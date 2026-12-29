"""Static ID compatibility comparison; never treats it as functional certification."""
import hashlib,json,subprocess,sys,re
from pathlib import Path
from html.parser import HTMLParser
class IDs(HTMLParser):
    def __init__(self): super().__init__();self.ids=set()
    def handle_starttag(self,tag,attrs):
        self.ids.update(x for k,x in attrs if k=='id' and x)
def extract(raw):
    p=IDs();p.feed(raw.decode('utf-8'));return p.ids
def manifest(path):
    raw=Path(path).read_bytes();return {'schema':1,'baseline':'53068fb12c9c5543c4185ab507b8855f3c2e7f6b','version':(re.search(r'<title>[^<]*?(A\.\d+ RC\d+)',raw.decode('utf-8')) or [None,'candidate'])[1],'sha256':hashlib.sha256(raw).hexdigest(),'static_ids':sorted(extract(raw))}
if sys.argv[1]=='--create':
    print(json.dumps(manifest(sys.argv[2]),indent=2));sys.exit(0)
contract=json.loads(Path(sys.argv[1]).read_text())
main=subprocess.check_output(['git','rev-parse','origin/main']).decode().strip()
if main!=contract['baseline']:
    print('Historical contract only: current main differs; compare with recorded baseline below.')
raw=subprocess.check_output(['git','show',contract['baseline']+':index.html'])
old=extract(raw);new=set(contract['static_ids']);missing=sorted(old-new)
print('Baseline',contract['baseline'],'IDs',len(old),'candidate IDs',len(new),'missing',missing)
if missing:sys.exit(1)
print('Static ID preservation only; dynamic regressions require functional tests.')
