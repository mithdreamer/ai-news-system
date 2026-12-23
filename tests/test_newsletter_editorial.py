import os
import unittest
from html.parser import HTMLParser
from unittest.mock import patch
from services.newsletter_sender import build_newsletter_html, extract_body, send_with_buttondown


class NewsletterParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.tds = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "td":
            self.tds += 1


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
        self.assertIn("4 haber",page)

    def test_empty_language_and_no_fabricated_stories(self):
        page=build_newsletter_html([], {})
        self.assertIn("0 haber",page)
        self.assertIn("Bu bültende İngilizce haber yok.",page)
        self.assertIn("Bu bültende Türkçe haber yok.",page)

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
