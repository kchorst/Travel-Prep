"""Exact ECOWAS review-only candidate vs pinned Aruba pair."""
import copy,csv,hashlib,json,sys,tempfile
from pathlib import Path
from apply_ecowas_overlay import apply_ecowas_overlay,MEMBERS,EXPECTED_SHA256
root=Path(__file__).resolve().parents[1]
visa,tpbase,vbbase=map(lambda p:Path(p).resolve(),sys.argv[1:])
mf=root/'research/first-scan/ecowas-reviewed-regional-overlay.json'
m=json.loads(mf.read_text())
assert hashlib.sha256(mf.read_bytes()).hexdigest()==EXPECTED_SHA256
def blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(p):
 x=p.read_text();return json.loads(x[x.index('{'):x.rindex('}')+1])
def index(d):
 x={(k,n['id']):n for k,ns in d['notes'].items() for n in ns}
 assert len(x)==sum(map(len,d['notes'].values()))
 return x
before={};after={}
for app,base,new,counts,hashes in [
 ('TP',tpbase/'first-scan-alerts.js',root/'first-scan-alerts.js',(2780,2816),('e7ecd56cdc3c353c4aadd58961bf72c3b6683619','058cf6a0d8075610f8d91404c1d6e554e4171aee')),
 ('VB',vbbase/'site/first-scan-alerts.js',visa/'site/first-scan-alerts.js',(498,510),('56fffb99c0da31a389b8e0b7476035ecfaee8af1','ab85ab5df0f69e02a71428727e62db9919bd20a0'))]:
 assert (blob(base),blob(new))==hashes
 b,a=before[app],after[app]=js(base),js(new)
 old,now=index(b),index(a);expected=dict(old)
 assert (len(old),len(now))==counts and b['destinations']==a['destinations'] and len(a['destinations'])==275
 assert set(a)==set(b)|{'supportingSources'} and len(a['supportingSources'])==48
 for e in m['entries']:
  code=e['code'];n=e['after'];key=(code,n['id'])
  assert code in MEMBERS
  for prev in e['before'][app]:
   k=(code,prev['id']);assert expected.pop(k)==prev
  expected[key]=n
  sources=a['supportingSources'][n['id']]
  assert [s['url'] for s in sources]==[u for u in e['additional_sources'] if u!=n['url']]
  assert all(s['url'].startswith('https://www.ecowas.int/') and s['label'] for s in sources)
 assert now==expected
 adds=now.keys()-old.keys();removes=old.keys()-now.keys();changes={k for k in old.keys()&now.keys() if old[k]!=now[k]}
 assert (len(adds),len(removes),len(changes))==((36,0,12) if app=='TP' else (24,12,24))
 for code in ['BF','ML','NE','AW']:
  assert a['notes'][code]==b['notes'][code]
 assert all(k[0] in MEMBERS for k in adds|removes|changes)
 for code in MEMBERS:
  note=now[code,'ecowas-enbic-2027-'+code]
  assert '1 January 2027' in note['text'] and 'does not establish acceptance' in note['text']
  assert 'another current member' in note['scope'] and 'National Biometric ID Card' in note['scope']
  h=now[code,'ecowas-article-three-health-document-'+code]
  assert 'did not implement a relaxation' in h['text'] and 'no general vaccine requirement or waiver' in h['scope']
 if app=='VB':
  prior=json.loads((root/'research/first-scan/visa-reviewed-overrides.json').read_text())['candidates']
  assert len(prior)==109
  for x in prior: assert now[x['code'],x['id']]==old[x['code'],x['id']]
 print(app,counts,len(adds),len(removes),len(changes))
assert after['TP']['supportingSources']==after['VB']['supportingSources']
orig=copy.deepcopy(before)
assert apply_ecowas_overlay(before['TP'],before['VB'],mf)==(after['TP'],after['VB'])
assert before==orig
def reject(t,v,f):
 orig=copy.deepcopy((t,v))
 try:apply_ecowas_overlay(t,v,f)
 except (ValueError,FileNotFoundError):pass
 else:raise AssertionError('invalid input accepted')
 assert (t,v)==orig
reject(before['TP'],before['VB'],mf.with_name('missing.json'))
with tempfile.TemporaryDirectory() as tmp:
 f=Path(tmp)/'m.json'
 for change in [lambda x:x['entries'].pop(),lambda x:x['current_members'].append('BF'),lambda x:x['entries'][2].update(effective_date='2026-12-27'),lambda x:x['entries'][3]['after'].update(text='No vaccine needed'),lambda x:x['entries'][2]['after'].update(scope='All travelers')]:
  x=copy.deepcopy(m);change(x);f.write_text(json.dumps(x));reject(before['TP'],before['VB'],f)
for field in ['text','scope','checked','url']:
 v=copy.deepcopy(before['VB']);n=next(n for n in v['notes']['BJ'] if n['id']=='west-africa-movement-BJ');n[field]+=' stale';reject(before['TP'],v,mf)
v=copy.deepcopy(before['VB']);v['notes']['BJ']=[n for n in v['notes']['BJ'] if n['id']!='west-africa-transition-BJ'];reject(before['TP'],v,mf)
v=copy.deepcopy(before['VB']);v['notes']['BJ'].append(copy.deepcopy(v['notes']['BJ'][0]));reject(before['TP'],v,mf)
t=copy.deepcopy(before['TP']);del t['destinations']['BJ'];reject(t,before['VB'],mf)
t=copy.deepcopy(before['TP']);t['notes']['BJ'].append(copy.deepcopy(m['entries'][0]['after']));reject(t,before['VB'],mf)
reject(after['TP'],after['VB'],mf)
t=copy.deepcopy(before['TP']);t['supportingSources']={};reject(t,before['VB'],mf)
for f in ['research/first-scan/findings.csv','research/first-scan/coverage.csv','research/first-scan/visa-reviewed-overrides.json','research/first-scan/cross-app-source-supersessions.json','research/s10-review.csv','travel-restrictions.js','travel-restrictions-update.js']:
 assert (root/f).read_bytes()==(tpbase/f).read_bytes(),f
for f in ['site/reviewed.js','site/rules.js','site/health.js','site/tourist.js','site/version.js','site/travel-restrictions.js','site/travel-restrictions-update.js']:
 assert (visa/f).read_bytes()==(vbbase/f).read_bytes(),f
for p in (vbbase/'site/data').rglob('*'):
 if p.is_file():assert p.read_bytes()==(visa/p.relative_to(vbbase)).read_bytes(),p
assert {p.relative_to(vbbase/'site/data') for p in (vbbase/'site/data').rglob('*') if p.is_file()}=={p.relative_to(visa/'site/data') for p in (visa/'site/data').rglob('*') if p.is_file()}
a=json.loads((root/'data/index.json').read_text());b=json.loads((tpbase/'data/index.json').read_text())
assert a.pop('dataVersion')!=b.pop('dataVersion') and a==b
def cov(p):return {r['destination']:r for r in csv.DictReader(p.open())}
a=cov(root/'research/s10-coverage.csv');b=cov(tpbase/'research/s10-coverage.csv')
assert set(a)==set(b)
for code in a:
 expected=b[code].copy()
 if code in MEMBERS:
  for k in ['sources','statements']:expected[k]=str(int(expected[k])+3)
 assert expected==a[code],code
print('PASS 48 exact shared records, all 16 fail-closed guards, all 109 protected overrides, source URLs, unchanged underlying coverage/passport data, exact derived +36 coverage counts')
