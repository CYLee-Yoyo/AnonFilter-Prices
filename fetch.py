"""Public quote collector only. No game or account access. Standard library."""
import json, math, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

LEAGUE = 'Conquerors of Wraeclast'
BANDS = ('75-79', '80', '81', '82')
NAMES = json.loads(Path('bases.json').read_bytes())
MAX = 6_000_000
TABLETS = {t+' Tablet' for t in 'Abyss Ritual Delirium Expedition Irradiated Breach Temple Overseer'.split()}
FRAMES = ('Normal','Magic','Rare')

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

def tablet_quotes(old):
    query=urllib.parse.urlencode(dict(league=LEAGUE,type='PrecursorTablets'),quote_via=urllib.parse.quote)
    headers={'User-Agent':'AnonFilter-Prices/1.1 (https://github.com/CYLee-Yoyo/AnonFilter-Prices/issues)','Accept':'application/json'}
    if old.get('etag'):headers['If-None-Match']=old['etag']
    req=urllib.request.Request('https://poe.ninja/poe2/api/economy/stash/current/item/overview?'+query,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=25) as r:
            require(r.status==200 and urllib.parse.urlsplit(r.url).netloc=='poe.ninja','Unexpected market')
            raw=r.read(MAX+1)
            require(len(raw)<=MAX,'Oversize market')
            return parse_tablets(json.loads(raw),r.headers.get('ETag',''))
    except urllib.error.HTTPError as exc:
        if exc.code!=304 or not old.get('etag'):raise
        return {key:old[key] for key in ('etag','rates','rows')}

def parse_tablets(data,etag):
    core=data['core']
    require(core['primary']=='divine','Wrong primary')
    rates={k:core['rates'][k] for k in ('exalted','chaos')}
    require(all(type(x) in (int,float) and 0<x<1e6 for x in rates.values()),'Bad rates')
    rows={}
    for line in data['lines']:
        name,frame=line.get('baseType'),line.get('variant')
        if name not in TABLETS or frame not in FRAMES or line.get('corrupted') is not False:continue
        if line.get('category')!='Tablet' or line.get('name')!=name:continue
        p,n=line.get('primaryValue'),line.get('listingCount')
        if type(p) not in (int,float) or not 0<p<1e5 or type(n)!=int or not 0<n<=100_000_000:continue
        require(frame not in rows.setdefault(name,{}),'Duplicate tablet variant')
        rows[name][frame]=[p,n]
    require(rows,'No tablet quotes')
    return dict(etag=etag,rates=rates,rows=rows)

def tablet_levels(data):
    # priceListings describes the actual median, not the whole observation window.
    result={}
    for item in data['items']:
        name=item.get('nameEn')
        if name not in TABLETS or item.get('baseKind')!='normal':continue
        for il in ('<75',*BANDS,'83+'):
            stat=item.get('bands',{}).get(il)
            if not stat:continue
            p,n,day=stat.get('medianEx'),stat.get('priceListings'),stat.get('latestDay')
            if type(p) not in (float,int) or not 0<p<1e6 or type(n)!=int or not 0<n<=100_000_000:continue
            if not isinstance(day,str) or not 0<=(date.fromisoformat(data['asOfDay'])-date.fromisoformat(day)).days<=7:continue
            result.setdefault(name,{})[il]=[p,n,day]
    return result

def collect(load=request, now=None, ninja=None):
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
        if days==7 and ninja:
            try:result['tablets']=dict(ninja,white=tablet_levels(data))
            except (KeyError,ValueError,TypeError):
                result['tablets']=dict(ninja,white={})
                print('Tablet levels unavailable')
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
    old=json.loads(Path('prices.json').read_bytes())['data'] if Path('prices.json').exists() else {}
    try:
        quotes=tablet_quotes(old.get('tablets',{}) if old.get('league')==LEAGUE else {})
        print('Tablet variants:',sum(len(v) for v in quotes['rows'].values()))
    except Exception as exc:
        quotes=None
        print('::warning::Tablet quotes unavailable, using filter defaults:',type(exc).__name__)
    out=collect(ninja=quotes)
    if old:
        if old['league']==LEAGUE:
            require(all(out['windows'][d]['day']>=old['windows'][d]['day'] for d in ('7','14')), 'Provider date went backwards')
            require(out['collected']>old['collected'],'Invalid timestamp')
    Path('quotes.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')),encoding='utf8')

