import unittest
from html.parser import HTMLParser
from services.html_generator import generate_news_html,source_line,render_card

class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth=0;self.articles=[];self.article=None;self.details=0;self.provenance=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="article":
            self.article={"headlines":[],"bylines":[],"times":[],"related":[]}
            self.articles.append(self.article)
        if self.article is None: return
        if tag=="details": self.details+=1
        if tag=="div" and a.get("class")=="story-provenance":
            assert self.details==0
            self.provenance=1
        if tag=="time" and self.provenance:self.article["times"].append(a.get("datetime"))
        if tag=="a":
            dest="related" if self.details else "bylines" if self.provenance else "headlines"
            self.article[dest].append(a.get("href"))
    def handle_endtag(self,tag):
        if self.article is None: return
        if tag=="div" and self.provenance: self.provenance=0
        if tag=="details": self.details-=1
        if tag=="article": self.article=None

class EditorialIdentityTests(unittest.TestCase):
    def test_provenance_open_without_details_and_never_ingestion(self):
        row=render_card({"title":"News","source":"Publisher","link":"https://example.com/1","published":"Tue, 22 Dec 2026 09:39:00 GMT","fetched_at":"2026-12-22T12:44:00","lang":"tr"})
        self.assertIn('datetime="2026-12-22T12:39:00+03:00"',row)
        self.assertIn('22 Ara · 12:39',row)
        self.assertNotIn('12:44',row)
        self.assertIn('>Publisher</a>',row)
        self.assertNotIn('<time',source_line({"source":"Publisher","link":"https://example.com/1","published":"","fetched_at":"2026-12-22T12:44:00"}, "tr"))
        self.assertNotIn('<time',source_line({"published":"bogus", "fetched_at":"2026"}, "tr"))
        self.assertNotIn('<time',source_line({"published":"Tue, 22 Dec 2026 12:00:00 -0000"}, "tr"))
    def test_every_news_once_as_headline_independent_source_link(self):
        records=[{"title":f"Actual title {i}","source":f"Source {i}","summary":f"Real summary {i}","link":f"https://example.com/{i}","category":"genel" if i%2 else "ekonomi","lang":"tr","published":"Tue, 22 Dec 2026 12:39:00 +0300","related":[{"source":"Other","title":"Alternate actual headline","link":f"https://other.example/{i}"}]} for i in range(8)]
        page=generate_news_html(records,{"generated_at":"2026-12-22"})
        parser=ArticleParser();parser.feed(page)
        self.assertEqual(len(parser.articles),len(records))
        for row in parser.articles:
            self.assertEqual(len(row["headlines"]),1)
            self.assertEqual(row["headlines"],row["bylines"])
            self.assertEqual(row["times"],["2026-12-22T12:39:00+03:00"])
            self.assertEqual(len(row["related"]),1)
        self.assertNotIn("Başlıkları karşılaştır",page)
        self.assertNotIn('class="multi-source"',page)
