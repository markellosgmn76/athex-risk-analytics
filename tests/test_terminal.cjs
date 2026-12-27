// Lightweight DOM contract test, not a rendered-browser test.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const root = path.resolve(__dirname,"..");
const html = fs.readFileSync(path.join(root,"ui/index.html"),"utf8");
const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(new Set(ids).size,ids.length);
class Element {
  constructor(){this.children=[];this.style={};this.events={};this.value="";this.textContent="";}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  setCustomValidity(message){this.validityMessage=message;}
  reportValidity(){}
  addEventListener(event,callback){this.events[event]=callback;}
}
const elements=Object.fromEntries(ids.map(id=>[id,new Element()]));
elements.confidence.value="0.99";elements.capital.value="100000";
const report=JSON.parse(fs.readFileSync(path.join(root,"reports/research_comparison_2026-12-27.json"),"utf8"));
const context={document:{getElementById:id=>elements[id],createElement:()=>new Element()},
  fetch:async()=>({ok:true,json:async()=>report}),Intl,console};
vm.runInNewContext(fs.readFileSync(path.join(root,"ui/terminal.js"),"utf8"),context);
setImmediate(()=>{
  assert.equal(elements.results.hidden,false);
  assert.match(elements["metric-var"].textContent,/3,023\.34/);
  assert.equal(elements.backtest.children.length,4);
  elements.confidence.value="0.95";elements.confidence.events.change();
  assert.match(elements["metric-var"].textContent,/1,588\.79/);
  elements.capital.value="200000";elements.capital.events.change();
  assert.match(elements["metric-var"].textContent,/3,177\.59/);
  elements.capital.value="-1";elements.capital.events.change();
  assert.ok(elements.capital.validityMessage);
  console.log("Terminal DOM contract passed.");
});
