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
additions={(app,d,t,i) for app,d,t,i,mode in audit["additions"]}
tp,vb=({(d,t) for app,d,t,i,*_ in audit["records"] if app==tag and (app,d,t,i) not in additions} for tag in ("TP","VB"))
assert len(tp)==5251 and len(vb)==1919 and len(vb-tp)==181
expected=set()
overlaps=set()
routes=set()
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
            if name!="specialist":
                if row["review"]=="overlap":
                    overlaps.add((*k,i))
                else:
                    expected.add((*k,i))
                    if row["route"]=="also_check_VB": routes.add(k)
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

current={(d,t,i) for app,d,t,i in additions if app=="TP"}
visa={(d,t,i) for app,d,t,i in additions if app=="VB"}
assert current==expected and len(current)==2724
assert visa <= current and len(visa)==474
assert {(d,t) for d,t,i in visa}==routes
assert overlaps <= set(map(tuple,audit["references"])) and len(overlaps)==6
assert len({(d,t) for d,t,i in current})==2704
assert len({(d,t) for d,t,i in visa})==473
print("S15/S16 passed: 2,704 new topic entries, six linked topics, 474 VisaBrowser records")
