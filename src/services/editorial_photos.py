"""Rights-cleared editorial context, never an automatic publisher-image scraper.

Only selected, locally stored archive photographs with documented licenses and
captions can render. Institution photos may match an exact named entity, but
never a claim that the image depicts the current event.
"""
import json
import hashlib
import re
from pathlib import Path
from functools import lru_cache
from html import escape
from urllib.parse import urlsplit, parse_qs, unquote

ROOT = Path(__file__).resolve().parents[2]
PHOTO_CONFIG = ROOT / "config" / "editorial_photos.json"
ASSET_DIR = ROOT / "docs" / "assets" / "editorial-photos"
LICENSES = {
    "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 2.0": "https://creativecommons.org/licenses/by-sa/2.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
}
SENSITIVE = re.compile(
    r"\b(?:attack\w*|kill\w*|casualt\w*|dead|death\w*|bomb\w*|strike\w*|shoot\w*|"
    r"massacre\w*|accus\w*|alleg\w*|fraud\w*|arrest\w*|victim\w*|"
    r"saldır\w*|öldür\w*|ölüm\w*|hayatını\s+kaybet\w*|can\s+kayb\w*|bomb\w*|"
    r"suçla\w*|iddia\w*|tutukla\w*|mağdur\w*)\b", re.IGNORECASE
)


@lru_cache(maxsize=1)
def catalog():
    try:
        data = json.loads(PHOTO_CONFIG.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        # A malformed or missing photo catalog must not stop the news build.
        return {}


def _valid_photo(key, photo):
    if not isinstance(photo, dict) or not re.fullmatch(r"[a-z0-9-]+", key or ""):
        return False
    file = str(photo.get("file", ""))
    if not re.fullmatch(r"[a-z0-9-]+\.(?:jpg|jpeg|webp|png)", file):
        return False
    if photo.get("license_url") != LICENSES.get(photo.get("license")) or not photo.get("license"):
        return False
    if photo.get("context") != "archive":
        return False
    try:
        source = urlsplit(photo.get("source", ""))
        revision = urlsplit(photo.get("source_revision", ""))
        original = urlsplit(photo.get("original_source", ""))
        original_image = urlsplit(photo.get("original_image", ""))
        if source.scheme != "https" or source.netloc != "commons.wikimedia.org" or not source.path.startswith("/wiki/File:"):
            return False
        if revision.scheme != "https" or revision.netloc != "commons.wikimedia.org" or revision.path != "/w/index.php":
            return False
        params = parse_qs(revision.query, strict_parsing=True)
        if set(params) != {"title", "oldid"} or params["title"] != [unquote(source.path.removeprefix("/wiki/"))] or len(params["oldid"]) != 1 or not params["oldid"][0].isdigit():
            return False
        if original.scheme != "https" or original.netloc not in {"commons.wikimedia.org", "www.flickr.com"}:
            return False
        if original.netloc == "commons.wikimedia.org" and original.geturl() != source.geturl():
            return False
        if original.netloc == "www.flickr.com" and not re.fullmatch(r"/photos/[^/]+/\d+/?", original.path):
            return False
        if original_image.scheme != "https" or original_image.netloc != "upload.wikimedia.org" or not original_image.path.startswith("/wikipedia/commons/"):
            return False
        if unquote(original_image.path.rsplit("/", 1)[-1]) != unquote(source.path.removeprefix("/wiki/File:")):
            return False
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", photo.get("date", "")):
            return False
        if not all(isinstance(photo.get(field), str) and photo[field].strip() for field in ("title", "original_title", "author", "caption_tr", "caption_en", "alt_tr", "alt_en")):
            return False
        review = photo["review"]
        if not isinstance(review, dict) or review.get("status") != "approved-local-editorial" or review.get("method") != "visual-comparison-to-original" or review.get("license_verified") is not True or not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", review.get("reviewed_at", "")):
            return False
        digest = photo.get("sha256", "")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            return False
        if hashlib.sha256((ASSET_DIR / file).read_bytes()).hexdigest() != digest:
            return False
        return 0 < int(photo["width"]) <= 1600 and 0 < int(photo["height"]) <= 1600
    except (AttributeError, KeyError, TypeError, ValueError, OSError):
        return False


def photo_for_story(item):
    data = catalog()
    assets = data.get("assets") or {}
    exact = data.get("exact") or {}
    if not isinstance(assets, dict) or not isinstance(exact, dict):
        return None
    assignment = exact.get(item.get("link"))
    key = None
    # Require the actual reviewed headline in addition to the URL: repurposed URLs fail closed.
    if assignment is not None:
        if not isinstance(assignment, dict):
            return None
        normalize = lambda text: " ".join(str(text or "").split()).casefold()
        if not assignment.get("title") or normalize(item.get("title")) != normalize(assignment.get("title")):
            return None
        key = assignment.get("asset")
    # Exact article assignments are manually reviewed. No fallback to arbitrary RSS media URLs.
    if assignment is None:
        title = str(item.get("title") or "")
        if SENSITIVE.search(title):
            return None
        rules = data.get("institution_rules") or []
        if not isinstance(rules, list):
            return None
        for rule in rules:
            if not isinstance(rule, dict):
                continue
            if item.get("category") not in rule.get("categories", []):
                continue
            for term in rule.get("title_terms", []):
                if term and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", title, re.IGNORECASE):
                    key = rule.get("asset")
                    break
            if key:
                break
    if not isinstance(key, str):
        return None
    photo = assets.get(key)
    return (key, photo) if _valid_photo(key, photo) else None


def e(value):
    return escape(str(value or ""), quote=True)


def photo_figure(item, lang, lead=False):
    match = photo_for_story(item)
    if not match:
        return ""
    key, photo = match
    en = lang == "en"
    archive = "Archive" if en else "Arşiv"
    credit = "Photograph credit and licence" if en else "Fotoğraf bilgisi ve lisansı"
    alt = photo["alt_en" if en else "alt_tr"]
    # Caption labels the photograph as archive context and links to full attribution.
    return (
        f'<figure class="editorial-photo {"lead-photo" if lead else "mini-photo"}">'
        f'<img src="assets/editorial-photos/{e(photo["file"])}" width="{int(photo["width"])}" height="{int(photo["height"])}" '
        f'alt="{e(alt)}" loading="{"eager" if lead else "lazy"}" decoding="async">'
        f'<figcaption><a href="photo-credits.html#{e(key)}" aria-label="{e(photo["caption_en" if en else "caption_tr"] + ", " + archive + " " + photo["date"] + ": " + credit + ", " + photo["author"] + ", " + photo["license"])}">'
        f'{e(photo["caption_en" if en else "caption_tr"])} · {archive} {e(photo["date"][:4])}</a></figcaption></figure>'
    )


def generate_photo_credits_html():
    from services.page_shell import page_head, site_nav, site_footer, page_end
    assets = catalog().get("assets") or {}
    credits = []
    if isinstance(assets, dict):
        for key, photo in assets.items():
            if not _valid_photo(key, photo):
                continue
            credits.append(
                f'<section class="photo-credit" id="{e(key)}"><h2>{e(photo["original_title"])}</h2>'
                f'<p>{e(photo["alt_tr"])} · {e(photo["alt_en"])}</p>'
                f'<p>{e(photo["date"])} · {e(photo["author"])} · <a href="{e(photo["license_url"])}" target="_blank" rel="noopener">{e(photo["license"])}</a></p>'
                f'<p><a href="{e(photo["original_source"])}" target="_blank" rel="noopener">Özgün kaynak / Original source</a> · '
                f'<a href="{e(photo["source"])}" target="_blank" rel="noopener">Wikimedia Commons: {e(photo["title"])}</a> · '
                f'<a href="{e(photo["source_revision"])}" target="_blank" rel="noopener">Doğrulanan sürüm / Reviewed revision</a></p>'
                '<p>Arşiv fotoğrafı; güncel olayı göstermeyebilir. Boyut ve sıkıştırma değiştirildi, EXIF ve konum verileri kaldırıldı; fotoğrafın kompozisyonu değiştirilmedi. Archive photograph; may not depict the current event. Resized, recompressed and EXIF/location metadata removed; original composition retained.</p>'
                '<p>Her fotoğraf belirtilen kendi lisansına tabidir. Site kodundan bağımsızdır. Each image retains its own stated license, separate from the site code.</p></section>'
            )
    return page_head("Fotoğraf bilgileri / Photo credits", "photo-credits.html") + site_nav("photo-credits") + '<main class="site-wrapper" id="content" tabindex="-1"><h1>Fotoğraf bilgileri / Photo credits</h1>' + "".join(credits) + site_footer() + "</main>" + page_end()
