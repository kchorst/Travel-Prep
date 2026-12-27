import assert from "node:assert/strict";
import {readFileSync, writeFileSync} from "node:fs";
import {buildDestinationIndex} from "../destination-index.mjs";
import {topics, organizeGuidance} from "../travel-topics.mjs";
import "../first-scan-alerts.js";
import "../travel-restrictions.js";
import "../travel-restrictions-update.js";

const profiles = JSON.parse(readFileSync(new URL("../data/index.json", import.meta.url))).destinations;
const {destinations, globalAviation} = buildDestinationIndex(profiles, firstScanTravelAlerts, travelRestrictions);
assert.equal(new Set(topics.map(t => t.code)).size, 35);
assert.equal(topics.length, 35);
const counts = new Map(topics.map(t => [t.code, {alerts: 0, restrictions: 0, items: 0}]));
const exceptions = [["destination", "reason", "primary", "source_topic", "source", "id", "source_url"]];
const seen = new Set();
const totals = {destinations: destinations.length, records: 0, items: 0, globalRecords: 0};
const reasons = {};
const labels = new Set();
for (const row of [...destinations, {...globalAviation, code: "GLOBAL-AVIATION"}]) {
  const buckets = organizeGuidance(row);
  const originals = new Set([...row.restrictions, ...row.alerts]);
  for (const {topic, items} of buckets) {
    for (const item of items) {
      assert.equal(item.primary, topic.code);
      counts.get(topic.code).items++;
      totals.items++;
      for (const {note, flags, source, code} of item.evidence) {
        assert(originals.delete(note), row.code + " lost or repeated a source");
        assert(!seen.has(source + ":" + note.id));
        seen.add(source + ":" + note.id);
        labels.add(note.category ?? note.title);
        counts.get(code)[source]++;
        totals.records++;
        if (row.code === "GLOBAL-AVIATION") totals.globalRecords++;
        const issues = [...flags];
        if (item.evidence.length > 1 && note !== item.evidence[0].note) {
          issues.push("shared statement");
          if (code !== item.primary) issues.push("cross-reference");
        }
        for (const reason of issues) {
          reasons[reason] = (reasons[reason] ?? 0) + 1;
          exceptions.push([row.code, reason, item.primary, code, source, note.id, note.url]);
        }
      }
    }
  }
  assert.equal(originals.size, 0);
}
const retired = ["Access to parts of Hakkari", "Prescribed controlled medicines in Nauru"];
for (const label of retired) {
  assert(topics.some(t => t.titles.includes(label)), label + " alias lost");
  assert(!labels.has(label), label + " remains in current records");
}
assert.equal(labels.size, topics.reduce((n,t) => n + 1 + t.titles.length, 0) - retired.length);
assert.equal(totals.records, Object.values(firstScanTravelAlerts.notes).flat().length +
  Object.values(travelRestrictions).flat().length);
assert.equal(totals.records - totals.items, reasons["shared statement"]);
const sample = {title: topics[0].category, text:"A", phase:"before_go", scope:"Local", checked:"2026-12-14", url:"example"};
const pair = changes => organizeGuidance({restrictions:[sample], alerts:[{...sample,
  category:topics[1].category, ...changes}]}).flatMap(b => b.items);
assert.deepEqual(pair({})[0].related, [topics[1].code]);
for (const change of [{scope:"Other"}, {phase:"during_visit"}, {text:"Exception"}, {url:"other"},
  {checked:""}, {checked:"2025-01-01"}, {status:"conflicting_authority_guidance"}, {format:"generic_research_prompt"}]) {
  assert.equal(pair(change).length, 2);
}
assert.throws(() => pair({category:"new"}), /Unmapped/);
console.log(totals, reasons);
if (process.argv.includes("--report")) {
  const csv = (file, rows) => writeFileSync(new URL("../research/" + file, import.meta.url),
    rows.map(row => row.map(v => '"' + String(v ?? "").replaceAll('"','""') + '"').join(",")).join("\n") + "\n");
  csv("topic-exceptions.csv", exceptions);
  csv("topic-counts.csv", [["section","code","topic","research_category","alerts","restrictions","primary_items"],
    ...topics.map(t => [t.section,t.code,t.name,t.category,...Object.values(counts.get(t.code))])]);
}
