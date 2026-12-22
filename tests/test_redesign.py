import unittest
from services.html_generator import generate_news_html, format_published
from services.search_page import generate_search_page


class RedesignTests(unittest.TestCase):
    def test_preserves_edition_date(self):
        body = generate_news_html([], {"generated_at": "2026-07-10 13:16"})
        self.assertIn('datetime="2026-07-10"', body)
        self.assertIn("Temmuz 2026",body)
        self.assertIn("Son bülten", body)

    def test_source_links_and_language(self):
        body = generate_news_html([
            {"title": "Title", "summary": "English", "lang": "en", "source_count": 2,
             "source": "Example", "link": "https://example.com/one",
             "related": [{"source": "Second", "link": "https://example.com/two"}]},
            {"title": "<Headline>", "lang": "tr", "link": "javascript:void(0)"},
        ], {})
        self.assertIn('id="panel-en" data-lang="en" lang="en" aria-label="English news" hidden', body)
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


class RelatedSourcesTests(unittest.TestCase):
    def test_each_outlet_listed_once(self):
        from services.story_clusterer import cluster_news
        summary = "Borsa İstanbul'da BIST 100 endeksi günü yüzde 0,80 değer kazanarak 11.098,00 puandan tamamladı."
        items = [
            {"title": "Borsa günü 11.098,00 puandan kapattı", "summary": summary, "source": "TRT Haber", "lang": "tr", "link": "https://e.com/1"},
            {"title": "Borsa günü 11.098,00 puandan tamamladı", "summary": summary, "source": "Anadolu Ajansı", "lang": "tr", "link": "https://e.com/2"},
            {"title": "Borsa günü 11.098,00 puandan kapattı", "summary": summary, "source": "Anadolu Ajansı Ekonomi", "outlet": "Anadolu Ajansı", "lang": "tr", "link": "https://e.com/3"},
            {"title": "Borsa günü 11.098,00 puandan kapattı", "summary": summary + " Ek.", "source": "Dünya Gazetesi", "lang": "tr", "link": "https://e.com/4"},
        ]
        story = cluster_news(items)[0]
        self.assertEqual(story["source_count"], 3)
        names = [r["source"] for r in story["related"]]
        self.assertEqual(len(names), 2)
        self.assertEqual(len(set(names)), 2)
        self.assertNotIn(story.get("outlet") or story["source"], names)


class LanguageSplitTests(unittest.TestCase):
    def test_turkish_and_english_kept_apart(self):
        body = generate_news_html([
            {"title": "Türkçe haber", "summary": "a", "lang": "tr", "link": "https://e.com/tr"},
            {"title": "English story", "summary": "b", "lang": "en", "link": "https://e.com/en"},
            {"title": "Second English story", "summary": "c", "lang": "en", "link": "https://e.com/en2"},
        ], {})
        self.assertIn('data-lang="tr" lang="tr" aria-label="Türkçe" aria-pressed="true">TR</button>', body)
        self.assertIn('data-lang="en" lang="en" aria-label="English" aria-pressed="false">EN</button>', body)
        en_panel = body.split('id="panel-en"')[1]
        tr_panel = body.split('id="panel-tr"')[1].split('id="panel-en"')[0]
        self.assertIn("hidden", en_panel.split(">")[0])
        self.assertNotIn("English", tr_panel)


class LineFeedTests(unittest.TestCase):
    def test_headline_link_is_the_feed_action(self):
        from services.html_generator import render_card
        row = render_card({"title": "İkinci haber", "source": "Test",
                           "link": "https://example.com/article", "source_count": 2})
        self.assertIn('<h3><a href="https://example.com/article"', row)
        self.assertNotIn('class="read-btn"', row)
        self.assertNotIn("2 kaynak", row)
        self.assertIn("story-provenance", row)
        self.assertNotIn("story-details", row) # no summary or alternate report; no empty disclosure

    def test_english_visible_even_if_edition_only_has_turkish(self):
        body = generate_news_html([{"title": "Manşet", "lang": "tr", "source": "Test"}], {})
        self.assertIn('data-lang="en" lang="en" aria-label="English" aria-pressed="false">EN</button>', body)
        self.assertIn("Bu bültende İngilizce haber yok.", body)
        self.assertIn("Bu bültende başka haber yok.", body)

    def test_english_only_edition_opens_on_english(self):
        body = generate_news_html([{"title": "Headline", "lang": "en", "source": "Test"}], {})
        self.assertIn('data-lang="en" lang="en" aria-label="English" aria-pressed="true">EN</button>', body)
        self.assertIn("Bu bültende Türkçe haber yok.", body)

    def test_english_category_copy_keeps_the_category_key(self):
        body = generate_news_html([
            {"title": "Lead", "lang": "en", "category": "dünya"},
            {"title": "Tech", "lang": "en", "category": "teknoloji"},
            {"title": "Manşet", "lang": "tr", "category": "genel"},
            {"title": "Teknoloji", "lang": "tr", "category": "teknoloji"},
        ], {})
        self.assertIn('<option value="dünya">World</option>', body)
        self.assertIn('<option value="teknoloji">Technology</option>', body)
        self.assertIn('<option value="teknoloji">Teknoloji</option>', body)
        self.assertIn('>Tech</a>', body)
        self.assertIn('<option value="teknoloji">Technology</option>', body)

class StudioRefreshTests(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"title": "Lead", "summary": "First summary", "lang": "en", "source_count": 3, "source": "Example", "category": "dünya", "link": "https://example.com/lead"},
            {"title": "Other", "summary": "Second summary", "lang": "en", "source": "Other outlet", "category": "teknoloji", "link": "https://example.com/other"}
        ]

    def test_lead_is_clickable_and_included_in_filter_count(self):
        body = generate_news_html(self.items, {})
        self.assertEqual(body.count('>Lead</a>'), 1)
        self.assertIn('data-search="lead first summary', body)
        self.assertIn('<option value="all">All stories</option>', body)
        self.assertIn('<option value="dünya">World</option>', body)
        self.assertEqual(body.count('>Other</a>'), 1)

    def test_english_source_copy_and_reset(self):
        body = generate_news_html(self.items, {})
        self.assertNotIn('3 sources', body)
        self.assertIn('story-provenance',body)
        self.assertIn('Summary and sources',body)
        self.assertIn('Clear filters', body)
        self.assertIn('No matching stories.', body)

    def test_canonical_edition_archive_and_search(self):
        from services.archive_generator import generate_archive
        from pathlib import Path
        body = generate_news_html(self.items, {}, edition_date="2026-12-22")
        self.assertIn('href="https://mithdreamer.github.io/ai-news-system/2026-12-22-news.html"', body)
        self.assertIn('22 Aralık 2026 tarihli', body)
        self.assertIn('href="https://mithdreamer.github.io/ai-news-system/search.html"', generate_search_page())
        self.assertIn('href="https://mithdreamer.github.io/ai-news-system/archive.html"', generate_archive(Path(".")))
