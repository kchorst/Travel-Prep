import {organizeGuidance, topics} from "./travel-topics.mjs";

const sections = [...new Set(topics.map(t => t.section))];
const escape = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);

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

function evidence({note, source, code}) {
  const departure = topics.some(t => t.code === code && t.section === "Leaving the destination");
  const extra = (note.additionalUrls || []).map((url,index) =>
    ` · <a href="${escape(url)}" target="_blank" rel="noopener noreferrer">Source ${index+2}</a>`).join("");
  const provenance = note.review && note.review !== "checked" ? "Research date " : "Checked ";
  const date = note.checked ? provenance + escape(note.checked) : "Check date unavailable";
  const authority = escape(note.authority || "Source");
  const link = /^https?:\/\//i.test(note.url) ?
    `<a href="${escape(note.url)}" target="_blank" rel="noopener noreferrer">${authority}</a>` : authority;
  return `<li data-source="${source}" data-evidence="${escape(note.id)}">
    ${link}${extra} · ${date}<br>${escape(note.title || note.category)} ·
    ${escape(note.type || note.status?.replaceAll("_", " "))} ·
    ${departure ? "Leaving the destination" : note.phase === "before_go" ? "Before travel" : "During the visit"}</li>`;
}

function statement(item) {
  const note = item.evidence[0].note;
  const labels = [...new Set(item.evidence.map(label))].map(escape).join(" · ");
  return `<article class="finding">
    <strong>${labels}</strong>
    <p>${escape(note.text)}</p>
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
  if (global) return buckets.flatMap(b => b.items).map(statement).join("");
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
  // Count distinct topics from both source feeds, including cross-references.
  const open = topics.length - available.length;
  return `<div class="guide">${renderPriority(row,buckets)}${conflicts}${lookup}${output}
    <details class="coverage"><summary>Coverage and limitations</summary>
    <p>Check nationality, route and exceptions. UK entry advice may apply specifically to British citizens.
    Preliminary checks do not establish a rule. Missing guidance does not mean travel is unrestricted.</p>
    <p data-topic-count="${available.length}">This guide covers ${available.length} of ${topics.length} topics, including preliminary leads.
    ${open ? `${open} ${open === 1 ? "topic has" : "topics have"} no entry here.` : "Check the scope of each entry."}</p></details></div>`;
}
