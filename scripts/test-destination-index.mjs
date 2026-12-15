import assert from 'node:assert/strict';
import {readFileSync, writeFileSync} from 'node:fs';
import {buildDestinationIndex} from '../destination-index.mjs';
import '../first-scan-alerts.js';
import '../travel-restrictions.js';
import '../travel-restrictions-update.js';
import "../guidance-before.js";
import "../guidance-during.js";
import "../guidance-departure.js";

const profiles = JSON.parse(readFileSync(new URL('../data/index.json', import.meta.url))).destinations;
const scan = globalThis.firstScanTravelAlerts;
const rules = globalThis.travelRestrictions;
const {destinations, globalAviation} = buildDestinationIndex(profiles, scan, rules);
const map = new Map(destinations.map(row => [row.code, row]));
assert.equal(map.size, 275);
assert.equal(new Set(destinations.map(row => row.name)).size, 275);
assert.equal(destinations.filter(row => row.profile).length, 196);
assert.equal(destinations.filter(row => !row.profile).length, 79);
assert(!map.has('GLOBAL-AVIATION'));
assert.equal(globalAviation.alerts, scan.notes['GLOBAL-AVIATION']);
for (const row of destinations) {
  const code = row.code;
  assert.equal(row.profile, profiles.find(p => p.iso === code) ?? null);
  assert.equal(row.research, scan.destinations[code]);
  assert.deepEqual(row.alerts, scan.notes[code] ?? []);
  assert.deepEqual(row.restrictions, rules[code] ?? []);
  for (const name of [row.research.name, row.profile?.country].filter(Boolean)) {
    assert([row.name, ...row.aliases].includes(name));
  }
}
for (const code of ['AS', 'GU', 'SH', 'X-SHT']) assert.equal(map.get(code).profile, null);
assert.equal(map.get('HR').profile.country, 'Croatia');
assert(map.get('TR').aliases.includes('Türkiye'));
assert.equal(map.get('NR').alerts.length, 0);
assert(map.get('NR').restrictions.length > 0);
assert.throws(() => buildDestinationIndex([...profiles, profiles[0]], scan, rules), /duplicate/);
assert.throws(() => buildDestinationIndex(profiles, scan, {...rules, UNKNOWN: []}), /Unmatched/);
assert.throws(() => buildDestinationIndex(profiles, {...scan, notes: {UNKNOWN: []}}, rules), /Unmatched/);
const count = arrays => arrays.reduce((n, a) => n + a.length, 0);
for (const [field, original] of [['alerts', scan.notes], ['restrictions', rules]]) {
  const local = count(destinations.map(row => row[field]));
  const global = globalAviation[field].length;
  assert.equal(local + global, count(Object.values(original)));
  console.log(field, {local, global});
}
console.log('275 destinations, 196 profiles, 79 partial records. All checks passed.');
if (process.argv[2] === '--snapshot') {
  // Compact audit view. The runtime join retains the original arrays and scope.
  const rows = destinations.map(({code, name, aliases, profile, alerts, restrictions}) =>
    ({code, name, aliases, profileId: profile?.id ?? null, alerts: alerts.length, restrictions: restrictions.length}));
  writeFileSync(new URL('../research/destination-index.json', import.meta.url),
    JSON.stringify({destinations: rows, globalAviation: {alerts: globalAviation.alerts.length,
      restrictions: globalAviation.restrictions.length}}, null, 2) + '\n');
}
