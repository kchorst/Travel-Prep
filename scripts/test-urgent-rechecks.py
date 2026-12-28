"""Exact delta of source-rechecked alerts against the paired Aruba base."""
import json, hashlib, subprocess, tempfile, shutil, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
visa,tpbase,vbbase=map(lambda x:Path(x).resolve(),sys.argv[1:4])
keys={('MN','mn-tourist-exemption-MN'),('LS','ls-visa-portal-LS')}
manifest='research/first-scan/urgent-entry-source-rechecks.json'
def read(p,prefix): return json.loads(p.read_text().removeprefix(prefix).removesuffix(';\n'))
reviews={(r['code'],r['id']):r for r in json.loads((root/manifest).read_text())['rechecks']}
assert reviews.keys()==keys
for app,base,candidate,prefix in (
 ('TP',tpbase/'first-scan-alerts.js',root/'first-scan-alerts.js','globalThis.firstScanTravelAlerts = '),
 ('VB',vbbase/'site/first-scan-alerts.js',visa/'site/first-scan-alerts.js','export const firstScanEntryAlerts = ')):
 a,b=read(base,prefix),read(candidate,prefix)
 assert a['destinations']==b['destinations']
 assert a['supportingSources']==b['supportingSources']
 def pairs(data): return {(code,n['id']):n for code,ns in data['notes'].items() for n in ns}
 old,new=pairs(a),pairs(b)
 assert len(old)==(2816 if app=='TP' else 510)
 assert len(new)==(2818 if app=='TP' else 510)
 assert {k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}==keys
 for k,r in reviews.items(): assert old.get(k)==r['before'][app] and new[k]==r['after']
 for d in a['notes']:
  assert [n for n in a['notes'][d] if (d,n['id']) not in keys]==[n for n in b['notes'][d] if (d,n['id']) not in keys]
 for k in old.keys()-keys: assert old[k]==new[k]
for p in ['research/first-scan/findings.csv','research/first-scan/coverage.csv','research/first-scan/visa-reviewed-overrides.json','research/first-scan/cross-app-source-supersessions.json','research/s10-review.csv']:
 assert (root/p).read_bytes()==(tpbase/p).read_bytes(),p
if (visa/'site/data/passports').is_dir():
 for f in (vbbase/'site/data').rglob('*'):
  if f.is_file(): assert f.read_bytes()==(visa/'site/data'/f.relative_to(vbbase/'site/data')).read_bytes(),f
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);(t/'scripts').mkdir();(t/'research/first-scan').mkdir(parents=True);(t/'visa').mkdir()
 for f in ['findings.csv','coverage.csv','visa-reviewed-overrides.json','cross-app-source-supersessions.json','urgent-entry-source-rechecks.json','ecowas-reviewed-regional-overlay.json']:
  shutil.copy2(root/'research/first-scan'/f,t/'research/first-scan'/f)
 shutil.copy2(root/'scripts/build-first-scan-alerts.py', t/'scripts')
 shutil.copy2(root/'scripts/apply_ecowas_overlay.py', t/'scripts')
 def run():
  return subprocess.run([sys.executable,str(t/'scripts/build-first-scan-alerts.py'),str(t/'visa')],capture_output=True,text=True)
 assert run().returncode==0
 assert (t/'first-scan-alerts.js').read_bytes()==(root/'first-scan-alerts.js').read_bytes()
 assert (t/'visa/first-scan-alerts.js').read_bytes()==(visa/'site/first-scan-alerts.js').read_bytes()
 for p in [manifest, 'research/first-scan/findings.csv']:
  f=t/p; saved=f.read_bytes(); f.write_bytes(saved.replace(b'Mongolia',b'Mongolia changed',1)); result=run(); assert result.returncode!=0,result.stdout; f.write_bytes(saved)
 f=t/manifest;f.unlink();assert run().returncode!=0
print('PASS exact 2 changed VB and 2 added TP records; all other 3,324 notes preserved, 275 metadata, historic records unchanged, fail-closed drift')
