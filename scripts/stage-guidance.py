"""Compile the frozen S15/S16 queues without rewriting either cumulative source."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("ledger", type=Path)
parser.add_argument("visa", type=Path)
args = parser.parse_args()
if hashlib.sha256(args.ledger.read_bytes()).hexdigest() != "139312c97a60b50fbbacd02466c97c49028987ed7b7e1b98f091dc1388b95f08":
    raise ValueError("Reconcile changed ledger before regenerating this snapshot")

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

records = {r["finding_id"]:r for r in read(args.ledger)}
topics = {r["code"]:r for r in read(root/"research/topic-counts.csv")}
questions = {
    "ENTRY_DOCUMENTS":"Confirm which passport, visa or transit documents you need for each leg.",
    "ARRIVAL_FORMS":"Ask immigration which forms and supporting documents apply to your route and when to submit them.",
    "HEALTH":"Check certificate and insurance requirements for your origin, transit stops and length of stay.",
    "MEDICINE":"Check each active ingredient, quantity and permit requirement with the destination authority before packing.",
    "CURRENCY":"Ask customs what counts toward the declaration threshold and whether it applies on arrival or departure.",
    "CUSTOMS":"Confirm personal baggage allowances and declaration procedures with customs before travel.",
    "BIOSECURITY":"Check whether food, plants or animal products must be declared or left at home.",
    "VAPING":"Confirm whether personal imports are permitted. Retail rules may differ.",
    "PLASTICS":"Check whether restrictions cover items in personal baggage, packaging or only local distribution.",
    "POWER_BANK_AIR":"Ask each operating carrier about capacity, quantity, cabin storage and use during the flight.",
    "CLOTHING":"Check whether the item is subject to import restrictions or local dress rules.",
    "DRIVING_DOCS":"Ask the licensing authority and rental provider which licence, translation or permit you need.",
    "AREA_PERMITS":"Check the exact area, entry route, advance permission and guide requirements.",
    "REGISTRATION":"Ask your host who must register your stay, where and by what deadline.",
    "COMMERCE":"Confirm local payment methods and transaction limits before relying on a card or cash.",
    "COMMUNICATIONS":"Ask the provider about identification and registration for visitor service.",
    "DRIVING":"Check local road rules and vehicle restrictions for your route.",
    "CURFEWS":"Confirm current access hours and movement restrictions locally before setting out.",
    "MEDICINE_POSSESSION":"Check whether you may carry your prescribed ingredients locally and what proof to keep with you.",
    "CLOTHING_CONDUCT":"Check posted dress requirements at the places you plan to visit.",
    "PUBLIC_BEHAVIOR":"Check local conduct rules and posted restrictions at the site.",
    "RELIGION_SPEECH":"Check current local rules on religious activities and public expression.",
    "PHOTOS":"Ask before recording people or restricted sites. Check separate professional permit requirements.",
    "PROTECTED_AREAS":"Check visitor permits, closures and permitted activities with the site manager.",
    "HERITAGE":"Check local access rules before entering a heritage site or handling objects.",
    "ENVIRONMENT":"Check site rules for waste, wildlife and restricted activities before visiting.",
    "COLLECTING":"Ask before collecting or removing natural materials, even as souvenirs.",
    "DEPARTURE":"Check exit documents, fees and deadlines with the departure authority.",
    "EXIT_EXPORT":"Ask customs whether you need export authorization or proof of purchase for items you take home.",
    "CITES":"Check species, origin and permit requirements at both ends of your journey before buying wildlife products."
}

# These short summaries were checked separately against the linked material.
checked = {
    ("AD","ENTRY_DOCUMENTS"):"Andorra has no visitor visa of its own. Check entry through France or Spain. If you need a Schengen visa, allow enough entries for your return and any repeat crossings.",
    ("AD","CURRENCY"):"Declare accompanied cash equivalent to €10,000 or more to Andorran customs on entry or departure.",
    ("AS","CUSTOMS"):"Arriving passengers and crew must complete a customs declaration. Ask customs how to submit it for your arrival route.",
    ("AS","CURRENCY"):"When leaving American Samoa, check the signed reporting requirement for covered currency and instruments totaling more than US$10,000. Check arrival rules separately.",
    ("AS","MEDICINE_POSSESSION"):"Controlled substances require local authorization. Confirm whether your prescription and documents meet territorial requirements.",
    ("AS","DRIVING"):"Drive on the right on roads of sufficient width, subject to local exceptions such as lawful passing.",
    ("AS","COLLECTING"):"Check village permission and protected zones before fishing in the national park. Subsistence fishing rules apply.",
    ("AS","DEPARTURE"):"At the departure TSA checkpoint, travelers aged 18 or older need TSA-accepted identification. A territorial Certificate of Identity is not accepted there."
}
risk = re.compile(r"not established|not establish|not verified|not located|not confirmed|could not|no (specific|clear|direct|evidence)|unverified|unclear|not found|historical|previously|expired|superseded|202[0-5] only|\b(weapons?|firearms?|ammunition|explosives?)\b",re.I)
def make(row,source):
    d,t = row["code"],row["topic"]
    if (source["destination_id"],source["category_code"]) != (d,t):
        raise ValueError(source["finding_id"])
    urls = list(dict.fromkeys(s.strip() for s in source["official_or_government_url"].split("|")))
    for url in urls:
        parts=urlsplit(url)
        if parts.scheme!="https" or not parts.hostname or parts.username or re.search(r"\s",url):
            raise ValueError(url)
    if not all(source[k].strip() for k in ["finding","authority","jurisdiction_scope","evidence_status"]):
        raise ValueError(source["finding_id"])
    if not date(2026,11,1)<=date.fromisoformat(source["source_date_checked"])<=date(2026,12,15):
        raise ValueError(source["source_date_checked"])
    status = source["evidence_status"]
    text = source["finding"].strip()
    mode = "scoped"
    label = "Source note · confirm current applicability"
    if row["review"]=="conflict":
        mode,label,text="conflict","Conflicting guidance · verify before travel",questions[t]
    elif row["review"] in ("lead","scope") or risk.search(text) or (d,t)==("HR","PUBLIC_BEHAVIOR"):
        mode,label,text="prompt","Check before travel · rule unconfirmed",questions[t]
    elif (d,t) in checked:
        mode,label,text="checked","Scoped guidance",checked[d,t]
    elif t=="POWER_BANK_AIR" and text.startswith("International passenger air segments only: ICAO") and "www.icao.int" in urls[0]:
        mode,label="checked","International air travel · check your airline"
        text="On international flights, carry at most two power banks in cabin baggage. Protect terminals against short circuits and do not recharge the banks on board. Confirm capacity and stricter airline limits for each flight."
    elif row["review"]=="advice_review":
        mode="advice"
        label="Carrier guidance · check your flight" if "carrier" in status else "Travel guidance · check who it covers"
    if mode=="conflict": status="conflicting_authority_guidance"
    note=dict(id=source["finding_id"],phase=source["phase"],title=topics[t]["research_category"],text=text,
              scope=source["jurisdiction_scope"],type=label,authority=source["authority"],url=urls[0],
              checked="2026-12-15" if mode=="checked" else source["source_date_checked"],status=status,review=mode)
    if len(urls)>1: note["additionalUrls"]=urls[1:]
    return note

def dump(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":"))
def lines(rows):
    return "{\n"+",\n".join(dump(d)+":[\n"+",\n".join(map(dump,rows[d]))+"\n]" for d in sorted(rows))+"\n}"

visas=defaultdict(list)
report=root/"research/s15-s16"
report.mkdir(exist_ok=True)
seen=set()
for stage in ("before","during","departure"):
    notes=defaultdict(list)
    audit=[]
    for row in read(root/("research/s14/"+stage+".csv")):
        d,t=row["code"],row["topic"]
        ids=row["finding_ids"].split("|")
        modes=set()
        sent=0
        for i in ids:
            if i in seen: raise ValueError(i)
            seen.add(i)
            s=records[i]
            if row["review"]=="overlap":
                modes.add("existing")
                continue
            n=make(row,s)
            modes.add(n["review"])
            notes[d].append(n)
            if s["visa_browser_relevant"]=="yes" and stage!="during":
                visas[d].append(n)
                sent+=1
        audit.append([d,t,"|".join(sorted(modes)),len(ids),sent])
    with (report/(stage+".csv")).open("w",encoding="utf8",newline="") as out:
        w=csv.writer(out,lineterminator="\n")
        w.writerow(["code","topic","treatment","ledger_records","visa_records"])
        w.writerows(audit)
    print(stage,len(audit),Counter(r[2] for r in audit),sum(r[4] for r in audit))
    (root/("guidance-"+stage+".js")).write_text("""// Generated by scripts/stage-guidance.py from the reconciled research ledger.
(() => {
const entries = """+lines(notes)+""";
for (const [code, rows] of Object.entries(entries)) {
  (globalThis.travelRestrictions[code] ??= []).push(...rows);
}
})();
""",encoding="utf8")
(args.visa/"site/entry-guidance.js").write_text("// Generated from the Travel-Prep S15/S16 research queues.\nexport const entryGuidance = "+lines(visas)+";\n",encoding="utf8")
print("Total",len(seen),"VisaBrowser",len(visas),sum(map(len,visas.values())))
