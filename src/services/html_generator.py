from email.utils import parsedate_to_datetime
from html import escape, unescape

from services.page_shell import page_head, site_nav, site_footer, page_end


CATEGORY_LABELS = {
    "genel": "Genel",
    "dünya": "Dünya",
    "ekonomi": "Ekonomi",
    "teknoloji": "Teknoloji",
    "gümrük": "Gümrük",
    "spor": "Spor",
}

STAT_SKIP_KEYS = {"toplam_haber", "generated_at"}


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


def generate_news_html(news_items, stats):
    generated_at = stats.get("generated_at", "")
    total = stats.get("toplam_haber", len(news_items))

    html = page_head("Günün Haberleri")
    html += site_nav("index")

    html += f"""
<main class="site-wrapper">
    <section class="hero">
        <h1>Günün Haberleri</h1>
        <p>{total} haber · Son güncelleme: {escape(str(generated_at))}</p>
    </section>

    <div class="search-box">
        <input
            type="search"
            id="home-search-input"
            placeholder="Güncel haberlerde ara..."
            aria-label="Güncel haberlerde ara"
        >
    </div>
"""

    grouped_news = {}
    for item in news_items:
        grouped_news.setdefault(item.get("category", "genel"), []).append(item)

    html += """
    <div class="category-filters" role="toolbar" aria-label="Kategori filtresi">
        <button class="category-filter-btn active" data-category="all">Tümü</button>
"""
    for category, items in grouped_news.items():
        html += (
            f'        <button class="category-filter-btn" data-category="{attr(category)}">'
            f'{escape(category_label(category))} <span class="count">{len(items)}</span></button>\n'
        )
    html += "    </div>\n"

    html += """
    <div class="stats-grid">
"""
    html += f"""
        <div class="stat-card stat-total">
            <strong>Toplam</strong>
            <span>{escape(str(total))}</span>
        </div>
"""
    for key, value in stats.items():
        if key in STAT_SKIP_KEYS:
            continue
        html += f"""
        <div class="stat-card">
            <strong>{escape(category_label(key))}</strong>
            <span>{escape(str(value))}</span>
        </div>
"""
    html += """
    </div>
"""

    top_news = sorted(
        news_items,
        key=lambda x: x.get("importance_score", 0),
        reverse=True
    )[:5]

    html += """
    <section class="featured" id="featured">
        <h2>🔥 Öne Çıkan Haberler</h2>
        <ul class="featured-list">
"""
    for item in top_news:
        html += f"""
            <li>
                <a href="{attr(item.get("link"))}" target="_blank" rel="noopener">
                    {txt(item.get("title"))}
                </a>
            </li>
"""
    html += """
        </ul>
    </section>
"""

    for category, items in grouped_news.items():
        html += f"""
    <section class="category-section" data-category="{attr(category)}">
        <h2 class="category-title">{escape(category_label(category))}</h2>
"""
        for item in items:
            search_text = " ".join([
                item.get("title", ""),
                item.get("summary", ""),
                item.get("category", ""),
                item.get("source", ""),
            ])
            # Türkçe küçük harf: tarayıcıdaki toLocaleLowerCase("tr") ile aynı sonuç
            search_text = unescape(search_text).replace("İ", "i").replace("I", "ı").lower()

            published = format_published(item.get("published", ""))
            meta = txt(item.get("source"))
            if published:
                meta += f" · {published}"

            html += f"""
        <article
            class="news-card"
            data-search="{txt(search_text)}"
            data-category="{attr(item.get("category", "genel"))}"
        >
            <h3>{txt(item.get("title"))}</h3>
            <p>{txt(item.get("summary"))}</p>
            <div class="source">{meta}</div>
            <a href="{attr(item.get("link"))}" target="_blank" rel="noopener">Haberi Oku</a>
        </article>
"""
        html += """
    </section>
"""

    html += """
    <p id="no-results" class="empty-state" hidden>Aramanıza uygun haber bulunamadı.</p>
"""
    html += site_footer()
    html += "</main>\n"
    html += page_end()

    return html
