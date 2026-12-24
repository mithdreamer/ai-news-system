import os
import unittest
from html.parser import HTMLParser
from unittest.mock import patch
from services.newsletter_sender import build_newsletter_html, extract_body, send_with_buttondown


class NewsletterParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.link_attrs = []
        self.visible_text = []
        self.tds = 0
        self.heading_depth = 0
        self.heading_links = 0
        self.heading_open = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            is_heading = attrs.get("role") == "heading"
            self.heading_open.append(is_heading)
            self.heading_depth += is_heading
        if tag == "a":
            self.links.append(attrs.get("href"))
            self.link_attrs.append(attrs)
            if self.heading_depth:
                self.heading_links += 1
        if tag == "td":
            self.tds += 1
    def handle_data(self, data):
        self.visible_text.append(data)
    def handle_endtag(self, tag):
        if tag == "div" and self.heading_open:
            self.heading_depth -= self.heading_open.pop()


class NewsletterEditorialTests(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"title": "Öncü haber", "link":"https://example.com/tr?a=1&b=2", "source":"Kaynak <One>", "summary":"A & B", "category":"dünya", "lang":"tr", "source_count":2, "related":[{"source":"Diğer", "link":"https://example.com/related"}]},
            {"title": "English headline", "link":"https://example.com/en", "source":"Source", "summary":"Second", "category":"teknoloji", "lang":"en"},
            {"title": "Another English", "link":"https://example.com/other", "source":"Other", "summary":"Third", "category":"teknoloji", "lang":"en"},
            {"title": "Unsafe", "link":"javascript:alert(1)", "category":"ekonomi", "lang":"tr"}
        ]

    def test_single_link_per_story_order_bilingual_and_escaping(self):
        page = build_newsletter_html(self.items,{})
        parser = NewsletterParser()
        parser.feed(page)
        self.assertEqual(parser.links.count("https://example.com/tr?a=1&b=2"),1)
        self.assertEqual(parser.links.count("https://example.com/en"),1)
        self.assertEqual(parser.links.count("https://example.com/related"),1)
        self.assertNotIn("javascript:",page)
        self.assertIn("Kaynak &lt;One&gt;",page)
        self.assertIn("A &amp; B",page)
        self.assertIn("Technology",page)
        self.assertIn('lang="en"',page)
        self.assertNotIn("Haberi Oku",page)
        self.assertNotIn("🤖",page)
        self.assertNotIn("🧠",page)
        self.assertEqual(page.count("Öncü haber"),1)
        self.assertEqual(parser.heading_links,0)
        self.assertIn('href="https://example.com/tr?a=1&amp;b=2"',page)
        self.assertNotIn("4 haber",page)
        self.assertNotIn("2 kaynak",page)
        self.assertNotIn("bgcolor=",page)
        self.assertNotIn("#f7f4ec",page)

    def test_empty_language_and_no_fabricated_stories(self):
        page=build_newsletter_html([], {})
        self.assertNotIn("0 haber",page)
        self.assertIn("Bu bültende İngilizce haber yok.",page)
        self.assertIn("Bu bültende Türkçe haber yok.",page)

    def test_actual_news_source_and_related_url_retained_with_readable_metadata(self):
        self.items[0]["published"] = "Wed, 23 Dec 2026 10:02:00 GMT"
        page = build_newsletter_html(self.items,{})
        self.assertIn("23.12.2026 13:02",page)
        self.assertIn('>Kaynak &lt;One&gt;</a>',page)
        self.assertNotIn("Ayrıca:",page)
        self.assertIn(">Diğer kaynak</a>",page)
        self.assertIn('aria-label="Diğer kaynak: Diğer"',page)
        self.assertIn('role="heading" aria-level="2"',page)
        self.assertIn('font:bold 23px/1.32 Georgia',page)
        self.assertIn('font:bold 20px/1.32 Georgia',page)

    def test_compact_numbered_related_links_remain_accessible_and_exact(self):
        self.items[0]["related"].extend([
            {"source": "Çok Uzun Diğer Yayıncı Adı", "link": "https://example.com/more?foo=1&bar=2"},
            {"source": "Unsafe", "link": "javascript:alert(2)"}
        ])
        page=build_newsletter_html(self.items,{})
        parser=NewsletterParser()
        parser.feed(page)
        visible="".join(parser.visible_text)
        self.assertIn("Türkiye",visible)
        self.assertNotIn("Türkçe",visible)
        self.assertIn('aria-label="Türkiye, Türkçe kaynaklar"',page)
        self.assertIn("English",visible)
        self.assertIn("Diğer kaynaklar:",visible)
        self.assertNotIn("Çok Uzun Diğer Yayıncı Adı",visible)
        self.assertNotIn("Ayrıca:",visible)
        self.assertEqual(parser.links.count("https://example.com/more?foo=1&bar=2"),1)
        self.assertEqual(parser.links.count("https://example.com/related"),1)
        self.assertNotIn("javascript:",page)
        related = next(a for a in parser.link_attrs if a.get("href")=="https://example.com/more?foo=1&bar=2")
        self.assertEqual(related["aria-label"],"Diğer kaynak 2: Çok Uzun Diğer Yayıncı Adı")
        self.assertEqual(related["title"],"Çok Uzun Diğer Yayıncı Adı")
        self.assertIn("text-decoration:underline",related["style"])
        self.assertIn("color:inherit",related["style"])
        self.assertEqual(parser.heading_links,0)

    def test_provider_body_retains_inline_layout_and_no_network(self):
        page=build_newsletter_html(self.items,{})
        body=extract_body(page)
        self.assertNotIn("<head>",body)
        self.assertIn('role="presentation"',body)
        self.assertIn('max-width:600px',body)
        with patch.dict(os.environ, {"BUTTONDOWN_STATUS":"draft"}), patch("services.newsletter_sender.requests.post") as post:
            post.return_value.status_code=200
            post.return_value.json.return_value={"id":"mock","status":"draft"}
            result=send_with_buttondown("mock-key","Mock subject",page)
            self.assertEqual(result["status"],"draft")
            payload=post.call_args.kwargs["json"]
            self.assertEqual(payload["status"],"draft")
            self.assertTrue(payload["body"].startswith("<!-- buttondown-editor-mode: fancy -->"))
            self.assertIn('Öncü haber',payload["body"])
            self.assertNotIn("X-Buttondown-Live-Dangerously",post.call_args.kwargs["headers"])
