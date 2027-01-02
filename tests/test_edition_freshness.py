import unittest

from services.html_generator import generate_news_html


class EditionFreshnessTest(unittest.TestCase):
    stats = {"generated_at": "2026-12-31 08:01"}

    def test_home_page_carries_its_edition_time(self):
        self.assertIn('data-edition="2026-12-31 08:01"', generate_news_html([], self.stats))

    def test_archive_page_never_refreshes_to_another_day(self):
        page = generate_news_html([], self.stats, edition_date="2026-12-30")
        self.assertNotIn("data-edition", page)


if __name__ == "__main__":
    unittest.main()
