"""
Tüm üretilen sayfaların ortak <head>, menü ve alt bilgisi.

PWA için gereken parçalar (viewport, manifest, ikonlar, service worker)
burada tek yerde tutulur; docs/ altındaki manifest.webmanifest, sw.js ve
assets/ klasörü statik dosyalardır ve publish() tarafından silinmez.
"""

from html import escape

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


def site_footer() -> str:
    return """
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
