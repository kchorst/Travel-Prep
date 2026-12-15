"""Join the research ledger and both app feeds without changing any source record."""
import argparse, csv, json, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("research", type=Path, help="Directory with both cumulative CSVs")
parser.add_argument("visa", type=Path, help="VisaBrowser checkout")
parser.add_argument("--out", type=Path, default=root/"research/s15-s16/remaining")
args = parser.parse_args()
def load(name):
    with (args.research/name).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def save(name, header, rows):
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/name).open("w",encoding="utf-8",newline="") as out:
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
def key(r):
    return r["destination_id"],r["category_code"]
def normalize(text):
    return " ".join(text.casefold().split())
def require(ok,msg):
    if not ok: raise ValueError(msg)

matrix = load("country_category_research_matrix.csv")
findings = load("official_source_findings_expanded.csv")
published = json.loads(subprocess.check_output(["node",root/"scripts/audit-published.mjs",args.visa]))
topics = dict(published["topics"])
cells = {key(r):r for r in matrix}
require(len(cells)==len(matrix)==9625 and set(cells)=={(d,t) for d in published["scan"] for t in topics},"Invalid matrix")
require(len({r["finding_id"] for r in findings})==len(findings),"Duplicate finding ID")
live = defaultdict(set)
by_id, by_text, by_url = (defaultdict(set) for _ in range(3))
for app,d,t,i,text,url in published["records"]:
    require((d,t) in cells, "Unmapped published topic")
    live[d,t].add(app)
    by_id[i].add((d,t))
    by_text[d,normalize(text)].add(t)
    by_url[d,url].add(t)
# Count only explicit secondary references that actually link to existing material.
for d,t,i in published.get("references",[]):
    if i in by_id and any(code==d for code,_ in by_id[i]):
        live[d,t].add("TP")
evidence = defaultdict(list)
excluded = Counter()
for r in findings:
    if r["destination_id"]=="GLOBAL-AVIATION":
        excluded["global"]+=1
    elif r["evidence_status"] in ("no_finding","superseded"):
        excluded[r["evidence_status"]]+=1
    else:
        require(key(r) in cells, "Unmapped finding "+r["finding_id"])
        evidence[key(r)].append(r)

def classify(d, records):
    statuses = {r["evidence_status"] for r in records}
    flags=set()
    for r in records:
        if by_id.get(r["finding_id"]): flags.add("same_id")
        if by_text.get((d,normalize(r["finding"]))): flags.add("same_text")
        if by_url.get((d,r["official_or_government_url"])): flags.add("shared_url")
        if not all(r[k].strip() for k in ("finding","jurisdiction_scope","source_date_checked","authority")) or urlsplit(r["official_or_government_url"]).scheme not in ("http","https"):
            flags.add("incomplete")
    if "conflicting_authority_guidance" in statuses: decision="conflict"
    elif flags & {"same_text","same_id"}: decision="overlap"
    elif "incomplete" in flags: decision="incomplete"
    elif any("lead" in s or "unverified" in s for s in statuses): decision="lead"
    elif any("partial" in s or "scope_review" in s or "transition" in s for s in statuses): decision="scope"
    elif statuses <= {"official_primary_scoped","confirmed","confirmed_scoped","official_primary"}: decision="primary_review"
    else: decision="advice_review"
    return decision, flags

names = dict(zip(dict.fromkeys(topics.values()),["before","during","departure","specialist"]))
queues = {v:[] for v in names.values()}
summary, gaps, stats = [],[],Counter()
per_topic=defaultdict(Counter)
for d in sorted(published["scan"]):
    counts=Counter()
    for t,section in topics.items():
        records=evidence[d,t]
        if live[d,t]:
            state = "both" if len(live[d,t])==2 else next(iter(live[d,t]))
        elif not records:
            state="gap"
            gaps.append([d,t,cells[d,t]["research_status"]])
        else:
            state="candidate"
            decision,flags=classify(d,records)
            ids=sorted(r["finding_id"] for r in records)
            linked=cells[d,t]["finding_id"]
            link="matched" if linked and set(linked.split("|")) <= set(ids) else "different" if linked else "blank"
            if link!="matched": flags.add("matrix_"+link)
            routes={r["visa_browser_relevant"] for r in records}
            route="also_check_VB" if "yes" in routes else "check_route" if "candidate_only" in routes else "TP"
            queues[names[section]].append([d,t,decision,route,"|".join(sorted(flags)),"|".join(ids)])
            stats[decision]+=1
        counts[state]+=1
        per_topic[t][state]+=1
    tp=counts["both"]+counts["TP"]
    vb=counts["both"]+counts["VB"]
    require(sum(counts.values())==35,"Coverage partition error")
    summary.append([d,tp,vb,counts["both"],counts["VB"],counts["candidate"],counts["gap"],35-tp,35-tp-counts["VB"],published["scan"][d]["openChecks"]])
save("destinations.csv",["code","travel_prep","visa_browser","both","visa_only","candidates","gaps","absent_travel_prep","absent_both","legacy_first_scan_open"],summary)
save("topics.csv",["section","topic","both","TP_only","VB_only","candidate","gap"],[[section,t,*[per_topic[t][k] for k in ("both","TP","VB","candidate","gap")]] for t,section in topics.items()])
save("gaps.csv",["code","topic","matrix_status"],gaps)
for name,rows in queues.items():
    save(name+".csv",["code","topic","review","route","flags","finding_ids"],rows)
print("Queues", {k:len(v) for k,v in queues.items()}, "gaps",len(gaps))
print("Decisions",stats,"excluded",excluded)
print("Sums",list(map(sum,zip(*(r[1:] for r in summary)))))
