from email.utils import parsedate_to_datetime
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from html import escape, unescape
import re

from services.editorial_photos import photo_figure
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

def source_line(item, lang):
    """Publisher and actual RSS publication time; never substitute ingestion time."""
    source = item.get("source") or item.get("outlet") or ""
    link = safe_link(item.get("link"))
    publisher = (f'<a href="{link}" target="_blank" rel="noopener">{txt(source)}</a>'
                 if source and link != "#" else txt(source))
    date_html = ""
    try:
        date = parsedate_to_datetime(item.get("published") or "")
        if date.tzinfo is not None:
            date = date.astimezone(ZoneInfo("Europe/Istanbul"))
            months = ("Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara") if lang == "tr" else ("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")
            date_html = f'<time datetime="{attr(date.isoformat())}" title="{attr(item.get("published"))}">{date.day} {months[date.month - 1]} · {date:%H:%M}</time>'
    except (TypeError, ValueError, AttributeError, OverflowError):
        pass
    return f'<div class="story-provenance">{publisher}{date_html}</div>' if publisher or date_html else ""


def story_sources(item, lang, include_primary=True):
    """Only disclose actual original links on request."""
    primary = []
    if include_primary and item.get("source") and safe_link(item.get("link")) != "#":
        primary = [(item.get("source"), item.get("link"), "")]
    related = [(r.get("source"), r.get("link"), r.get("title", "")) for r in item.get("related") or []
               if r.get("source") and safe_link(r.get("link")) != "#"]
    links = primary + related
    if not links:
        return ""
    return '<ul class="story-sources">' + "".join(
        f'<li><a href="{safe_link(link)}" target="_blank" rel="noopener">{txt(source)}</a>'
        f'{f"<span>{txt(title)}</span>" if title else ""}</li>'
        for source, link, title in links
    ) + '</ul>'


def story_details(item, lang, lead=False, remainder=""):
    sources = story_sources(item, lang, include_primary=False)
    summary = txt(remainder) if lead else txt(item.get("summary"))
    if not sources and not summary:
        return ""
    label = (("More" if lang == "en" else "Devamı") if remainder else ("Sources" if lang == "en" else "Kaynaklar")) if lead else ("Summary and sources" if lang == "en" else "Özet ve kaynaklar")
    icon = '<svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="m6 8 4 4 4-4"/></svg>'
    aria = label if lead else f"{label}: {txt(item.get('title'))}"
    return f'<details class="story-details{" lead-details" if lead else ""}"><summary aria-label="{aria}">{label if lead else icon}</summary><div class="story-detail-body">{f"<p>{summary}</p>" if summary else ""}{sources}</div></details>'


def render_card(item) -> str:
    lang = item.get("lang", "tr")
    photo = photo_figure(item, lang)
    return f"""
        <article class="news-card{" has-editorial-photo" if photo else ""}" data-search="{txt(item_search_text(item))}" data-category="{attr(item.get("category", "genel"))}" lang="{attr(lang)}">
            <h3><a href="{safe_link(item.get("link"))}" target="_blank" rel="noopener">{txt(item.get("title"))}</a></h3>
            {photo}
            {source_line(item, lang)}
            {story_details(item, lang)}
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


def _briefing(items, lang, active):
    top = _top_stories(items)
    if not top:
        return ""
    lead = top[0]
    following = _without_lead(items)[:3]
    hidden = "" if active else " hidden"
    category = lead.get("category", "genel")
    # Show an exact complete first sentence only when a long summary has further sentences.
    summary = str(lead.get("summary") or "")
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", summary, maxsplit=1) if len(summary) > 170 else [summary]
    preview, remainder = (sentences[0], sentences[1]) if len(sentences) == 2 and len(sentences[0]) >= 65 else (summary, "")
    photo = photo_figure(lead, lang, lead=True)
    return f"""
<section class="edition-stories" data-brief-lang="{lang}"{hidden} lang="{lang}">
    <article class="briefing-lead" data-search="{txt(item_search_text(lead))}" data-category="{attr(category)}">
        <p class="briefing-kicker">{"Lead story" if lang == "en" else "Manşet"}</p>
        <h2><a href="{safe_link(lead.get("link"))}" target="_blank" rel="noopener">{txt(lead.get("title"))}</a></h2>
        <div class="lead-story-body{" has-editorial-photo" if photo else ""}">{photo}<p class="lead-text">{txt(preview)}</p></div>
        <div class="lead-provenance-wrap">{source_line(lead, lang)}{story_details(lead, lang, lead=True, remainder=remainder)}</div>
    </article>
    {f'<aside class="briefing-side"><h2>{"Other stories" if lang == "en" else "Diğer haberler"}</h2>{"".join(map(render_card, following))}</aside>' if following else ""}
</section>
"""


def category_select(lang, items, active):
    options = [f'<option value="all">{"All stories" if lang == "en" else "Tüm haberler"}</option>']
    for category in dict.fromkeys(item.get("category", "genel") for item in items):
        options.append(f'<option value="{attr(category)}">{txt(category_label(category, lang))}</option>')
    label = "Category" if lang == "en" else "Kategori"
    cats = [("all", "All stories" if lang == "en" else "Tüm haberler")] + [(category, category_label(category, lang)) for category in dict.fromkeys(item.get("category", "genel") for item in items)]
    buttons = "".join(f'<button class="edition-category" type="button" data-category="{attr(key)}" aria-pressed="{"true" if key == "all" else "false"}">{txt(name)}</button>' for key, name in cats)
    return f'<div class="category-picker" data-lang="{lang}" lang="{lang}"{" " if active else " hidden"}><div class="desktop-categories" role="group" aria-label="{label}">{buttons}</div><select class="category-select" data-lang="{lang}" lang="{lang}" aria-label="{label}">{"".join(options)}</select></div>'


def render_language_panel(lang, label, items, active):
    hidden = "" if active else " hidden"
    panel_label = "English news" if lang == "en" else "Türkçe haberler"
    if not items:
        message = f"Bu bültende {label} haber yok."
        return f'<section class="lang-panel" id="panel-{lang}" data-lang="{lang}" lang="{lang}" aria-label="{panel_label}"{hidden}><p class="empty-state edition-empty">{txt(message)}</p></section>'
    featured = {id(item) for item in _top_stories(items) + _without_lead(items)[:3]}
    grouped = {}
    for item in items:
        grouped.setdefault(item.get("category", "genel"), []).append(item)
    sections = []
    for category, entries in grouped.items():
        rows = [item for item in entries if id(item) not in featured]
        if rows:
            sections.append(f'<section class="category-section"><h3 class="category-title">{txt(category_label(category, lang))}</h3><div class="news-list">{"".join(map(render_card, rows))}</div></section>')
    no_results = "No matching stories." if lang == "en" else "Sonuç bulunamadı."
    reset = "Clear filters" if lang == "en" else "Filtreleri temizle"
    single_story = ("<p class='single-story-note'>No other stories in this edition.</p>" if lang == "en" else "<p class='single-story-note'>Bu bültende başka haber yok.</p>") if len(items) == 1 else ""
    return f"""
<section class="lang-panel" id="panel-{lang}" data-lang="{lang}" lang="{lang}" aria-label="{panel_label}"{hidden}>
    {_briefing(items, lang, True)}
    <div class="reading-column">
    <p class="sr-only filter-status" role="status" hidden></p>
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
    title = "Günün bülteni" if edition_date else "Son bülten"
    if date_html:
        tr_date = issue_label(date)
        en_date = f"{date.day:02} {date.strftime('%B')} {date.year}"
        stamp = f'<time class="masthead-date" datetime="{date:%Y-%m-%d}" data-tr="{attr(tr_date)}" data-en="{attr(en_date)}">{txt(en_date if default_lang == "en" else tr_date)}</time>'
    else:
        stamp = '<span class="masthead-date" data-tr="Son bülten" data-en="Latest edition">Son bülten</span>'
    options = "".join(f'<button type="button" class="lang-tab" data-lang="{code}" lang="{code}" aria-label="{("English" if code == "en" else "Türkçe")}" aria-pressed="{("true" if code == default_lang else "false")}">{code.upper()}</button>' for code, _ in languages)
    categories = "".join(category_select(code, by_lang[code], code == default_lang) for code, _ in languages)
    panels = "".join(render_language_panel(code, label, by_lang[code], code == default_lang) for code, label in languages)
    # Yalnızca ana sayfa: news.js daha yeni bülten çıktıysa sayfayı yeniler.
    edition_attr = "" if edition_date else f' data-edition="{attr(str(stats.get("generated_at", "")))}"'
    return page_head(title, path=f"{edition_date}-news.html" if edition_date else "", description=f"{issue_label(date)} tarihli Türkçe ve İngilizce haber bülteni. Başlıklar, özetler ve orijinal kaynaklar." if date_html else None) + site_nav("index", stamp) + f"""
<main id="content" class="site-wrapper edition-page" tabindex="-1"{edition_attr}>
    <noscript><style>.lang-panel[hidden]{{display:block !important}} .edition-controls{{display:none}}</style></noscript>
    <section class="feed-tools" aria-labelledby="feed-title">
        <h1 id="feed-title" class="sr-only">Haber akışı</h1>
        <div class="edition-controls">
            {categories}
            <div class="lang-tabs" role="group" aria-label="Haber dili">{options}</div>
            <div class="edition-search" hidden><div class="search-box"><label class="sr-only" for="home-search-input">Bu bültende ara</label><input type="search" id="home-search-input" placeholder="Bu bültende ara"><button type="button" id="edition-search-close" aria-label="Aramayı kapat">×</button></div></div>
        </div>
        {panels}
    </section>
    {site_footer()}
</main>
""" + page_end()
