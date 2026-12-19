from datetime import datetime, timedelta, timezone

import feedparser
import requests

from utils.config_loader import load_rss_sources
from utils.logger import get_logger

logger = get_logger()

REQUEST_TIMEOUT = 20  # saniye
MAX_AGE_DAYS = 3      # bundan eski haberler bayat sayılır ve alınmaz
USER_AGENT = (
    "Mozilla/5.0 (compatible; AIHaberBot/1.0; "
    "+https://github.com/mithdreamer/ai-news-system)"
)


def _entry_time(entry):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc)


def _download_feed(url):
    """
    Feed'i requests ile indirir: zaman aşımı olur ve bazı siteler
    (ör. Habertürk) feedparser'ın varsayılan isteğini reddettiği için
    tarayıcı benzeri bir User-Agent gönderilir.
    """
    last_error = None

    # Bağlantı ara sıra koparsa (AA'da görüldü) bir kez daha dene
    for _attempt in range(2):
        try:
            response = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return feedparser.parse(response.content)
        except requests.RequestException as error:
            last_error = error

    raise last_error


def fetch_news(limit_per_source=10):

    all_news = []
    oldest_allowed = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)

    rss_sources = load_rss_sources()

    print("Yüklenen kaynaklar:", ", ".join(s["name"] for s in rss_sources))

    for source in rss_sources:

        name = source["name"]
        logger.info(f"RSS çekiliyor: {name}")

        try:
            feed = _download_feed(source["url"])
        except Exception as error:
            logger.warning(f"RSS alınamadı: {name} -> {error}")
            print(f"UYARI: {name} alınamadı: {error}")
            continue

        if not feed.entries:
            logger.warning(f"RSS boş geldi: {name}")
            print(f"UYARI: {name} hiç haber döndürmedi")
            continue

        fresh_entries = []
        stale_count = 0

        for entry in feed.entries:
            published_at = _entry_time(entry)
            if published_at and published_at < oldest_allowed:
                stale_count += 1
                continue
            fresh_entries.append(entry)

        if stale_count and not fresh_entries:
            logger.warning(f"RSS bayat: {name} ({stale_count} haberin hepsi {MAX_AGE_DAYS} günden eski)")
            print(f"UYARI: {name} bayat, son {MAX_AGE_DAYS} günde haber yok")

        print(f"{name}: {len(feed.entries)} haber, {len(fresh_entries)} güncel")
        logger.info(f"RSS tamamlandı: {name} ({len(fresh_entries)} güncel haber)")

        for rank, entry in enumerate(fresh_entries[:limit_per_source]):

            all_news.append(
                {
                    "source": name,
                    # Aynı yayın kuruluşunun farklı akışları (AA Güncel / AA Ekonomi)
                    # haber gruplamada tek kaynak sayılır
                    "outlet": source.get("outlet", name),
                    "lang": source.get("lang", "tr"),
                    "source_category": source.get("category", ""),
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", ""),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "fetched_at": datetime.now().isoformat(),
                    "feed_rank": rank,  # kaynağın kendi sırasındaki yeri (0 = en üstte)
                }
            )

    return all_news
