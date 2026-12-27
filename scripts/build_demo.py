"""Build the portable review demo from the maintained UI and aggregate report.

No external dependencies or runtime network access are required. The source UI remains
the single source of truth; the generated HTML is an intentionally committed snapshot.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo/ATHEX_Risk_Analytics.html"
BASE = "https://github.com/markellosgmn76/athex-risk-analytics/blob/main/"


def build(root=ROOT):
    terminal = (root / "ui/index.html").read_text(encoding="utf-8")
    guide = (root / "ui/methodology.html").read_text(encoding="utf-8")
    css = (root / "ui/style.css").read_text(encoding="utf-8")
    javascript = (root / "ui/terminal.js").read_text(encoding="utf-8")
    report = json.loads((root / "reports/research_comparison_2026-12-27.json").read_text(encoding="utf-8"))
    # Escape '<' so even a text field containing an HTML closing tag cannot
    # terminate the inert script element. No provider-level observations are included.
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    if "</script" in javascript.lower() or "</style" in css.lower():
        raise ValueError("Source contains an unsafe inline element terminator")
    guide_body = re.search(r'<main class="guide">(.*?)</main>', guide, flags=re.S).group(1)
    # Namespace guide IDs: the original dashboard uses some of the same words.
    guide_body = re.sub(r'\bid="([^"]+)"', r'id="guide-\1"', guide_body)
    guide_body = re.sub(r'href="#([^"]+)"', r'href="#guide-\1"', guide_body)
    guide_body = guide_body.replace('href="index.html"', 'href="#terminal-top"')
    guide_section = '<section class="guide" id="methodology">' + guide_body + '</section>'
    html = terminal.replace('<link rel="stylesheet" href="style.css">', '<style>\n' + css + '\n</style>')
    html = html.replace('<script src="terminal.js" defer></script>', '')
    html = html.replace('<main class="terminal">', '<main class="terminal" id="terminal-top">')
    html = html.replace('href="index.html"', 'href="#terminal-top"')
    html = html.replace('href="methodology.html#run"', 'href="#guide-run"')
    html = html.replace('href="methodology.html"', 'href="#methodology"')
    html = html.replace('Results require a local HTTP server.', 'Loading the embedded research snapshot.')
    html = html.replace('</body>', guide_section + '\n<script type="application/json" id="embedded-risk-report">' +
                        payload + '</script>\n<script>\n' + javascript + '\n</script>\n</body>')
    html = re.sub(r'href="\.\./([^"]+)"', lambda m: 'href="' + BASE + m.group(1) + '"', html)
    return html


if __name__ == "__main__":
    DEMO.parent.mkdir(exist_ok=True)
    DEMO.write_text(build(), encoding="utf-8")
    print(f"Built {DEMO.relative_to(ROOT)} ({DEMO.stat().st_size:,} bytes)")
