"""Build a compact local inventory. All files are staged before replacing the capture."""
import json
import re
import tempfile
import unicodedata
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from acquire import halifax, toronto
from sources import SOURCES

ROOT = Path(__file__).resolve().parents[1]
UNNAMED = "Sites without a recorded beach name"


def slug(label):
    plain = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode("ascii")
    return re.sub("[^a-z0-9]+", "-", plain.lower()).strip("-")


def normalize(city, row):
    if city == "Toronto":
        day, beach, station = (row[k] for k in ("collectionDate", "beachName", "siteName"))
        marker, units, reading, limit = "E. coli", "CFU/100 mL", row["eColi"], None
    else:
        day, beach, station = (row[k] for k in ("SAMPLING_DATE", "BEACH_NAME", "BEACH_SAMPLE_NAME"))
        marker = row["PARAMETER"].strip()
        if marker.casefold() in {"escherichia coli", "e. coli"}:
            marker = "E. coli"
        units = row["UNITS"].strip()
        if units.casefold().replace(" ", "") == "cfu/100ml":
            units = "CFU/100 mL"
        reading, limit = row["REPORT_VALUE"], row["REPORTABLE_DETECTION_LIMIT"]
    if not day or not station or not marker or not units:
        raise ValueError(f"Incomplete sample identity in {city}: {row}")
    day = date.fromisoformat(day).isoformat()
    value = None if reading is None or not str(reading).strip() else str(reading).strip()
    site = " ".join(station.split())
    return (beach or UNNAMED).strip(), [day, site, marker, units, value, limit]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def collect(raw, dest, checked):
    catalog = {"checked_at": checked, "cities": {}, "beaches": {}}
    total = 0
    for city, items in raw.items():
        groups = defaultdict(list)
        for item in items:
            name, row = normalize(city, item)
            groups[name].append(row)
        if not groups:
            raise ValueError(f"No samples in {city}")
        total += len(items)
        city_summary = dict(SOURCES[city], count=len(items), named_beaches=len(groups) - int(UNNAMED in groups))
        catalog["cities"][city] = city_summary
        days = []
        for name, rows in sorted(groups.items()):
            key = slug(city + "-" + name)
            if key in catalog["beaches"]:
                raise ValueError(f"Ambiguous source beach identifier {key}")
            rows.sort(key=lambda r: (r[0], r[1], r[2], str(r[4]), str(r[5])))
            years = defaultdict(list)
            for r in rows:
                years[r[0][:4]].append(r)
            for year, season in years.items():
                write(dest / key / (year + ".json"), season)
            days.extend([rows[0][0], rows[-1][0]])
            results = [r for r in rows if r[4] is not None]
            catalog["beaches"][key] = {
                "city": city, "name": name, "years": sorted(years, reverse=True), "count": len(rows),
                "first": rows[0][0], "last": rows[-1][0], "reported": len(results),
                "last_reported": results[-1][0] if results else None, "sites": len({r[1] for r in rows}),
                "indicators": sorted({r[2] for r in rows}),
            }
        city_summary.update(first=min(days), last=max(days))
    catalog["count"] = total
    write(dest / "index.json", catalog)
    write(dest / "status.json", {"checked_at": checked, "count": total, "cities": {
        city: {"count": s["count"], "last_sample_date": s["last"]} for city, s in catalog["cities"].items()}})
    return catalog


def main():
    from metro import collect_metro
    from ottawa import collect_ottawa
    with ThreadPoolExecutor(2) as pool:
        t, h = pool.submit(toronto), pool.submit(halifax)
        raw = {"Toronto": t.result(), "Halifax": h.result()}
    dest = ROOT / "web/data"
    previous = json.loads((dest / "index.json").read_text()) if (dest / "index.json").exists() else None
    with tempfile.TemporaryDirectory(dir=ROOT / "web") as work:
        tmp = Path(work) / "data"
        new = collect(raw, tmp, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        collect_metro(tmp,new["checked_at"])
        collect_ottawa(tmp,new["checked_at"])
        from rain import update
        try:
            update(tmp,dest/'rain.json')
        except (OSError,ValueError,KeyError,TypeError) as err:
            import shutil
            print('::warning::Retaining prior precipitation comparison',err)
            shutil.copyfile(dest/'rain.json',tmp/'rain.json')
        if previous:
            for city, s in previous["cities"].items():
                n = new["cities"][city]
                if n["count"] < s["count"] * .9 or n["first"] > s["first"] or n["last"] < s["last"]:
                    raise ValueError(f"Unexpected loss of {city} history. Review the upstream inventory.")
        if dest.exists():
            dest.rename(Path(work) / "previous")
        try:
            tmp.rename(dest)
        except OSError:
            if (Path(work) / "previous").exists():
                (Path(work) / "previous").rename(dest)
            raise
    print(f"Checked {new['count']:,} municipal sample records.")


if __name__ == "__main__":
    main()
