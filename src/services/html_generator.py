from email.utils import parsedate_to_datetime
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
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
        date = parsedate_to_datetime(value)
        if date.tzinfo is not None:
            date = date.astimezone(ZoneInfo("Europe/Istanbul"))
        return date.strftime("%d.%m.%Y %H:%M")
    except (TypeError, ValueError):
        return ""


def txt(value) -> str:
    """RSS'ten gelen metni (olası &amp; gibi varlıklarla) güvenle HTML'e yazar."""
    return escape(unescape(str(value or "")), quote=True)


def attr(value) -> str:
    return escape(str(value or ""), quote=True)


def safe_link(value):
    try:
        url = urlsplit(str(value or "").strip())
        if url.scheme in ("https", "http") and url.hostname:
            return attr(value)
    except ValueError:
        pass
    return "#"


def issue_label(date):
    months = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
              "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
    return f"{date.day} {months[date.month - 1]} {date.year}"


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


def related_links(item) -> str:
    """Aynı haberi veren diğer kaynakların linkleri."""
    related = item.get("related") or []
    if not related:
        return ""
    links = " · ".join(
        f'<a href="{safe_link(r.get("link"))}" target="_blank" rel="noopener" title="{txt(r.get("title"))}">{txt(r.get("source"))}</a>'
        for r in related
    )
    return f'<div class="related">Ayrıca: {links}</div>'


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
        badge = f'<span class="multi-source" title="Bu haberi {attr(source_count)} farklı kaynak verdi">{txt(source_count)} kaynak</span>'

    related_html = related_links(item)

    return f"""
        <article
            class="news-card"
            data-search="{txt(search_text)}"
            data-category="{attr(item.get("category", "genel"))}"
            lang="{attr(item.get("lang", "tr"))}"
        >
            {badge}
            <p class="category-label">{txt(category_label(item.get("category", "genel")))}</p>
            <h3>{txt(item.get("title"))}</h3>
            <p>{txt(item.get("summary"))}</p>
            <div class="source">{meta}</div>
            {related_html}
            <a class="read-btn" href="{safe_link(item.get("link"))}" target="_blank" rel="noopener">{read_label}</a>
        </article>
"""


def _top_stories(items):
    return sorted(items, key=lambda x: (x.get("source_count", 1), x.get("importance_score", 0)), reverse=True)[:5]


def _without_lead(items):
    """Manşet zaten en üstte tam haliyle duruyor; akışta tekrar gösterilmez."""
    top = _top_stories(items)
    if not top:
        return items
    lead = top[0]
    return [item for item in items if item is not lead]


def _briefing(items, lang, active):
    top = _top_stories(items)
    hidden = "" if active else " hidden"
    if not top:
        return f'<section class="edition-stories" data-brief-lang="{lang}"{hidden}><p class="empty-state">Bu bültende haber bulunmuyor.</p></section>'
    lead, *remaining = top
    title = txt(lead.get("title"))
    source = txt(lead.get("source"))
    date = format_published(lead.get("published", ""))
    meta = " · ".join(part for part in (source, date) if part)
    links = "".join(
        f'<li class="briefing-item"><article><span class="briefing-rank" aria-hidden="true">{i}</span>'
        f'<div class="briefing-copy"><p class="source">{txt(item.get("source"))}</p>'
        f'<h3 lang="{lang}"><a href="{safe_link(item.get("link"))}" target="_blank" rel="noopener">{txt(item.get("title"))}</a></h3>'
        '</div></article></li>' for i, item in enumerate(remaining, 2)
    )
    side = f'<aside class="briefing-side"><h2 class="briefing-side-title">Kısa kısa</h2><ol class="briefing-list">{links}</ol></aside>' if links else ""
    badge = f' · {txt(lead.get("source_count"))} kaynak' if lead.get("source_count", 1) > 1 else ""
    return f"""
<section class="edition-stories" data-brief-lang="{lang}"{hidden} aria-label="Öne çıkan haberler">
    <div class="briefing-shell">
        <article class="briefing-lead">
            <p class="briefing-kicker">MANŞET · {txt(category_label(lead.get("category", "genel")))}</p>
            <h2 lang="{lang}">{title}</h2>
            <p lang="{lang}">{txt(lead.get("summary"))}</p>
            <div class="card-footer"><span class="source">{meta}{badge}</span>
            <a class="read-link" href="{safe_link(lead.get("link"))}" target="_blank" rel="noopener">Haberi oku</a></div>
            {related_links(lead)}
        </article>
        {side}
    </div>
</section>
"""


def render_language_panel(lang, label, items, active):
    grouped = {}
    for item in items:
        grouped.setdefault(item.get("category", "genel"), []).append(item)
    hidden = "" if active else " hidden"
    controls = [f'<button type="button" class="category-filter-btn active" aria-pressed="true" data-category="all">Tümü <span class="count">{len(items)}</span></button>']
    sections = []
    for category, entries in grouped.items():
        controls.append(f'<button type="button" class="category-filter-btn" aria-pressed="false" data-category="{attr(category)}">{txt(category_label(category))} <span class="count">{len(entries)}</span></button>')
        sections.append(f'<section class="category-section"><div class="category-heading"><h3 class="category-title">{txt(category_label(category))}</h3><span class="category-count">{len(entries)} haber</span></div><div class="news-list">{"".join(map(render_card, entries))}</div></section>')
    return f"""
<section class="lang-panel" id="panel-{lang}" data-lang="{lang}" aria-label="{attr(label)} haberler"{hidden}>
    <div class="category-filters" role="group" aria-label="Kategori filtresi">{"".join(controls)}</div>
    <p class="empty-state no-results" role="status"{' hidden' if items else ''}>Sonuç bulunamadı.</p>
    {"".join(sections)}
</section>
"""


def generate_news_html(news_items, stats, edition_date=None):
    by_lang = {code: [] for code, _, _ in LANGUAGES}
    for item in news_items:
        lang = item.get("lang") or "tr"
        by_lang[lang if lang in by_lang else "tr"].append(item)
    languages = [(code, label) for code, label, _ in LANGUAGES if by_lang[code]] or [("tr", "Türkçe")]
    try:
        date = datetime.strptime(str(edition_date or stats.get("generated_at", ""))[:10], "%Y-%m-%d")
        date_html = f'<time datetime="{date:%Y-%m-%d}">{issue_label(date)}</time>'
    except ValueError:
        date_html = ""
    subscribe = '<a class="edition-subscribe" href="#bulten">Bültene abone ol</a>' if buttondown_username() else ""
    tabs = ""
    if len(languages) > 1:
        buttons = "".join(
            f'<button type="button" class="lang-tab" data-lang="{code}" aria-pressed="{str(i == 0).lower()}">{txt(label)} <span class="count">{len(by_lang[code])}</span></button>'
            for i, (code, label) in enumerate(languages)
        )
        tabs = f'<div class="lang-tabs" role="group" aria-label="Haber dili">{buttons}</div>'
    title = "Günün bülteni" if edition_date else "Son bülten"
    briefs = "".join(_briefing(by_lang[code], code, i == 0) for i, (code, _) in enumerate(languages))
    panels = "".join(render_language_panel(code, label, _without_lead(by_lang[code]), i == 0) for i, (code, label) in enumerate(languages))
    return page_head(title) + site_nav("index") + f"""
<main id="content" class="site-wrapper" tabindex="-1">
    <header class="hero">
        <div><p class="hero-date">HABER BÜLTENİ</p><h1>{title}</h1></div>
        <div class="edition-meta">{date_html}<span>{len(news_items)} haber</span>{subscribe}</div>
    </header>
    {tabs}
    {briefs}
    <section class="feed-tools" aria-labelledby="feed-title">
        <h2 id="feed-title">Haber akışı</h2>
        <div class="search-box">
            <span class="search-icon" aria-hidden="true">Ara</span>
            <label class="sr-only" for="home-search-input">Bu bültende ara</label>
            <input type="search" id="home-search-input" placeholder="Bu bültende ara">
        </div>
        {panels}
    </section>
    {site_footer()}
</main>
""" + page_end()
