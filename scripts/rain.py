"""One observation per named beach, indicator and sampling date. No pooling across cities."""
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import median
import json
from urllib.request import urlopen

WEB=Path(__file__).resolve().parents[1]/'web'
BASE='https://api.weather.gc.ca/collections/climate-daily/items'

def climate(gauge,payload):
    days={}
    for feature in payload['features']:
        p=feature['properties']
        if p['CLIMATE_IDENTIFIER']!=gauge['id']: raise ValueError('Incorrect climate station')
        d=p['LOCAL_DATE'][:10]
        date.fromisoformat(d)
        mm=p.get('TOTAL_PRECIPITATION')
        if type(mm) in (int,float) and 0<=mm<2000 and p.get('TOTAL_PRECIPITATION_FLAG')!='M':
            if d in days: raise ValueError('Duplicate daily reading')
            days[d]=mm
    if not days or any(l['rel']=='next' for l in payload.get('links',[])):
        raise ValueError('Incomplete precipitation file')
    return days

def combine(rows,weather):
    groups=defaultdict(list)
    for d,site,marker,units,value,limit in rows:
        if units!='CFU/100 mL': raise ValueError('Unknown sample units')
        groups[(d,marker)].append(float(value) if str(value).isnumeric() else None)
    result=defaultdict(list)
    for (d,marker),values in sorted(groups.items()):
        day=date.fromisoformat(d)
        mm=[weather.get(str(day-timedelta(days=lag))) for lag in range(1,4)]
        numeric=[n for n in values if n is not None]
        result[marker].append([d,median(numeric) if numeric else None,len(numeric),len(values)-len(numeric),*mm])
    return result

def update(data,previous=None,cache=None):
    stations=json.loads((WEB/'rain-stations.json').read_text())
    index=json.loads((data/'index.json').read_text())
    beaches={}
    now=datetime.now(timezone.utc)
    for city,gauge in stations.items():
        first,last=[index['cities'][city][k][:4] for k in ('first','last')]
        end=max(last,str(now.year))
        url=BASE+f"?CLIMATE_IDENTIFIER={gauge['id']}&datetime={first}-05-01/{end}-09-30&f=json&limit=10000"
        if cache: payload=json.loads(cache[city].read_text())
        else:
            with urlopen(url,timeout=90) as response: payload=json.load(response)
        weather=climate(gauge,payload)
        gauge.update(url=url,coordinates=payload['features'][0]['geometry']['coordinates'])
        for key,beach in index['beaches'].items():
            if beach['city']!=city or 'without-a-recorded-beach-name' in key: continue
            samples=[row for year in beach['years'] for row in json.loads((data/key/(year+'.json')).read_text())]
            series=combine(samples,weather)
            beaches[key]={'city':city,'name':beach['name'],'series':series}
    def count(bs):
        return sum(r[1] is not None and None not in r[4:] for b in bs.values() for series in b['series'].values() for r in series)
    if not count(beaches) or (previous and previous.exists() and count(beaches)<count(json.loads(previous.read_text())['beaches'])*.95):
        raise ValueError('Loss of sample and precipitation history')
    result={'retrieved':str(now.date()),'samplesChecked':index['checked_at'][:10],
            'columns':['date','medianCFU','numericSamples','omittedSamples','mm1DayBefore','mm2DaysBefore','mm3DaysBefore'],
            'stations':stations,'beaches':beaches}
    (data/'rain.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
    print(count(beaches),'beach-indicator days paired with three complete precipitation days')

if __name__=='__main__':update(WEB/'data', WEB/'data/rain.json')
