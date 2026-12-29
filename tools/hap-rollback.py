#!/usr/bin/env python3
"""Restore only exact previously published artifacts. Never merge or deploy."""
import argparse, hashlib, importlib.util, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

FILES=('index.html','release/Tampermonkey.txt','release/manifest.json','release/functional-evidence.json')
RECORD='release/rollback.json'
EVIDENCE='release/rollback-evidence.json'
BACKUP=re.compile(r'backup/[A-Za-z0-9][A-Za-z0-9._/-]{0,150}\Z')

def git(root,*args,ok=True):
    p=subprocess.run(['git','-C',str(root),*args],capture_output=True,check=ok)
    return p.stdout if ok else p

def digest(b): return hashlib.sha256(b).hexdigest() if b is not None else None

def valid_name(name):
    if not isinstance(name,str) or not BACKUP.fullmatch(name) or '..' in name or '//' in name or name.endswith(('/','.')) or any(x.endswith('.lock') or x.startswith('.') for x in name.split('/')):
        raise ValueError('Choose an existing backup/... branch')
    return name

def commit(root,ref): return git(root,'rev-parse','--verify',ref+'^{commit}').decode().strip()

def blob(root,sha,path):
    present=git(root,'ls-tree','-z',sha,'--',path)
    if not present: return None
    if not present.startswith((b'100644 blob ',b'100755 blob ')): raise ValueError('Not a regular file: '+path)
    return git(root,'show',sha+':'+path)

def checkout_bytes(root,path):
    p=root/path
    if p.is_symlink(): raise ValueError('Symlink not permitted: '+path)
    return p.read_bytes() if p.exists() else None

def source(root,backup,fetch=False):
    valid_name(backup)
    ref='refs/remotes/origin/'+backup
    if fetch: git(root,'fetch','--no-tags','origin','refs/heads/'+backup+':'+ref)
    base=commit(root,'refs/remotes/origin/main'); target=commit(root,ref)
    if target==base: raise ValueError('Backup is already the current published commit')
    if git(root,'merge-base','--is-ancestor',target,base,ok=False).returncode: raise ValueError('Backup is not an ancestor of published main')
    files={p:blob(root,target,p) for p in FILES}
    if not files['index.html']: raise ValueError('Backup has no index.html')
    if files['release/manifest.json'] is not None:
        m=json.loads(files['release/manifest.json'])
        if m.get('rc') is not None: raise ValueError('Backup is not a stable version')
        if m.get('html_sha256')!=digest(files['index.html']) or m.get('tampermonkey_sha256')!=digest(files['release/Tampermonkey.txt']): raise ValueError('Backup manifest mismatch')
    if all(blob(root,base,p)==b for p,b in files.items()): raise ValueError('Published artifacts already match the backup')
    return {'schema':1,'kind':'rollback','base_commit':base,'backup_branch':backup,'target_commit':target,'sha256':{p:digest(b) for p,b in files.items()}},files

def prepare(root,backup,fetch=False):
    branch=git(root,'branch','--show-current').decode().strip()
    if not branch.startswith('development/'): raise ValueError('Rollback preparation only on a development branch')
    if git(root,'status','--porcelain'): raise ValueError('Working tree must be clean')
    record,files=source(root,backup,fetch)
    if commit(root,'HEAD')!=record['base_commit']: raise ValueError('Start from exact current main commit')
    for p,b in files.items():
        path=root/p
        if path.is_symlink() or path.parent.is_symlink(): raise ValueError('Symlink prohibited')
        if b is None: path.unlink(missing_ok=True)
        else:
            path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(b)
    (root/RECORD).parent.mkdir(exist_ok=True); (root/RECORD).write_text(json.dumps(record,indent=2)+'\n'); (root/EVIDENCE).unlink(missing_ok=True)
    print('Restoration prepared locally; no push or merge.')
    return record

def verify(root,fetch=False,promotion=False):
    rec=json.loads(checkout_bytes(root,RECORD)); expected,files=source(root,rec.get('backup_branch'),fetch)
    if rec!=expected: raise ValueError('Rollback record mismatch or main/backup changed')
    for p,b in files.items():
        if checkout_bytes(root,p)!=b: raise ValueError('Restored artifact differs from backup: '+p)
    allowed=set(FILES)|{RECORD,EVIDENCE}
    # Compare committed PR/push content and any working-tree edits to published main.
    changed=set(git(root,'diff','--name-only','refs/remotes/origin/main').decode().splitlines())
    changed.update(git(root,'ls-files','--others','--exclude-standard').decode().splitlines())
    if changed-allowed: raise ValueError('Rollback modifies unrelated files: '+str(sorted(changed-allowed)))
    if promotion:
        raw=checkout_bytes(root,EVIDENCE)
        if raw is None: raise ValueError('Rollback requires recorded functional/migration evidence before merge')
        e=json.loads(raw); checks=e.get('checks'); notes=e.get('evidence'); required={'browser','backup-restore','migration'}
        if e.get('base_commit')!=rec['base_commit'] or e.get('target_commit')!=rec['target_commit'] or not isinstance(e.get('reviewer'),str) or not e['reviewer'].strip() or not isinstance(checks,dict) or not isinstance(notes,dict) or any(checks.get(k)!='passed' or not isinstance(notes.get(k),str) or not notes[k].strip() for k in required): raise ValueError('Functional evidence incomplete or not bound to exact rollback')
    print('Exact backup artifacts verified; owner review remains mandatory.')
    return rec

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.r=Path(self.tmp.name)
        git(self.r,'init','-b','main');git(self.r,'config','user.name','Test');git(self.r,'config','user.email','test@example.invalid')
        (self.r/'index.html').write_bytes(b'old');git(self.r,'add','.');git(self.r,'commit','-m','old');self.old=commit(self.r,'HEAD');git(self.r,'update-ref','refs/remotes/origin/backup/old',self.old)
        (self.r/'index.html').write_bytes(b'new');(self.r/'release').mkdir();(self.r/'release/Tampermonkey.txt').write_bytes(b'new script');git(self.r,'add','.');git(self.r,'commit','-m','new');self.new=commit(self.r,'HEAD');git(self.r,'update-ref','refs/remotes/origin/main',self.new);git(self.r,'switch','-c','development/test')
    def tearDown(self): self.tmp.cleanup()
    def test_exact_restore(self):
        prepare(self.r,'backup/old');verify(self.r);self.assertEqual((self.r/'index.html').read_bytes(),b'old');self.assertFalse((self.r/'release/Tampermonkey.txt').exists());self.assertEqual(commit(self.r,'main'),self.new)
    def test_tampering(self):
        prepare(self.r,'backup/old');(self.r/'index.html').write_bytes(b'wrong');self.assertRaises(ValueError,verify,self.r)
    def test_unrelated_change(self):
        prepare(self.r,'backup/old');(self.r/'unrelated.txt').write_text('x');self.assertRaises(ValueError,verify,self.r)
    def test_main_blocked(self):
        git(self.r,'switch','main');self.assertRaises(ValueError,prepare,self.r,'backup/old')
    def test_same_commit_blocked(self):
        git(self.r,'update-ref','refs/remotes/origin/backup/same',self.new);self.assertRaises(ValueError,prepare,self.r,'backup/same')
    def test_nonancestor_blocked(self):
        git(self.r,'switch','-c','unpublished');(self.r/'index.html').write_bytes(b'unpublished');git(self.r,'commit','-am','unpublished');git(self.r,'update-ref','refs/remotes/origin/backup/unpublished',commit(self.r,'HEAD'));git(self.r,'switch','development/test');self.assertRaises(ValueError,prepare,self.r,'backup/unpublished')
    def test_base_changed(self):
        prepare(self.r,'backup/old');git(self.r,'update-ref','refs/remotes/origin/main',self.old);self.assertRaises(ValueError,verify,self.r)
    def test_promotion_requires_evidence(self):
        prepare(self.r,'backup/old');self.assertRaises(ValueError,verify,self.r,promotion=True)
    def test_wrong_evidence_target(self):
        r=prepare(self.r,'backup/old');(self.r/EVIDENCE).write_text(json.dumps({'base_commit':r['base_commit'],'target_commit':'wrong'}));self.assertRaises(ValueError,verify,self.r,promotion=True)
    def test_bad_ref(self):
        for x in ('main','backup/../main','backup/a.lock','backup/','backup/a//b','backup/x;echo hi','backup/-foo'):
            self.assertRaises(ValueError,valid_name,x)

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);sub.add_parser('selftest');a=sub.add_parser('prepare');a.add_argument('backup');a.add_argument('--fetch',action='store_true');v=sub.add_parser('verify');v.add_argument('--fetch',action='store_true');v.add_argument('--promotion',action='store_true');args=p.parse_args()
    if args.cmd=='selftest': unittest.main(argv=[sys.argv[0]])
    else:
        try:
            root=Path(git(Path.cwd(),'rev-parse','--show-toplevel').decode().strip())
            if args.cmd=='prepare': prepare(root,args.backup,args.fetch)
            else: verify(root,args.fetch,args.promotion)
        except (ValueError,OSError,subprocess.CalledProcessError) as e: p.exit(1,f'BLOCKED: {e}\n')
