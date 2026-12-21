from email.utils import parsedate_to_datetime
from html import escape, unescape

from services.page_shell import page_head, site_nav, site_footer, page_end, buttondown_username


CATEGORY_LABELS = {
    "genel": "Genel",
    "dünya": "Dünya",
    "ekonomi": "Ekonomi",
    "teknoloji": "Teknoloji",
    "gümrük": "Gümrük",
    "spor": "Spor",
}

def category_label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category.capitalize())


def format_published(value: str) -> str:
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).strftime("%d.%m.%Y %H:%M")
    except (TypeError, ValueError):
        return ""


def txt(value) -> str:
    """RSS'ten gelen metni (olası &amp; gibi varlıklarla) güvenle HTML'e yazar."""
    return escape(unescape(str(value or "")), quote=True)


def attr(value) -> str:
    return escape(str(value or ""), quote=True)


LANGUAGES = [
    ("tr", "Türkçe", ""),
    ("en", "İngilizce", ""),
]


def search_fold(text: str) -> str:
    """
    Arama için metni sadeleştirir: Türkçe küçük harf, ardından ı -> i.
    Tarayıcıdaki searchFold() ile aynı sonucu verir; böylece "ai", "AI",
    "iran", "İRAN" yazımları eşleşir.
    """
    text = unescape(text or "").replace("İ", "i").replace("I", "ı").lower()
    return text.replace("\u0307", "").replace("ı", "i")


def render_card(item) -> str:
    search_text = search_fold(" ".join([
        item.get("title", ""),
        item.get("summary", ""),
        item.get("category", ""),
        item.get("source", ""),
    ]))

    published = format_published(item.get("published", ""))
    meta = txt(item.get("source"))
    if published:
        meta += f" · {published}"

    read_label = "Haberi Oku" if item.get("lang", "tr") == "tr" else "Haberi Oku (EN)"

    source_count = item.get("source_count", 1)
    badge = ""
    if source_count > 1:
        badge = f'<span class="multi-source" title="Bu haberi {source_count} farklı kaynak verdi">{source_count} kaynak</span>'

    related_html = ""
    related = item.get("related") or []
    if related:
        links = " · ".join(
            f'<a href="{attr(r.get("link"))}" target="_blank" rel="noopener" title="{txt(r.get("title"))}">{txt(r.get("source"))}</a>'
            for r in related
        )
        related_html = f'<div class="related">Ayrıca: {links}</div>'

    return f"""
        <article
            class="news-card"
            data-search="{txt(search_text)}"
            data-category="{attr(item.get("category", "genel"))}"
            lang="{attr(item.get("lang", "tr"))}"
        >
            {badge}
            <h3>{txt(item.get("title"))}</h3>
            <p>{txt(item.get("summary"))}</p>
            <div class="source">{meta}</div>
            {related_html}
            <a class="read-btn" href="{attr(item.get("link"))}" target="_blank" rel="noopener">{read_label}</a>
        </article>
"""


def render_language_panel(lang, label, items, active) -> str:
    grouped_news = {}
    for item in items:
        grouped_news.setdefault(item.get("category", "genel"), []).append(item)

    hidden = "" if active else " hidden"
    html = f"""
    <section class="lang-panel" data-lang="{lang}" aria-label="{escape(label)} haberler"{hidden}>
        <div class="category-filters" role="toolbar" aria-label="Kategori filtresi">
            <button class="category-filter-btn active" data-category="all">Tümü <span class="count">{len(items)}</span></button>
"""
    for category, category_items in grouped_news.items():
        html += (
            f'            <button class="category-filter-btn" data-category="{attr(category)}">'
            f'{escape(category_label(category))} <span class="count">{len(category_items)}</span></button>\n'
        )
    html += "        </div>\n"

    # Önce kaç kaynağın verdiği, sonra önem puanı
    top_news = sorted(
        items,
        key=lambda x: (x.get("source_count", 1), x.get("importance_score", 0)),
        reverse=True
    )[:5]

    html += """
        <section class="featured">
            <h2>🔥 Öne Çıkan Haberler</h2>
            <ul class="featured-list">
"""
    for item in top_news:
        html += f"""
                <li>
                    <a href="{attr(item.get("link"))}" target="_blank" rel="noopener">
                        {txt(item.get("title"))}
                    </a>
                    {f'<span class="multi-source">{item.get("source_count")} kaynak</span>' if item.get("source_count", 1) > 1 else ""}
                </li>
"""
    html += """
            </ul>
        </section>
"""

    for category, category_items in grouped_news.items():
        html += f"""
        <section class="category-section" data-category="{attr(category)}">
            <h2 class="category-title">{escape(category_label(category))}</h2>
"""
        for item in category_items:
            html += render_card(item)
        html += """
        </section>
"""

    html += """
        <p class="empty-state no-results" hidden>Aramanıza uygun haber bulunamadı.</p>
    </section>
"""
    return html


def generate_news_html(news_items, stats):
    generated_at = stats.get("generated_at", "")
    total = len(news_items)

    by_lang = {code: [] for code, _, _ in LANGUAGES}
    for item in news_items:
        by_lang.setdefault(item.get("lang", "tr"), []).append(item)

    languages = [(code, label, flag) for code, label, flag in LANGUAGES if by_lang.get(code)]
    if not languages:
        languages = [LANGUAGES[0]]

    subscribe_link = (
        ' · <a href="#bulten">📬 Bültene abone ol</a>' if buttondown_username() else ""
    )

    html = page_head("Günün Haberleri")
    html += site_nav("index")

    html += f"""
<main class="site-wrapper">
    <section class="hero">
        <h1>Günün Haberleri</h1>
        <p>{total} haber · Son güncelleme: {escape(str(generated_at))}{subscribe_link}</p>
    </section>
"""

    if len(languages) > 1:
        html += """
    <div class="lang-tabs" role="tablist" aria-label="Haber dili">
"""
        for index, (code, label, _) in enumerate(languages):
            selected = "true" if index == 0 else "false"
            html += (
                f'        <button class="lang-tab" role="tab" data-lang="{code}" aria-selected="{selected}">'
                f'{escape(label)} '
                f'<span class="count">{len(by_lang[code])}</span></button>\n'
            )
        html += "    </div>\n"

    html += """
    <div class="search-box">
        <input
            type="search"
            id="home-search-input"
            placeholder="Güncel haberlerde ara..."
            aria-label="Güncel haberlerde ara"
        >
    </div>
"""

    for index, (code, label, _) in enumerate(languages):
        html += render_language_panel(code, label, by_lang.get(code, []), active=index == 0)

    html += site_footer()
    html += "</main>\n"
    html += page_end()

    return html
