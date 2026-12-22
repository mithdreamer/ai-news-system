import unittest
from html.parser import HTMLParser
from services.html_generator import generate_news_html


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href"))


class ReadingFirstTests(unittest.TestCase):
    def test_all_remaining_stories_have_one_reading_row(self):
        items=[
            {"title": f"Story {i}", "summary": f"Full summary {i}", "lang":"en",
             "link":f"https://example.com/{i}", "source_count":5 if i==0 else 1,
             "category":"dünya"} for i in range(5)
        ]
        page=generate_news_html(items,{"generated_at":"2026-12-22"})
        parser=LinkParser()
        parser.feed(page)
        for i in range(5):
            self.assertEqual(parser.links.count(f"https://example.com/{i}"),1)
            self.assertIn(f"Full summary {i}",page)
        self.assertIn('class="reading-column"',page)
        self.assertIn('class="category-filters reading-categories"',page)
        self.assertIn('datetime="2026-12-22"',page)
        self.assertIn('class="issue-day">22',page)
        self.assertIn('class="issue-month">December 2026',page)
        self.assertIn('id="index-en"',page)
        self.assertIn('<details id="index-en" class="issue-index" open>',page)
        self.assertNotIn('class="briefing-side"',page)
        self.assertIn('World',page)
        self.assertIn('data-lang="tr"',page)
