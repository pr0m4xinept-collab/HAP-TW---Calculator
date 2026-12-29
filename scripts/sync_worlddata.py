#!/usr/bin/env python3
"""Validate public map snapshots before replacing a world. No credentials or game actions."""
import argparse, concurrent.futures, csv, hashlib, io, json, os, re, sys, tempfile, time, urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse

WORLDS=('pt119.tribalwars.com.pt','ptc1.tribalwars.com.pt')
DOMAINS={'pt':'tribalwars.com.pt','br':'tribalwars.com.br','en':'tribalwars.net','de':'die-staemme.de','pl':'plemiona.pl','es':'guerrastribales.es','fr':'guerretribale.fr','nl':'tribalwars.nl','it':'tribals.it','tr':'klanlar.org','cs':'divokekmeny.cz','sk':'divoke-kmene.sk','ro':'triburile.ro','ru':'voyna-plemyon.ru','hu':'klanhaboru.hu','gr':'fyletikesmaxes.gr','us':'tribalwars.us','uk':'tribalwars.co.uk','ch':'staemme.ch'}
REQUIRED=('ally','player','village'); OPTIONAL=('kill_att','kill_def','kill_sup','conquer'); FILES=REQUIRED+OPTIONAL; CAP=50_000_000

def ms(): return int(time.time()*1000)
def nat(s): return bool(re.fullmatch(r'[0-9]+',s)) and int(s)<=9007199254740991

def market(host):
    if not isinstance(host,str) or len(host)>200: raise ValueError('Invalid host')
    for code,domain in DOMAINS.items():
        if re.fullmatch(re.escape(code)+r'[a-z]{0,3}[0-9]+\.'+re.escape(domain),host): return code,domain
    raise ValueError('Unrecognized public world host')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl): raise ValueError('Unexpected redirect')

def request(url,cap):
    req=urllib.request.Request(url,headers={'User-Agent':'HAP-Public-Map-Snapshot/2.0','Accept':'text/plain, */*;q=0.1'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=45) as r:
        if r.geturl()!=url: raise ValueError('Unexpected response URL')
        data=r.read(cap+1)
        if len(data)>cap: raise ValueError('Response too large')
        return data,r.headers.get('Last-Modified')

def catalog_hosts(text,code,domain):
    found=set()
    for row in csv.reader(io.StringIO(text)):
        if len(row)<3: continue
        try:
            u=urlparse(row[2]); h=u.hostname
            if u.scheme!='https' or u.netloc!=h or u.path not in ('','/') or u.query or u.fragment or market(h)!=(code,domain) or h!=row[0]+'.'+domain: continue
            found.add(h)
        except (ValueError,TypeError): continue
    return found

def verify_catalog(host):
    code,domain=market(host); b,_=request('https://www.'+domain+'/backend/get_servers_csv.php',1_000_000)
    if host not in catalog_hosts(b.decode('utf-8-sig'),code,domain): raise ValueError('World not confirmed by official public catalog')

def parse_rows(data,name,now=None):
    if name not in FILES or len(data)>CAP: raise ValueError('Invalid file')
    now=ms() if now is None else now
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
            if len(c)!=4 or not all(nat(x) for x in c) or not int(c[0]) or not int(c[1]) or int(c[1])*1000>now+60000: raise ValueError('conquer: invalid row')
        else:
            if len(c)!=3 or not all(nat(x) for x in c) or not int(c[0]) or not int(c[1]) or int(c[1]) in ids: raise ValueError(f'{name}: invalid row')
            ids.add(int(c[1]))
        rows.append(c)
    return rows

def fetch(host,name):
    market(host)
    if name not in FILES: raise ValueError('Invalid map file')
    url=f'https://{host}/map/{name}.txt'; data,last=request(url,CAP); rows=parse_rows(data,name)
    meta={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'rows':len(rows),'sourceURL':url}
    try:
        modified=int(parsedate_to_datetime(last).timestamp()*1000)
        if 0<modified<=ms(): meta['sourceModifiedMs']=modified
    except (ValueError,TypeError,KeyError,OverflowError,AttributeError): pass
    return data,meta,rows

def quality(results,strict=True):
    v,p,a=[results[k][2] for k in ('village','player','ally')]
    if not v: raise ValueError('Empty village map')
    owned=[x for x in v if int(x[4])]; tribal=[x for x in p if int(x[2])]
    players={int(x[0]) for x in p}; tribes={int(x[0]) for x in a}
    unknown_owners=sum(int(x[4]) not in players for x in owned); unknown_tribes=sum(int(x[2]) not in tribes for x in tribal)
    if owned and not p or tribal and not a: raise ValueError('Mandatory referenced data unavailable')
    # Snapshots can differ slightly in time; do not invent missing relationships.
    if strict and (unknown_owners>=20 and unknown_owners/max(1,len(owned))>.05 or unknown_tribes>=20 and unknown_tribes/max(1,len(tribal))>.05): raise ValueError('Suspicious cross-file mismatch; previous snapshot retained')
    return {'villages':len(v),'players':len(p),'tribes':len(a),'unknownOwners':unknown_owners,'unknownTribes':unknown_tribes}

def timestamp(entry,now):
    t=entry.get('sourceModifiedMs')
    if t is not None and (type(t) is not int or not 0<t<=now): raise ValueError('Invalid publication date')
    return t

def read_snapshot(root,host,now=None):
    market(host); now=ms() if now is None else now; dest=root/host
    if dest.is_symlink(): raise ValueError('World directory is symlink')
    manifest=dest/'meta.json'
    if manifest.is_symlink() or manifest.stat().st_size>200000: raise ValueError('Invalid manifest')
    meta=json.loads(manifest.read_text()); collected=meta.get('collectedAtMs')
    if meta.get('schema')!=1 or meta.get('world')!=host or type(collected) is not int or not 0<collected<=now+60000: raise ValueError('Invalid world manifest')
    f=meta.get('files'); missing=meta.get('optionalMissing')
    if not isinstance(f,dict) or not set(REQUIRED)<=set(f)<=set(FILES) or not isinstance(missing,list) or set(missing)!=set(OPTIONAL)-set(f) or len(missing)!=len(set(missing)): raise ValueError('Inconsistent manifest file list')
    results={}
    for k,e in f.items():
        if not isinstance(e,dict) or type(e.get('bytes')) is not int or not 0<=e['bytes']<=CAP or not re.fullmatch('[a-fA-F0-9]{64}',str(e.get('sha256',''))): raise ValueError('Invalid file metadata: '+k)
        timestamp(e,min(now,collected));
        if 'sourceURL' in e and e['sourceURL']!=f'https://{host}/map/{k}.txt': raise ValueError('Source URL mismatch: '+k)
        p=dest/(k+'.txt')
        if p.is_symlink() or p.stat().st_size!=e['bytes']: raise ValueError('Size mismatch: '+k)
        b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()!=e['sha256'].lower(): raise ValueError('Hash mismatch: '+k)
        rows=parse_rows(b,k,now)
        if 'rows' in e and (type(e['rows']) is not int or e['rows']!=len(rows)): raise ValueError('Row count mismatch: '+k)
        results[k]=(b,e,rows)
    q=quality(results,strict=False)
    if 'quality' in meta and meta['quality']!=q: raise ValueError('Quality metadata mismatch')
    return meta,results,q

def check_transition(previous,results,errors):
    if previous is None: return
    oldmeta,old,_=previous
    for k in REQUIRED:
        before=old[k][1].get('sourceModifiedMs'); after=results[k][1].get('sourceModifiedMs')
        if before and (not after or after<before): raise ValueError(k+': older or undated replacement refused')
        n,m=len(old[k][2]),len(results[k][2])
        if n>=100 and m*2<n: raise ValueError(k+': suspicious reduction above 50%; manual investigation required')
    for k in OPTIONAL:
        if k not in old or k not in results: continue
        before=old[k][1].get('sourceModifiedMs'); after=results[k][1].get('sourceModifiedMs')
        if before and (not after or after<before): del results[k];errors[k]='older or undated optional file omitted'

def sync(root,host):
    market(host); root.mkdir(parents=True,exist_ok=True); dest=root/host
    prev=read_snapshot(root,host) if dest.exists() else None
    if prev and (set(x.name for x in dest.iterdir())-({'meta.json'}|{k+'.txt' for k in FILES}) or 'growthHistory' in prev[0]): raise ValueError('Unmanaged historical files; refusing to remove them')
    results={};errors={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs={pool.submit(fetch,host,k):k for k in FILES}
        for f in concurrent.futures.as_completed(jobs):
            k=jobs[f]
            try: results[k]=f.result()
            except Exception as e: errors[k]=str(e)
    if any(k not in results for k in REQUIRED): raise ValueError(f'Mandatory files unavailable: {errors}')
    q=quality(results);check_transition(prev,results,errors)
    meta={'schema':1,'world':host,'collectedAtMs':ms(),'files':{k:v[1] for k,v in results.items()},'optionalMissing':sorted(errors),'quality':q}
    # Prepare and verify an entire world outside the tracked worktree. Swap only validated directory.
    with tempfile.TemporaryDirectory(prefix='.hap-world-',dir=root.parent) as tmp:
        stage=Path(tmp)/host;stage.mkdir()
        for k,v in results.items(): (stage/f'{k}.txt').write_bytes(v[0])
        (stage/'meta.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n',encoding='utf-8')
        read_snapshot(Path(tmp),host)
        old=Path(tmp)/'previous'
        if dest.exists(): os.replace(dest,old)
        try: os.replace(stage,dest)
        except BaseException:
            if old.exists(): os.replace(old,dest)
            raise
    print(f'{host}: {q}; optional missing: {sorted(errors)}')

def audit(root,host):
    meta,_,q=read_snapshot(root,host); dates=[meta['files'][k].get('sourceModifiedMs') for k in REQUIRED]; age='unknown' if None in dates else f'{max(0,(ms()-min(dates))/3600000):.2f} h'
    print(f'{host}: hashes/formats valid; {q}; oldest mandatory publication: {age}; mirror collection: {meta["collectedAtMs"]}')

def main():
    p=argparse.ArgumentParser();p.add_argument('destination',type=Path);p.add_argument('--audit-only',action='store_true');p.add_argument('--world',action='append',default=[]);args=p.parse_args();failed=[]
    for host in list(dict.fromkeys(args.world or WORLDS)):
        try:
            if args.audit_only: audit(args.destination,host)
            else:
                if host not in WORLDS: verify_catalog(host)
                sync(args.destination,host)
        except Exception as e: print(f'{host}: {e}',file=sys.stderr);failed.append(host)
    return int(bool(failed))
if __name__=='__main__': raise SystemExit(main())
