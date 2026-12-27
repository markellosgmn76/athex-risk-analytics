"use strict";
const $ = id => document.getElementById(id);
const money = x => new Intl.NumberFormat("en-IE",{style:"currency",currency:"EUR",maximumFractionDigits:2}).format(x);
const pct = x => (100*x).toFixed(2)+"%";
const integer = x => Number(x).toLocaleString("en-GB");
const pvalue = x => x == null ? "—" : x < .0001 ? "<0.0001" : x.toFixed(4);
const make = (tag,text,cls) => {const e=document.createElement(tag); if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;};
function tableRow(target,values,classes=[]) {
  const row=make("tr");
  values.forEach((v,i)=>row.append(make("td",v,classes[i])));
  target.append(row);
}
function replace(id,children=[]) { $(id).replaceChildren(...children); }
function track(ratio,cls) {
  const t=make("div",null,"track"),f=make("div",null,"fill "+cls);
  f.style.width=(100*Math.max(0,Math.min(1,ratio)))+"%";t.append(f);return t;
}
let report;
function render() {
  const capital=Number($("capital").value);
  if (!Number.isFinite(capital)||capital<1||capital>1e9) {
    $("capital").setCustomValidity("Enter a nominal between 1 and 1,000,000,000 EUR.");
    $("capital").reportValidity();return;
  }
  $("capital").setCustomValidity("");
  const level=report.comparisons.find(x=>x.confidence===Number($("confidence").value));
  const models=level.models,hist=models[0],scale=capital/report.capital_eur;
  $("subtitle").textContent=report.quality.first_return_date+" — "+report.quality.last_return_date+" · "+report.window_observations+"-observation risk window";
  $("metric-var").textContent=money(hist.var_eur*scale);
  $("metric-es").textContent=money(hist.es_eur*scale);
  $("metric-test").textContent=integer(report.test_observations);
  $("metric-test-date").textContent="Holdout from "+report.test_start;
  $("metric-universe").textContent=report.universe.length+" equities";
  $("metric-panel").textContent=integer(report.quality.eligible_return_rows)+" aligned returns";
  $("confidence-label").textContent=pct(level.confidence)+" CONFIDENCE";
  const max=Math.max(0,...models.flatMap(m=>[m.var,m.es]))||1;
  replace("bars",models.map(m=>{
    const g=make("div",null,"bar-group");g.append(make("header",m.model));
    for (const [k,cls] of [["var","var"],["es","es"]]) {
      const row=make("div",null,"bar-line");
      row.append(track(m[k]/max,cls),make("span",money(m[k]*capital),"bar-value"));g.append(row);
    }
    return g;
  }));
  replace("quality",[
    [report.quality.provider_union_dates,"Provider dates"],[report.quality.excluded_candidate_pairs,"Excluded return pairs"],
    [report.quality.large_asset_moves_abs_gt_25pct,"Retained >25% asset moves"],[report.train_observations,"Training returns"]
  ].map(([v,label])=>{const box=make("div",null,"quality-item");box.append(make("b",integer(v)),make("span",label));return box;}));
  replace("universe",report.universe.map(a=>{const el=make("span",a.symbol,"ticker");el.title=a.name;return el;}));
  replace("backtest");
  models.forEach(m=>{
    const b=m.backtest;
    if(!b){tableRow($("backtest"),[m.model,"—","—","—","—","—","—","Not tested"]);return;}
    const reject=[b.kupiec_p,b.christoffersen_ind_p,b.christoffersen_cc_p].some(p=>p!=null&&p<.05);
    const complete=[b.kupiec_p,b.christoffersen_ind_p,b.christoffersen_cc_p].every(p=>p!=null);
    const label=reject?"Rejection flagged":complete?"Not rejected":"Incomplete";
    tableRow($("backtest"),[m.model,b.exceptions+"/"+b.forecasts,b.expected_exceptions.toFixed(1),pct(b.exception_rate),pvalue(b.kupiec_p),pvalue(b.christoffersen_ind_p),pvalue(b.christoffersen_cc_p),label],
      ["","","","",b.kupiec_p<.05?"bad":"",b.christoffersen_ind_p!=null&&b.christoffersen_ind_p<.05?"bad":"",b.christoffersen_cc_p!=null&&b.christoffersen_cc_p<.05?"bad":"",reject?"bad":""]);
  });
  replace("stress");
  report.stress.forEach(s=>tableRow($("stress"),[s.scenario,money(s.python_pnl_eur*scale),s.cpp_pnl_eur==null?"—":money(s.cpp_pnl_eur*scale)],["","bad","bad"]));
  replace("portfolios");
  for(const [label,key] of [["Equal weight","equal_weight_test"],["Minimum variance","minimum_variance_test"]]){
    const s=report.portfolios[key];tableRow($("portfolios"),[label,pct(s.annualized_arithmetic_return),pct(s.annualized_volatility)]);
  }
  replace("weights",report.universe.map(a=>{
    const w=report.portfolios.minimum_variance_weights[a.id],row=make("div",null,"weight-item");
    row.append(make("span",a.symbol),track(w,"var"),make("span",pct(w)));return row;
  }));
  replace("engines",[
    ["Python / SQL","Ingestion, local SQLite, risk reference, GARCH and optimization."],
    ["C++20",report.simulation.native_cpp?"Native Monte Carlo and stress executed; no speed benchmark.":"Native execution not recorded."],
    ["OCaml",report.simulation.native_ocaml?"Actual-data historical parity executed.":"Historical VaR/ES implemented; actual-data parity not executed in this report."]
  ].map(([a,b])=>{const box=make("article");box.append(make("b",a),make("p",b));return box;}));
  replace("assumptions",report.assumptions.map(a=>make("li",a)));
}
async function load() {
  try {
    const embedded=$("embedded-risk-report");
    if(embedded) {
      // The generated standalone HTML embeds only the published aggregate report.
      report=JSON.parse(embedded.textContent);
    } else {
      const response=await fetch("../reports/research_comparison_2026-12-27.json");
      if(!response.ok)throw Error("HTTP "+response.status);
      report=await response.json();
    }
    if(report.schema_version!==1)throw Error("Unsupported report schema");
    render();$("error").hidden=true;$("results").hidden=false;
    $("confidence").disabled=false;$("capital").disabled=false;
    $("confidence").addEventListener("change",render);
    $("capital").addEventListener("change",render);
  } catch(e) {
    $("error").textContent="Could not load the aggregate report. Open a freshly downloaded standalone demo, or serve the repository locally. "+e.message;
  }
}
load();
