#!/usr/bin/env python3
"""Opt-in read-only test. Fetch public endpoints once, never push, never log personal game data."""
import importlib.util, json, pathlib, sys, tempfile, xml.etree.ElementTree as ET
p=pathlib.Path(__file__).resolve().parents[1]/'scripts'/'sync_worlddata.py'
if not p.exists(): p=pathlib.Path(__file__).resolve().parent/'scripts'/'sync_worlddata.py'
s=importlib.util.spec_from_file_location('worlddata',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def config(host):
    data,_=m.request(f'https://{host}/interface.php?func=get_config',1_000_000)
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper(): raise ValueError('Unsafe XML declaration')
    root=ET.fromstring(data)
    if root.tag!='config': raise ValueError('Unexpected configuration XML')
    speed=float(root.findtext('speed','nan')); units=float(root.findtext('unit_speed','nan'))
    if not .01<=speed<=400 or not .01<=units<=100: raise ValueError('Invalid world speeds')
    return {'speed':speed,'unitSpeed':units,'archers':root.findtext('game/archer'),'knight':root.findtext('game/knight')}

fail=[]
for market in ('pt','br'):
    domain=m.DOMAINS[market]
    try:
        data,_=m.request('https://www.'+domain+'/backend/get_servers_csv.php',1_000_000)
        hosts=m.catalog_hosts(data.decode('utf-8-sig'),market,domain)
        if not hosts: raise ValueError('Catalog format empty or incompatible')
        print('CATALOG',market,'verified entries',len(hosts), 'requested PT worlds: '+str([x for x in m.WORLDS if x in hosts]) if market=='pt' else '')
    except Exception as e:
        print('CATALOG UNCONFIRMED',market,str(e));fail.append('catalog:'+market)
with tempfile.TemporaryDirectory(prefix='hap-live-validation-') as tmp:
    root=pathlib.Path(tmp)
    for host in m.WORLDS:
        try:
            m.sync(root,host);m.audit(root,host)
        except Exception as e:
            print('MAP UNCONFIRMED',host,str(e));fail.append('map:'+host)
        try:
            print('CONFIG',host,json.dumps(config(host),sort_keys=True))
        except Exception as e:
            print('CONFIG UNCONFIRMED',host,str(e));fail.append('config:'+host)
print('NO PUBLICATION. Temporary files discarded. Failed stages:',fail)
sys.exit(bool(fail))
