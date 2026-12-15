"""Check S14 queue partitions against both app snapshots without private inputs."""
import csv, json, subprocess, sys
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
audit = json.loads(subprocess.check_output(["node",root/"scripts/audit-published.mjs",sys.argv[1]]))
def read(name):
    with (root/"research/s14"/(name+".csv")).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))

grid={(d,t) for d in audit["scan"] for t,_ in audit["topics"]}
assert len(grid)==9625
tp,vb=({(d,t) for app,d,t,*_ in audit["records"] if app==tag} for tag in ("TP","VB"))
assert len(tp)==5251 and len(vb)==1919 and len(vb-tp)==181
queues=set()
ids=set()
decisions=Counter()
for name,section,count in zip(["before","during","departure","specialist"],dict.fromkeys(t[1] for t in audit["topics"]),[1087,1275,348,637]):
    rows=read(name)
    assert len(rows)==count
    for row in rows:
        k=(row["code"],row["topic"])
        assert k not in queues and dict(audit["topics"])[k[1]]==section
        queues.add(k)
        decisions[row["review"]]+=1
        for i in row["finding_ids"].split("|"):
            assert i and i not in ids
            ids.add(i)
assert len(ids)==3375 and decisions["conflict"]==24 and decisions["overlap"]==7
gaps=read("gaps")
assert len(gaps)==846
assert grid-(tp|vb)==queues|{(r["code"],r["topic"]) for r in gaps}
summary=read("destinations")
assert len(summary)==275 and {r["code"] for r in summary}==set(audit["scan"])
for r in summary:
    d=r["code"]
    for key,pairs in [("travel_prep",tp),("visa_browser",vb),("both",tp&vb),("visa_only",vb-tp),
                      ("absent_travel_prep",grid-tp),("absent_both",grid-(tp|vb)),("candidates",queues),("gaps",grid-(tp|vb|queues))]:
        assert int(r[key])==sum(code==d for code,_ in pairs),(key,d)
print("S14 passed: all 9,625 cells reconciled, 3,375 unique candidate IDs, 846 gaps")
