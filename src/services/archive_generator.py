from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
import json

from services.page_shell import page_head, site_nav, site_footer, page_end
from services.html_generator import issue_label, generate_news_html
from html import escape
from services.news_categorizer import detect_category, detect_language


def generate_archive(project_root):

    raw_folder = (
        project_root
        / "data"
        / "raw"
    )

    archive_files = []

    for file in raw_folder.glob("*-news.json"):

        if file.name == "latest-news.json":
            continue

        archive_files.append(file)

    archive_files.sort(reverse=True)

    html = page_head("Haber Arşivi", "archive.html", "Tarihe göre geçmiş haber bültenleri.")
    html += site_nav("archive")
    html += """
<main id="content" class="site-wrapper" tabindex="-1">
    <section class="hero hero-small">
        <h1>Haber Arşivi</h1>
        <p>En yeni bültenden başlayarak.</p>
    </section>

    <ul class="archive-list">
"""

    for file in archive_files:

        date_name = (
            file.stem
            .replace("-news", "")
        )

        try:
            label = issue_label(datetime.strptime(date_name, "%Y-%m-%d"))
        except ValueError:
            label = date_name

        html += f"""
        <li class="archive-entry">
            <a href="{escape(date_name, quote=True)}-news.html">
                <span>{escape(label)}</span>
                <span class="chevron" aria-hidden="true">›</span>
            </a>
        </li>
"""

    html += """
    </ul>
"""
    html += site_footer()
    html += "</main>\n"
    html += page_end()

    return html

STALE_AFTER = timedelta(days=7)


def is_stale(item) -> bool:
    """
    Yayın tarihi, çekildiği andan 7 günden eskiyse haber bayattır
    (ör. artık güncellenmeyen eski CNN feed'inden gelen 2023 haberleri).
    """
    try:
        published = parsedate_to_datetime(item.get("published", ""))
        fetched = datetime.fromisoformat(item.get("fetched_at", ""))
    except (TypeError, ValueError):
        return False
    if published.tzinfo is not None:
        published = published.astimezone().replace(tzinfo=None)
    return fetched - published > STALE_AFTER


def generate_search_index(project_root):

    raw_folder = project_root / "data" / "raw"

    all_news = []
    seen_links = set()

    for file in raw_folder.glob("*-news.json"):

        try:
            with open(file, "r", encoding="utf-8") as f:
                news = json.load(f)

                if isinstance(news, list):

                    for item in news:

                        link = item.get("link", "").strip()

                        if not link:
                            continue

                        if link in seen_links:
                            continue

                        seen_links.add(link)

                        if is_stale(item):
                            continue

                        # Eski günlerin haberleri de güncel kurallarla kategorilensin
                        item["lang"] = detect_language(item)
                        item["category"] = detect_category(item)

                        all_news.append(item)

        except Exception as e:
            print(f"Hata: {file.name} -> {e}")

    return all_news

def rebuild_archive_pages(project_root, skip_dates=()):
    """Geçmiş günlerin sayfalarını kayıtlı ham veriden yeniden üretir.

    Arşiv sayfaları üretildikleri günün kurallarıyla donmuş kalıyordu;
    her çalıştırmada güncel kategori kuralları ve tasarımla yenilenir.
    """
    raw_folder = project_root / "data" / "raw"
    stats_folder = project_root / "data" / "stats"
    html_folder = project_root / "outputs" / "html"
    html_folder.mkdir(parents=True, exist_ok=True)

    rebuilt = 0
    for file in sorted(raw_folder.glob("*-news.json")):
        date_name = file.name.removesuffix("-news.json")
        if date_name == "latest" or date_name in skip_dates:
            continue
        try:
            datetime.strptime(date_name, "%Y-%m-%d")
            items = json.loads(file.read_text(encoding="utf-8"))
            if not isinstance(items, list):
                continue
            items = [item for item in items if isinstance(item, dict)]
            for item in items:
                item["lang"] = detect_language(item)
                item["category"] = detect_category(item)

            stats_file = stats_folder / f"{date_name}-statistics.json"
            stats = {}
            if stats_file.exists():
                stats = json.loads(stats_file.read_text(encoding="utf-8"))

            page = generate_news_html(items, stats, edition_date=date_name)
            (html_folder / f"{date_name}-news.html").write_text(page, encoding="utf-8")
            rebuilt += 1
        except (OSError, ValueError, TypeError, AttributeError) as error:
            print(f"Arşiv sayfası yeniden üretilemedi ({file.name}): {error}")

    return rebuilt
