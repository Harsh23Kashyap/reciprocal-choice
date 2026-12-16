"""Build the runtime from an explicit public asset list."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,shutil,subprocess,sys
R=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(R/'scripts/project_data.py')],check=True)
s=R/'site';digest=hashlib.sha256((s/'study.json').read_bytes()).hexdigest();(s/'data-hash.txt').write_text(digest+'\n')
html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Review saved causal question scores in both directions, with a fixed-budget study and its uncertainty."><meta name="study-sha256" content="'+digest+'"><title>Reciprocal Choice — two readings, one review queue</title><style id="app-style">'+(s/'screen.css').read_text()+'</style></head><body>'+(s/'body.html').read_text()+'</body></html>'
for name in ['app.js','presentation.js']:html=html.replace('src="'+name+'"','src="'+name+'?v='+hashlib.sha256((s/name).read_bytes()).hexdigest()[:16]+'"')
class Check(HTMLParser):
 def __init__(self):super().__init__();self.ids=[]
 def handle_starttag(self,tag,attrs):
  if 'id' in dict(attrs):self.ids.append(dict(attrs)['id'])
c=Check();c.feed(html);assert len(c.ids)==len(set(c.ids));(s/'index.html').write_text(html)
files=['index.html','app.js','presentation.js','study.json','data-hash.txt']+[str(p.relative_to(s)) for p in sorted((s/'fonts').iterdir())]
out=R/'_site';out.mkdir(exist_ok=True);manifest={}
for name in files:
 p=out/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(s/name,p);manifest[name]=hashlib.sha256(p.read_bytes()).hexdigest()
assert set(str(p.relative_to(out)) for p in out.rglob('*') if p.is_file())==set(files)
(R/'SITE_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Built',len(files),'allowedruntimeassets')
