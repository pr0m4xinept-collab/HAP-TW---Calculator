#!/usr/bin/env python3
"""Publish validated public map snapshots. No login, cookies or game actions."""
import argparse, concurrent.futures, hashlib, json, re, sys, time, urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path

WORLDS = ('pt119.tribalwars.com.pt', 'ptc1.tribalwars.com.pt')
REQUIRED = ('ally', 'player', 'village')
OPTIONAL = ('kill_att', 'kill_def', 'kill_sup', 'conquer')
CAP = 50_000_000

def ms(): return int(time.time()*1000)
def nat(s): return bool(re.fullmatch(r'[0-9]+',s)) and int(s)<=9007199254740991

def fetch(host, name):
    url=f'https://{host}/map/{name}.txt'
    req=urllib.request.Request(url,headers={'User-Agent':'HAP-Public-Map-Snapshot/1.0','Accept':'text/plain, */*;q=0.1'})
    with urllib.request.urlopen(req,timeout=45) as r:
        if r.geturl()!=url: raise ValueError(f'Unexpected redirect: {name}')
        data=r.read(CAP+1)
        if len(data)>CAP: raise ValueError(f'{name}: file too large')
        text=data.decode('utf-8-sig',errors='strict')
        if text.lstrip().startswith('<'): raise ValueError(f'{name}: HTML response')
        ids=set(); coords=set(); rows=[]
        for line in text.splitlines():
            if not line.strip(): continue
            c=line.strip().split(',')
            if name in REQUIRED:
                n,cols={'ally':(8,(3,4,5,6,7)), 'player':(6,(2,3,4,5)), 'village':(7,(2,3,4,5))}[name]
                if len(c)<n or not nat(c[0]) or int(c[0])==0 or any(not nat(c[i]) for i in cols) or int(c[0]) in ids: raise ValueError(f'{name}: invalid or duplicate row')
                ids.add(int(c[0]))
                if name=='village':
                    xy=(int(c[2]),int(c[3]))
                    if max(xy)>999 or xy in coords: raise ValueError('village: invalid or duplicate position')
                    coords.add(xy)
            elif name=='conquer':
                if len(c)!=4 or not all(nat(x) for x in c) or not int(c[0]) or not int(c[1]) or int(c[1])*1000>ms()+60000: raise ValueError('conquer: invalid row')
            else:
                if len(c)!=3 or not all(nat(x) for x in c) or not int(c[0]) or not int(c[1]) or int(c[1]) in ids: raise ValueError(f'{name}: invalid row')
                ids.add(int(c[1]))
            rows.append(c)
        meta={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
        try:
            modified=int(parsedate_to_datetime(r.headers['Last-Modified']).timestamp()*1000)
            if 0<modified<=ms(): meta['sourceModifiedMs']=modified
        except (ValueError,TypeError,KeyError,OverflowError): pass
        return data,meta,rows

def sync(root,host):
    dest=root/host; dest.mkdir(parents=True,exist_ok=True)
    results={}; errors={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs={pool.submit(fetch,host,k):k for k in REQUIRED+OPTIONAL}
        for f in concurrent.futures.as_completed(jobs):
            k=jobs[f]
            try: results[k]=f.result()
            except Exception as e: errors[k]=str(e)
    if any(k not in results for k in REQUIRED): raise ValueError(f'Mandatory files unavailable: {errors}')
    if not results['village'][2]: raise ValueError('Empty village map')
    if not results['player'][2] and any(int(x[4]) for x in results['village'][2]): raise ValueError('Missing players')
    if not results['ally'][2] and any(int(x[2]) for x in results['player'][2]): raise ValueError('Missing tribes')
    try: prev=json.loads((dest/'meta.json').read_text())
    except (OSError,ValueError): prev={}
    for k in REQUIRED:
        old=prev.get('files',{}).get(k,{}).get('sourceModifiedMs'); new=results[k][1].get('sourceModifiedMs')
        if old and new and new<old: raise ValueError(f'{k}: older snapshot refused')
    # Prepare the entire snapshot before writing. Git publishes the files together in one commit.
    meta={'schema':1,'world':host,'collectedAtMs':ms(),'files':{k:v[1] for k,v in results.items()},'optionalMissing':sorted(errors)}
    for k,v in results.items(): (dest/f'{k}.txt').write_bytes(v[0])
    for k in OPTIONAL:
        if k not in results: (dest/f'{k}.txt').unlink(missing_ok=True)
    (dest/'meta.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(f'{host}: {len(results["village"][2])} villages; optional missing: {sorted(errors)}')

def main():
    p=argparse.ArgumentParser();p.add_argument('destination',type=Path);args=p.parse_args();failed=[]
    for host in WORLDS:
        try: sync(args.destination,host)
        except Exception as e: print(f'{host}: {e}',file=sys.stderr);failed.append(host)
    return int(bool(failed))
if __name__=='__main__': raise SystemExit(main())
