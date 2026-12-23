"""Take one dated municipal beach snapshot. Never send provider output to a log."""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, Request


DEST = Path(__file__).resolve().parents[1] / 'web' / 'montevideo'
TOKEN = 'https://mvdapi-auth.montevideo.gub.uy/auth/realms/pci/protocol/openid-connect/token'
BEACHES = 'https://api.montevideo.gub.uy/api/environment/beaches'
SOURCE = 'https://api.montevideo.gub.uy/apidocs/beaches'
LIMIT = 2_000_000
KEYS = ('MONTEVIDEO_BEACHES_CLIENT_ID', 'MONTEVIDEO_BEACHES_CLIENT_SECRET')
ERRORS = {
    'missing': 'Montevideo Beaches client ID or secret is missing. Check repository secrets.',
    'rejected': 'Montevideo Beaches denied access. Check the client ID, secret and Playas subscription.',
    'quota': 'Montevideo Beaches rate limit reached. Wait before the next collection.',
    'upstream': 'Montevideo Beaches service or connection failed. Retry later.',
    'invalid': 'Montevideo Beaches returned incomplete or unexpected data. Review coverage.',
}


class CollectionError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(request):
    try:
        with build_opener(NoRedirect).open(request, timeout=35) as response:
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT or response.status != 200:
                raise CollectionError('invalid')
            return json.loads(raw)
    except HTTPError as exc:
        if exc.code in (401, 403) or (request.full_url == TOKEN and exc.code == 400):
            raise CollectionError('rejected') from None
        raise CollectionError('quota' if exc.code == 429 else 'upstream') from None


def label(value, required=False):
    if value is None:
        value = ''
    if not isinstance(value, (int, str)) or isinstance(value, bool):
        raise CollectionError('invalid')
    value = ' '.join(str(value).split())
    if (required and not value) or len(value) > 300 or '://' in value or '@' in value:
        raise CollectionError('invalid')
    return value


def identity(text):
    # The station table names its beach but supplies no beach ID.
    text = unicodedata.normalize('NFKD', text.casefold())
    clean = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'^playa\s+', '', clean)


def point(row):
    location = row.get('location')
    if not location:
        return None
    xy = location.get('coordinates')
    if (location.get('type') != 'Point' or not isinstance(xy, list) or len(xy) != 2
            or not all(type(n) in (int, float) and math.isfinite(n) for n in xy)
            or not (-56.7 <= xy[0] <= -55.8 and -35.1 <= xy[1] <= -34.6)):
        return None
    return [round(n, 6) for n in xy]


def expiry(value):
    # Missing offsets are ambiguous and must never make a flag look recent.
    try:
        end = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if end.tzinfo is not None:
            return end.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except (AttributeError, TypeError, ValueError, OverflowError):
        pass
    return None


def normalized(rows, stations=False):
    if not isinstance(rows, list) or not rows:
        raise CollectionError('invalid')
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise CollectionError('invalid')
        key = label(row.get('id'), required=True)
        if key in result:
            raise CollectionError('invalid')
        item = dict(id=key, name=label(row.get('name'), required=True), point=point(row))
        if stations:
            if not ('safetyFlag' in row or 'healthFlag' in row):
                raise CollectionError('invalid')
            safety = label(row.get('safetyFlag')).casefold()
            health = str(row.get('healthFlag')).strip().casefold()
            item.update(
                beach=label(row.get('beach')), address=label(row.get('address')),
                safety=safety if safety in ('red', 'yellow', 'green', 'black') else None,
                safety_until=expiry(row.get('safetyFlagExpiration')),
                health={'true': True, 'false': False}.get(health),
                health_until=expiry(row.get('healthFlagExpiration')),
                cause=label(row.get('healthFlagCauseDesc')) if health == 'true' else '',
            )
        else:
            item['description'] = label(row.get('description'))
        result[key] = item
    return sorted(result.values(), key=lambda row: (row['name'], row['id']))


def collect(env, get, stamp, previous):
    cid, secret = (env.get(key, '').strip() for key in KEYS)
    if not cid or not secret:
        raise CollectionError('missing')
    form = urlencode(dict(grant_type='client_credentials', client_id=cid, client_secret=secret))
    auth = get(Request(TOKEN, data=form.encode(), headers={'Content-Type': 'application/x-www-form-urlencoded'}))
    token = auth.get('access_token') if isinstance(auth, dict) else None
    if not isinstance(token, str) or not token.strip() or any(c.isspace() for c in token):
        raise CollectionError('invalid')
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/json'}
    beaches = normalized(get(Request(BEACHES, headers=headers)))
    stations = normalized(get(Request(BEACHES + '/lifeguardstations', headers=headers)), True)
    names = {}
    for beach in beaches:
        names.setdefault(identity(beach['name']), []).append(beach['id'])
    for station in stations:
        matches = names.get(identity(station['beach']), [])
        station['beach_id'] = matches[0] if len(matches) == 1 else None
    for key, rows in (('beaches', beaches), ('stations', stations)):
        if len(rows) < .75 * len(previous.get(key, [])):
            raise CollectionError('invalid')
    data = dict(checked_at=stamp, source=SOURCE, provider='Intendencia de Montevideo',
                dataset='Servicio de playas', licence='Licencia de Datos Abiertos – Uruguay',
                changes='CoolCode selected and normalized fields and linked stations by beach name.',
                beaches=beaches, stations=stations)
    encoded = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    if any(value in encoded for value in (cid, secret, token)):
        raise CollectionError('invalid')
    return data


def health(status):
    result = status.get('error') or ('ok' if status.get('ok') else 'pending')
    return [dict(key=key, status=result, checkedAt=status.get('attempted_at'),
                 lastSuccessAt=status.get('checked_at')) for key in KEYS]


def save(path, data):
    staged = path.with_suffix('.tmp')
    staged.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n',
                      encoding='utf-8')
    staged.replace(path)


def refresh(dest=DEST, env=os.environ, get=fetch, stamp=None):
    stamp = stamp or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    dest.mkdir(exist_ok=True, parents=True)
    path = dest / 'data.json'
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    error = None
    try:
        fresh = collect(env, get, stamp, data)
        save(path, fresh)
        data = fresh
    except CollectionError as exc:
        error = str(exc) if str(exc) in ERRORS else 'invalid'
    except (ValueError, KeyError, TypeError, AttributeError):
        error = 'invalid'
    except Exception:
        # Even exception strings can contain provider data or request details.
        error = 'upstream'
    stations = data.get('stations', [])
    summary = dict(ok=error is None, error=error, attempted_at=stamp, checked_at=data.get('checked_at'),
                   count=len(stations), beaches=len(data.get('beaches', [])),
                   unmatched=sum(s['beach_id'] is None for s in stations))
    save(dest / 'status.json', summary)
    if error:
        print('::error::' + ERRORS[error])
        return 1
    print(f"Checked {summary['beaches']} beaches and {len(stations)} stations. "
          f"{summary['unmatched']} stations without a unique beach match.")
    return 0


if __name__ == '__main__':
    raise SystemExit(refresh())
