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

# Rolling public snapshots for recruitment, shared across browsers. No account data.
HOUR = 3600000
DAY = 24 * HOUR

def growth_history(dest, host, results, collected):
    path = dest / 'growth-history.json'
    try:
        previous = json.loads(path.read_text(encoding='utf-8'))
        if previous.get('schema') != 1 or previous.get('world') != host: previous = {}
    except (OSError, ValueError): previous = {}
    rows = sorted([int(r[0]), int(r[5]), int(r[4])] for r in results['village'][2])
    sha = results['village'][1]['sha256']
    at = results['village'][1].get('sourceModifiedMs', collected)
    samples = previous.get('samples', [])
    # On first installation, seed from the existing verified public snapshot if available.
    if not samples:
        try:
            old_meta=json.loads((dest/'meta.json').read_text(encoding='utf-8'))
            vmeta=old_meta['files']['village']; old_bytes=(dest/'village.txt').read_bytes()
            old_at=vmeta.get('sourceModifiedMs',old_meta['collectedAtMs'])
            if old_meta['world']==host and 0<old_at<at and old_at>=collected-30*DAY and len(old_bytes)==vmeta['bytes'] and hashlib.sha256(old_bytes).hexdigest()==vmeta['sha256']:
                old_rows=[]; seen=set()
                for line in old_bytes.decode('utf-8-sig').splitlines():
                    if not line.strip(): continue
                    c=line.split(',')
                    if len(c)<7 or not all(nat(c[i]) for i in (0,4,5)) or int(c[0])<=0 or int(c[0]) in seen: raise ValueError('Invalid previous village snapshot')
                    seen.add(int(c[0]));old_rows.append([int(c[0]),int(c[5]),int(c[4])])
                if old_rows: samples=[{'time':old_at,'rows':sorted(old_rows)}];previous['lastSha']=vmeta['sha256']
        except (OSError,ValueError,TypeError,KeyError,IndexError): pass
    last = samples[-1] if samples else None
    changes = {int(i):int(t) for i,t in previous.get('changes', []) if t>=collected-30*DAY}
    if last and at <= last['time']:
        if rows != last['rows']: raise ValueError('Growth history: changed data without a newer source timestamp')
    elif not last or results['village'][1].get('sourceModifiedMs') or previous.get('lastSha') != sha:
        old = {r[0]:r[2] for r in last['rows']} if last else {}
        for i,_,owner in rows:
            if i in old and old[i] != owner: changes[i] = at
        samples.append({'time':at,'rows':rows})
    # Conquests are optional; record observed transitions even if the file is absent.
    if 'conquer' in results:
        for r in results['conquer'][2]:
            i,t=int(r[0]),int(r[1])*1000
            if t>=collected-30*DAY: changes[i]=max(t,changes.get(i,0))
    samples=[x for x in samples if x['time']>=collected-30*DAY]
    if not samples: samples=[{'time':at,'rows':rows}]
    # Preserve the latest snapshot and historical anchors before thinning. Keep both row and byte caps.
    latest=samples[-1]; kept={latest['time']:latest}; used=len(latest['rows'])
    def add(x):
        nonlocal used
        if x and x['time'] not in kept and used+len(x['rows'])<=1100000 and len(kept)<64:
            kept[x['time']]=x; used+=len(x['rows'])
    for hours in (1,3,6,12,24,48,168,336,720):
        add(next((x for x in reversed(samples) if x['time']<=latest['time']-hours*HOUR),None))
    add(samples[0])
    buckets={}
    for x in samples:
        step=HOUR if latest['time']-x['time']<=48*HOUR else DAY
        buckets[(step,x['time']//step)]=x
    for x in sorted(buckets.values(),key=lambda x:x['time'],reverse=True): add(x)
    ids={r[0] for r in rows}
    changes=[[i,t] for i,t in sorted(changes.items()) if i in ids]
    doc={'schema':1,'world':host,'lastSha':sha,'conquestsAvailable':'conquer' in results,'samples':sorted(kept.values(),key=lambda x:x['time']),'changes':changes}
    payload=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    if len(payload)>45000000 or used>1100000: raise ValueError('Growth history exceeds size limit')
    return payload,{'sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload),'samples':len(doc['samples'])}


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
    # History failure must not block the already validated map publication.
    try:
        history,history_meta=growth_history(dest,host,results,meta['collectedAtMs'])
        (dest/'growth-history.json').write_bytes(history)
        meta['growthHistory']=history_meta
    except (ValueError,OSError,TypeError,KeyError,IndexError) as e:
        print(f'{host}: growth history unavailable: {e}',file=sys.stderr)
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
