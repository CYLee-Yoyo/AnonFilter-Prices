"""Public quote collector only. No game or account access. Standard library."""
import json, math, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

LEAGUE = 'Conquerors of Wraeclast'
BANDS = ('75-79', '80', '81', '82')
NAMES = json.loads(Path('bases.json').read_bytes())
MAX = 6_000_000

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def request(days):
    params = urllib.parse.urlencode(dict(kind='bases', league=LEAGUE, baseKind='normal', days=days, minListings=1))
    req = urllib.request.Request('https://www.poe2way.com/api/market/item-values?' + params,
          headers={'User-Agent':'AnonFilter-Prices/1.0 (https://github.com/CYLee-Yoyo/AnonFilter-Prices)', 'Accept':'application/json'})
    with urllib.request.urlopen(req, timeout=35) as r:
        require(r.status==200 and urllib.parse.urlsplit(r.url).netloc=='www.poe2way.com','Unexpected response')
        data = r.read(MAX+1)
        require(len(data)<=MAX,'Response too large')
    return json.loads(data)

def collect(load=request, now=None):
    now = now or datetime.now(timezone.utc)
    result = dict(schema=1, league=LEAGUE, collected=int(now.timestamp()), windows={})
    require(len(set(NAMES))==len(NAMES) and 20<=len(NAMES)<=500, 'Invalid watch list')
    dates=[]
    for days in (7,14):
        data=load(days)
        require(data['league']==LEAGUE and data['windowDays']==days,'Wrong league or window')
        day=date.fromisoformat(data['asOfDay'])
        require(-1<=(now.date()-day).days<=3,'Check provider date')
        dates.append(day)
        rows={}
        for item in data['items']:
            name=item['nameEn']
            if name not in NAMES or item['baseKind']!='normal':
                continue
            require(name not in rows,'Duplicate item')
            latest=date.fromisoformat(item['latestDay'])
            require(0<=(day-latest).days<=days,'Bad item date')
            bands=[]
            for k in BANDS:
                stat=item['bands'].get(k)
                if stat is None:
                    bands.append(None)
                    continue
                p,n=stat['medianEx'],stat['listings']
                require(type(p) in (int,float) and math.isfinite(p) and 0<p<1_000_000 and
                        type(n)==int and 0<n<=100_000_000, 'Invalid price or sample size')
                bands.append([p,n])
            rows[name]=[latest.isoformat(),bands]
        count=sum(bool(v) for x in rows.values() for v in x[1])
        require(len(rows)>=len(NAMES)*.75 and count>=len(NAMES)*2,'Unexpectedly low coverage')
        result['windows'][str(days)]=dict(day=day.isoformat(),rows=rows)
        print(days,'days,',day,len(rows),'bases,',count,'quotes')
    require(abs((dates[0]-dates[1]).days)<=1,'Mismatched windows')
    return result

if __name__=='__main__':
    out=collect()
    if Path('prices.json').exists():
        old=json.loads(Path('prices.json').read_bytes())['data']
        if old['league']==LEAGUE:
            require(all(out['windows'][d]['day']>=old['windows'][d]['day'] for d in ('7','14')), 'Provider date went backwards')
            require(out['collected']>old['collected'],'Invalid timestamp')
    Path('quotes.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')),encoding='utf8')

