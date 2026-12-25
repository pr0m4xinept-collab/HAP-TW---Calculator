from pathlib import Path
from html.parser import HTMLParser
import re, subprocess, tempfile
class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(); self.active=False; self.scripts=[]
    def handle_starttag(self, tag, attrs):
        if tag=='script':
            a=dict(attrs); self.active=not a.get('src') and a.get('type','').lower() in ('','text/javascript','application/javascript','module')
            if self.active: self.scripts.append([a.get('type')=='module',''])
    def handle_data(self,data):
        if self.active: self.scripts[-1][1]+=data
    def handle_endtag(self,tag):
        if tag=='script': self.active=False
html=Path('index.html').read_text(encoding='utf-8')
assert re.search(r'V2\.00-A\.\d+',html), 'Missing version'
p=Scripts(); p.feed(html)
assert p.scripts, 'No inline scripts'
with tempfile.TemporaryDirectory() as d:
    for i,(module,code) in enumerate(p.scripts):
        f=Path(d)/ (str(i)+('.mjs' if module else '.js'))
        f.write_text(code,encoding='utf-8')
        subprocess.run(['node','--check',str(f)],check=True)
print('Static syntax checks passed; browser tests not covered.')
