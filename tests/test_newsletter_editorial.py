import os
import unittest
from html.parser import HTMLParser
from unittest.mock import patch
from services.newsletter_sender import MAX_EMAIL_BYTES, build_newsletter_html, estimated_email_size, extract_body, send_with_buttondown


class NewsletterParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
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
            if self.heading_depth:
                self.heading_links += 1
        if tag == "td":
            self.tds += 1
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
        self.assertIn("Ayrıca:",page)
        self.assertIn('role="heading" aria-level="2"',page)
        self.assertIn('font:bold 23px/1.3 Georgia',page)
        self.assertIn('font:bold 18px/1.3 Georgia',page)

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

    def test_each_story_has_its_own_category_colored_card(self):
        page=build_newsletter_html(self.items,{})
        self.assertEqual(page.count('class="ed-card"'),len(self.items))
        self.assertEqual(page.count("border-left:5px solid #6d28d9"),2)
        self.assertEqual(page.count("border-left:5px solid #1d4ed8"),1)
        self.assertIn("Öne çıkan · Dünya",page)
        self.assertIn("Top story · Technology",page)

    def test_long_bulletin_stays_under_gmail_limit_and_keeps_small_sections(self):
        def item(i, lang, category):
            return {"title":f"{lang}-{category}-{i:03d} "+"başlık "*8, "summary":"özet "*45, "source":"Kaynak",
                    "link":f"https://example.com/{lang}/{category}/{i}/"+"x"*90, "category":category, "lang":lang}
        items=[item(i,"tr","dünya") for i in range(80)]+[item(i,"en","dünya") for i in range(60)]
        items+=[item(i,"tr","spor") for i in range(2)]+[item(0,"en","spor")]
        page=build_newsletter_html(items,{})
        self.assertLessEqual(estimated_email_size(page),MAX_EMAIL_BYTES)
        self.assertLess(page.count('class="ed-card"'),len(items))
        for kept in ("tr-dünya-000","tr-dünya-001","en-dünya-000","en-dünya-001","tr-spor-000","tr-spor-001","en-spor-000"):
            self.assertIn(kept,page)
        self.assertNotIn("tr-dünya-079",page)
        self.assertRegex(page,r"\d+ haber daha sitede")
        self.assertRegex(page,r"\d+ more on the website")

    def test_short_bulletin_is_not_trimmed(self):
        page=build_newsletter_html(self.items,{})
        self.assertNotIn("haber daha sitede",page)
        self.assertNotIn("more on the website",page)

    def test_dark_mode_paints_the_background_behind_light_headings(self):
        page=build_newsletter_html(self.items,{})
        self.assertIn(".email-container,.ed-paper { background-color:#121314 !important; }",page)
