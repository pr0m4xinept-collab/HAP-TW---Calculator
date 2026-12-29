"""Official XML audit, no publication and no game account access."""
import importlib.util,pathlib,sys,xml.etree.ElementTree as ET,math
p=pathlib.Path(__file__).resolve().parents[1]/'scripts'/'sync_worlddata.py'
if not p.exists():p=pathlib.Path(__file__).resolve().parent/'scripts'/'sync_worlddata.py'
s=importlib.util.spec_from_file_location('worlddata',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
failed=[]
for host in m.WORLDS:
    for kind,field in [('get_unit_info','speed'),('get_building_info','max_level')]:
        try:
            data,_=m.request(f'https://{host}/interface.php?func={kind}',1_000_000)
            if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise ValueError('Unsafe XML declaration')
            root=ET.fromstring(data)
            if root.tag!='config':raise ValueError('Unexpected XML root')
            rows={}
            for n in root:
                values=n.findall(field)
                if len(values)>1 or n.tag in rows:raise ValueError('Duplicate fields or entries')
                if values:
                    raw=values[0].text
                    if not raw or not math.isfinite(float(raw)) or float(raw)<0:raise ValueError('Non-numeric field')
                    rows[n.tag]=raw
            if not rows:raise ValueError('No recognized fields')
            print(host,kind,'official raw',field,rows)
        except Exception as e:
            print(host,kind,'UNCONFIRMED',str(e));failed.append((host,kind))
sys.exit(bool(failed))
