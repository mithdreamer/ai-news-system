"""Rights-cleared editorial context, never an automatic publisher-image scraper.

Only selected, locally stored archive photographs with documented licenses and
captions can render. Institution photos may match an exact named entity, but
never a claim that the image depicts the current event.
"""
import json
import re
from pathlib import Path
from functools import lru_cache
from html import escape
from urllib.parse import urlsplit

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
    if not (ASSET_DIR / file).is_file():
        return False
    if photo.get("license_url") != LICENSES.get(photo.get("license")) or not photo.get("license"):
        return False
    if photo.get("context") != "archive":
        return False
    try:
        source = urlsplit(photo.get("source", ""))
        if source.scheme != "https" or source.hostname != "commons.wikimedia.org" or not source.path.startswith("/wiki/File:"):
            return False
        if not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", photo.get("date", "")):
            return False
        if not all(str(photo.get(field, "")).strip() for field in ("title", "author", "alt_tr", "alt_en")):
            return False
        return 0 < int(photo["width"]) <= 1600 and 0 < int(photo["height"]) <= 1600
    except (AttributeError, KeyError, TypeError, ValueError):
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
        for rule in data.get("institution_rules") or []:
            if item.get("category") not in rule.get("categories", []):
                continue
            for term in rule.get("title_terms", []):
                if term and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", title, re.IGNORECASE):
                    key = rule.get("asset")
                    break
            if key:
                break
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
        f'<figcaption><a href="photo-credits.html#{e(key)}" aria-label="{e(archive + " " + photo["date"] + ": " + credit + ", " + photo["author"] + ", " + photo["license"])}">'
        f'{archive} · {e(photo["date"][:4])}</a></figcaption></figure>'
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
                f'<section class="photo-credit" id="{e(key)}"><h2>{e(photo["title"])}</h2>'
                f'<p>{e(photo["alt_tr"])} · {e(photo["alt_en"])}</p>'
                f'<p>{e(photo["date"])} · {e(photo["author"])} · <a href="{e(photo["license_url"])}" target="_blank" rel="noopener">{e(photo["license"])}</a></p>'
                f'<p><a href="{e(photo["source"])}" target="_blank" rel="noopener">Wikimedia Commons / Original photograph</a></p>'
                '<p>Arşiv fotoğrafı; güncel olayı göstermeyebilir. Yalnızca boyut ve dosya sıkıştırması değiştirildi. Archive photograph; may not depict the current event. Only dimensions and file compression changed.</p></section>'
            )
    return page_head("Fotoğraf bilgileri / Photo credits", "photo-credits.html") + site_nav("photo-credits") + '<main class="site-wrapper" id="content" tabindex="-1"><h1>Fotoğraf bilgileri / Photo credits</h1>' + "".join(credits) + site_footer() + "</main>" + page_end()
