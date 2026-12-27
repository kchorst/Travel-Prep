"""Exact S21E delta, including consistency with both existing base advisories."""
import json, sys, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
visa=Path(sys.argv[1]).resolve()
previous=Path(sys.argv[2]).resolve()
def load(path):
    text=path.read_text(encoding='utf-8')
    return json.loads(text[text.index('{'):text.rindex('}')+1])
def blob(p):
    b=p.read_bytes()
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert blob(previous/'site/first-scan-alerts.js')=='3c60f9b55dd70af94702a644d68351bc48bb4015'
assert blob(visa/'site/first-scan-alerts.js')=='3c9b826006972c90ddc29783cf0f25e47d291ae1'
assert blob(root/'first-scan-alerts.js')=='c404d851644de52dc9b67aa9064f4f29dbb950fd'
before=load(previous/'site/first-scan-alerts.js')
after=load(visa/'site/first-scan-alerts.js')
assert before['destinations']==after['destinations'] and len(after['destinations'])==275
b={(cc,n['id']):n for cc,ns in before['notes'].items() for n in ns}
a={(cc,n['id']):n for cc,ns in after['notes'].items() for n in ns}
assert len(a)==len(b)==497 and a.keys()==b.keys()
key=('KR','kr-keta-temporary-waiver-KR')
assert [k for k in a if a[k]!=b[k]]==[key]
manifest=json.loads((root/'research/first-scan/visa-reviewed-overrides.json').read_text())
review=next(x for x in manifest['candidates'] if x['id']==key[1])
assert b[key]==review['before'] and a[key]==review['after']
assert 'December 31, 2027' in a[key]['text']
assert '31 December 2026' not in a[key]['text']
for x in ('travel-restrictions.js','travel-restrictions-update.js'):
    assert (visa/'site'/x).read_bytes()==(previous/'site'/x).read_bytes()
assert blob(visa/'site/travel-restrictions.js')=='ff719cb9662048ac648bfc6c2f765dd697233e53'
assert blob(root/'travel-restrictions.js')=='83c431a0163e9f993fcc2c9c1ad9fb3e6759112c'
for p in (root/'travel-restrictions.js',visa/'site/travel-restrictions.js'):
    records=load(p)['KR']
    r=next(x for x in records if x['id']==review['matched_base_id'])
    assert 'December 31, 2027' in r['text'] and 'same eligible passport groups' in r['text']
assert json.loads((visa/'package.json').read_text())['version']=='0.4.46'
assert "export const version = '0.4.46';" in (visa/'site/version.js').read_text()
print('PASS exact single supersession, both existing base records agree, no other alerts or rule data changed')
