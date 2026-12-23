import unittest
from services.html_generator import generate_news_html, story_sources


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
        self.assertIn('<details class="story-details lead-details">', body)
        self.assertNotIn("Compare headlines", body)
        self.assertNotIn("Other coverage", body)
        self.assertIn("World", body)
    def test_no_coverage_panel_when_no_valid_alternate_link(self):
        empty = dict(self.lead, related=[])
        invalid = dict(self.lead, related=[{"source":"Bad", "title":"Bad","link":"javascript:alert(1)"}])
        self.assertIn("Primary outlet",story_sources(empty, "en"))
        self.assertNotIn("javascript:",story_sources(invalid, "en"))
    def test_turkish_coverage_labels(self):
        body = generate_news_html([dict(self.lead,lang="tr")],{})
        self.assertIn("Kaynaklar", body)
        self.assertNotIn("Başlıkları karşılaştır", body)

    def test_editorial_controls_and_visible_provenance(self):
        body = generate_news_html([dict(self.lead, published="Tue, 22 Dec 2026 12:39:00 +0300")], {"generated_at": "2026-12-22"})
        self.assertIn('class="lang-tab" data-lang="en"', body)
        self.assertIn('<select class="category-select"', body)
        self.assertNotIn('class="coverage-rail"', body)
        self.assertNotIn('class="multi-source"', body)
        self.assertIn('12:39', body)
        self.assertIn('class="story-provenance"', body)
        self.assertIn('class="briefing-kicker"', body)
        self.assertIn('id="edition-search-open"', body)

    def test_long_lead_reveals_exact_remaining_sentence(self):
        first = "This is the exact first long factual sentence about a report the reader can understand without a second sentence."
        second = "This is the exact second sentence that provides additional details and will only be shown after the user opens the disclosure."
        body = generate_news_html([dict(self.lead, summary=f"{first} {second}")], {})
        self.assertIn(f'<p class="lead-text">{first}</p>', body)
        self.assertIn(f'<p>{second}</p>', body)
        self.assertEqual(body.count(first), 1)
