from datetime import datetime
from pathlib import Path
import json

from services.page_shell import page_head, site_nav, site_footer, page_end
from services.news_categorizer import detect_category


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

    html = page_head("Haber Arşivi")
    html += site_nav("archive")
    html += """
<main class="site-wrapper">
    <section class="hero">
        <h1>Haber Arşivi</h1>
        <p>Geçmiş günlerin bültenleri</p>
    </section>

    <ul class="archive-list">
"""

    for file in archive_files:

        date_name = (
            file.stem
            .replace("-news", "")
        )

        try:
            label = datetime.strptime(date_name, "%Y-%m-%d").strftime("%d.%m.%Y")
        except ValueError:
            label = date_name

        html += f"""
        <li>
            <a href="{date_name}-news.html">
                <span>{label}</span>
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

                        # Eski günlerin haberleri de güncel kurallarla kategorilensin
                        item["category"] = detect_category(item)

                        all_news.append(item)

        except Exception as e:
            print(f"Hata: {file.name} -> {e}")

    return all_news