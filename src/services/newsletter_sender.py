import html
import os
import re
from datetime import datetime
from typing import Any

import requests

BUTTONDOWN_EMAILS_URL = "https://api.buttondown.com/v1/emails"

# Bültendeki bölüm sırası ve renkleri. Hepsi beyaz yazıyla okunacak kadar koyudur.
CATEGORY_COLORS = {
    "genel": "#475569",
    "dünya": "#1d4ed8",
    "ekonomi": "#15703c",
    "teknoloji": "#6d28d9",
    "gümrük": "#a14a08",
    "spor": "#b91c1c",
}

# Gmail yaklaşık 102 KB'tan uzun maillerin sonunu keser; hedef, pay bırakarak 96 KB.
MAX_EMAIL_BYTES = 96 * 1024
# 02.01.2027'de ulaşan mailden ölçüldü: Buttondown çerçevesi ~12 KB ekliyor, her
# etikete de satır içi stil yazıyor (etiket başına ~24 bayt).
WRAPPER_BYTES = 12_500
BYTES_PER_TAG = 24


def estimated_email_size(newsletter_html: str) -> int:
    """Mailin Buttondown'dan geçtikten sonraki yaklaşık HTML boyutu (bayt)."""

    body = extract_body(newsletter_html)
    tags = len(re.findall(r"<[a-z]", body))
    return len(body.encode("utf-8")) + tags * BYTES_PER_TAG + WRAPPER_BYTES


def build_newsletter_html(
    categorized_news: list[dict[str, Any]],
    stats: dict[str, Any],
) -> str:
    """Gmail'in kesmeyeceği en uzun bülteni üretir.

    Sığmazsa yalnızca kalabalık kategoriler kısalır: her kategoride en fazla
    `limit` haber kalır, geri kalanı için siteye bağlantı verilir.
    """

    page = render_newsletter(categorized_news)
    limit = len(categorized_news)
    while limit > 1 and estimated_email_size(page) > MAX_EMAIL_BYTES:
        limit -= 1
        page = render_newsletter(categorized_news, limit)
    return page


def render_newsletter(
    categorized_news: list[dict[str, Any]],
    limit: int | None = None,
) -> str:
    """Single-column bulletin: one card per story, color-coded by category."""

    from services.html_generator import category_label, format_published
    from urllib.parse import urlsplit

    def text(value):
        return html.escape(html.unescape(str(value or "")), quote=True)

    def link(value):
        try:
            url = urlsplit(str(value or "").strip())
            if url.scheme in ("http", "https") and url.hostname:
                return html.escape(str(value).strip(), quote=True)
        except ValueError:
            pass
        return ""

    def category_of(item):
        category = str(item.get("category") or "genel").strip().lower()
        return category if category in CATEGORY_COLORS else "genel"

    def story(item, lang, large=False):
        color = CATEGORY_COLORS[category_of(item)]
        title = text(item.get("title") or ("Untitled story" if lang == "en" else "Başlıksız haber"))
        href = link(item.get("link"))
        source = text(item.get("source") or ("Read source" if lang == "en" else "Kaynağı oku"))
        # The source name is the one deliberate click target. A client may recolor or
        # underline it without turning the complete headline into a wall of blue text.
        source_html = f'<a class="ed-link" href="{href}" style="color:#862f32;font-weight:bold;text-decoration:underline">{source}</a>' if href else source
        published = format_published(item.get("published", ""))
        meta = " · ".join(filter(None, [source_html, published]))
        related = []
        for entry in item.get("related") or []:
            href = link(entry.get("link"))
            if href:
                label = text(entry.get("source") or ("Source" if lang == "en" else "Kaynak"))
                related.append(f'<a class="ed-link" href="{href}" style="color:#862f32">{label}</a>')
        if related:
            meta += f'<br>{"Also:" if lang == "en" else "Ayrıca:"} {" · ".join(related)}'
        # Explicitly sized inline divs avoid provider/client default margins on h2/h3.
        # Heading roles restore the structure for clients that support ARIA.
        level, font_size = ("2", 23) if large else ("3", 18)
        kicker = ""
        if large:
            label = "Top story" if lang == "en" else "Öne çıkan"
            kicker = (
                f'<div style="margin-bottom:10px"><span style="display:inline-block;background-color:{color};color:#ffffff;'
                f'border-radius:4px;padding:3px 9px;font-size:12px;line-height:1.5;font-weight:bold">'
                f'{label} · {text(category_label(category_of(item), lang))}</span></div>'
            )
        summary = text(item.get("summary"))
        if summary:
            summary = f'<div class="ed-summary" style="color:#3c4046;line-height:1.55;margin-bottom:12px">{summary}</div>'
        # Each story is one bordered cell followed by a spacer row, so cards stay apart
        # even in clients that drop border-radius. Keep this markup small: it repeats
        # for every story and Gmail clips long emails.
        return (
            f'<tr><td lang="{lang}" class="ed-card" style="background-color:#ffffff;color:#202124;border:1px solid #d5d9de;border-left:5px solid {color};border-radius:8px;padding:16px">'
            f'{kicker}'
            f'<div role="heading" aria-level="{level}" style="color:inherit;font:bold {font_size}px/1.3 Georgia,serif;margin-bottom:8px">{title}</div>'
            f'{summary}'
            f'<div class="ed-meta" style="color:#55595f;font-size:13px;line-height:1.6">{meta}</div>'
            f'</td></tr>{spacer}'
        )

    spacer = '<tr><td style="border:0;padding:0;height:14px;line-height:14px;font-size:0">&nbsp;</td></tr>'
    grouped = {"tr": [], "en": []}
    for item in categorized_news:
        grouped["en" if item.get("lang") == "en" else "tr"].append(item)
    site_url = link(os.getenv("NEWSLETTER_SITE_URL", "https://mithdreamer.github.io/ai-news-system/")) or "https://mithdreamer.github.io/ai-news-system/"
    sections = []
    for lang, items in grouped.items():
        label = "Türkçe" if lang == "tr" else "English"
        if not items:
            sections.append(f'<tr><td class="ed-meta" style="padding:16px 0;color:#55595f;font-size:14px">{"Bu bültende Türkçe haber yok." if lang == "tr" else "Bu bültende İngilizce haber yok."}</td></tr>')
            continue
        sections.append(f'<tr><td lang="{lang}" class="ed-rule" style="border:0;border-bottom:2px solid #202124;padding:12px 0 6px;font-size:20px;line-height:1.3;font-weight:bold">{label}</td></tr>{spacer}')
        lead = max(items, key=lambda x:(x.get("source_count") or 1, x.get("importance_score") or 0))
        sections.append(story(lead, lang, True))
        categories = {}
        for item in items:
            if item is lead:
                continue
            categories.setdefault(category_of(item), []).append(item)
        for category, color in CATEGORY_COLORS.items():
            entries = categories.get(category)
            if not entries:
                continue
            sections.append(
                f'<tr><td lang="{lang}" style="border:0;background-color:{color};color:#ffffff;border-radius:6px;padding:8px 14px">'
                f'<div role="heading" aria-level="2" style="color:#ffffff;font-family:Arial,sans-serif;font-size:16px;line-height:1.4;font-weight:bold">{text(category_label(category, lang))}</div>'
                f'</td></tr>{spacer}'
            )
            # Haberler önem sırasında gelir; kısaltınca en önemliler kalır.
            shown = entries[:limit]
            sections.extend(story(item, lang) for item in shown)
            hidden = len(entries) - len(shown)
            if hidden:
                more = f"{hidden} more on the website" if lang == "en" else f"{hidden} haber daha sitede"
                sections.append(
                    f'<tr><td lang="{lang}" class="ed-meta" style="border:0;padding:0 0 18px;color:#55595f;font-size:14px">'
                    f'<a class="ed-link" href="{site_url}" style="color:#862f32;font-weight:bold;text-decoration:underline">{more}</a></td></tr>'
                )

    # Buttondown extracts the body into its own email wrapper. Do not add an outer
    # background, border, or horizontal inset: the provider can already be narrow.
    # Buttondown's .email-container stays white in dark mode, so the dark rules paint it
    # and our own table; otherwise light headings would land on a white background.
    # Inline critical layout and typography survive clients that strip style blocks.
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>AI Haber</title></head>
<body style="margin:0;padding:0">
<style>
@media (prefers-color-scheme:dark) {{
 .email-container,.ed-paper {{ background-color:#121314 !important; }}
 .ed-paper,.ed-paper td {{ color:#f2f2f2 !important; }}
 .ed-paper .ed-card {{ background-color:#1e2023 !important;border-top-color:#45484d !important;border-right-color:#45484d !important;border-bottom-color:#45484d !important; }}
 .ed-paper .ed-summary {{ color:#d9dbde !important; }}
 .ed-paper .ed-meta {{ color:#c3c5c8 !important; }}
 .ed-paper .ed-accent,.ed-paper .ed-link {{ color:#efb2b4 !important; }}
 .ed-paper .ed-rule {{ border-color:#85888c !important; }}
}}
</style>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" class="ed-paper" style="width:100%;border:0;background:transparent;color:#202124;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5">
<tr><td align="center" style="border:0;padding:0">
<!--[if mso]><table role="presentation" width="600"><tr><td><![endif]-->
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;border:0;border-collapse:separate;background:transparent;table-layout:fixed;color:inherit;font:15px/1.5 Arial,Helvetica,sans-serif;overflow-wrap:break-word">
<tr><td style="padding:5px 0 12px">
<div style="font-size:13px;line-height:1.5"><strong class="ed-accent" style="color:#862f32">AI Haber</strong> &nbsp;<a class="ed-link" style="color:#862f32;text-decoration:underline" href="{site_url}">Web'de oku</a></div>
</td></tr>
{"".join(sections)}
<tr><td class="ed-meta" style="padding:14px 0;color:#55595f;font-size:12px;line-height:1.5">RSS kaynaklarından otomatik derlenir. <a class="ed-link" style="color:#862f32;text-decoration:underline" href="{site_url}">Bülten ve arşiv</a></td></tr>
</table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>"""


def newsletter_subject() -> str:
    return f"Günün Haberleri - {datetime.now().strftime('%d.%m.%Y')}"


def extract_body(document: str) -> str:
    """Tam HTML belgesinden <body> içeriğini alır (Buttondown kendi şablonunu sarar)."""

    match = re.search(r"<body[^>]*>(.*)</body>", document, re.S)
    return match.group(1).strip() if match else document


def send_with_buttondown(api_key: str, subject: str, newsletter_html: str) -> dict[str, Any]:
    """Bülteni Buttondown'daki tüm onaylı abonelere gönderir.

    BUTTONDOWN_STATUS=draft ile yalnızca taslak oluşturulur (test için).
    """

    status = os.getenv("BUTTONDOWN_STATUS", "about_to_send")
    body = "<!-- buttondown-editor-mode: fancy -->\n" + extract_body(newsletter_html)

    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "application/json",
    }

    if status == "about_to_send":
        # Yeni API sürümlerinde bir anahtarla ilk gerçek gönderimde zorunlu.
        headers["X-Buttondown-Live-Dangerously"] = "true"

    print(f"Buttondown API çağrısı yapılıyor (status={status})...")

    response = requests.post(
        BUTTONDOWN_EMAILS_URL,
        headers=headers,
        json={"subject": subject, "body": body, "status": status},
        timeout=30,
    )

    if response.status_code >= 400:
        raise RuntimeError(
            f"Buttondown hata {response.status_code}: {response.text[:500]}"
        )

    data = response.json()
    result = {
        "provider": "buttondown",
        "id": data.get("id"),
        "status": data.get("status"),
    }
    print("Buttondown cevabı:", result)
    return result


def send_with_resend(api_key: str, subject: str, newsletter_html: str) -> dict[str, Any]:
    """Bülteni NEWSLETTER_TO'daki tek alıcıya Resend ile gönderir."""

    import resend

    recipient = os.getenv("NEWSLETTER_TO")
    sender = os.getenv(
        "NEWSLETTER_FROM",
        "AI News <onboarding@resend.dev>",
    )

    if not recipient:
        raise RuntimeError("NEWSLETTER_TO tanımlı değil.")

    resend.api_key = api_key

    params: resend.Emails.SendParams = {
        "from": sender,
        "to": [recipient],
        "subject": subject,
        "html": newsletter_html,
    }

    print("Resend API çağrısı yapılıyor...")

    response = resend.Emails.send(params)

    print("Resend cevabı:", response)

    return response


def send_newsletter(
    categorized_news: list[dict[str, Any]],
    stats: dict[str, Any],
) -> dict[str, Any]:
    """Bülteni gönderir.

    BUTTONDOWN_API_KEY varsa tüm abonelere Buttondown ile,
    yoksa RESEND_API_KEY ile yalnızca NEWSLETTER_TO adresine gider.
    """

    subject = newsletter_subject()
    newsletter_html = build_newsletter_html(categorized_news, stats)

    buttondown_key = os.getenv("BUTTONDOWN_API_KEY")
    if buttondown_key:
        return send_with_buttondown(buttondown_key, subject, newsletter_html)

    resend_key = os.getenv("RESEND_API_KEY")
    if resend_key:
        return send_with_resend(resend_key, subject, newsletter_html)

    raise RuntimeError("BUTTONDOWN_API_KEY veya RESEND_API_KEY tanımlı değil.")
