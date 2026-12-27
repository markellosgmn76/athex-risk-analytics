"""Portable HTML generation and offline document contract."""
import importlib.util
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_demo", ROOT / "scripts/build_demo.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.anchors = []
        self.dependencies = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            assert values["id"] not in self.ids
            self.ids.add(values["id"])
        if tag == "a" and values.get("href", "").startswith("#"):
            self.anchors.append(values["href"][1:])
        if tag in {"script", "img"} and "src" in values:
            self.dependencies.append(values["src"])
        if tag == "link" and values.get("rel") == "stylesheet":
            self.dependencies.append(values.get("href"))


def test_offline_demo_is_reproducible():
    built = module.build()
    assert built == module.DEMO.read_text(encoding="utf-8")
    page = Document()
    page.feed(built)
    assert not page.dependencies
    assert set(page.anchors) <= page.ids
    assert {"embedded-risk-report", "methodology", "guide-run", "guide-var"} <= page.ids
