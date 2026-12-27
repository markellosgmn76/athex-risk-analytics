"""Run a reproducible research experiment; export aggregate-only results."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from athex_risk.research_panel import load_research_panel, save_local_database
from athex_risk.risk_models import (historical, normal_risk, rolling_forecasts, backtest,
                                    fit_garch, garch_forecasts, min_variance_weights, portfolio_stats)

CAPITAL = 100_000.0  # hypothetical nominal portfolio, not client money
SEED = 42
SIMULATIONS = 200_000
WINDOW = 250


def native_values(executable, command):
    completed = subprocess.run([str(Path(executable).resolve())], input=command,
                               text=True, capture_output=True, check=True, timeout=30)
    values = [float(x) for x in completed.stdout.split()]
    if not values or not np.isfinite(values).all():
        raise ValueError("Invalid native output")
    return values


def run(root, coverage, cpp=None, ocaml=None):
    rows, frames, panel, quality = load_research_panel(root, coverage)
    save_local_database(root/"data/research.sqlite", root/"sql/research.sql", rows, frames, panel)
    x = panel.to_numpy()
    train_size = int(len(x)*.7)
    if train_size < WINDOW or len(x)-train_size < 100:
        raise ValueError("Insufficient train/test observations")
    weights = np.full(x.shape[1],1/x.shape[1])
    portfolio = x @ weights
    optimized = min_variance_weights(x[:train_size])
    fitted = fit_garch(portfolio[:train_size])
    recent = portfolio[-WINDOW:]
    # Compare convergence of normal-law simulation against its analytic counterpart.
    scenarios = {"Uniform -10%": [-.10]*x.shape[1],
                 "Bank-led shock": [-.20 if a=="nbg" else -.05 for a in panel.columns],
                 "Energy-led shock": [-.20 if a in ("ppc","motor_oil","helleniq") else -.03 for a in panel.columns]}
    stress = []
    for name, shocks in scenarios.items():
        reference = float(CAPITAL * weights @ shocks)
        result = native_values(cpp, "stress "+str(len(weights))+" "+
                               " ".join(map(str,CAPITAL*weights))+" "+" ".join(map(str,shocks))) if cpp else None
        if result is not None and (len(result)!=1 or not np.isclose(reference,result[0],rtol=1e-12,atol=1e-8)):
            raise ValueError("C++ stress result differs")
        stress.append({"scenario":name,"shocks":dict(zip(panel.columns,shocks)),
                       "python_pnl_eur":reference,"cpp_pnl_eur":result[0] if result else None})
    union = sorted(set().union(*(set(f.index) for f in frames.values())))
    positions = {date:i for i,date in enumerate(union)}
    adjacency = np.diff([positions[d] for d in panel.index[train_size:]]) == 1
    comparison = []
    for conf in (.95,.99):
        hist = historical(-recent,conf)
        normal = normal_risk(recent.mean(),recent.std(ddof=1),conf)
        hv,pv = rolling_forecasts(portfolio,train_size,conf,WINDOW)
        gv,garch_next = garch_forecasts(portfolio,train_size,fitted,conf)
        native = native_values(cpp,f"normal_mc {recent.mean()} {recent.std(ddof=1)} {conf} {SIMULATIONS} {SEED}\n") if cpp else None
        if native is not None and (len(native)!=2 or native[1] < native[0]):
            raise ValueError("Unexpected Monte Carlo output")
        ocaml_values = native_values(ocaml,f"{conf}\n{len(recent)}\n"+
                                      "\n".join(map(str,-recent))+"\n") if ocaml else None
        if ocaml_values is not None and (len(ocaml_values)!=2 or not np.allclose(hist,ocaml_values,rtol=1e-10,atol=1e-12)):
            raise ValueError("OCaml historical result differs")
        models = []
        for name,(var,es),forecasts in [("Historical",hist,hv),("Parametric normal",normal,pv),
                                         ("Gaussian GARCH(1,1)",garch_next,gv)]:
            bt = backtest(-portfolio[train_size:],forecasts,conf)
            bt["gap_aware"] = backtest(-portfolio[train_size:],forecasts,conf,adjacency)
            models.append({"model":name,"var":var,"es":es,"var_eur":var*CAPITAL,"es_eur":es*CAPITAL,
                           "backtest":bt})
        if native:
            models.append({"model":"C++ normal Monte Carlo","var":native[0],"es":native[1],
                           "var_eur":native[0]*CAPITAL,"es_eur":native[1]*CAPITAL,"backtest":None,
                           "difference_vs_analytic_var_eur":(native[0]-normal[0])*CAPITAL,
                           "difference_vs_analytic_es_eur":(native[1]-normal[1])*CAPITAL})
        comparison.append({"confidence":conf,"models":models,
                           "ocaml_historical":ocaml_values})
    return {"schema_version":1,
            "generated_at_utc":datetime.now(timezone.utc).isoformat(),
            "status":"research_only_unverified_exchange_calendar_and_adjustments",
            "source_coverage":coverage.name,"source_sha256":{r["asset_id"]:r["snapshot_sha256"] for r in rows},
            "source":"Yahoo Finance adjusted-close snapshots; aggregate research estimates",
            "universe":[{"id":r["asset_id"],"symbol":r["provider_symbol"],"name":r["name"]} for r in rows],
            "requested_start":"2016-01-01","quality":quality,
            "capital_eur":CAPITAL,"window_observations":WINDOW,"train_observations":train_size,
            "test_observations":len(x)-train_size,"train_end":panel.index[train_size-1].date().isoformat(),
            "test_start":panel.index[train_size].date().isoformat(),
            "assumptions":["Fixed daily-rebalanced equal-weight hypothetical portfolio; no costs or leverage.",
                           "Nine selected current equities; survivorship and selection bias.",
                           "Provider adjusted prices and exchange calendar not independently verified.",
                           "Positive volume and aligned consecutive provider dates; removed pairs not imputed.",
                           "One retained observation ahead, a proxy for a trading day; gaps complicate GARCH and backtests.",
                           "Backtest standard UC/IND/CC uses retained observations; gap-aware IND excludes discontinuities and CC is unavailable when gaps exist.",
                           "GARCH fitted on first 70%, fixed parameters updated recursively on realized returns.",
                           "Annualization uses 252 as a convention, not verified session count.",
                           "No raw prices, individual returns or forecast series are published."],
            "garch":{"parameters":fitted,"persistence":fitted["alpha"]+fitted["beta"]},
            "simulation":{"native_cpp":bool(cpp),"seed":SEED,"draws":SIMULATIONS,
                          "scope":"univariate normal portfolio loss, not multivariate path simulation",
                          "native_ocaml":bool(ocaml)},
            "comparisons":comparison,"stress":stress,
            "portfolios":{"equal_weights":dict(zip(panel.columns,weights)),
                          "minimum_variance_weights":dict(zip(panel.columns,optimized)),
                          "equal_weight_test":portfolio_stats(portfolio[train_size:]),
                          "minimum_variance_test":portfolio_stats(x[train_size:]@optimized)}}


def markdown(r):
    q=r["quality"]
    out=["# Research risk comparison — exploratory, not production validated","",
         f"Generated {r['generated_at_utc']}; source: {r['source']}.",
         "No raw price observations or return series are published.",
         f"Panel: {len(r['universe'])} equities, {q['eligible_return_rows']:,} aligned return observations, "
         f"{q['first_return_date']} to {q['last_return_date']}. Train/test: {r['train_observations']}/{r['test_observations']}.",
         f"Excluded candidate pairs: {q['excluded_candidate_pairs']}; large retained single-asset moves (>25% absolute): {q['large_asset_moves_abs_gt_25pct']}.",
         f"Hypothetical portfolio: EUR {r['capital_eur']:,.0f}; latest {r['window_observations']} observed returns for historical and normal methods.",
         "", "## Next-observation risk", "",
         "| Confidence | Method | VaR (EUR) | ES (EUR) | Test exceptions | Kupiec p | Christoffersen IND p | CC p |",
         "|---|---|---:|---:|---:|---:|---:|---:|"]
    def fmt(x):
        return "—" if x is None else f"{x:.4f}"
    for level in r["comparisons"]:
        for m in level["models"]:
            b=m["backtest"]
            out.append(f"| {level['confidence']:.0%} | {m['model']} | {m['var_eur']:,.2f} | {m['es_eur']:,.2f} | "
                       + (f"{b['exceptions']}/{b['forecasts']} | {fmt(b['kupiec_p'])} | {fmt(b['christoffersen_ind_p'])} | {fmt(b['christoffersen_cc_p'])} |" if b else "— | — | — | — |"))
    out += ["","Monte Carlo is a numerical approximation to the same normal law, not independent evidence. Standard backtests are on retained observation sequences; gap-aware results are in JSON.",
            "","## Deterministic stress scenarios","", "| Scenario | Python P&L (EUR) | C++ P&L (EUR) |","|---|---:|---:|"]
    for s in r["stress"]:
        native="—" if s["cpp_pnl_eur"] is None else f"{s['cpp_pnl_eur']:,.2f}"
        out.append(f"| {s['scenario']} | {s['python_pnl_eur']:,.2f} | {native} |")
    p=r["portfolios"]
    out += ["","## Out-of-sample portfolio comparison","",
            "| Portfolio | Annualized arithmetic return | Annualized volatility |","|---|---:|---:|"]
    for name,key in [("Equal weight","equal_weight_test"),("Train-only minimum variance","minimum_variance_test")]:
        s=p[key]; out.append(f"| {name} | {s['annualized_arithmetic_return']:.2%} | {s['annualized_volatility']:.2%} |")
    out += ["",f"Native OCaml actual-data parity executed: {r['simulation']['native_ocaml']}. Native C++ execution: {r['simulation']['native_cpp']}.",
            "","## Assumptions and limitations",""]+["- "+v for v in r["assumptions"]]
    return "\n".join(out)+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--cpp",type=Path)
    parser.add_argument("--ocaml",type=Path)
    args=parser.parse_args()
    result=run(Path.cwd(),args.coverage,args.cpp,args.ocaml)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    args.output.with_suffix(".md").write_text(markdown(result),encoding="utf-8")
    print(markdown(result))


if __name__=="__main__":
    main()
