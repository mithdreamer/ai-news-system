import unittest
import hashlib
import tempfile
from pathlib import Path
from unittest.mock import patch
from services.editorial_photos import catalog, photo_figure, photo_for_story, generate_photo_credits_html
from services.html_generator import generate_news_html

class EditorialPhotoTests(unittest.TestCase):
    def test_approved_assets_exist_and_credits_link_to_source_license(self):
        data = catalog()
        for link, assignment in data["exact"].items():
            key = assignment["asset"]
            item = {"link": link, "title": assignment["title"], "category": "genel"}
            match = photo_for_story(item)
            self.assertEqual(match[0], key)
            figure = photo_figure(item, "tr", lead=True)
            self.assertIn('src="assets/editorial-photos/', figure)
            self.assertIn("photo-credits.html#", figure)
            self.assertIn("Arşiv", figure)
            self.assertNotIn('src="http', figure)
        credits = generate_photo_credits_html()
        for photo in data["assets"].values():
            self.assertIn(photo["author"], credits)
            self.assertIn(photo["license_url"], credits)
            self.assertIn(photo["source"].replace("&", "&amp;"), credits)

    def test_exact_link_with_changed_headline_fails_closed(self):
        link, assignment = next(iter(catalog()["exact"].items()))
        self.assertIsNone(photo_for_story({"link":link,"title":"Unexpected repurposed headline","category":"genel"}))

    def test_narrow_title_rule_and_sensitive_fallback(self):
        news = {"title": "IMF announces loan", "category": "ekonomi"}
        self.assertEqual(photo_for_story(news)[0], "imf")
        self.assertIsNone(photo_for_story({"title":"Avrupa Merkez Bankası faiz kararı", "category":"ekonomi"}))
        self.assertIsNone(photo_for_story({"title":"Clint Eastwood hayatını kaybetti","category":"dünya"}))
        self.assertIsNone(photo_for_story({"title":"IMF attack claims", "category":"dünya"}))
        self.assertIsNone(photo_for_story({"title":"IMF'ye saldırı", "category":"dünya"}))
        self.assertIsNone(photo_for_story({"title":"SIMFEX rises", "category":"ekonomi"}))
        self.assertIsNone(photo_for_story({"title":"IMF", "category":"spor"}))

    def test_bare_rss_image_is_ignored(self):
        item = {"title":"Story", "category":"genel", "image":"https://publisher.com/image.jpg",
                "media_thumbnail":[{"url":"https://publisher.com/image.jpg"}]}
        self.assertEqual(photo_figure(item, "en"), "")
        self.assertNotIn("editorial-photo",generate_news_html([item], {}))

    def test_invalid_license_or_missing_file_never_render(self):
        valid = dict(catalog()["assets"]["imf"])
        for changes in [{"license":"unknown"}, {"file":"not-found.jpg"}, {"file":"../../private.jpg"}, {"source":"https://unknown.example/image.jpg"}, {"sha256":"0"*64}, {"source_revision":"https://commons.wikimedia.org/w/index.php?title=File:Different.jpg&oldid=1"}, {"original_image":"https://upload.wikimedia.org/wikipedia/commons/d/d6/Other.jpg"}, {"original_source":"https://evil.example/"}, {"review":{}}, {"original_title":""}]:
            with patch("services.editorial_photos.catalog", return_value={"assets":{"imf":dict(valid,**changes)},"exact":{"https://example.com/a":{"asset":"imf","title":"Story"}}}):
                self.assertIsNone(photo_for_story({"link":"https://example.com/a","title":"Story"}))

    def test_real_thumbnail_does_not_remove_story_details_or_provenance(self):
        item = {"title":"IMF announces loan","summary":"A factual summary","category":"ekonomi","lang":"en",
                "source":"News Outlet","link":"https://example.com/loan","published":"Wed, 23 Dec 2026 07:27:00 +0300"}
        page=generate_news_html([item],{"generated_at":"2026-12-23"})
        self.assertIn("lead-story-body has-editorial-photo",page)
        self.assertIn("IMF headquarters · Archive 2026",page)
        self.assertIn("News Outlet",page)
        self.assertIn("A factual summary",page)
        self.assertIn("https://example.com/loan",page)

    def test_reviewed_files_only_exact_hash_and_source_credits(self):
        data = catalog()
        self.assertEqual(set(data["assets"]), {"imf", "starship"})
        root = Path(__file__).resolve().parents[1]
        photos = root / "docs" / "assets" / "editorial-photos"
        self.assertEqual({p.name for p in photos.glob("*.jpg")}, {"imf.jpg", "starship.jpg"})
        licenses = (photos / "LICENSES.md").read_text()
        for photo in data["assets"].values():
            self.assertEqual(hashlib.sha256((photos / photo["file"]).read_bytes()).hexdigest(), photo["sha256"])
            self.assertIn(photo["sha256"], licenses)
            self.assertIn(photo["license_url"], licenses)
        credits = generate_photo_credits_html()
        self.assertIn("Coming in Hot", credits)
        self.assertIn("https://www.flickr.com/photos/jurvetson/54071782663/", credits)
        self.assertIn("1229355622", credits)
        self.assertIn("1134333094", credits)
        self.assertIn("EXIF/location metadata removed", credits)
        self.assertNotIn("id=\"ecb\"", credits)
        self.assertNotIn("id=\"eastwood\"", credits)
        worker = (root / "docs/sw.js").read_text()
        self.assertNotIn("eastwood.jpg", worker)
        self.assertNotIn("ecb.jpg", worker)

    def test_replaced_local_file_fails_closed(self):
        actual = catalog()
        with tempfile.TemporaryDirectory() as directory:
            new_dir = Path(directory)
            (new_dir / "imf.jpg").write_bytes(b"unreviewed substitute")
            with patch("services.editorial_photos.ASSET_DIR", new_dir):
                self.assertIsNone(photo_for_story({"title":"IMF loan", "category":"ekonomi"}))
                self.assertNotIn("lead-photo", photo_figure({"title":"IMF loan", "category":"ekonomi"}, "en", lead=True))
                self.assertNotIn("id=\"imf\"", generate_photo_credits_html())
