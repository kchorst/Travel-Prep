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

# Two legacy specific titles are intentionally retired from current records, but
# remain supported aliases. All encountered labels still have to map correctly.
test=root/'scripts/test-travel-topics.mjs'
replace(test,
 'assert.equal(labels.size, topics.reduce((n,t) => n + 1 + t.titles.length, 0));',
 '''const retired = ["Access to parts of Hakkari", "Prescribed controlled medicines in Nauru"];
for (const label of retired) {
  assert(topics.some(t => t.titles.includes(label)), label + " alias lost");
  assert(!labels.has(label), label + " remains in current records");
}
assert.equal(labels.size, topics.reduce((n,t) => n + 1 + t.titles.length, 0) - retired.length);''',1)
# First-scan generated alert evidence remains tied to its source registry.
import csv
manifest=json.loads((root/'research/s21c/manifest.json').read_text())
p=root/'research/first-scan/findings.csv'
with p.open(encoding='utf-8-sig',newline='') as f:
 reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
for item in manifest['replacements']:
 if item['file']!='first-scan-alerts.js':continue
 before,after=item['before'],item['after']
 matches=[r for r in rows if r['finding_id']==before['id']]
 assert len(matches)==1
 r=matches[0]
 assert r['finding']==before['text'] and r['source_date_checked']==before['checked']
 r['finding']=after['text'];r['source_date_checked']=after['checked']
with p.open('w',encoding='utf-8',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
