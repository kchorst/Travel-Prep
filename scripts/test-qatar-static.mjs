/* Bounded S21K Qatar-specific static gate. The full app and installed-cache gates are separate.
   Usage: node test-qatar-static.mjs oldtp newtp oldvb newvb [VB exact data source directory]
   old/new paths are full repository directories. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import vm from 'node:vm';

const [ot,nt,ov,nv,sourceDir]=process.argv.slice(2).map(p=>path.resolve(p));
const read=(d,f)=>fs.readFileSync(path.join(d,f),'utf8');
const imp=(d,f)=>import(pathToFileURL(path.join(d,f)).href);
const entryId='medicine-review-qa-clearance-control-QA';
const refillId='s2-20261127-c58-qa-during_visit-medicine_possession';
const guide='https://fli.moph.gov.qa/GuideEn.pdf';
const portal='https://fli.moph.gov.qa/?lang=en';
const manual='https://fli.moph.gov.qa/UserGuideEn.pdf';
const history='data-qatar-medicine-historical';
const currentMarker='data-qatar-medicine-current';
const get=(s,re)=>[...s.matchAll(re)].map(m=>m[1]);
const currentReg=/data-qatar-medicine-current="([^"]+)"/g;
const clean=s=>s.replace(/<div data-qatar-medicine-current="[^"]+">[\s\S]*?<\/div>/g,'')
  .replace(/<p data-qatar-medicine-historical="statement">[\s\S]*?<\/p>/g,'')
  .replace(/<span data-qatar-medicine-historical="evidence">[\s\S]*?<\/span><br>/g,'');
const assertEntry=s=>{
  for(const word of ['10 days for permitted narcotic medicines','60 days for permitted psychotropic medicines',
    'Do not assume a general 30-day','cannot be cleared','Law No. 9 of 1987',
    'prior approval','five working days','declare the medicines','both documents',
    'Arabic or English','six months','Ministry of Foreign Affairs attestation','personal-use undertaking',
    guide,portal,manual,'2026-12-28'])assert(s.includes(word),word);
};
const assertRefill=s=>{
  for(const word of ['licensed local doctor','medical file','local pharmacies if available','Injectable medicines',
    'do not assume a refill will be available',guide,'2026-12-28'])assert(s.includes(word),word);
};

for(const file of ['first-scan-alerts.js','travel-restrictions.js','travel-restrictions-update.js']) {
  assert.equal(read(nt,file),read(ot,file),file+' original registry changed');
  await imp(ot,file);
}
const old=await imp(ot,'guidance-view.mjs'),now=await imp(nt,'guidance-view.mjs');
const {buildDestinationIndex}=await imp(ot,'destination-index.mjs');
const profile=JSON.parse(read(ot,'data/index.json')).destinations;
const index=buildDestinationIndex(profile,globalThis.firstScanTravelAlerts,globalThis.travelRestrictions);
const qa=index.destinations.filter(r=>r.code==='QA');
assert.equal(qa.length,1);
for(const row of [...index.destinations,{...index.globalAviation,code:'GLOBAL-AVIATION'}]){
  const before=old.renderGuidance(row,{},row.code==='GLOBAL-AVIATION');
  const after=now.renderGuidance(row,{},row.code==='GLOBAL-AVIATION');
  assert.equal(clean(after),before,row.code+' old source output changed');
  if(row.code!=='QA')assert.equal(after,before,row.code+' unauthorized impact');
  else{
    assert.deepEqual(get(after,currentReg).sort(),['entry','refill']);
    for(const [kind,id,check] of [['entry',entryId,assertEntry],['refill',refillId,assertRefill]]){
      const articles=[...after.matchAll(/<article[\s\S]*?<\/article>/g)].map(x=>x[0]);
      const cards=articles.filter(x=>x.includes(currentMarker+'="'+kind+'"'));
      assert.equal(cards.length,1,kind);
      const card=cards[0];
      assert(card.includes('data-evidence="'+id+'"'),id);
      assert(card.includes(history+'="statement"'));
      assert(card.includes(history+'="evidence"'));
      assert(card.indexOf(currentMarker)<card.indexOf(history));
      assert(card.includes('www.moph.gov.qa/_layouts/15/download.aspx'));
      check(card);
    }
  }
}
console.log('PASS TP exact Qatar evidence adjacency and historical labels, '+index.destinations.length+' destinations plus global unchanged after removing correction; all other rows byte-identical.');

const site=sourceDir?path.join(sourceDir,'site'):path.join(ov,'site');
for(const file of ['first-scan-alerts.js','travel-restrictions.js','travel-restrictions-update.js']){
  assert.equal(read(path.join(nv,'site'),file),read(path.join(ov,'site'),file),file+' original registry changed');
}
const base=read(site,'travel-restrictions.js').replace('export const travelRestrictions','const travelRestrictions');
const update=read(site,'travel-restrictions-update.js').replace(/^import[^\n]+\n/,'').replace('export { travelRestrictions };','');
const restrictions=vm.runInNewContext(base+'\n'+update+'\ntravelRestrictions;');
const scan=JSON.parse(read(ov,'site/first-scan-alerts.js').replace(/^export const firstScanEntryAlerts = /,'').trim().replace(/;\s*$/,''));
const el=(tag,props={},...contents)=>({tag,props,children:contents.flat(Infinity).filter(x=>x!==null&&x!==undefined&&x!==false)});
const make=d=>{
 const s=read(d,'site/app.js');
 const start=s.indexOf('\nconst aviation2027Text'),end=s.indexOf('\nfunction destinationDetails');
 const reportStart=s.indexOf('\nfunction reportText'),reportEnd=s.indexOf('\nasync function copyOrShare');
 assert(start>0&&end>start&&reportStart>0&&reportEnd>reportStart);
 const context={travelRestrictions:restrictions,firstScanEntryAlerts:scan,el,
   muted:text=>el('p',{class:'muted'},text),link:(text,url)=>el('a',{href:url,target:'_blank',rel:'noopener noreferrer'},text),
   places:{QA:'Qatar',US:'United States'},travelPrep:'https://example.org/travelprep',disclaimerText:'Disclaimer',
   statuses:()=>'',touristEntryTerms:()=>({}),healthNotices:()=>[],touristDetails:()=>[],auditDateLabel:()=>''};
 return vm.runInNewContext(s.slice(start,end)+s.slice(reportStart,reportEnd)+'\n({borderPreparation,preliminaryEntryNotes,reportText});',context);
};
const ob=make(ov),nb=make(nv);
function walk(t,pred,res=[]){if(t&&typeof t==='object'){if(pred(t))res.push(t);for(const v of t.children??[])walk(v,pred,res);}return res;}
function strip(t){
 if(!t||typeof t!=='object')return t;
 if(t.props?.[currentMarker]) return null;
 if(t.children.length&&t.children.every(x=>x?.props?.[currentMarker])) return null;
 return {...t,children:t.children.map(strip).filter(x=>x!==null)};
}
const codes=new Set([...index.destinations.map(r=>r.code),...Object.keys(restrictions),...Object.keys(scan.destinations)]);
const reportRow={passenger:{name:'Test',passport:'US'},flags:[]};
for(const c of codes){
 const oldBorder=ob.borderPreparation(c),newBorder=nb.borderPreparation(c);
 const panels=walk(newBorder,x=>x.props?.[currentMarker]);
 assert.equal(JSON.stringify(strip(newBorder)),JSON.stringify(oldBorder),c+' old border notes changed');
 assert.equal(JSON.stringify(nb.preliminaryEntryNotes(c)),JSON.stringify(ob.preliminaryEntryNotes(c)),c+' old scan notes changed');
 const previousReport=ob.reportText(c,{rows:[reportRow]},'2026-12-28');
 const newReport=nb.reportText(c,{rows:[reportRow]},'2026-12-28');
 if(c!=='QA'){
  assert.equal(panels.length,0,c);
  assert.equal(JSON.stringify(newBorder),JSON.stringify(oldBorder),c+' unauthorized border change');
  assert.equal(newReport,previousReport,c+' unauthorized report change');
 }else{
  assert.deepEqual(panels.map(x=>x.props[currentMarker]),['entry','refill']);
  assertEntry(JSON.stringify(panels[0]));
  assertRefill(JSON.stringify(panels[1]));
  assertEntry(newReport);assertRefill(newReport);
  assert.equal(newReport.split('\nVisaBrowser:')[1],previousReport.split('\nVisaBrowser:')[1]);
  const start=newReport.indexOf('\nQatar controlled medicines — current MOPH guidance');
  const ending='MOPH sources checked 2026-12-28';
  const end=newReport.lastIndexOf(ending)+ending.length;
  assert(start>0&&end>start);
  assert.equal(newReport.slice(0,start)+newReport.slice(end),previousReport,'Qatar report prior content changed');
 }
}
console.log('PASS VB actual isolated border and report functions; '+codes.size+' destination rows tested, Qatar-only view/report correction and exact old content preserved.');
