"""Read-only comparison of current official public game data and existing mirror.
No account data, no push, no publication. Use the already validated collector."""
import concurrent.futures, importlib.util, json, pathlib, sys, time, xml.etree.ElementTree as ET
p=pathlib.Path(__file__).resolve().parents[1]/'scripts'/'sync_worlddata.py'
if not p.exists():p=pathlib.Path(__file__).resolve().parent/'scripts'/'sync_worlddata.py'
s=importlib.util.spec_from_file_location('worlddata',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
mirror=pathlib.Path(sys.argv[1])
def read(host,fn):
    data,_=m.request(f'https://{host}/interface.php?func={fn}',1_000_000)
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise ValueError('Unsafe XML declaration')
    root=ET.fromstring(data)
    if root.tag!='config':raise ValueError('Unexpected root')
    return root
def table(root,allowed):
    seen=set();out={}
    for n in root:
        if n.tag in seen:raise ValueError('Duplicate row '+n.tag)
        seen.add(n.tag);row={}
        for f in n:
            if f.tag in row:raise ValueError('Duplicate field '+f.tag)
            if f.tag in allowed:row[f.tag]=f.text
        out[n.tag]=row
    return out
def compare(name,live,old):
    idx=lambda rows:{int(r[0]):r for r in rows}
    a,b=idx(live),idx(old);common=a.keys()&b.keys()
    r={'sameIDs':len(common),'newIDs':len(a.keys()-b.keys()),'absentIDs':len(b.keys()-a.keys()),'changedRows':sum(a[k]!=b[k] for k in common)}
    if name=='village':
        r.update(coordinateChanges=sum(a[k][2:4]!=b[k][2:4] for k in common),ownerChanges=sum(a[k][4]!=b[k][4] for k in common),pointsChanges=sum(a[k][5]!=b[k][5] for k in common))
    elif name=='player':r['tribeChanges']=sum(a[k][2]!=b[k][2] for k in common)
    return r
failed=[]
for host in m.WORLDS:
    try:
        m.verify_catalog(host)
        config=read(host,'get_config');buildings=read(host,'get_building_info')
        settings={k:config.findtext(k) for k in ('speed','unit_speed','game/buildtime_formula','game/base_production','game/archer','game/church','game/watchtower','game/knight','snob/gold')}
        fields={'wood','stone','iron','wood_factor','stone_factor','iron_factor','pop','pop_factor','build_time','build_time_factor','min_level','max_level'}
        print('OFFICIAL_BUILDINGS '+json.dumps({'host':host,'settings':settings,'buildings':table(buildings,fields)},separators=(',',':'),sort_keys=True),flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            jobs={k:pool.submit(m.fetch,host,k) for k in m.REQUIRED};live={k:f.result() for k,f in jobs.items()}
        q=m.quality(live);meta,old,oq=m.read_snapshot(mirror,host)
        now=m.ms();age=lambda e:round((now-e['sourceModifiedMs'])/3600000,3) if 'sourceModifiedMs' in e else None
        print('MAP_COMPARISON '+json.dumps({'host':host,'utc_ms':now,'official':q,'mirror':oq,'officialAgesHours':{k:age(live[k][1]) for k in m.REQUIRED},'mirrorAgesHours':{k:age(old[k][1]) for k in m.REQUIRED},'diff':{k:compare(k,live[k][2],old[k][2]) for k in m.REQUIRED},'hashesEqual':{k:live[k][1]['sha256']==old[k][1]['sha256'] for k in m.REQUIRED}},separators=(',',':'),sort_keys=True),flush=True)
    except Exception as e:
        print('UNCONFIRMED',host,str(e),flush=True);failed.append(host)
sys.exit(bool(failed))
