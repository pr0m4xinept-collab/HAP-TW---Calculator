"""Use actual published bytes in a disposable local repository; never push or change origin."""
import importlib.util,subprocess,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
p=here.parent/'tools'/'hap-rollback.py'
if not p.exists():p=here/'tools'/'hap-rollback.py'
spec=importlib.util.spec_from_file_location('rollback',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
published=subprocess.check_output(['git','show','53068fb12c9c5543c4185ab507b8855f3c2e7f6b:index.html'])
with tempfile.TemporaryDirectory() as d:
    r=Path(d);g=lambda *x:m.git(r,*x)
    g('init','-b','main');g('config','user.name','Local test');g('config','user.email','test@example.invalid')
    (r/'index.html').write_bytes(published);g('add','.');g('commit','-m','Actual A107 bytes');old=m.commit(r,'HEAD')
    g('update-ref','refs/remotes/origin/backup/ci-a107',old)
    (r/'index.html').write_bytes(published+b'\n<!-- Disposable CI fixture, not a released version -->\n')
    g('commit','-am','Hypothetical new version');new=m.commit(r,'HEAD');g('update-ref','refs/remotes/origin/main',new)
    g('switch','-c','development/rollback-ci')
    rec=m.prepare(r,'backup/ci-a107');m.verify(r)
    assert (r/'index.html').read_bytes()==published and m.commit(r,'main')==new
    try:m.verify(r,promotion=True)
    except ValueError:pass
    else:raise AssertionError('Promotion allowed without evidence')
    print('Actual A107 bytes recovered exactly in disposable repository; main not modified; promotion without evidence blocked.')
