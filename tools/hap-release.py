#!/usr/bin/env python3
"""Prepare release artifacts; explicit submit can push a development branch and open a PR, never merge/deploy. Python stdlib + Node."""
import argparse, hashlib, json, re, subprocess, tempfile, unittest, sys
from pathlib import Path
from html.parser import HTMLParser

MANIFEST = Path('release/manifest.json')
SCRIPT = Path('release/Tampermonkey.txt')
INDEX = Path('index.html')
RECONCILIATION = (107, 113)  # Only the historical unpublished A.108–A.112 gap.
LIMIT = 25_000_000

class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.title=''; self.ids=set(); self.scripts=[]; self.in_title=False; self.active=False
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if a.get('id'): self.ids.add(a['id'])
        if tag=='title': self.in_title=True
        if tag=='script':
            self.active=not a.get('src') and a.get('type','').lower() in ('','text/javascript','application/javascript','module')
            if self.active: self.scripts.append([a.get('type')=='module',''])
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
        if tag=='script': self.active=False
    def handle_data(self,data):
        if self.in_title: self.title+=data
        if self.active: self.scripts[-1][1]+=data

def inspect(text):
    page=Page(); page.feed(text); m=re.search(r'V2\.00-A\.(\d+)\b',page.title)
    if not m: raise ValueError('HTML title is missing a recognizable application version')
    return int(m[1]),page

def read(path):
    if path.stat().st_size>LIMIT: raise ValueError(f'File too large: {path}')
    return path.read_bytes()

def sha(data): return hashlib.sha256(data).hexdigest()
def git(root,*args): return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT).decode().strip()
def git_bytes(root,*args): return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT)

def validate_pair(html,script):
    h=html.decode('utf-8'); s=script.decode('utf-8'); version,page=inspect(h)
    m=re.search(r'^//\s*@version\s+2\.0\.(\d+)(?:\.(\d+))?\s*$',s,re.M)
    if not m or int(m[1])!=version: raise ValueError('Tampermonkey version does not match HTML')
    rc=int(m[2]) if m[2] else None
    if rc is not None and rc<1: raise ValueError('Invalid RC number')
    marker='const HTML='
    if marker not in s: raise ValueError('Missing embedded HTML')
    embedded,_=json.JSONDecoder().raw_decode(s.split(marker,1)[1])
    if embedded!=h: raise ValueError('HTML and Tampermonkey embedded HTML differ')
    return version,rc,page

def validate_transition(base, html, version, page):
    old,previous=inspect(base.decode('utf-8'))
    if version!=old+1 and (old,version)!=RECONCILIATION: raise ValueError(f'Invalid version transition A.{old} -> A.{version}')
    missing=previous.ids-page.ids
    if missing: raise ValueError('Removed HTML IDs: '+ ', '.join(sorted(missing)))
    if base==html: raise ValueError('Candidate is identical to published index')
    return old

def syntax(html,script,page):
    if not page.scripts: raise ValueError('No inline scripts')
    h=html.decode(); marker='const mapperSource='
    if marker not in h: raise ValueError('Missing embedded mapper')
    mapper,_=json.JSONDecoder().raw_decode(h.split(marker,1)[1]); scripts=page.scripts+[[False,mapper],[False,script.decode()]]
    with tempfile.TemporaryDirectory() as d:
        for i,(module,code) in enumerate(scripts):
            f=Path(d)/f'{i}{".mjs" if module else ".js"}'; f.write_text(code,encoding='utf-8')
            subprocess.run(['node','--check',str(f)],check=True)
    return len(scripts)

def create_manifest(base_sha,base,html,script):
    version,rc,page=validate_pair(html,script); old=validate_transition(base,html,version,page); count=syntax(html,script,page)
    return {'schema':1,'version':version,'rc':rc,'base_commit':base_sha,'base_index_sha256':sha(base),'html_sha256':sha(html),'tampermonkey_sha256':sha(script),'static_syntax_checks':count,'reconciliation': [old,version] if (old,version)==RECONCILIATION else None}

def assert_manifest(manifest,base_sha,base,html,script):
    if manifest!=create_manifest(base_sha,base,html,script): raise ValueError('Manifest or artifact mismatch; prepare again against latest main')

def assert_promotion(manifest,record):
    if manifest['rc'] is not None: raise ValueError('Release candidates can be staged, never promoted to main')
    required={'map-selection','world-source','backup-restore','migration','calculators','snipe-backtime','tampermonkey'}
    if not isinstance(record,dict) or record.get('html_sha256')!=manifest['html_sha256'] or record.get('tampermonkey_sha256')!=manifest['tampermonkey_sha256']:
        raise ValueError('Missing functional record bound to the exact artifacts')
    checks=record.get('checks'); evidence=record.get('evidence'); reviewer=record.get('reviewer')
    if not isinstance(checks,dict) or any(checks.get(k)!='passed' for k in required) or not isinstance(evidence,dict) or any(not isinstance(evidence.get(k),str) or not evidence[k].strip() for k in required) or not isinstance(reviewer,str) or not reviewer.strip():
        raise ValueError('Functional evidence incomplete; owner review remains mandatory')

def repo_base(root,ref):
    if ref!='origin/main': raise ValueError('Only origin/main is supported as release base')
    base_sha=git(root,'rev-parse',ref); base=git_bytes(root,'show',base_sha+':index.html'); return base_sha,base

def prepare(root,html_path,script_path):
    branch=git(root,'branch','--show-current')
    if not branch.startswith('development/'): raise ValueError('Prepare only on a development branch, never main')
    if git(root,'status','--porcelain'): raise ValueError('Working tree must be clean; commit or stash previous changes first')
    html=read(html_path); script=read(script_path); base_sha,base=repo_base(root,'origin/main'); manifest=create_manifest(base_sha,base,html,script)
    # All checks first; files are written only after validation. Git retains prior versions.
    (root/MANIFEST.parent).mkdir(exist_ok=True)
    for path,data in [(INDEX,html),(SCRIPT,script),(MANIFEST,(json.dumps(manifest,indent=2)+'\n').encode())]:
        temp=root/path.with_suffix(path.suffix+'.hap-tmp'); temp.write_bytes(data); temp.replace(root/path)
    (root/'release/rollback.json').unlink(missing_ok=True)
    (root/'release/rollback-evidence.json').unlink(missing_ok=True)
    print(json.dumps(manifest,indent=2)); print('Prepared locally; no push, merge or deployment. Review git diff and test the candidate.')

def verify(root,promotion=False):
    base_sha,base=repo_base(root,'origin/main'); manifest=json.loads((root/MANIFEST).read_text()); html=read(root/INDEX); script=read(root/SCRIPT)
    assert_manifest(manifest,base_sha,base,html,script)
    if promotion:
        if manifest['rc'] is not None: raise ValueError('Release candidates can be staged, never promoted to main')
        assert_promotion(manifest,json.loads((root/'release/functional-evidence.json').read_text()))
    print('Exact artifact/manifest/static checks passed. Functional tests and owner approval remain separate.')

def submit(root):
    """Explicitly requested stable candidate only. Opens a review PR; never merges."""
    branch=git(root,'branch','--show-current')
    if not branch.startswith('development/'): raise ValueError('Submit only a development branch')
    repo='pr0m4xinept-collab/HAP-TW---Calculator'
    expected={f'https://github.com/{repo}.git',f'https://github.com/{repo}',f'git@github.com:{repo}.git'}
    if git(root,'remote','get-url','origin') not in expected: raise ValueError('Unexpected origin; no push')
    subprocess.run(['git','-C',str(root),'fetch','origin','main:refs/remotes/origin/main'],check=True)
    verify(root,True)
    allowed={str(INDEX),str(SCRIPT),str(MANIFEST),'release/functional-evidence.json','release/rollback.json','release/rollback-evidence.json'}
    changes=git(root,'status','--porcelain','--untracked-files=all').splitlines()
    if any(line[3:] not in allowed or line[:2] not in (' M','??','M ','A ','AM','MM',' D','D ') for line in changes):
        raise ValueError('Unrelated or unsafe working tree changes; no commit/push')
    if changes:
        subprocess.run(['git','-C',str(root),'add','-A','--',*sorted({line[3:] for line in changes})],check=True)
        subprocess.run(['git','-C',str(root),'commit','-m','HAP: prepare validated release artifacts'],check=True)
    manifest=json.loads((root/MANIFEST).read_text())
    old_version=inspect(git_bytes(root,'show',manifest['base_commit']+':index.html').decode('utf-8'))[0]
    backup='refs/heads/backup/A'+str(old_version)+'-before-A'+str(manifest['version'])+'-'+manifest['base_commit'][:12]
    existing=git(root,'ls-remote','--heads','origin',backup).split()
    if existing and existing!=[manifest['base_commit'],backup]: raise ValueError('Backup ref already points elsewhere; no overwrite')
    if not existing: subprocess.run(['git','-C',str(root),'push','origin',manifest['base_commit']+':'+backup],check=True)
    observed=git(root,'ls-remote','--heads','origin',backup).split()
    if len(observed)!=2 or observed[0]!=manifest['base_commit'] or observed[1]!=backup: raise ValueError('Backup ref could not be verified; no candidate push')
    subprocess.run(['git','-C',str(root),'push','origin','HEAD:refs/heads/'+branch],check=True)
    title='HAP A.'+str(manifest['version'])+' — release review'
    subprocess.run(['gh','pr','create','--repo',repo,'--base','main','--head',branch,'--title',title,'--body','Static checks run locally; functional evidence is included. Require successful CI, verified backup and explicit owner approval before merge. No automatic merge.'],check=True)
    print('Review requested; publication still blocked until owner approves merge.')

class Tests(unittest.TestCase):
    def html(self,v=113,ids='id="map"'):
        return f'<title>V2.00-A.{v}</title><div {ids}></div><script>const mapperSource="let x=1;";</script>'.encode()
    def pair(self,v=113,rc='5'):
        h=self.html(v); return h,('// @version 2.0.'+str(v)+('.'+rc if rc else '')+'\nconst HTML='+json.dumps(h.decode())+';').encode()
    def test_exact_pair(self): self.assertEqual(validate_pair(*self.pair())[:2],(113,5))
    def test_stable_pair(self): self.assertEqual(validate_pair(*self.pair(rc=''))[:2],(113,None))
    def test_mismatch_embedded(self):
        h,s=self.pair(); self.assertRaises(ValueError,validate_pair,h+b'x',s)
    def test_mismatch_version(self):
        h,s=self.pair(); self.assertRaises(ValueError,validate_pair,h,s.replace(b'2.0.113.5',b'2.0.112.5'))
    def test_historical_gap(self):
        h,s=self.pair(); self.assertEqual(validate_transition(self.html(107),h,113,inspect(h.decode())[1]),107)
    def test_other_gap_refused(self):
        h,s=self.pair(); self.assertRaises(ValueError,validate_transition,self.html(108),h,113,inspect(h.decode())[1])
    def test_removed_id(self):
        h=self.html(ids='id="else"'); self.assertRaises(ValueError,validate_transition,self.html(107),h,113,inspect(h.decode())[1])
    def test_rc_blocked(self): self.assertRaises(ValueError,assert_promotion,{'rc':5},None)
    def test_no_evidence(self): self.assertRaises(ValueError,assert_promotion,{'rc':None,'html_sha256':'x','tampermonkey_sha256':'y'},None)
    def test_hash_mutation(self): self.assertNotEqual(sha(b'a'),sha(b'b'))
    def test_normal_increment(self):
        h,s=self.pair(114); self.assertEqual(validate_transition(self.html(113),h,114,inspect(h.decode())[1]),113)
    def test_rollback_version_refused(self):
        h,s=self.pair(112); self.assertRaises(ValueError,validate_transition,self.html(113),h,112,inspect(h.decode())[1])

if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True); sub.add_parser('selftest'); sub.add_parser('submit'); stage=sub.add_parser('prepare'); stage.add_argument('html',type=Path); stage.add_argument('tampermonkey',type=Path); check=sub.add_parser('verify'); check.add_argument('--promotion',action='store_true'); a=p.parse_args()
    if a.cmd=='selftest': unittest.main(argv=[sys.argv[0]])
    else:
        try:
            root=Path(git(Path.cwd(),'rev-parse','--show-toplevel'))
            if a.cmd=='prepare': prepare(root,a.html.resolve(),a.tampermonkey.resolve())
            elif a.cmd=='verify': verify(root,a.promotion)
            else: submit(root)
        except (ValueError,OSError,subprocess.CalledProcessError) as e: p.exit(1,f'BLOCKED: {e}\n')
