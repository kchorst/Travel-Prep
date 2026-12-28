"""Exact app/cache versions and protected offline-data integrity for urgent release."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
vb,tpbase,vbbase=map(lambda x:Path(x).resolve(),sys.argv[1:4])
def read(path):return json.loads(path.read_text())
assert read(root/'package.json')['version']=='1.3.12'
lock=read(root/'package-lock.json')
assert lock['version']==lock['packages']['']['version']=='1.3.12'
assert 'aria-label="Version 1.3.12">v1.3.12<' in (root/'index.html').read_text()
sw=(root/'sw.js').read_text()
assert 'const SHELL_CACHE = "travel-engine-shell-v92";' in sw
assert 'key !== "travel-engine-shell-v91"' in sw
assert read(vb/'package.json')['version']=='0.4.48'
assert (vb/'site/version.js').read_text().strip()=="export const version = '0.4.48';"
def files(p):return {str(f.relative_to(p)):f for f in p.rglob('*') if f.is_file()}
for old,new,allowed in [(tpbase/'data',root/'data',{'index.json'}),(vbbase/'site/data',vb/'site/data',set())]:
 a,b=files(old),files(new)
 assert a.keys()==b.keys()
 assert {k for k in a if a[k].read_bytes()!=b[k].read_bytes()}==allowed
assert read(root/'data/index.json')['dataVersion']!=read(tpbase/'data/index.json')['dataVersion']
assert (vb/'site/data/offline-manifest.json').read_bytes()==(vbbase/'site/data/offline-manifest.json').read_bytes()
assert (vb/'site/manifest.webmanifest').read_bytes()==(vbbase/'site/manifest.webmanifest').read_bytes()
print('PASS exact release versions, TP v92 retains v91, dataVersion changed only in TP index, all VB passport/manifest bytes and TP profile shards unchanged')
