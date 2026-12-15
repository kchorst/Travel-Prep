import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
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
import {priorityActions, selectPriorities, renderGuidance} from "../guidance-view.mjs";
for (const row of destinations) {
  const buckets = organizeGuidance(row);
  const actions = priorityActions(row,buckets,"2026-12-15");
  const count = ({AS:2,HR:1,JP:2})[row.code] ?? 0;
  assert.equal(actions.length,count,row.code);
  assert.equal(renderGuidance(row).includes("Priority travel checks"),count>0);
  if (!count) continue;
  console.log(row.code,actions.map(a=>a.code));
  const stale = priorityActions(row,buckets,"2027-03-16");
  assert.ok(stale.every(a=>a.kind==="recheck" && !a.text.includes("undefined")));
  const match = buckets.flatMap(b=>b.items).flatMap(i=>i.evidence).find(e=>e.note.id===actions[0].id);
  match.flags.push("conflict");
  assert.equal(priorityActions(row,buckets).length,count-1);
  match.flags.pop();
  match.note.scope += " changed";
  assert.equal(priorityActions(row,buckets).length,count-1);
}
const cases = ["mandatory","conditional","advice","advice","critical","critical"].map((kind,id)=>({kind,id,rank:10-id}));
assert.deepEqual(selectPriorities(cases).map(a=>a.id),[4,5,0,1,2]);
