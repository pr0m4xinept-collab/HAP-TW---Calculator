import importlib.util, hashlib, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
p=Path(__file__).resolve().parent/'../scripts/sync_worlddata.py'
if not p.exists(): p=Path(__file__).resolve().parent/'scripts/sync_worlddata.py'
spec=importlib.util.spec_from_file_location('worlddata',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
HOST=m.WORLDS[0];NOW=m.ms();DATA={'ally':b'1,Test,T,1,1,100,100,1\n','player':b'1,Test,1,1,100,1\n','village':b'1,Test,500,500,1,100,0\n','kill_att':b'1,1,5\n','kill_def':b'1,1,5\n','kill_sup':b'1,1,5\n','conquer':b'1,100,1,0\n'}
def result(k,b=None,at=NOW-1000):
 b=DATA[k] if b is None else b;meta={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'rows':len(m.parse_rows(b,k,NOW))}
 if at is not None:meta['sourceModifiedMs']=at
 return b,meta,m.parse_rows(b,k,NOW)
def fixture(): return {k:result(k) for k in m.FILES}
class Tests(unittest.TestCase):
 def test_valid_hosts(self): self.assertEqual(m.market(HOST)[0],'pt');self.assertEqual(m.market('br123.tribalwars.com.br')[0],'br')
 def test_spoof_host(self):
  for h in ['pt119.tribalwars.com.pt.evil.example','pt119.tribalwars.com.br','../pt119.tribalwars.com.pt','http://pt119.tribalwars.com.pt']:self.assertRaises(ValueError,m.market,h)
 def test_catalog_exact(self):
  txt='br123,Name,https://br123.tribalwars.com.br\nbr456,Name,https://br456.tribalwars.com.br.evil.example\nbr678,Name,https://br678.tribalwars.com.br/path\n';self.assertEqual(m.catalog_hosts(txt,'br','tribalwars.com.br'),{'br123.tribalwars.com.br'})
 def test_duplicate(self):self.assertRaises(ValueError,m.parse_rows,DATA['village']*2,'village',NOW)
 def test_html(self):self.assertRaises(ValueError,m.parse_rows,b'<html>error','village',NOW)
 def test_invalid_coords(self):self.assertRaises(ValueError,m.parse_rows,b'1,T,1000,1,0,1,0','village',NOW)
 def test_missing_owners(self):
  r=fixture();r['player']=result('player',b'');self.assertRaises(ValueError,m.quality,r)
 def test_small_cross_mismatch_labelled(self):
  r=fixture();r['village']=result('village',b'1,T,100,100,9,1,0');self.assertEqual(m.quality(r)['unknownOwners'],1)
 def test_mass_mismatch_blocked(self):
  r=fixture();r['village']=result('village',''.join(f'{i+1},T,{i},1,999,1,0\n' for i in range(25)).encode());self.assertRaises(ValueError,m.quality,r)
 def test_older_required_blocked(self):
  r=fixture();r['village']=result('village',at=NOW-2000);self.assertRaises(ValueError,m.check_transition,({},fixture(),{}),r,{})
 def test_missing_required_date_blocked(self):
  r=fixture();r['village']=result('village',at=None);self.assertRaises(ValueError,m.check_transition,({},fixture(),{}),r,{})
 def test_older_optional_omitted(self):
  r=fixture();r['kill_att']=result('kill_att',at=NOW-2000);errors={};m.check_transition(({},fixture(),{}),r,errors);self.assertNotIn('kill_att',r);self.assertIn('kill_att',errors)
 def test_large_drop_blocked(self):
  old=fixture();old['village']=result('village',''.join(f'{i+1},T,{i},1,0,1,0\n' for i in range(100)).encode());self.assertRaises(ValueError,m.check_transition,({},old,{}),fixture(),{})
 def test_write_and_audit(self):
  with tempfile.TemporaryDirectory() as d,patch.object(m,'fetch',side_effect=lambda h,k:result(k)):
   root=Path(d)/'data';m.sync(root,HOST);meta,_,q=m.read_snapshot(root,HOST);self.assertEqual(q['villages'],1);self.assertEqual(meta['files']['village']['rows'],1);(root/HOST/'village.txt').write_bytes(b'bad');self.assertRaises(ValueError,m.read_snapshot,root,HOST)
 def test_failed_mandatory_preserves_old(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'data'
   with patch.object(m,'fetch',side_effect=lambda h,k:result(k)):m.sync(root,HOST)
   before=(root/HOST/'meta.json').read_bytes()
   def fetch(h,k):
    if k=='player':raise ValueError('network')
    return result(k)
   with patch.object(m,'fetch',side_effect=fetch):self.assertRaises(ValueError,m.sync,root,HOST)
   self.assertEqual((root/HOST/'meta.json').read_bytes(),before);m.read_snapshot(root,HOST)
 def test_failed_swap_preserves_old(self):
  with tempfile.TemporaryDirectory() as d,patch.object(m,'fetch',side_effect=lambda h,k:result(k)):
   root=Path(d)/'data';m.sync(root,HOST);before=(root/HOST/'meta.json').read_bytes();real=m.os.replace
   def replace(a,b):
    if a.name==HOST and b==root/HOST:raise OSError('injected')
    real(a,b)
   with patch.object(m.os,'replace',side_effect=replace):self.assertRaises(OSError,m.sync,root,HOST)
   self.assertEqual((root/HOST/'meta.json').read_bytes(),before);m.read_snapshot(root,HOST)
if __name__=='__main__':unittest.main()
