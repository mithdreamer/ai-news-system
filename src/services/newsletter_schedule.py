"""Bültenin günde bir kez, sabah 08:00'den sonra gitmesini sağlar.

Site günde birkaç kez güncellenir ve GitHub zamanlayıcısı saatlerce gecikebilir.
Bu yüzden hangi zamanlamanın çalıştığına değil, bugünün bülteninin gidip
gitmediğine bakılır: 08:00'den sonraki ilk çalıştırma gönderir, diğerleri atlar.
"""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ISTANBUL = ZoneInfo("Europe/Istanbul")
SEND_HOUR = 8


def istanbul_now() -> datetime:
    return datetime.now(ISTANBUL)


def newsletter_due(marker: Path, now: datetime, force: bool = False) -> bool:
    if force:
        return True
    if now.hour < SEND_HOUR:
        return False
    last_sent = marker.read_text(encoding="utf-8").strip() if marker.exists() else ""
    return last_sent != now.strftime("%Y-%m-%d")


def mark_newsletter_sent(marker: Path, now: datetime) -> None:
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(now.strftime("%Y-%m-%d") + "\n", encoding="utf-8")
