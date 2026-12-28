"""Exact candidate vs pinned baseline gate; no production writes."""
import hashlib, json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
visa,tpbase,vbbase=map(lambda p: Path(p).resolve(),sys.argv[1:])
def blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(p):
 x=p.read_text();return json.loads(x[x.index('{'):x.rindex('}')+1])
def records(p):
 j=js(p);a={(c,n['id']):n for c,ns in j['notes'].items() for n in ns}
 assert len(a)==sum(map(len,j['notes'].values()))
 return j['destinations'],a
key=('AW','aruba-air-ed-card-fee-AW')
manifest=json.loads((root/'research/first-scan/cross-app-source-supersessions.json').read_text())['supersessions']
assert len(manifest)==1 and (manifest[0]['code'],manifest[0]['id'])==key
review=manifest[0]
for old,new,expected,oldhash,newhash,oldcount in (
 (tpbase/'first-scan-alerts.js',root/'first-scan-alerts.js',2780,'c404d851644de52dc9b67aa9064f4f29dbb950fd','e7ecd56cdc3c353c4aadd58961bf72c3b6683619',2780),
 (vbbase/'site/first-scan-alerts.js',visa/'site/first-scan-alerts.js',498,'3c9b826006972c90ddc29783cf0f25e47d291ae1','56fffb99c0da31a389b8e0b7476035ecfaee8af1',497)):
 assert (blob(old),blob(new))==(oldhash,newhash)
 d,b=records(old);e,a=records(new)
 assert d==e and len(d)==275 and (len(b),len(a))==(oldcount,expected)
 assert {k for k in b.keys()|a.keys() if b.get(k)!=a.get(k)}=={key}
 assert a[key]==review['after']
 assert b.get(key)==review['before']['TP' if oldcount==2780 else 'VB']
for f in ('research/first-scan/findings.csv','research/first-scan/coverage.csv','research/first-scan/visa-reviewed-overrides.json','research/s10-coverage.csv','research/s10-review.csv','travel-restrictions.js','travel-restrictions-update.js'):
 assert (root/f).read_bytes()==(tpbase/f).read_bytes(),f
for f in ('site/travel-restrictions.js','site/travel-restrictions-update.js'):
 assert (visa/f).read_bytes()==(vbbase/f).read_bytes(),f
for a,b in [(root,tpbase),(visa/'site',vbbase/'site')]:
 assert all((a/f).read_bytes()==(b/f).read_bytes() for f in ['travel-restrictions.js','travel-restrictions-update.js'])
old=(vbbase/'site/reviewed.js').read_text()
new=(visa/'site/reviewed.js').read_text()
a="flags: ['Complete Aruba’s ED Card'], notes: ['Check proof of yellow fever vaccination and other arrival requirements before travel.'],\n    routes: [{ title: 'Aruba ED Card and sustainability levy', url: 'https://www.aruba.com/br/planeje-sua-visita/como-chegar-em-aruba/ed-card-online' }]"
b="flags: ['Check current Aruba pre-travel authorization before departure'], notes: ['Check proof of yellow fever vaccination and other arrival requirements before travel.'],\n    routes: [{ title: 'TRIP Aruba registration and ED Card transition', url: '"+review['after']['url']+"' }]"
assert old.count(a)==1 and new==old.replace(a,b)
oldidx=json.loads((tpbase/'data/index.json').read_text());newidx=json.loads((root/'data/index.json').read_text())
assert oldidx.pop('dataVersion')!=newidx.pop('dataVersion') and oldidx==newidx
assert blob(root/'data/index.json')=='5733c5504e1491cb92eec4794fc527d0238154cb'
assert json.loads((root/'package.json').read_text())['version']=='1.3.11'
assert json.loads((root/'package-lock.json').read_text())['version']=='1.3.11'
assert 'Version 1.3.11' in (root/'index.html').read_text()
assert 'travel-engine-shell-v91' in (root/'sw.js').read_text() and 'key !== "travel-engine-shell-v90"' in (root/'sw.js').read_text()
assert json.loads((visa/'package.json').read_text())['version']=='0.4.47'
assert "export const version = '0.4.47';" in (visa/'site/version.js').read_text()
# All VisaBrowser dataset bytes are unchanged (full checkouts only).
for p in (vbbase/'site/data').rglob('*'):
 if p.is_file(): assert p.read_bytes()==(visa/p.relative_to(vbbase)).read_bytes(),p
assert {p.relative_to(vbbase/'site/data') for p in (vbbase/'site/data').rglob('*') if p.is_file()}=={p.relative_to(visa/'site/data') for p in (visa/'site/data').rglob('*') if p.is_file()}
print('PASS exact one TP replacement, one VB addition, BR action only, dataVersion only, preserved baseline evidence and passport data')
