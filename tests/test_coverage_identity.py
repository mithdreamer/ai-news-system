import unittest
from services.html_generator import generate_news_html, coverage_panel


class CoverageIdentityTests(unittest.TestCase):
    def setUp(self):
        self.lead = {"title": "Primary story", "source": "Primary outlet", "link": "https://example.com/primary",
                     "summary": "Real summary", "lang": "en", "category": "dünya", "source_count": 3,
                     "related": [{"source": "Second outlet", "title": "Different real heading", "link": "https://example.com/second"},
                                 {"source": "Third outlet", "title": "<Actual heading>", "link": "https://example.com/third"}]}
    def test_reference_headlines_preserved_and_safely_linked(self):
        body = generate_news_html([self.lead], {"generated_at": "2026-12-22"})
        self.assertEqual(body.count(">Primary story</a>"), 1)
        self.assertIn('>Primary outlet</a>', body)
        self.assertIn('href="https://example.com/second" target="_blank" rel="noopener"', body)
        self.assertIn("Different real heading", body)
        self.assertIn("&lt;Actual heading&gt;", body)
        self.assertIn('<details class="coverage-details" open>', body)
        self.assertIn("Compare headlines", body)
        self.assertIn("Other coverage", body)
        self.assertIn("World", body)
    def test_no_coverage_panel_when_no_valid_alternate_link(self):
        empty = dict(self.lead, related=[])
        invalid = dict(self.lead, related=[{"source":"Bad", "title":"Bad","link":"javascript:alert(1)"}])
        self.assertEqual(coverage_panel(empty, "en"), "")
        self.assertEqual(coverage_panel(invalid, "en"), "")
    def test_turkish_coverage_labels(self):
        body = coverage_panel(self.lead, "tr")
        self.assertIn("Diğer kaynaklarda", body)
        self.assertIn("Başlıkları karşılaştır", body)
