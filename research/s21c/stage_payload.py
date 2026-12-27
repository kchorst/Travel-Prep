"""Apply reviewed exact block swaps to isolated candidate files only. No deployment.
Usage: python stage_payload.py /path/to/pinned/Travel-Prep /path/to/pinned/VisaBrowser /path/to/fresh/output
"""
import pathlib, sys, json, hashlib
here=pathlib.Path(__file__).resolve().parent
patch=json.loads((here/'patch.json').read_text())
assert len(sys.argv)==4, __doc__
roots=dict(zip(['Travel-Prep','VisaBrowser'],map(pathlib.Path,sys.argv[1:3])))
out=pathlib.Path(sys.argv[3]).resolve()
assert not out.exists(), 'output must be a new directory'
pending=[]
def blob_sha(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
for repo,files in patch.items():
 for file,spec in files.items():
  raw=(roots[repo]/file).read_bytes()
  assert blob_sha(raw)==spec['source_blob_sha'],(repo,file,'pinned original changed')
  for block in spec['blocks']:
   old,new=block['old'].encode(),block['new'].encode()
   assert raw.count(old)==1,(repo,file,block['id'])
   raw=raw.replace(old,new)
  pending.append((out/repo/file,raw))
for p,b in pending:
 p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b)
 print(blob_sha(b),p)
