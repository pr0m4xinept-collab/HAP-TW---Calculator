"""Read-only public world audit; no deployment. Verify observed speed scaling, limits and field coverage."""
import importlib.util, pathlib, sys, math, xml.etree.ElementTree as ET
p=pathlib.Path(__file__).resolve().parents[1]/'scripts'/'sync_worlddata.py'
if not p.exists():p=pathlib.Path(__file__).resolve().parent/'scripts'/'sync_worlddata.py'
s=importlib.util.spec_from_file_location('worlddata',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
base={'spear':18,'sword':22,'spy':9,'light':10,'ram':30,'snob':35}
def read(host,fn):
    data,_=m.request(f'https://{host}/interface.php?func={fn}',1_000_000)
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise ValueError('Unsafe XML declaration')
    root=ET.fromstring(data)
    if root.tag!='config':raise ValueError('Unexpected root')
    return root
fail=[]
for host in m.WORLDS:
    try:
        config=read(host,'get_config');ws=float(config.findtext('speed'));us=float(config.findtext('unit_speed'))
        if not .01<=ws<=400 or not .01<=us<=100:raise ValueError('Invalid world speed')
        units=read(host,'get_unit_info');buildings=read(host,'get_building_info')
        matches={base[k] for k in base if units.find(k+'/speed') is not None and math.isclose(float(units.findtext(k+'/speed'))*ws*us,base[k],rel_tol=1e-7,abs_tol=1e-6)}
        if len(matches)<3:raise ValueError('Speed interpretation insufficient independent matches')
        limits={n.tag:int(n.findtext('max_level')) for n in buildings if n.find('max_level') is not None}
        if not all(limits.get(k,0)>=1 for k in ('main','farm','storage','wood','stone','iron')):raise ValueError('Core limits missing')
        print('CONFIRMED',host,'world',ws,'unit',us,'independent anchors',len(matches),'academy',limits.get('snob'),'spear raw',units.findtext('spear/speed'))
        print('UNIT FIELD COVERAGE',host,sorted({f.tag for u in units for f in u}))
        print('BUILDING FIELD COVERAGE',host,sorted({f.tag for b in buildings for f in b}))
    except Exception as e:
        print('UNCONFIRMED',host,str(e));fail.append(host)
sys.exit(bool(fail))
