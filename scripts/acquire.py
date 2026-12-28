"""Fetch both official inventories. Cross-check published counts before transforming."""
import csv
import io
import json
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from sources import HRM_LAYER, TOR_PACKAGE, TORONTO


TRANSIENT_HTTP = {408, 500, 502, 503, 504, 522, 524}


def fetch(url):
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "Beach Sheet public sample archive (+https://coolcode.ca/beachsheet/)"})
            with urlopen(request, timeout=120) as response:
                raw = response.read()
                length = response.headers.get("Content-Length")
                if length and len(raw) != int(length):
                    raise ValueError("Incomplete response from " + url)
                return raw
        except (OSError, ValueError) as error:
            if isinstance(error, HTTPError) and (
                error.code not in TRANSIENT_HTTP
                or (error.headers and error.headers.get("Retry-After") is not None)
            ):
                raise
            if attempt == 2:
                raise
            # Let a busy gateway recover without increasing request volume.
            time.sleep((10, 30)[attempt])


def toronto():
    pkg = json.loads(fetch(TOR_PACKAGE))["result"]
    resources = pkg["resources"]
    csv_url = next(r["url"] for r in resources if r["url"].endswith("-4326.csv"))
    resource = next(r["id"] for r in resources if r.get("datastore_active"))
    count_url = TORONTO + "/api/3/action/datastore_search?" + urlencode({"resource_id": resource, "limit": 0})
    expected = json.loads(fetch(count_url))["result"]["total"]
    rows = list(csv.DictReader(io.StringIO(fetch(csv_url).decode("utf-8-sig"))))
    if not rows or len(rows) != expected or len({r["_id"] for r in rows}) != expected:
        raise ValueError("Toronto CSV and published record counts disagree")
    return rows


def halifax():
    def query(**params):
        return json.loads(fetch(HRM_LAYER + "/query?" + urlencode({"f": "json", **params})))

    expected = set(query(where="1=1", returnIdsOnly="true")["objectIds"])
    if not expected:
        raise ValueError("Empty Halifax inventory")
    rows = []
    # Short range queries avoid URL length and transfer-size limits. Source IDs may have gaps.
    low, high = min(expected), max(expected)
    for start in range(low, high + 1, 900):
        end = min(start + 899, high)
        result = query(where=f"OBJECTID BETWEEN {start} AND {end}", outFields="*")
        batch = [f["attributes"] for f in result["features"]]
        if result.get("exceededTransferLimit"):
            raise ValueError("Halifax truncated a page")
        rows.extend(batch)
    if len(rows) != len(expected) or {r["OBJECTID"] for r in rows} != expected:
        raise ValueError("Halifax inventory changed during collection")
    return rows
