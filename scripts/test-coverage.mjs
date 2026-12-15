import assert from "node:assert/strict";
import {readFileSync, writeFileSync} from "node:fs";
import {buildDestinationIndex} from "../destination-index.mjs";
import {organizeGuidance} from "../travel-topics.mjs";
import "../first-scan-alerts.js";
import "../travel-restrictions.js";
import "../travel-restrictions-update.js";
import "../guidance-before.js";
import "../guidance-during.js";
import "../guidance-departure.js";

const profiles = JSON.parse(readFileSync(new URL("../data/index.json", import.meta.url))).destinations;
const {destinations} = buildDestinationIndex(profiles, firstScanTravelAlerts, travelRestrictions);
import {priorityActions} from "../guidance-view.mjs";

// Review status is independent of severity. A lead cannot establish a requirement.
const rows = [["destination","sources","statements","summaries","critical","conflicts","undated","review_records","review_topics"]];
const exceptions = [["destination","topic","source","id","reason"]];
assert.equal(destinations.length,275);
for (const row of destinations) {
  const buckets = organizeGuidance(row);
  const items = buckets.flatMap(b=>b.items);
  const evidence = items.flatMap(i=>i.evidence);
  const actions = priorityActions(row,buckets,"2026-12-15");
  const review = new Set();
  let conflicts = 0, undated = 0, count = 0;
  for (const {note,source,code,flags} of evidence) {
    assert(note.scope.trim() && note.authority.trim() && /^https?:/.test(note.url),note.id);
    const reasons = [...flags];
    if (/lead|review|partial/.test(note.status)) reasons.push(note.status);
    if (!reasons.length) continue;
    count++;
    if (flags.includes("conflict")) conflicts++;
    if (!note.checked) undated++;
    review.add(code);
    exceptions.push([row.code,code,source,note.id,reasons.join(" + ")]);
    assert(!actions.some(a=>a.id===note.id),note.id);
  }
  assert.equal(evidence.length,row.restrictions.length+row.alerts.length);
  assert.equal(new Set(actions.map(a=>a.id)).size,actions.length);
  for (const a of actions) {
    const target = buckets.find(b=>b.topic.code===a.code);
    assert(target.items.some(i=>i.evidence.some(e=>e.note.id===a.id && e.note.url===a.url)));
    const conflict = {evidence:[{note:{id:"test"},flags:["conflict"]}]};
    target.items.push(conflict);
    assert(!priorityActions(row,buckets,"2026-12-15").some(x=>x.id===a.id));
    target.items.pop();
  }
  rows.push([row.code,evidence.length,items.length,actions.length,actions.filter(a=>a.kind==="critical").length,
    conflicts,undated,count,[...review].sort().join(" ")]);
}
for (const [name,data] of [["coverage",rows],["review",exceptions]]) {
  const csv = data.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(",")).join("\n")+"\n";
  const path = new URL("../research/s15-s16/"+name+".csv",import.meta.url);
  if (process.argv.includes("--report")) writeFileSync(path,csv);
  else assert.equal(readFileSync(path,"utf8"),csv,"Review changed evidence and regenerate "+name);
}
console.log(rows.length-1,"destinations,",exceptions.length-1,"records for review");
