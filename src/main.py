from pathlib import Path
from datetime import datetime

from services.news_fetcher import fetch_news
from services.news_cleaner import clean_news
from services.news_filter import filter_news
from services.news_categorizer import add_categories
from services.story_clusterer import cluster_news, select_stories
from services.statistics import generate_statistics
from services.script_generator import generate_news_script
from services.html_generator import generate_news_html
from services.editorial_photos import generate_photo_credits_html
from services.search_page import generate_search_page
from services.archive_generator import generate_archive, generate_search_index, rebuild_archive_pages
from services.publisher import publish
from services.newsletter_sender import send_newsletter
from services.newsletter_schedule import istanbul_now, mark_newsletter_sent, newsletter_due

from utils.file_helper import save_json, save_text
from utils.logger import get_logger
import os


PROJECT_ROOT = Path(__file__).resolve().parent.parent



def main():
    logger = get_logger()
    today = datetime.now().strftime("%Y-%m-%d")

    logger.info("Uygulama başlatıldı")
    print("AI Haber Yayın Sistemi başlatıldı...")

    # Ortak haberleri yakalayabilmek için her kaynaktan geniş çekilir,
    # sayfada her kaynaktan yine en fazla 10 tek kaynaklı haber kalır.
    news_items = fetch_news(limit_per_source=30)
    cleaned_news = clean_news(news_items)
    filtered_news = filter_news(cleaned_news)
    categorized_news = add_categories(filtered_news)
    stories = cluster_news(categorized_news)
    categorized_news = select_stories(stories, per_source=10)
    multi_source = sum(1 for s in categorized_news if s.get("source_count", 1) > 1)
    print(f"{len(filtered_news)} haber -> {len(stories)} hikâye, "
          f"{len(categorized_news)} gösterilecek ({multi_source} tanesi birden çok kaynakta)")

    stats = generate_statistics(categorized_news)
    script = generate_news_script(categorized_news)
    html = generate_news_html(categorized_news, stats)
   

    latest_json_file = PROJECT_ROOT / "data" / "raw" / "latest-news.json"
    archive_json_file = PROJECT_ROOT / "data" / "raw" / f"{today}-news.json"

    latest_stats_file = PROJECT_ROOT / "data" / "stats" / "latest-statistics.json"
    archive_stats_file = PROJECT_ROOT / "data" / "stats" / f"{today}-statistics.json"

    latest_script_file = PROJECT_ROOT / "outputs" / "scripts" / "daily-news-script.txt"
    archive_script_file = PROJECT_ROOT / "outputs" / "scripts" / f"{today}-script.txt"

    latest_html_file = PROJECT_ROOT / "outputs" / "html" / "index.html"
    archive_html_file = PROJECT_ROOT / "outputs" / "html" / f"{today}-news.html"
    archive_page_file = PROJECT_ROOT / "outputs" / "html" / "archive.html"


    save_json(categorized_news, latest_json_file)
    save_json(categorized_news, archive_json_file)

    save_json(stats, latest_stats_file)
    save_json(stats, archive_stats_file)

    save_text(script, latest_script_file)
    save_text(script, archive_script_file)

    public_stats_file = (
    PROJECT_ROOT
    / "outputs"
    / "html"
    / "data"
    / "stats"
    / "latest-statistics.json"
    )
    public_stats_file.parent.mkdir(
    parents=True,
    exist_ok=True
    )
    search_index_file = (
    PROJECT_ROOT
    / "data"
    / "index"
    / "search-index.json"
)
    public_search_index_file = (
    PROJECT_ROOT
    / "outputs"
    / "html"
    / "data"
    / "index"
    / "search-index.json"
)
            

    save_json(stats, public_stats_file)
    save_text(html, latest_html_file)
    save_text(generate_news_html(categorized_news, stats, edition_date=today), archive_html_file)
    save_text(html, latest_html_file.parent / "daily-news.html")
    save_text(generate_search_page(), latest_html_file.parent / "search.html")
    save_text(generate_photo_credits_html(), latest_html_file.parent / "photo-credits.html")

    rebuilt = rebuild_archive_pages(PROJECT_ROOT, skip_dates={today})
    print(f"{rebuilt} arşiv sayfası güncel kurallarla yeniden üretildi.")

    archive_html = generate_archive(PROJECT_ROOT)
    search_index = generate_search_index(PROJECT_ROOT)

    save_json(search_index, public_search_index_file)
    save_json(search_index, search_index_file)
    save_text(archive_html, archive_page_file)

    publish(PROJECT_ROOT)

    send_newsletter_enabled = os.getenv("SEND_NEWSLETTER")
    print("SEND_NEWSLETTER değeri:", repr(send_newsletter_enabled))

    if send_newsletter_enabled == "true":
        marker = PROJECT_ROOT / "data" / "newsletter-last-sent.txt"
        now = istanbul_now()
        force = os.getenv("FORCE_NEWSLETTER") == "true"

        if newsletter_due(marker, now, force):
            print("Newsletter gönderme aşamasına girildi.")
            try:
                email_result = send_newsletter(categorized_news, stats)
                mark_newsletter_sent(marker, now)
                print("Bülten gönderildi:", email_result)
            except Exception as error:
                # Mail hatası siteyi durdurmasın; workflow yayından sonra hata verir
                # ve sonraki çalıştırma göndermeyi yeniden dener.
                logger.error(f"Bülten gönderilemedi: {error}")
                print(f"::error::Bülten gönderilemedi: {error}")
                if os.getenv("GITHUB_OUTPUT"):
                    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                        output.write("newsletter_failed=true\n")
        else:
            print("Bülten atlandı: saat 08:00 olmadı ya da bugünkü bülten zaten gitti.")
    else:
        print("Newsletter gönderimi kapalı.")

    print("\n--- HABER İSTATİSTİKLERİ ---")
    for key, value in stats.items():
        print(f"{key}: {value}")

    logger.info(f"{len(news_items)} adet ham haber çekildi")
    logger.info(f"{len(filtered_news)} adet filtrelenmiş haber kaydedildi")
    logger.info(f"HTML oluşturuldu: {latest_html_file}")
    logger.info(f"Yayın klasörü güncellendi: {PROJECT_ROOT / 'docs'}")

    print("Haberler çekildi.")
    print(f"Ham haber sayısı: {len(news_items)}")
    print(f"Filtrelenmiş haber sayısı: {len(filtered_news)}")
    print(f"Güncel HTML: {latest_html_file}")
    print(f"Arşiv HTML: {archive_html_file}")
    print(f"Arşiv Sayfası: {archive_page_file}")
    print(f"Search Index: {search_index_file}")
    print("Yayın klasörü güncellendi:", PROJECT_ROOT / "docs")


if __name__ == "__main__":
    main()