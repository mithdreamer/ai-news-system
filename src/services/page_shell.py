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
    ("index", "index.html", "Güncel", "📰"),
    ("archive", "archive.html", "Arşiv", "🗂️"),
    ("search", "search.html", "Arama", "🔎"),
]


def page_head(title: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <meta name="theme-color" content="#2563EB">
    <meta name="description" content="Her gün otomatik derlenen güncel haberler.">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="default">
    <meta name="apple-mobile-web-app-title" content="AI Haber">
    <title>{escape(title)} — AI Haber</title>
    <link rel="manifest" href="manifest.webmanifest">
    <link rel="icon" href="assets/icons/favicon-32.png" type="image/png">
    <link rel="apple-touch-icon" href="assets/icons/apple-touch-icon.png">
    <link rel="stylesheet" href="assets/css/news.css">
    <script src="assets/js/news.js" defer></script>
</head>
<body>
"""


def site_nav(active: str) -> str:
    top_links = ""
    tab_links = ""

    for key, href, label, icon in NAV_ITEMS:
        current = ' aria-current="page"' if key == active else ""
        top_links += f'<a href="{href}"{current}>{label}</a>\n'
        tab_links += (
            f'<a href="{href}"{current}>'
            f'<span class="tab-icon" aria-hidden="true">{icon}</span>'
            f'<span>{label}</span></a>\n'
        )

    return f"""
<header class="site-nav">
    <div class="nav-inner">
        <a class="brand" href="index.html">
            <img src="assets/icons/icon-192.png" alt="" width="28" height="28">
            <span>AI Haber</span>
        </a>
        <nav class="top-links">
            {top_links}
        </nav>
        <button id="install-btn" class="install-btn" hidden>Uygulamayı yükle</button>
    </div>
</header>

<nav class="tab-bar" aria-label="Ana menü">
    {tab_links}
</nav>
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
        <h2>📬 Günlük bülten</h2>
        <p>Günün öne çıkan haberleri her sabah e-postana gelsin.</p>
        <form class="subscribe-form" action="{action}" method="post" target="_blank">
            <label class="visually-hidden" for="bd-email">E-posta adresin</label>
            <input id="bd-email" type="email" name="email" placeholder="ornek@mail.com" autocomplete="email" required>
            <button type="submit">Abone ol</button>
        </form>
        <p class="subscribe-note">Onay e-postasındaki linke tıklayınca abonelik başlar. Her bültenin altında tek tıkla abonelikten çıkabilirsin.</p>
    </section>
"""


def site_footer() -> str:
    return subscribe_box() + """
    <footer class="site-footer">
        <div class="inner">
            <div>AI Haber — otomatik derlenir</div>
            <div><a href="https://github.com/mithdreamer/ai-news-system">GitHub</a> · Korhan ÖRS</div>
        </div>
    </footer>

<div id="ios-install-hint" class="ios-hint" hidden>
    Ana ekrana eklemek için Paylaş <span aria-hidden="true">⎋</span> menüsünden
    <strong>“Ana Ekrana Ekle”</strong>yi seçin.
    <button type="button" class="ios-hint-close" aria-label="Kapat">✕</button>
</div>
"""


def page_end() -> str:
    return """
</body>
</html>
"""
