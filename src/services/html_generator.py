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

CATEGORY_LABELS_EN = {
    "genel": "General", "dünya": "World", "ekonomi": "Economy",
    "teknoloji": "Technology", "gümrük": "Customs", "spor": "Sports",
}

def category_label(category: str, lang: str = "tr") -> str:
    labels = CATEGORY_LABELS_EN if lang == "en" else CATEGORY_LABELS
    return labels.get(category, category.capitalize())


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
    label = "Also:" if item.get("lang") == "en" else "Ayrıca:"
    return f'<div class="related">{label} {links}</div>'


def item_search_text(item) -> str:
    return search_fold(" ".join([
        item.get("title", ""),
        item.get("summary", ""),
        item.get("category", ""),
        category_label(item.get("category", "genel"), item.get("lang", "tr")),
        item.get("source", ""),
    ]))

def render_card(item) -> str:
    search_text = item_search_text(item)
    english = item.get("lang") == "en"
    published = format_published(item.get("published", ""))
    meta = txt(item.get("source"))
    if published:
        meta += f" · {published}"

    source_count = item.get("source_count", 1)
    badge = ""
    if source_count > 1:
        label = "sources" if english else "kaynak"
        badge = f'<span class="multi-source">{txt(source_count)} {label}</span>'

    related_html = related_links(item)

    return f"""
        <article
            class="news-card"
            data-search="{txt(search_text)}"
            data-category="{attr(item.get("category", "genel"))}"
            lang="{attr(item.get("lang", "tr"))}"
        >
            <div class="story-head">
                <h3><a href="{safe_link(item.get("link"))}" target="_blank" rel="noopener">{txt(item.get("title"))}</a></h3>
                <div class="source">{meta}{badge}</div>
            </div>
            <div class="story-description"><p>{txt(item.get("summary"))}</p>{related_html}</div>
        </article>
"""


def _top_stories(items):
    return sorted(items, key=lambda x: (x.get("source_count", 1), x.get("importance_score", 0)), reverse=True)[:1]


def _without_lead(items):
    """Manşet zaten en üstte tam haliyle duruyor; akışta tekrar gösterilmez."""
    top = _top_stories(items)
    if not top:
        return items
    lead = top[0]
    return [item for item in items if item is not lead]


def coverage_panel(lead, lang):
    """Expose actual original headlines, not constructed claims or scores."""
    related = [r for r in lead.get("related") or [] if r.get("source") and safe_link(r.get("link")) != "#"]
    if not related:
        return ""
    english = lang == "en"
    label = "Other coverage" if english else "Diğer kaynaklarda"
    show = "Compare headlines" if english else "Başlıkları karşılaştır"
    compact = "".join(
        f'<a href="{safe_link(r.get("link"))}" target="_blank" rel="noopener">{txt(r.get("source"))}</a>'
        for r in related
    )
    rows = "".join(
        f'<li><a href="{safe_link(r.get("link"))}" target="_blank" rel="noopener">'
        f'<span class="coverage-outlet">{txt(r.get("source"))}</span>'
        f'<span class="coverage-title">{txt(r.get("title") or r.get("source"))}</span></a></li>'
        for r in related
    )
    return f"""
    <aside class="coverage-rail" aria-label="{label}">
        <h3>{label}</h3>
        <div class="coverage-compact">{compact}</div>
        <details class="coverage-details" open>
            <summary>{show}</summary>
            <ul class="coverage-list">{rows}</ul>
        </details>
    </aside>"""


def _briefing(items, lang, active):
    top = _top_stories(items)
    hidden = "" if active else " hidden"
    if not top:
        return ""
    lead = top[0]
    title = txt(lead.get("title"))
    source = txt(lead.get("source"))
    source_link = f'<a href="{safe_link(lead.get("link"))}" target="_blank" rel="noopener">{source}</a>' if source and safe_link(lead.get("link")) != "#" else source
    date = format_published(lead.get("published", ""))
    source_label = "sources" if lang == "en" else "kaynak"
    badge = f'<span class="multi-source">{txt(lead.get("source_count"))} {source_label}</span>' if lead.get("source_count", 1) > 1 else ""
    kicker = "Top story" if lang == "en" else "Manşet"
    category = lead.get("category", "genel")
    coverage = coverage_panel(lead, lang)
    return f"""
<section class="edition-stories" data-brief-lang="{lang}"{hidden} lang="{lang}" aria-label="{kicker}">
    <article class="briefing-lead{' has-coverage' if coverage else ''}" data-search="{txt(item_search_text(lead))}" data-category="{attr(category)}">
        <div class="lead-content">
            <p class="briefing-kicker">{kicker} / {txt(category_label(category, lang))}</p>
            <h2><a href="{safe_link(lead.get("link"))}" target="_blank" rel="noopener">{title}</a></h2>
            <p class="lead-text">{txt(lead.get("summary"))}</p>
            <div class="card-footer"><span class="source lead-source">{source_link}</span><span class="source">{date}</span>{badge}</div>
        </div>
        {coverage}
    </article>
</section>
"""


def render_language_panel(lang, label, items, active, edition_stamp=""):
    hidden = "" if active else " hidden"
    if not items:
        message = f"Bu bültende {label} haber yok."
        return f'<section class="lang-panel" id="panel-{lang}" data-lang="{lang}" aria-label="{attr(label)} haberler"{hidden}><div class="issue-cover"><div class="issue-stamp">{edition_stamp}</div><p class="empty-state">{txt(message)}</p></div></section>'
    featured = {id(item) for item in _top_stories(items)}
    grouped = {}
    for item in items:
        grouped.setdefault(item.get("category", "genel"), []).append(item)
    all_label = "All" if lang == "en" else "Tümü"
    controls = [f'<button type="button" class="category-filter-btn active" aria-pressed="true" data-category="all">{all_label} <span class="count">{len(items)}</span></button>']
    sections = []
    for category, entries in grouped.items():
        count_label = ("story" if len(entries) == 1 else "stories") if lang == "en" else "haber"
        controls.append(f'<button type="button" class="category-filter-btn" aria-pressed="false" data-category="{attr(category)}">{txt(category_label(category, lang))} <span class="count">{len(entries)}</span></button>')
        rows = [item for item in entries if id(item) not in featured]
        if rows:
            row_count_label = ("story" if len(rows) == 1 else "stories") if lang == "en" else "haber"
            sections.append(f'<section class="category-section"><div class="category-heading"><h3 class="category-title">{txt(category_label(category, lang))}</h3><span class="category-count">{len(rows)} {row_count_label}</span></div><div class="news-list">{"".join(map(render_card, rows))}</div></section>')
    no_results = "No matching stories." if lang == "en" else "Sonuç bulunamadı."
    reset = "Clear filters" if lang == "en" else "Filtreleri temizle"
    filter_label = "Categories" if lang == "en" else "Kategori filtresi"
    # Language panel owns the headline, all category filters and all result rows.
    panel_label = "English news" if lang == "en" else "Türkçe haberler"
    single_story = ("<p class=\"single-story-note\">No other stories in this edition.</p>" if lang == "en" else "<p class=\"single-story-note\">Bu bültende başka haber yok.</p>") if len(items) == 1 else ""
    return f"""
<section class="lang-panel" id="panel-{lang}" data-lang="{lang}" lang="{lang}" aria-label="{panel_label}"{hidden}>
    <div class="issue-cover">
        <header class="issue-stamp">
            {edition_stamp}
            <div id="index-{lang}" class="issue-index">
                <div class="category-filters reading-categories" role="group" aria-label="{filter_label}">{"".join(controls)}</div>
            </div>
        </header>
        {_briefing(items, lang, True)}
    </div>
    <div class="reading-column">
    <p class="results-meta filter-status" role="status" hidden></p>
    <div class="empty-state no-results" hidden><p>{no_results}</p><button class="btn reset-filters" type="button">{reset}</button></div>
    {single_story}
    {"".join(sections)}
    </div>
</section>
"""

def generate_news_html(news_items, stats, edition_date=None):
    by_lang = {code: [] for code, _, _ in LANGUAGES}
    for item in news_items:
        lang = item.get("lang") or "tr"
        by_lang[lang if lang in by_lang else "tr"].append(item)
    languages = [(code, label) for code, label, _ in LANGUAGES]
    default_lang = "en" if by_lang["en"] and not by_lang["tr"] else "tr"
    try:
        date = datetime.strptime(str(edition_date or stats.get("generated_at", ""))[:10], "%Y-%m-%d")
        date_html = f'<time datetime="{date:%Y-%m-%d}">{issue_label(date)}</time>'
    except ValueError:
        date_html = ""
    subscribe = '<a class="edition-subscribe" href="#bulten">Bültene abone ol</a>' if buttondown_username() else ""
    tabs = ""
    if len(languages) > 1:
        buttons = "".join(
            f'<button type="button" class="lang-tab" data-lang="{code}" aria-pressed="{str(code == default_lang).lower()}">{txt(label)} <span class="count">{len(by_lang[code])}</span></button>'
            for code, label in languages
        )
        tabs = f'<div class="lang-tabs" role="group" aria-label="Haber dili">{buttons}</div>'
    title = "Günün bülteni" if edition_date else "Son bülten"
    def edition_stamp(code):
        if not date_html:
            return f'<h1 class="undated-edition">{title}</h1>'
        month_year = issue_label(date).split(" ", 1)[1] if code == "tr" else f"{date.strftime('%B')} {date.year}"
        return f'<h1><time lang="{code}" datetime="{date:%Y-%m-%d}">{date.day:02} {txt(month_year)}</time></h1>'
    panels = "".join(render_language_panel(code, label, by_lang[code], code == default_lang, edition_stamp(code)) for code, label in languages)
    return page_head(title, path=f"{edition_date}-news.html" if edition_date else "", description=f"{issue_label(date)} tarihli Türkçe ve İngilizce haber bülteni. Başlıklar, özetler ve orijinal kaynaklar." if date_html else None) + site_nav("index") + f"""
<main id="content" class="site-wrapper edition-page" tabindex="-1">
    <noscript><style>.lang-panel[hidden]{{display:block !important}} .lang-tabs,.category-filters,.feed-tools .search-box{{display:none}}</style></noscript>
    <section class="feed-tools" aria-labelledby="feed-title">
        <h2 id="feed-title" class="sr-only">Haber akışı</h2>
        <div class="edition-controls">{tabs}
        <div class="search-box">
            <svg class="search-icon" aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/></svg>
            <label class="sr-only" for="home-search-input">Bu bültende ara</label>
            <input type="search" id="home-search-input" placeholder="Bu bültende ara">
        </div>
        {subscribe}
        </div>
        {panels}
    </section>
    {site_footer()}
</main>
""" + page_end()
