import re, json, subprocess, argparse
from pathlib import Path
from html.parser import HTMLParser
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=set(); self.title=''; self.in_title=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'): self.ids.add(a['id'])
        if tag=='title': self.in_title=True
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
    def handle_data(self,data):
        if self.in_title: self.title+=data
def inspect(html):
    p=Page(); p.feed(html)
    m=re.search(r'V2\.00-A\.(\d+)',p.title)
    if not m: raise ValueError('Missing title version')
    return int(m.group(1)),p.ids
def validate(base,candidate):
    old,ids=inspect(base); new,newids=inspect(candidate)
    if new not in (old,old+1): raise ValueError('Version must be unchanged or increment by one')
    missing=ids-newids
    if missing: raise ValueError('Removed HTML IDs: '+str(sorted(missing)))
    if old==new and base!=candidate: raise ValueError('Changed application requires version increment')
    return new
def selftest():
    a='<title>V2.00-A.107</title><div id="map"></div>'
    assert validate(a,a)==107
    assert validate(a,a.replace('107','108'))==108
    for b in [a.replace('107','109'),a.replace('107','108').replace('id="map"',''),a+'x']:
        try: validate(a,b)
        except ValueError: continue
        raise AssertionError('Invalid candidate accepted')
if __name__=='__main__':
    selftest()
    p=argparse.ArgumentParser(); p.add_argument('--base',default='origin/main'); p.add_argument('--next',action='store_true'); a=p.parse_args()
    base=subprocess.check_output(['git','show',a.base+':index.html']).decode('utf-8')
    if a.next: print('V2.00-A.'+str(inspect(base)[0]+1))
    else:
        print('Validated version:',validate(base,Path('index.html').read_text(encoding='utf-8')))
        print('Static ID preservation only; functional browser tests still required.')
