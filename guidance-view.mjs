import {organizeGuidance, topics} from "./travel-topics.mjs";

const sections = [...new Set(topics.map(t => t.section))];
const escape = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);

const aviation2027Text = "From 1 January 2027, flights applying IATA's 68th-edition dangerous goods rules prohibit lithium-ion power banks above 100 Wh and limit each passenger to no more than two power banks. Carry them in cabin baggage, protect against short circuits, and follow the operating carrier's storage and use restrictions; airlines can be stricter. Other spare batteries follow separate rules. Check all operating carriers for the actual travel dates. This is not a blanket change to national law.";
const aviation2027Url = "https://www.iata.org/contentassets/9dece0d6bb3c41d2bd95456b18215908/dgr-68-en-significant-changes.pdf";
const aviationQualifierText = "From 1 January 2027, flights applying the 2027 IATA rules prohibit power banks above 100 Wh, even if earlier guidance describes an approval route. Check each operating carrier and travel date; national rules and other spare batteries may differ.";
const aviationQualifierIds = new Set(["au-casa-power-AU", "br-mpor-powerbank-2026-BR", "de-lufthansa-power-banks", "et-ethiopian-air-power-banks-ET", "gb-caa-powerbank-passenger-rating-GB", "it-ita-power-bank", "jp-mlit-april-2026-implementation-JP", "my-malaysia-airlines-powerbank-MY", "next-20261205-uz-before_go-power_bank_air", "nz-aviation-spare-battery-protection-NZ", "prior-8aaf62578d6fc445", "prior-a8e43e620c7474a7", "prior-f3f920e519c0425e", "review-20261211-r7-er-before_go-power_bank_air", "review-20261212-ra-kh-before_go-power_bank_air", "s19-prioritized-0357", "s19-prioritized-0421", "s19-prioritized-0552", "s19-prioritized-0664", "s19-prioritized-0687", "s19-prioritized-0707", "s1a-faa-icao-distinction-US", "s1as-mlit-2026-lithium-rule-JP", "s2-20261128-c59-bt-before_go-power_bank_air", "sg-sia-power-SG", "stage-20261202-gp-before_go-power_bank_air", "stage-20261202-sg-before_go-power_bank_air", "stage-20261202-th-before_go-power_bank_air", "th-caareg-122-crosscheck-TH", "th-caat-power-TH"]);
const aviationSpecific = {"jp-mlit-april-2026-implementation-JP": {"text": "Japan Airlines prohibits power banks above 100 Wh on departures from 1 January 2027 (JST); ANA applies its 100 Wh limit to boarding from 1 January 2027. MLIT advises checking the actual airline.", "links": [["Japan Airlines", "https://www.jal.co.jp/jp/en/info/2026/other/260330/?inbound=ar&m=important_notice"], ["ANA", "https://www.ana.co.jp/en/ca/special-notice/001380.html?p1=top&p2=en&p3=global"], ["MLIT", "https://www.mlit.go.jp/koku/koku_fr2_000007.html"]]}, "s1as-mlit-2026-lithium-rule-JP": {"text": "Japan Airlines prohibits power banks above 100 Wh on departures from 1 January 2027 (JST); ANA applies its 100 Wh limit to boarding from 1 January 2027. MLIT advises checking the actual airline.", "links": [["Japan Airlines", "https://www.jal.co.jp/jp/en/info/2026/other/260330/?inbound=ar&m=important_notice"], ["ANA", "https://www.ana.co.jp/en/ca/special-notice/001380.html?p1=top&p2=en&p3=global"], ["MLIT", "https://www.mlit.go.jp/koku/koku_fr2_000007.html"]]}, "stage-20261202-sg-before_go-power_bank_air": {"text": "Singapore Airlines and Scoot prohibit power banks over 100 Wh from 1 January 2027; no more than two in cabin baggage. This is a carrier rule, not a blanket Singapore national-law change.", "links": [["Singapore Airlines / Scoot", "https://www.singaporeair.com/en_UK/ch/corporate/newsroom/newsalert-listing/advisory-on-the-carriage-of-power-banks-on-board-sia-flights-/"]]}, "sg-sia-power-SG": {"text": "Singapore Airlines and Scoot prohibit power banks over 100 Wh from 1 January 2027; no more than two in cabin baggage. This is a carrier rule, not a blanket Singapore national-law change.", "links": [["Singapore Airlines / Scoot", "https://www.singaporeair.com/en_UK/ch/corporate/newsroom/newsalert-listing/advisory-on-the-carriage-of-power-banks-on-board-sia-flights-/"]]}, "au-casa-power-AU": {"text": "For Qantas flights from 1 January 2027, power banks over 100 Wh are forbidden; up to two in cabin baggage. Confirm your actual carrier, including connecting flights.", "links": [["Qantas", "https://www.qantas.com/en-au/baggage/dangerous-goods/spare-batteries-and-powerbanks"]]}, "s19-prioritized-0421": {"text": "For Qantas flights from 1 January 2027, power banks over 100 Wh are forbidden; up to two in cabin baggage. Confirm your actual carrier, including connecting flights.", "links": [["Qantas", "https://www.qantas.com/en-au/baggage/dangerous-goods/spare-batteries-and-powerbanks"]]}, "et-ethiopian-air-power-banks-ET": {"text": "Ethiopian Airlines currently prohibits power banks above 100 Wh and states an aggregate 100 Wh capacity limit. Follow this stricter published carrier requirement, not the older approval wording.", "links": [["Ethiopian Airlines", "https://www.ethiopianairlines.com/information/baggage-information/restricted-items"]]}, "review-20261211-r7-er-before_go-power_bank_air": {"text": "Ethiopian Airlines currently prohibits power banks above 100 Wh and states an aggregate 100 Wh capacity limit. Follow this stricter published carrier requirement, not the older approval wording.", "links": [["Ethiopian Airlines", "https://www.ethiopianairlines.com/information/baggage-information/restricted-items"]]}};

function aviationSource(label, url) {
  return `<a href="${escape(url)}" target="_blank" rel="noopener noreferrer">${escape(label)}</a>`;
}
function aviationGlobal() {
  return `<article class="finding" data-aviation-2027="global"><strong>Power banks — 2027 aviation update</strong><p>${escape(aviation2027Text)}</p><p>${aviationSource("IATA 68th-edition changes", aviation2027Url)}</p></article>`;
}
function aviationQualifier(id) {
  if (!aviationQualifierIds.has(id)) return "";
  const specific = aviationSpecific[id];
  return `<div data-aviation-qualifier="${escape(id)}"><strong>Earlier source guidance — check current carrier limits</strong><p>${escape(aviationQualifierText)}</p><p>${aviationSource("IATA 68th-edition changes", aviation2027Url)}</p>${specific ? `<p>${escape(specific.text)}</p><p>${specific.links.map(([label,url]) => aviationSource(label,url)).join(" · ")}</p>` : ""}</div>`;
}

// Qatar MOPH Controlled Medicines System and guidelines, checked 2026-12-28.
const qatarMedicineEntryTitle = "Qatar controlled medicines — current MOPH guidance";
const qatarMedicineRefillTitle = "Qatar controlled medicines — refills during your stay";
const qatarMedicineEntryText = "For personal use on arrival in Qatar, the Ministry of Public Health (MOPH) sets maximum supplies of 10 days for permitted narcotic medicines and 60 days for permitted psychotropic medicines, based on the prescribed treatment. Do not assume a general 30-day controlled-medicine allowance or automatic clearance. Medicines banned internationally or locally, or listed in sub-schedules A and B of schedule 1 of Law No. 9 of 1987, cannot be cleared. Check your exact active ingredients and eligibility with MOPH before travel.";
const qatarMedicineDocuments = "Apply for prior approval through the MOPH Controlled Medicines System. MOPH advises submitting at least five working days before travel; if approved, print the permit and carry the original prescription and medical report. If prior approval was not obtained, declare the medicines when arriving and present both documents; clearance is not guaranteed. Both documents must be in Arabic or English, issued within the preceding six months, recognized or stamped by the healthcare facility and include the required clinical details and prescriber contact information. The medical report requires Ministry of Foreign Affairs attestation. Provide a copy of your passport or Qatar ID and a signed personal-use undertaking. See the official guide for the full document and eligibility requirements.";
const qatarMedicineRefillText = "If your permitted supply runs out in Qatar, consult a licensed local doctor. If the doctor confirms a continuing need for treatment, the facility must open a medical file and prescribe the medicine for dispensing through local pharmacies if available. Injectable medicines require local healthcare-facility approval, supervision and registration in its records. Arrange continuity of care before travel; do not assume a refill will be available.";
const qatarMedicineChecked = "MOPH sources checked 2026-12-28";
const qatarMedicineGuide = "https://fli.moph.gov.qa/GuideEn.pdf";
const qatarMedicinePortal = "https://fli.moph.gov.qa/?lang=en";
const qatarMedicineUserGuide = "https://fli.moph.gov.qa/UserGuideEn.pdf";

// Keep the original records intact, but identify the old MOPH publication as historical.
const qatarMedicineKinds = new Map([
  ["medicine-review-qa-clearance-control-QA", "entry"],
  ["s2-20261127-c58-qa-during_visit-medicine_possession", "refill"]
]);
function qatarMedicineCorrection(id) {
  const kind = qatarMedicineKinds.get(id);
  if (!kind) return "";
  return `<div data-qatar-medicine-current="${kind}"><strong>${escape(kind === "entry" ? qatarMedicineEntryTitle : qatarMedicineRefillTitle)}</strong>
    <p>${escape(kind === "entry" ? qatarMedicineEntryText : qatarMedicineRefillText)}</p>
    ${kind === "entry" ? `<p>${escape(qatarMedicineDocuments)}</p>` : ""}
    <p>${aviationSource("Current MOPH controlled-medicine guidelines", qatarMedicineGuide)}${kind === "entry" ? ` · ${aviationSource("MOPH prior approval portal", qatarMedicinePortal)} · ${aviationSource("MOPH permit user guide", qatarMedicineUserGuide)}` : ""} · ${escape(qatarMedicineChecked)}</p></div>`;
}

function label({note, flags}) {
  if (flags.includes("conflict")) return "Conflicting guidance · verify before relying on this";
  if (flags.includes("research prompt")) return "Check with the authority · rule unconfirmed";
  if (flags.includes("missing date")) return "Check date unavailable · verify current guidance";
  if (note.status?.endsWith("_partial")) return "Partial guidance · confirm applicable conditions";
  if (note.status?.includes("scope_review")) return "Check who this guidance covers";
  if (note.type) return note.type;
  if (note.status === "carrier_policy") return "Carrier policy";
  if (note.status?.includes("lead")) return "Preliminary information · check applicability";
  return "Preliminary guidance";
}

function evidence({note, source}) {
  const date = note.checked ? "Checked " + escape(note.checked) : "Check date unavailable";
  const authority = escape(note.authority || "Source");
  const link = /^https?:\/\//i.test(note.url) ?
    `<a href="${escape(note.url)}" target="_blank" rel="noopener noreferrer">${authority}</a>` : authority;
  const related = source === 'alerts' ? (globalThis.firstScanTravelAlerts?.supportingSources?.[note.id] ?? []) : [];
  const supporting = related.filter(s => /^https:\/\//i.test(s.url)).map(s =>
    ` <a href="${escape(s.url)}" target="_blank" rel="noopener noreferrer">${escape(s.label)}</a>`).join(' · ');
  return `<li data-source="${source}" data-evidence="${escape(note.id)}">
    ${qatarMedicineKinds.has(note.id) ? '<span data-qatar-medicine-historical="evidence">Earlier source evidence — use current MOPH guidance above</span><br>' : ""}${link} · ${date}${supporting ? `<br>Supporting sources:${supporting}` : ""}<br>${escape(note.title || note.category)} ·
    ${escape(note.type || note.status?.replaceAll("_", " "))} ·
    ${note.phase === "before_go" ? "Before travel" : "During the visit"}</li>`;
}

function statement(item) {
  const note = item.evidence[0].note;
  const labels = [...new Set(item.evidence.map(label))].map(escape).join(" · ");
  return `<article class="finding">
    <strong>${labels}</strong>
    ${[...new Set(item.evidence.map(e => e.note.id))].map(aviationQualifier).join("")}
    ${[...new Set(item.evidence.map(e => e.note.id))].map(qatarMedicineCorrection).join("")}${qatarMedicineKinds.has(note.id) ? '<p data-qatar-medicine-historical="statement">Earlier source description (historical evidence)</p>' : ""}<p>${escape(note.text)}</p>
    <p class="scope">${escape(note.scope)}</p>
    <details><summary>Sources and dates (${item.evidence.length})</summary>
      <ul>${item.evidence.map(evidence).join("")}</ul>
    </details>
  </article>`;
}


 // S09 pilot: editorial summaries, never inferred from keywords or evidence labels.
 // Match the original source ID, URL and checked date; changed research needs review.
 const reviewedActions = [
   ["AS","stage-20261202b-as-before_go-entry_documents","https://legalaffairs.as.gov/usvisa30day","2026-12-02","conditional",100,"For the 30-day permit, apply online before travel and show approval on arrival. This route covers valid U.S. visa or green card holders and citizens of U.S. Visa Waiver Program countries."],
   ["AS","stage-20261202b-as-before_go-arrival_forms","https://legalaffairs.as.gov/usvisa30day","2026-12-02","conditional",90,"For the 30-day visa or waiver permit, prepare a round-trip ticket within 30 days, verified lodging and a local phone number."],
   ["HR","level2-20261205-registration-hr-registration","https://gov.hr/?id=1433&lang=en&url=print","2026-12-05","advice",80,"At paid lodging, have ID ready. Your accommodation provider must register you in eVisitor within 24 hours of arrival."],
   ["JP","stage-20261202-round4-jp-before_go-entry_documents","https://www.mofa.go.jp/j_info/visit/visa/visaonline.html","2026-12-02","conditional",100,"If traveling on a Japan eVISA, be ready to display the live visa issuance notice at the airport. Screenshots, PDFs and printouts are not accepted."],
   ["JP","medc-jp-controlled-inbound-JP","https://www.ncd.mhlw.go.jp/en/application2.html","2026-11-22","conditional",110,"Check medicine ingredients before travel. Some substances are prohibited. For permitted narcotics or stimulant raw materials, apply for permission at least 14 days ahead."]
 ];
const reviewedRecords = {
  "stage-20261202b-as-before_go-entry_documents": [
    "American Samoa has a separate, nonextendable 30-day visitor permit route for travelers with a valid U.S. visa or green card, or citizenship in a U.S. Visa Waiver Program country. Apply online and present the approval on arrival. A separate 10-day route applies to qualifying Samoa-born holders of Samoa-issued passports.",
    "American Samoa territorial immigration. Eligibility applies only to the named permit routes."
  ],
  "stage-20261202b-as-before_go-arrival_forms": [
    "Applications under the U.S. visa or waiver 30-day visitor permit route require a roundtrip ticket within the authorized 30-day period, verified accommodation and local contact information. The approved permit is presented to territorial immigration on arrival.",
    "American Samoa 30-day visitor permit only."
  ],
  "medc-jp-controlled-inbound-JP": [
    "The Narcotics Control Department distinguishes prior authorization for eligible prescribed narcotics and stimulant raw materials, documentary thresholds for psychotropics, and prohibited substances. Injectable psychotropics are treated differently from non-injectables.",
    "Japan, inbound user-carried regulated medicines"
  ],
  "stage-20261202-round4-jp-before_go-entry_documents": [
    "Japan’s current eVISA is a single-entry tourism visa for eligible ordinary passport holders. Eligibility depends on residence and can require an accredited agency or a designated package tour. Air travel is covered and sea travel is limited to scheduled Japan–Busan or Japan–Shanghai passenger ferries. Display the issuance notice live online, as printed copies, PDFs and screenshots are not accepted.",
    "Japan, short-term eVISA tourism, passport/residence/route-specific conditions."
  ],
  "level2-20261205-registration-hr-registration": [
    "In Croatia, covered paid lodging operators register guests in eVisitor within 24 hours of arrival and deregister them within 24 hours of departure. Owners of holiday homes, suites or apartments must also register occupants within 24 hours and deregister them on the last day. Have your identity document ready for the host.",
    "Croatia, the national eVisitor tourist registration system, including the separately described nautical accommodation pathways."
  ]
};

export function selectPriorities(actions) {
  const ranked = [...actions].sort((a,b) => b.rank-a.rank || a.id.localeCompare(b.id));
  return [...ranked.filter(a => a.kind === "critical"),
    ...ranked.filter(a => a.kind !== "critical").slice(0,3)];
}

const reviewDate = "2026-12-15";
export function priorityActions(row, buckets, today = new Date().toISOString().slice(0,10)) {
  const age = (Date.parse(today) - Date.parse(reviewDate)) / 86400000;
  const current = age >= 0 && age <= 90;
  const actions = [];
  for (const [destination,id,url,checked,kind,rank,text] of reviewedActions) {
    if (row.code !== destination) continue;
    const [original,scope] = reviewedRecords[id];
    const matches = buckets.flatMap(({items}) => items)
      .filter(item => item.evidence.some(e => e.note.id === id));
    // A separate conflicting statement must also stop promotion of this topic.
    if (matches.some(match => buckets.some(b => b.topic.code === match.primary &&
      b.items.some(item => item.evidence.some(e => e.flags.includes("conflict")))))) continue;
    if (!matches.length || matches.some(item => item.evidence.some(({note,flags}) =>
      flags.length || (note.id === id && (note.url !== url || note.checked !== checked ||
        note.text !== original || note.scope !== scope))))) continue;
    actions.push({id,code:matches[0].primary,kind:current ? kind : "recheck",rank,
      text:current ? text : "Verify " + topics.find(t => t.code === matches[0].primary).name + " with the authority before travel.",url});
  }
  return selectPriorities(actions);
}
 function renderPriority(row,buckets) {
   const actions = priorityActions(row,buckets);
   if (!actions.length) return "";
   const labels = {critical:"Critical",mandatory:"Required",conditional:"If applicable",advice:"Preparation advice",recheck:"Recheck current rule"};
   const citizen = row.code === "AS" ? '<p>U.S. citizen visiting from elsewhere? Check <a href="https://legalaffairs.as.gov/copy-of-usn-c-departure-docs">separate entry documents</a>. Confirm which requirements fit your visit with territorial immigration.</p>' : "";
  return '<section aria-label="Priority travel checks"><h3>Priority travel checks</h3><p>Selected checks reviewed ' + reviewDate + '. Review the full guidance below.</p>' + citizen +
     actions.map(a => '<article class="finding"><strong>' + labels[a.kind] + '</strong><p>' + escape(a.text) + '</p><button type="button" data-record="' + escape(a.id) + '" data-related="' + escape(a.code) + '">Details and evidence</button></article>').join("") + '</section>';
 }

// Questions identify the scope of an unresolved conflict without choosing a rule.
const verificationQuestions = {
  CITES: "Ask the wildlife authority whether your souvenir needs a permit for your route.",
  DRONE_IMPORT: "Before packing a drone, confirm import permission with customs at your arrival airport.",
  POWER_BANK_AIR: "Before flying, confirm battery capacity, quantity and storage limits with your airline.",
  ARRIVAL_FORMS: "Confirm the submission window for your route with immigration before departure.",
  CURRENCY: "Ask customs which valuables count and whether the exact threshold triggers a declaration on entry or exit."
};

// Keep cross-references even when a topic has no standalone statement.
export function renderGuidance(row, stages = {}, global = false) {
  const buckets = organizeGuidance(row);
  if (global) return aviationGlobal() + buckets.flatMap(b => b.items).map(statement).join("");
  const byCode = new Map(buckets.map(b => [b.topic.code, b.items]));
  const references = new Map();
  for (const {topic, items} of buckets) {
    for (const item of items) for (const code of item.related) {
      if (!references.has(code)) references.set(code, new Set());
      references.get(code).add(topic);
    }
  }
  // Link the existing practical advice to its specific local requirements.
  function stage(key, codes) {
    if (!stages[key]) return "";
    const links = topics.filter(t => codes.includes(t.code) && byCode.has(t.code))
      .map(t => `<button type="button" data-related="${t.code}">${escape(t.name)} ↗</button>`).join("");
    return stages[key].replace("<!-- local-topics -->", links ? `<div class="local-links">${links}</div>` : "");
  }
  const stageGroups = [
    [stage("preArrival", ["ENTRY_DOCUMENTS","ARRIVAL_FORMS","HEALTH","MEDICINE","AREA_PERMITS"])],
    [stage("arrival24h", ["REGISTRATION","CUSTOMS","COMMUNICATIONS","POWER_BANK_AIR"]),
     stage("mobility", ["DRIVING_DOCS","DRIVING","CURFEWS"]),
     stage("dailyLiving", ["COMMERCE","MEDICINE_POSSESSION","ENVIRONMENT"]),
     stage("socialCode", ["CLOTHING_CONDUCT","PUBLIC_BEHAVIOR","PHOTOS","RELIGION_SPEECH"])],
    [], []
  ];
  const available = topics.filter(t => byCode.has(t.code) || references.has(t.code));
  const alphabetical = [...available].sort((a,b) => a.name.localeCompare(b.name, "en"));
  const lookup = alphabetical.length ? `<details class="topic-index"><summary>Find a topic A–Z</summary>
    <ul>${alphabetical.map(t => `<li><button type="button" data-related="${t.code}">${escape(t.name)}</button></li>`).join("")}</ul></details>` : "";
  const disputed = new Set(buckets.filter(b => b.items.some(item =>
    item.evidence.some(e => e.flags.includes("conflict")))).map(b => b.topic.code));
  const conflicts = alphabetical.filter(t => disputed.has(t.code)).map(t =>
    `<p class="dispute"><strong>Sources disagree.</strong> ${escape(verificationQuestions[t.code] || "Confirm the current rule with the authority.")}
    <button type="button" data-related="${t.code}">Review ${escape(t.name)}</button></p>`).join("");
  const output = sections.map((section, i) => {
    const entries = stageGroups[i].filter(Boolean);
    for (const topic of (section === "Special activities" ? alphabetical : available).filter(t => t.section === section)) {
      const items = byCode.get(topic.code) || [];
      const related = [...(references.get(topic.code) || [])];
      if (!items.length && !related.length) continue;
      const links = related.map(t =>
        `<button type="button" data-related="${t.code}">See ${escape(t.name)}</button>`).join("");
      entries.push(`<details class="topic" id="topic-${topic.code}">
        <summary>${escape(topic.name)}${disputed.has(topic.code) ? " · Sources disagree" : ""}</summary>${items.map(statement).join("")}${links}</details>`);
    }
    if (!entries.length) return "";
    return `<details class="guide-section"><summary>${escape(section)}<span>${entries.length}</span></summary>
      ${entries.join("")}</details>`;
  }).join("");
  const open = row.research.openChecks;
  return `<div class="guide">${renderPriority(row,buckets)}${conflicts}${lookup}${output}
    <details class="coverage"><summary>Coverage and limitations</summary>
    <p>Check nationality, route and exceptions. UK entry advice may apply specifically to British citizens.
    Preliminary checks do not establish a rule. Missing guidance does not mean travel is unrestricted.</p>
    ${open ? `<p>${escape(open)} research checks have no recorded finding.</p>` : ""}</details></div>`;
}
