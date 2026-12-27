// Lightweight DOM contract tests, not rendered-browser tests.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const root = path.resolve(__dirname,"..");
const report=JSON.parse(fs.readFileSync(path.join(root,"reports/research_comparison_2026-12-27.json"),"utf8"));
const read=p=>fs.readFileSync(path.join(root,p),"utf8");
class Element {
  constructor(){this.children=[];this.style={};this.events={};this.value="";this.textContent="";}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  setCustomValidity(message){this.validityMessage=message;}
  reportValidity(){}
  addEventListener(event,callback){this.events[event]=callback;}
}
async function check(html,script,embedded) {
  const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(new Set(ids).size,ids.length);
  const elements=Object.fromEntries(ids.map(id=>[id,new Element()]));
  elements.confidence.value="0.99";elements.capital.value="100000";
  let fetchCalls=0;
  if(embedded) elements["embedded-risk-report"].textContent=embedded;
  const context={document:{getElementById:id=>elements[id],createElement:()=>new Element()},
    fetch:async()=>{fetchCalls++;if(embedded)throw new Error("Offline mode must not fetch");return {ok:true,json:async()=>report};},Intl,console};
  vm.runInNewContext(script,context);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(fetchCalls,embedded?0:1);
  assert.equal(elements.results.hidden,false);
  assert.match(elements["metric-var"].textContent,/3,023\.34/);
  assert.equal(elements.backtest.children.length,4);
  elements.confidence.value="0.95";elements.confidence.events.change();
  assert.match(elements["metric-var"].textContent,/1,588\.79/);
  elements.capital.value="200000";elements.capital.events.change();
  assert.match(elements["metric-var"].textContent,/3,177\.59/);
  elements.capital.value="-1";elements.capital.events.change();
  assert.ok(elements.capital.validityMessage);
  console.log(embedded?"Offline demo DOM contract passed (zero fetch calls).":"Source terminal DOM contract passed.");
}
async function main(){
  await check(read("ui/index.html"),read("ui/terminal.js"),null);
  const demo=read("demo/ATHEX_Risk_Analytics.html");
  const data=demo.match(/<script type="application\/json" id="embedded-risk-report">([\s\S]*?)<\/script>/)[1];
  const script=demo.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
  assert.deepEqual(JSON.parse(data),report);
  await check(demo,script,data);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
