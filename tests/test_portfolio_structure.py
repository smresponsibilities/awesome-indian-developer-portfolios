import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from maintenance_portfolio_structure import parse_structure
from autonomous_maintenance import Monitor

URL = "https://example.com/portfolio"


def html(body):
    return ("<html lang='en'><head><meta name='viewport' content='width=device-width'>"
            "<style>@media (max-width:600px){body{color:red}}</style></head><body>"
            + body + "</body></html>").encode()


class StructureTests(unittest.TestCase):
    def test_structure_only(self):
        d = parse_structure(URL, html("<main><h1>Private contact text</h1><img src='https://example.com/a'>"
            "<img alt='' width='10' height='10'><script src='https://evil.example/x'></script></main>"))
        self.assertEqual(d["elements"]["img"], 2)
        self.assertEqual(d["signals"]["images_missing_alt"], 1)
        self.assertEqual(d["signals"]["device_width_meta"], 1)
        self.assertEqual(d["signals"]["inline_media_queries"], 1)
        self.assertNotIn("Private", str(d))
        self.assertNotIn("evil", str(d))

    def test_reject_unsafe_or_invalid(self):
        for url in ("https://127.0.0.1/", URL + "?token=x"):
            with self.assertRaises(ValueError):
                parse_structure(url, html(""))
        with self.assertRaises(ValueError):
            parse_structure(URL, b"Access denied")

    def test_semantic_change(self):
        replies = iter([(200, None, html("<h1>one</h1>")), (200, None, html("<h1>two</h1>")),
                        (200, None, html("<h1>two</h1><canvas></canvas>"))])
        m = Monitor({}, fetch=lambda *a: next(replies))
        self.assertEqual(m.get(URL, adapter_kind="portfolio-structure")[0]["state"], "baseline")
        self.assertEqual(m.get(URL, adapter_kind="portfolio-structure")[0]["state"], "unchanged")
        self.assertEqual(m.get(URL, adapter_kind="portfolio-structure")[0]["state"], "changed-review")
