import {organizeGuidance, topics} from "./travel-topics.mjs";

const sections = [...new Set(topics.map(t => t.section))];
const escape = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);

function label({note, flags}) {
  if (flags.includes("conflict")) return "Conflicting guidance · verify before relying on this";
  if (flags.includes("research prompt")) return "Check with the authority · rule unconfirmed";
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
  return `<li data-source="${source}" data-evidence="${escape(note.id)}">
    ${link} · ${date}<br>${escape(note.title || note.category)} ·
    ${escape(note.type || note.status?.replaceAll("_", " "))} ·
    ${note.phase === "before_go" ? "Before travel" : "During the visit"}</li>`;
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
   ["AS","stage-20261202b-as-before_go-entry_documents","https://legalaffairs.as.gov/usvisa30day","2026-12-02","conditional",100,"If using the territorial 30-day U.S. visa/waiver permit route, obtain approval before traveling."],
   ["AS","stage-20261202b-as-before_go-arrival_forms","https://legalaffairs.as.gov/usvisa30day","2026-12-02","conditional",90,"For that permit route, prepare a round-trip ticket within 30 days and accommodation or host details."],
   ["HR","level2-20261205-registration-hr-registration","https://gov.hr/?id=1433&lang=en&url=print","2026-12-05","advice",80,"Have identification ready and confirm your lodging provider handles registration within 24 hours."],
   ["JP","stage-20261202-round4-jp-before_go-entry_documents","https://www.mofa.go.jp/j_info/visit/visa/visaonline.html","2026-12-02","conditional",100,"If traveling on a Japan eVISA, be ready to display the live visa issuance notice at check-in; a screenshot or printout is insufficient."],
   ["JP","medc-jp-controlled-inbound-JP","https://www.ncd.mhlw.go.jp/en/application2.html","2026-11-22","conditional",95,"If carrying regulated medicine, check its ingredients and obtain any required permission before departure."]
 ];
 export function priorityActions(row, buckets, today = new Date().toISOString().slice(0,10)) {
   const actions = [];
   for (const [destination,id,url,checked,kind,rank,text] of reviewedActions) {
     if (row.code !== destination) continue;
     for (const {topic,items} of buckets) for (const item of items) {
       const match = item.evidence.find(e => e.note.id === id && e.note.url === url && e.note.checked === checked);
       if (!match || item.evidence.some(e => e.flags.length)) continue;
       const age = (Date.parse(today) - Date.parse("2026-12-15")) / 86400000;
       const current = Number.isFinite(age) && age >= 0 && age <= 90;
       actions.push({id,code:topic.code,kind:current ? kind : "recheck",rank,text,url});
     }
   }
   actions.sort((a,b) => b.rank-a.rank || a.id.localeCompare(b.id));
   return [...actions.filter(a => a.kind === "critical"), ...actions.filter(a => a.kind !== "critical").slice(0,3)];
 }
 function renderPriority(row,buckets) {
   const actions = priorityActions(row,buckets);
   if (!actions.length) return "";
   const labels = {critical:"Critical",mandatory:"Required",conditional:"If applicable",advice:"Preparation advice",recheck:"Recheck current rule"};
   return '<section aria-label="Priority travel checks"><h3>Priority travel checks</h3><p>Selected checks only; review all guidance for your circumstances.</p>' +
     actions.map(a => '<article class="finding"><strong>' + labels[a.kind] + '</strong><p>' + escape(a.text) + '</p><button type="button" data-related="' + escape(a.code) + '">Details and evidence</button></article>').join("") + '</section>';
 }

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
  const output = sections.map((section, i) => {
    const entries = stageGroups[i].filter(Boolean);
    for (const topic of topics.filter(t => t.section === section)) {
      const items = byCode.get(topic.code) || [];
      const related = [...(references.get(topic.code) || [])];
      if (!items.length && !related.length) continue;
      const links = related.map(t =>
        `<button type="button" data-related="${t.code}">See ${escape(t.name)}</button>`).join("");
      entries.push(`<details class="topic" id="topic-${topic.code}">
        <summary>${escape(topic.name)}</summary>${items.map(statement).join("")}${links}</details>`);
    }
    if (!entries.length) return "";
    return `<details class="guide-section"><summary>${escape(section)}<span>${entries.length}</span></summary>
      ${entries.join("")}</details>`;
  }).join("");
  const open = row.research.openChecks;
  return `<div class="guide">${renderPriority(row,buckets)}${output}
    <details class="coverage"><summary>Coverage and limitations</summary>
    <p>Check nationality, route and exceptions. UK entry advice may apply specifically to British citizens.
    Preliminary checks do not establish a rule. Missing guidance does not mean travel is unrestricted.</p>
    ${open ? `<p>${escape(open)} research checks have no recorded finding.</p>` : ""}</details></div>`;
}
