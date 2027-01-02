"""
Tüm üretilen sayfaların ortak <head>, menü ve alt bilgisi.

PWA için gereken parçalar (viewport, manifest, ikonlar, service worker)
burada tek yerde tutulur; docs/ altındaki manifest.webmanifest, sw.js ve
assets/ klasörü statik dosyalardır ve publish() tarafından silinmez.
"""

import json
from html import escape
from pathlib import Path

NEWSLETTER_CONFIG = Path(__file__).resolve().parents[2] / "config" / "newsletter.json"

NAV_ITEMS = [
    ("index", "index.html", "Güncel"),
    ("archive", "archive.html", "Arşiv"),
    ("search", "search.html", "Arama"),
]

# Mobil alt menü ikonları (çizgi, temanın vurgu rengini alır).
_ICON_PATHS = {
    "index": '<rect x="4" y="4" width="16" height="16" rx="1.5"/><path d="M8 9h8M8 13h8M8 17h5"/>',
    "archive": '<rect x="3.5" y="4.5" width="17" height="4" rx="1"/><path d="M5 8.5V19a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8.5M10 12.5h4"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/>',
}


def _icon(key: str) -> str:
    return (
        '<svg class="tab-icon" viewBox="0 0 24 24" width="22" height="22" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[key]}</svg>'
    )


def page_head(title: str, path: str = "", description: str | None = None) -> str:
    description = description or "Türkçe ve İngilizce haber bülteni. Gelişmeleri ve orijinal kaynakları tek yerde okuyun."
    canonical = "https://mithdreamer.github.io/ai-news-system/" + path
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <meta name="theme-color" content="#fdfdfc">
    <meta name="description" content="{escape(description)}">
    <link rel="canonical" href="{escape(canonical)}">
    <meta property="og:title" content="{escape(title)} | AI Haber">
    <meta property="og:description" content="{escape(description)}">
    <meta property="og:url" content="{escape(canonical)}">
    <meta property="og:type" content="website">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="default">
    <meta name="apple-mobile-web-app-title" content="AI Haber">
    <title>{escape(title)} | AI Haber</title>
    <link rel="manifest" href="manifest.webmanifest">
    <link rel="icon" href="assets/icons/favicon-32.png" type="image/png">
    <link rel="apple-touch-icon" href="assets/icons/apple-touch-icon.png">
    <link rel="stylesheet" href="assets/css/news.css">
    <script src="assets/js/news.js" defer></script>
</head>
<body>
"""


def site_nav(active: str, edition_stamp: str = "") -> str:
    links = []
    tabs = []
    for key, href, label in NAV_ITEMS:
        current = ' class="active" aria-current="page"' if key == active else ""
        links.append(f'<a href="{href}"{current}>{label}</a>')
        tabs.append(f'<a href="{href}"{current}>{_icon(key)}<span>{label}</span></a>')

    mobile_subscribe = '<a class="mobile-subscribe" href="#bulten">Abone ol</a>' if buttondown_username() else ""
    if edition_stamp:
        utility_subscribe = '<a class="utility-subscribe" href="#bulten">Abone ol</a>' if buttondown_username() else ""
        utility = f'<details class="reader-utility"><summary aria-label="Diğer işlemler"><svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/></svg></summary><div class="utility-menu">{utility_subscribe}<button id="edition-search-open" class="install-btn" type="button">Bu bültende ara</button><button id="install-btn" class="install-btn" type="button" hidden>Uygulamayı yükle</button><button id="ios-install-open" class="install-btn" type="button" hidden>Ana ekrana ekle</button></div></details>'
    else:
        utility = mobile_subscribe + '<button id="install-btn" class="install-btn" type="button" hidden>Uygulamayı yükle</button>'
    return f"""
<a class="skip-link" href="#content">İçeriğe geç</a>
<header class="site-header">
    <div class="header-inner">
        <a class="brand" href="index.html" aria-label="AI Haber"><svg class="edition-mark" aria-hidden="true" viewBox="0 0 36 36" width="35" height="35"><rect width="36" height="36" fill="currentColor"/><g fill="none" stroke="#fdfdfc" stroke-width="2.5" stroke-linecap="square"><path d="M7 26 15 9 22 26 M10 19h9 M26 12h3 M25 19h4 M25 26h4"/></g></svg><span class="brand-name"><b>AI</b>haber</span></a>
        {edition_stamp}
        <nav class="nav-links" aria-label="Ana menü">{"".join(links)}</nav>
        {utility}
    </div>
</header>

<nav class="tab-bar" aria-label="Alt menü">{"".join(tabs)}</nav>
"""


def buttondown_username() -> str:
    try:
        data = json.loads(NEWSLETTER_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(data.get("buttondown_username", "")).strip()


def subscribe_box() -> str:
    """Buttondown abonelik formu; kullanıcı adı yoksa hiç gösterilmez."""

    username = buttondown_username()
    if not username:
        return ""

    action = escape(
        f"https://buttondown.com/api/emails/embed-subscribe/{username}", quote=True
    )

    return f"""
    <section id="bulten" class="subscribe-box">
        <h2>Günlük bülten</h2>
        <p>Günün öne çıkan haberleri e-postana gelsin.</p>
        <form class="subscribe-form" action="{action}" method="post" target="_blank">
            <label class="sr-only" for="bd-email">E-posta adresin</label>
            <input id="bd-email" type="email" name="email" placeholder="ornek@mail.com" autocomplete="email" required>
            <button type="submit">Abone ol</button>
        </form>
        <p class="subscribe-note">Aboneliği e-postadan onaylayabilir, istediğin zaman iptal edebilirsin.</p>
    </section>
"""


def site_footer() -> str:
    return subscribe_box() + """
    <footer class="site-footer">
        <div class="footer-inner">
            <div>AI Haber · RSS kaynaklarından otomatik derlenir</div>
            <div class="footer-links"><a href="https://github.com/mithdreamer/ai-news-system">GitHub</a> · Korhan ÖRS</div>
        </div>
    </footer>

<div id="ios-install-hint" class="ios-hint" hidden role="region" aria-label="Ana ekrana ekle">
    <div class="ios-hint-copy">
        <strong class="ios-hint-title">Ana ekrana ekle</strong>
        <span class="ios-hint-instruction">Paylaş → Ana Ekrana Ekle</span>
    </div>
    <button type="button" class="ios-hint-close" aria-label="Kapat"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button>
</div>
"""


def page_end() -> str:
    return """
</body>
</html>
"""
