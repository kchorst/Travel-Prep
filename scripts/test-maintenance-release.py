"""Paired exact-source gate. Usage: python scripts/test-maintenance-release.py ../VB/site"""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import hashlib,json,subprocess,sys
from apply_maintenance_overlay import apply_maintenance_overlay,load_entries
root=Path(__file__).resolve().parents[1]
visa=Path(sys.argv[1]).resolve()
folder=root/'research/first-scan'
first=folder/'maintenance-reviewed-overlay.json'
direct=folder/'maintenance-reviewed-direct.json'
def blob(b): return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def js(path): return json.loads(path.read_text().split(' = ',1)[1].removesuffix(';\n'))
tp_js=root/'first-scan-alerts.js'; vb_js=visa/'first-scan-alerts.js'
tp=js(tp_js); vb=js(vb_js)
old_tp,old_vb=apply_maintenance_overlay(deepcopy(tp),deepcopy(vb),first,reverse=True)
assert apply_maintenance_overlay(old_tp,old_vb,first)==(tp,vb)
# Verify both generated outputs against committed bytes, without writing over repo.
with TemporaryDirectory() as tmp:
    import shutil
    t=Path(tmp); (t/'scripts').mkdir(); (t/'research').mkdir(); (t/'visa').mkdir()
    shutil.copytree(folder,t/'research/first-scan')
    for filename in ['build-first-scan-alerts.py','apply_ecowas_overlay.py','apply_maintenance_overlay.py']:
        shutil.copy2(root/'scripts'/filename,t/'scripts'/filename)
    def regen(ok=True):
        p=subprocess.run([sys.executable,str(t/'scripts/build-first-scan-alerts.py'),str(t/'visa')],capture_output=True)
        assert (p.returncode==0)==ok,p.stderr.decode()
        return p
    regen()
    assert (t/'first-scan-alerts.js').read_bytes()==tp_js.read_bytes()
    assert (t/'visa/first-scan-alerts.js').read_bytes()==vb_js.read_bytes()
    f=t/'research/first-scan'/first.name
    manifest=json.loads(f.read_text())
    manifest['entries'][0]['before']['text']+=' [tampered]'
    f.write_text(json.dumps(manifest))
    assert b'Stale maintenance overlay' in regen(False).stderr
# Direct ledger: exact post-image, reverse to pinned Git blob, preserving all unrelated bytes.
rows=load_entries(direct)
from collections import defaultdict
groups=defaultdict(list)
for r in rows: groups[(r['product'],r['path'])].append(r)
def encode(x): return json.dumps(x,ensure_ascii=False,separators=(',',':'))
for (app,path),rs in groups.items():
    target=(root/path) if app=='TP' else (visa/path.removeprefix('site/'))
    text=target.read_text()
    for r in reversed(rs):
        after=r['replacement'];before=r['original']
        assert json.loads(after)==r['after'] and json.loads(before)==r['before']
        assert text.count(after)==1,(path,r['id'])
        text=text.replace(after,before,1)
    assert blob(text.encode())==rs[0]['blob'],(app,path,blob(text.encode()),rs[0]['blob'])
print(f'PASS paired generator, exact direct before/after, stale-overlay rejection: {len(load_entries(first))} generated + {len(rows)} direct.')
