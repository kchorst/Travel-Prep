/* S21J bounded local harness; exercises TP's real renderer and isolates VB view functions.
   Does not substitute for the full page, installed-cache, or paired CI gates.
   Usage: node test-aviation-static.mjs oldtp newtp oldvb newvb
   When exact VB source files are supplied separately, pass their parent as argument 5. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import vm from 'node:vm';
const [ot,nt,ov,nv,sourceDir]=process.argv.slice(2).map(x=>path.resolve(x));
const read=(d,f)=>fs.readFileSync(path.join(d,f),'utf8');
const imp=(d,f)=>import(pathToFileURL(path.join(d,f)).href);
const marker='data-aviation-qualifier',global='data-aviation-2027',exclude=['stage-20261202-il-before_go-power_bank_air','s19-prioritized-0172'];
const ids=s=>JSON.parse(/const aviationQualifierIds = new Set\((\[[^\n]+\])\);/.exec(s)[1]);
const tset=ids(read(nt,'guidance-view.mjs')),vset=ids(read(nv,'site/app.js'));
exclude.forEach(id=>{assert(!tset.includes(id));assert(!vset.includes(id))});
const evidenceReg=/data-evidence="([^"]+)"/g,qualifierReg=/data-aviation-qualifier="([^"]+)"/g;
const get=(html,re)=>[...html.matchAll(re)].map(m=>m[1]);
const cleanse=html=>html.replace(/<div data-aviation-qualifier="[^"]+">[\s\S]*?<\/div>/g,'').replace(/<article class="finding" data-aviation-2027="global">[\s\S]*?<\/article>/g,'').replace(/\s+</g,'<').trim();
const dateRules=s=>{assert.match(s,/1 January 2027/);assert.match(s,/IATA/);assert.match(s,/above 100 Wh/);assert.match(s,/two power banks/);assert.match(s,/cabin baggage/);assert.match(s,/Other spare batteries follow separate rules/);assert.match(s,/not a blanket change to national law/);assert.match(s,/iata.org.*dgr-68/);};
const before=await imp(ot,'guidance-view.mjs'),after=await imp(nt,'guidance-view.mjs');
await imp(ot,'first-scan-alerts.js');await imp(ot,'travel-restrictions.js');await imp(ot,'travel-restrictions-update.js');
const {buildDestinationIndex}=await imp(ot,'destination-index.mjs');
const profile=JSON.parse(read(ot,'data/index.json')).destinations;
const index=buildDestinationIndex(profile,globalThis.firstScanTravelAlerts,globalThis.travelRestrictions);
let tCount=0; const renderedTP=new Set(), renderedVB=new Set();
const checkTP=(row,isGlobal=false)=>{
 const old=before.renderGuidance(row,{},isGlobal);const actual=after.renderGuidance(row,{},isGlobal);
 assert.equal(cleanse(actual),cleanse(old),row.code+' old source output changed');
 const got=get(actual,qualifierReg),expected=get(old,evidenceReg).filter(id=>tset.includes(id));
 assert.deepEqual([...new Set(got)].sort(),[...new Set(expected)].sort(),row.code);
 for(const article of actual.matchAll(/<article[\s\S]*?<\/article>/g)){
  const card=article[0], expected=[...new Set(get(card,evidenceReg).filter(id=>tset.includes(id)))].sort();
  assert.deepEqual(get(card,qualifierReg).sort(),expected,row.code+' qualifier adjacency');
 }
 for(const id of got)renderedTP.add(id);
 tCount+=got.length;
 if(isGlobal){assert.equal((actual.match(/data-aviation-2027="global"/g)||[]).length,1);dateRules(actual);}
 else assert.equal((actual.match(/data-aviation-2027="global"/g)||[]).length,0);
};
for(const row of index.destinations)checkTP(row);
checkTP({...index.globalAviation,code:'GLOBAL-AVIATION'},true);
assert(tCount>=20,tCount);
console.log('PASS TP real view functions, exact preservation of prior markup/source records across',index.destinations.length,'rows; qualified render items',tCount);
const site=sourceDir?path.join(sourceDir,'site'):path.join(ov,'site');
const base=read(site,'travel-restrictions.js').replace('export const travelRestrictions','const travelRestrictions');
const update=read(site,'travel-restrictions-update.js').replace(/^import[^\n]+\n/,'').replace('export { travelRestrictions };','');
const current=vm.runInNewContext(base+'\n'+update+'\ntravelRestrictions;');
const scan=JSON.parse(read(ov,'site/first-scan-alerts.js').replace(/^export const firstScanEntryAlerts = /,'').trim().replace(/;\s*$/,''));
const el=(tag,props={},...contents)=>({tag,props,children:contents.flat(Infinity).filter(x=>x!==null&&x!==undefined&&x!==false)});
const make=(d,newVersion)=>{
 const s=read(d,'site/app.js'),start=newVersion?s.indexOf('\nconst aviation2027Text'):s.indexOf('\nfunction borderPreparation'),end=s.indexOf('\nfunction destinationDetails');
 assert(start>0&&end>start);
 const context={travelRestrictions:current,firstScanEntryAlerts:scan,el,muted:text=>el('p',{class:'muted'},text),link:(text,url)=>el('a',{href:url,target:'_blank',rel:'noopener noreferrer'},text)};
 return vm.runInNewContext(s.slice(start,end)+'\n({borderPreparation,preliminaryEntryNotes});',context);
};
const old=make(ov,false),newv=make(nv,true);
function walk(tree,pred,output=[]){if(tree&&typeof tree==='object'){if(pred(tree))output.push(tree);for(const v of tree.children??[])walk(v,pred,output);}return output;}
function strip(tree){if(!tree||typeof tree!=='object')return tree;if(tree.props?.[global]||tree.props?.[marker])return null;return {...tree,children:tree.children.map(strip).filter(x=>x!==null)};}
const codes=new Set([...Object.keys(current),...Object.keys(scan.destinations)]);
let vCount=0;
for(const c of codes){
 const oldBorder=old.borderPreparation(c),newBorder=newv.borderPreparation(c);
 const gl=walk(newBorder,x=>x.props?.[global]);assert.equal(gl.length,1,c);
 dateRules(JSON.stringify(gl[0]));
 if(oldBorder)assert.equal(JSON.stringify(strip(newBorder)),JSON.stringify(oldBorder),c+' old border notes changed');
 const op=old.preliminaryEntryNotes(c),np=newv.preliminaryEntryNotes(c);
 assert.equal(JSON.stringify(strip(np)),JSON.stringify(op),c+' old first-scan notes changed');
 for(const [arr,tree] of [[current[c]??[],newBorder],[scan.notes[c]??[],np]]){
  const got=walk(tree,x=>x.props?.[marker]).map(x=>x.props[marker]).sort();
  assert.equal(JSON.stringify(got),JSON.stringify(arr.filter(x=>vset.includes(x.id)).map(x=>x.id).sort()),c);
  for(const id of got)renderedVB.add(id);
  vCount+=got.length;
 }
}
assert(vCount>=5,vCount);
console.log('PASS VB isolated actual view functions, exact preservation of prior card content for',codes.size,'destination rows; qualified render items',vCount);

const inventory=path.resolve(path.dirname(new URL(import.meta.url).pathname),'inventory.json');
if(fs.existsSync(inventory)) {
 const exact=JSON.parse(fs.readFileSync(inventory,'utf8'));
 for(const [code,seen] of [['TP',renderedTP],['VB',renderedVB]]) {
   assert.deepEqual([...seen].sort(),exact.by_app[code].ids,code+' exact affected inventory mismatch');
   for(const row of exact.protected.filter(x=>x.app===code))assert(!seen.has(row.record.id),row.record.id);
 }
 console.log('PASS exact reviewed inventory ID coverage, qualifiers adjacent to all original evidence cards, protected source IDs untouched');
}
