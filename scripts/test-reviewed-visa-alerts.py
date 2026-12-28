"""Exact structural and fail-closed regeneration test for reviewed VB overrides."""
import json, subprocess, sys, tempfile, shutil, hashlib
from pathlib import Path
root = Path(__file__).resolve().parents[1]
visa = Path(sys.argv[1]).resolve()
def load(path, prefix):
    return json.loads(path.read_text().removeprefix(prefix).removesuffix(';\n'))
manifest = root/'research/first-scan/visa-reviewed-overrides.json'
reviewed = json.loads(manifest.read_text())['candidates']
def blob(p):
    b=p.read_bytes()
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert blob(root/'research/first-scan/findings.csv')=='418e3098108cb31b73cbe6cf7fd26ce4bc186e73'
assert blob(root/'research/first-scan/coverage.csv')=='7df16d03bf1b57688267c4d22275362644a4b42a'
tp_js=root/'first-scan-alerts.js'; vb_js=visa/'first-scan-alerts.js'
assert blob(tp_js)=='a5433fc4fc2cf200cb879fb344006e695a322945'
assert blob(root/'research/first-scan/cross-app-source-supersessions.json')=='06079cf062d5eb09a1c99df8b0b2c72af5ace7b4'
from apply_ecowas_overlay import EXPECTED_SHA256
assert hashlib.sha256((root/'research/first-scan/ecowas-reviewed-regional-overlay.json').read_bytes()).hexdigest()==EXPECTED_SHA256
expected_vb=vb_js.read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    (t/'scripts').mkdir(); (t/'research/first-scan').mkdir(parents=True); (t/'visa').mkdir()
    for f in ('findings.csv','coverage.csv','visa-reviewed-overrides.json','cross-app-source-supersessions.json','ecowas-reviewed-regional-overlay.json','urgent-entry-source-rechecks.json'):
        shutil.copy2(root/'research/first-scan'/f,t/'research/first-scan'/f)
    shutil.copy2(root/'scripts/build-first-scan-alerts.py',t/'scripts')
    shutil.copy2(root/'scripts/apply_ecowas_overlay.py',t/'scripts')
    script=t/'scripts/build-first-scan-alerts.py'; dest=t/'visa'; o=t/'research/first-scan/visa-reviewed-overrides.json'
    def run(ok=True):
        r=subprocess.run([sys.executable,str(script),str(dest)],capture_output=True,text=True)
        assert (r.returncode==0)==ok,r.stdout+r.stderr
        return r
    run(); assert (dest/'first-scan-alerts.js').read_bytes()==expected_vb
    assert (t/'first-scan-alerts.js').read_bytes()==tp_js.read_bytes()
    prefix='export const firstScanEntryAlerts = '
    after=load(dest/'first-scan-alerts.js',prefix)
    saved=o.read_bytes(); o.unlink()
    run(); assert blob(dest/'first-scan-alerts.js')=='0fa57ad88eeaebd04ee90ee9086cfa8c5af2b502'
    before=load(dest/'first-scan-alerts.js',prefix)
    assert before['destinations']==after['destinations'] and len(before['destinations'])==275
    b={(k,n['id']):n for k,ns in before['notes'].items() for n in ns}
    a={(k,n['id']):n for k,ns in after['notes'].items() for n in ns}
    changes={(x['code'],x['id']):x for x in reviewed}
    assert len(b)==len(a)==510 and b.keys()==a.keys() and len(changes)==len(reviewed)
    assert {k for k in a if a[k]!=b[k]}==set(changes)
    for k,x in changes.items(): assert b[k]==x['before'] and a[k]==x['after']
    cross = json.loads((t/'research/first-scan/cross-app-source-supersessions.json').read_text())['supersessions']
    assert len(cross)==1
    aw = cross[0]; aw_key = (aw['code'],aw['id'])
    assert aw_key == ('AW','aruba-air-ed-card-fee-AW')
    assert b[aw_key] == a[aw_key] == aw['after'] and aw_key not in changes
    bad=json.loads(saved); bad['candidates'][0]['before']['scope']+=' changed'
    o.write_text(json.dumps(bad)); assert 'Stale reviewed override' in run(False).stderr
    bad=json.loads(saved); bad['candidates'][0]['after']['scope']+=' changed'
    o.write_text(json.dumps(bad)); assert 'changes status/scope/routing' in run(False).stderr
    supersessions = [x for x in reviewed if x.get('review_type') == 'source_supersession']
    assert len(supersessions) == 1
    kr = supersessions[0]
    assert kr['code'] == 'KR' and kr['id'] == 'kr-keta-temporary-waiver-KR'
    assert '31 December 2026' in kr['before']['text']
    assert 'December 31, 2027' in kr['after']['text']
    for field, value, error in (
        ('review_type', 'generic_wording', 'Stale reviewed override'),
        ('supersedes_url', 'https://example.invalid/', 'Invalid source supersession'),
        ('source_published', '2026-11-21', 'Invalid source supersession date'),
        ('source_published', '2027-01-01', 'Invalid source supersession date'),
        ('matched_base_id', '', 'Invalid source supersession'),
    ):
        bad=json.loads(saved)
        item=next(x for x in bad['candidates'] if x['id'] == kr['id'])
        item[field]=value
        o.write_text(json.dumps(bad))
        assert error in run(False).stderr
    bad=json.loads(saved)
    item=next(x for x in bad['candidates'] if x['id'] == kr['id'])
    item['after']['scope'] += ' changed'
    o.write_text(json.dumps(bad)); assert 'changes status/scope/routing' in run(False).stderr
    bad=json.loads(saved); bad['candidates'].append(bad['candidates'][0])
    o.write_text(json.dumps(bad)); assert 'Duplicate reviewed override' in run(False).stderr
print(f'PASS exact {len(reviewed)} changes, 510 VB records, independently pinned TP supersession, source scope and routing, fail-closed stale/duplicate/altered scope')
