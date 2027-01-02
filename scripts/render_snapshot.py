"""Rebuild the local preview from committed RSS snapshots. No network or email."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from services.archive_generator import generate_archive, generate_search_index
from services.html_generator import generate_news_html
from services.editorial_photos import generate_photo_credits_html
from services.news_categorizer import detect_language
from services.search_page import generate_search_page


def read(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def render():
    docs = ROOT / "docs"
    data = ROOT / "data"
    raw = data / "raw"
    stats = data / "stats"

    def items(path):
        return [dict(item, lang=item.get("lang") or detect_language(item)) for item in read(path, [])]

    def write(name, text):
        (docs / name).write_text("\n".join(line.rstrip() for line in text.splitlines()) + "\n", encoding="utf-8")

    latest = generate_news_html(items(raw / "latest-news.json"), read(stats / "latest-statistics.json", {}))
    write("index.html", latest)
    write("daily-news.html", latest)
    write("archive.html", generate_archive(ROOT))
    write("search.html", generate_search_page())
    write("photo-credits.html", generate_photo_credits_html())
    for file in sorted(raw.glob("*-news.json")):
        date = file.name.removesuffix("-news.json")
        if date != "latest":
            write(file.name.removesuffix(".json") + ".html", generate_news_html(
                items(file), read(stats / (date + "-statistics.json"), {}), edition_date=date
            ))
    index = generate_search_index(ROOT)
    write("data/index/search-index.json", json.dumps(index, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    render()
