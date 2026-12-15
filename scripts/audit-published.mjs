// Resolve both applications through the same taxonomy, including alternate titles.
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {topics, organizeGuidance} from "../travel-topics.mjs";
import "../first-scan-alerts.js";
import "../travel-restrictions.js";
import "../travel-restrictions-update.js";
import "../guidance-before.js";
import "../guidance-during.js";
import "../guidance-departure.js";
const visa = file => import(pathToFileURL(resolve(process.argv[2],"site",file)));
const {firstScanEntryAlerts} = await visa("first-scan-alerts.js");
const {travelRestrictions: border} = await visa("travel-restrictions-update.js");
const records = [], labels = {}, additions = [], references = [];
for (const [app,scan,rules] of [["TP",firstScanTravelAlerts,travelRestrictions],["VB",firstScanEntryAlerts,border]]) {
  for (const destination of new Set([...Object.keys(scan.notes),...Object.keys(rules)])) {
    if (destination === "GLOBAL-AVIATION") continue;
    const row = {alerts:scan.notes[destination] ?? [],restrictions:rules[destination] ?? []};
    for (const {items} of organizeGuidance(row)) for (const item of items) {
      for (const {source,code,note} of item.evidence) {
        if (note.review) additions.push([app,destination,code,note.id,note.review]);
        if (app==="TP") for (const related of item.related) references.push([destination,related,note.id]);
        records.push([app,destination,code,note.id,note.text,note.url]);
        if (app === "VB") labels[source==="alerts" ? note.category : note.title] = code;
      }
    }
  }
}
const {codes} = await visa("topic-coverage.js");
for (const [label, code] of Object.entries(labels)) {
  if (codes[label] !== code) throw Error("VisaBrowser mapping mismatch: " + label);
}
console.log(JSON.stringify({records,labels,additions,references,topics:topics.map(t=>[t.code,t.section]),scan:firstScanTravelAlerts.destinations}));
