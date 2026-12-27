"""Generate two original SVG diagrams from the published architecture and results."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
report = json.loads((ROOT / "reports/research_comparison_2026-12-27.json").read_text())
ink, muted, teal, amber = "#e7edf5", "#a9b8cb", "#55b5b2", "#e5a56b"

def text(x, y, value, size=17, fill=ink, weight="400", anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="system-ui,Arial,sans-serif" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(value))}</text>'

def rect(x,y,w,h,fill,stroke="none",radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'

def save(path,w,h,title,items):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title>' + rect(0,0,w,h,"#101a25",radius=16)+"".join(items)+"</svg>\n"
    path.write_text(svg,encoding="utf-8")

# A left-to-right architecture diagram with explicit boundaries.
items=[text(30,40,"RESEARCH PIPELINE",14,teal,"700"),text(30,76,"From market data to interpretable risk",26,ink,"650")]
cards=[("01","Data","Yahoo Finance","BoG reference"),("02","Validation","Python · SQLite","Audited local data"),
       ("03","Risk engines","Python · OCaml · C++","VaR / ES · GARCH / MC"),("04","Reporting","HTML · Power BI pack","Aggregate output")]
for i,(num,title,detail,sub) in enumerate(cards):
    x=28+i*235
    items += [rect(x,116,210,125,"#1b2a39","#354a5b"),text(x+15,141,num,13,teal,"700"),
              text(x+15,168,title,21,ink,"650"),text(x+15,193,detail,13,muted),
              text(x+15,214,sub,12,muted)]
    if i<3:
        items.append(f'<path d="M {x+214} 178 h 17 m -6 -5 l 6 5 -6 5" fill="none" stroke="{teal}" stroke-width="2"/>')
items += [text(30,271,"Raw prices remain local. Published outputs are aggregate research estimates.",14,muted)]
save(OUT/"architecture.svg",1000,292,"ATHEX Risk Analytics research pipeline",items)

# Plot real aggregate model comparison with exact reported EUR amounts.
level=next(level for level in report["comparisons"] if level["confidence"]==.99)
models=level["models"]
items=[text(30,39,"OBSERVED RESEARCH OUTPUT  /  99% CONFIDENCE",14,teal,"700"),
       text(30,73,"Estimated loss on a hypothetical €100,000 portfolio",24,ink,"650"),
       text(30,101,"9 equities · 2,711 aligned returns · 814 holdout observations",15,muted),
       rect(31,124,12,12,teal,radius=2),text(50,135,"VaR",14,muted),
       rect(105,124,12,12,amber,radius=2),text(124,135,"Expected shortfall",14,muted)]
x0,plotw=230,620
for v in range(0,5001,1000):
    x=x0+plotw*v/5000
    items += [f'<line x1="{x}" y1="155" x2="{x}" y2="410" stroke="#304254" stroke-width="1"/>',
              text(x,432,f"{v:,}",13,muted,anchor="middle")]
for i,m in enumerate(models):
    y=164+i*63
    name=m["model"].replace("Gaussian ","")
    items.append(text(30,y+22,name,15,ink,"600"))
    for j,(k,color) in enumerate((("var_eur",teal),("es_eur",amber))):
        val=m[k]; width=plotw*val/5000
        items += [rect(x0,y+23*j,width,17,color,radius=3),
                  text(x0+width+8,y+13+23*j,f"€{val:,.2f}",13,ink)]
items += [text(30,464,"Exploratory: calendar/adjustments not independently verified. MC estimates the same normal law as parametric VaR.",13,muted)]
save(OUT/"risk_comparison.svg",1000,486,"Actual aggregate 99% model comparison from the published research run",items)
