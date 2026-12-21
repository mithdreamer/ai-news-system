import unittest
from services.html_generator import generate_news_html, format_published
from services.search_page import generate_search_page


class RedesignTests(unittest.TestCase):
    def test_preserves_edition_date(self):
        body = generate_news_html([], {"generated_at": "2026-07-10 13:16"})
        self.assertIn('<time datetime="2026-07-10">10 Temmuz 2026</time>', body)
        self.assertIn("Son bülten", body)

    def test_source_links_and_language(self):
        body = generate_news_html([
            {"title": "Title", "summary": "English", "lang": "en", "source_count": 2,
             "source": "Example", "link": "https://example.com/one",
             "related": [{"source": "Second", "link": "https://example.com/two"}]},
            {"title": "<Headline>", "lang": "tr", "link": "javascript:void(0)"},
        ], {})
        self.assertIn('data-brief-lang="en" hidden', body)
        self.assertIn("https://example.com/two", body)
        self.assertIn("&lt;Headline&gt;", body)
        self.assertNotIn("javascript:", body)

    def test_preserves_search_controls_and_pwa(self):
        body = generate_search_page()
        for value in ("search-input", "search-status", "search-more", "manifest.webmanifest", "install-btn"):
            self.assertIn(value, body)

    def test_istanbul_time(self):
        self.assertIn("12:25", format_published("Fri, 10 Jul 2026 09:25:09 GMT"))


class AppShellTests(unittest.TestCase):
    def test_mobile_tab_bar_and_install_button(self):
        body = generate_news_html([], {})
        self.assertIn('class="tab-bar"', body)
        self.assertEqual(body.count('id="install-btn"'), 1)
        header = body.split("</header>")[0]
        self.assertIn('id="install-btn"', header)

    def test_lead_not_repeated_in_feed(self):
        items = [
            {"title": "Lead story", "summary": "x", "lang": "tr", "source_count": 3, "link": "https://e.com/1"},
            {"title": "Second story", "summary": "y", "lang": "tr", "link": "https://e.com/2"},
        ]
        body = generate_news_html(items, {})
        self.assertEqual(body.count("Lead story"), 1)
        self.assertIn("Second story", body.split('id="feed-title"')[1])


class ArchiveRebuildTests(unittest.TestCase):
    def test_old_pages_use_current_categories(self):
        import json, tempfile
        from pathlib import Path
        from services.archive_generator import rebuild_archive_pages
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "data" / "raw"
            raw.mkdir(parents=True)
            item = {"title": "İstanbul'da Niğde Tanıtım Günleri başladı",
                    "summary": "Atatürk Havalimanı Millet Bahçesi'ndeki törenle açıldı.",
                    "category": "gümrük", "link": "https://example.com/a"}
            (raw / "2026-07-10-news.json").write_text(json.dumps([item, dict(item, title="İkinci haber")]), encoding="utf-8")
            (raw / "latest-news.json").write_text("[]", encoding="utf-8")
            self.assertEqual(rebuild_archive_pages(Path(tmp)), 1)
            page = (Path(tmp) / "outputs" / "html" / "2026-07-10-news.html").read_text(encoding="utf-8")
            self.assertIn("10 Temmuz 2026", page)
            self.assertNotIn('data-category="gümrük"', page)
