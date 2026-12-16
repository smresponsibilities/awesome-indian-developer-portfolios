"""Public HTML structure only. No JS execution, screenshots, text or assets."""
from collections import Counter
from html.parser import HTMLParser
import re

from validate import safe_url

TAGS = frozenset(("html", "body", "main", "nav", "header", "footer", "section", "article",
                  "h1", "h2", "h3", "a", "button", "img", "video", "canvas", "svg",
                  "iframe", "form", "input", "script", "link", "style"))
MEDIA = re.compile(r"@media\b", re.I)


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.counts = Counter()
        self.facts = Counter()
        self.in_style = False
        self.style_chars = 0
        self.total_tags = 0

    def handle_starttag(self, tag, attrs):
        self.total_tags += 1
        if self.total_tags > 50000:
            raise ValueError("HTML tag limit")
        a = dict(attrs)
        if tag in TAGS:
            self.counts[tag] += 1
        if tag == "html":
            self.facts["lang_present"] += bool(a.get("lang"))
        if tag == "meta" and (a.get("name") or "").lower() == "viewport":
            self.facts["viewport_meta"] += 1
            self.facts["device_width_meta"] += bool(re.search(r"\bwidth\s*=\s*device-width\b",
                                                              a.get("content") or "", re.I))
        if tag == "img":
            self.facts["images_missing_alt"] += "alt" not in a
            self.facts["images_missing_dimensions"] += not (a.get("width") and a.get("height"))
        if tag == "link" and "stylesheet" in (a.get("rel") or "").lower().split():
            self.facts["stylesheet_links"] += 1
        if tag == "style":
            self.in_style = True
        if tag == "script":
            self.facts["external_scripts"] += bool(a.get("src"))
        if tag == "a":
            self.facts["links_with_href"] += bool(a.get("href"))
        if a.get("role") in ("main", "navigation"):
            self.facts["aria_landmarks"] += 1

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.style_chars += len(data)
            self.facts["inline_media_queries"] += len(MEDIA.findall(data))


def parse_structure(url, body):
    safe_url(url, canonical_only=True)
    if len(body) > 1024 * 1024:
        raise ValueError("HTML too large")
    p = Structure()
    p.feed(body.decode("utf-8", errors="strict"))
    p.close()
    if not p.counts["html"] or not p.counts["body"]:
        raise ValueError("No complete HTML document")
    return {"scope": "static-html-structure-not-rendered-layout",
            "elements": {tag: p.counts[tag] for tag in sorted(TAGS)},
            "signals": {key: p.facts[key] for key in (
                "lang_present", "viewport_meta", "device_width_meta", "images_missing_alt",
                "images_missing_dimensions", "stylesheet_links", "external_scripts",
                "links_with_href", "aria_landmarks", "inline_media_queries")}}
