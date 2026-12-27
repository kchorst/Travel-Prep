from pathlib import Path
import shutil,subprocess,json
root=Path.cwd()
subprocess.run(['python','research/s21c/stage_payload.py','baseline','visa','candidate'],check=True)
for app,dest in [('Travel-Prep',root),('VisaBrowser',root/'visa')]:
 for p in (root/'candidate'/app).rglob('*'):
  if p.is_file(): shutil.copyfile(p,dest/p.relative_to(root/'candidate'/app))
def replace(p,a,b,n):
 s=p.read_text()
 assert s.count(a)==n,(p,a,s.count(a))
 p.write_text(s.replace(a,b))
replace(root/'index.html','1.3.9','1.3.10',2)
replace(root/'package.json','"1.3.9"','"1.3.10"',1)
replace(root/'package-lock.json','"1.3.9"','"1.3.10"',2)
replace(root/'sw.js','shell-v89','shell-v90',1)
replace(root/'sw.js','shell-v88','shell-v89',1)
replace(root/'visa/package.json','"0.4.43"','"0.4.44"',1)
replace(root/'visa/site/version.js','0.4.43','0.4.44',1)
