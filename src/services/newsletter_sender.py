import html
import os
import re
from datetime import datetime
from typing import Any

import requests

BUTTONDOWN_EMAILS_URL = "https://api.buttondown.com/v1/emails"


def build_newsletter_html(
    categorized_news: list[dict[str, Any]],
    stats: dict[str, Any],
) -> str:
    """Single-column editorial bulletin; all stories and original links are retained."""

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

    def story(item, lang, large=False):
        title = text(item.get("title") or ("Untitled story" if lang == "en" else "Başlıksız haber"))
        href = link(item.get("link"))
        source = text(item.get("source") or ("Read source" if lang == "en" else "Kaynağı oku"))
        # The source name is the one deliberate click target. A client may recolor or
        # underline it without turning the complete headline into a wall of blue text.
        source_html = f'<a href="{href}" style="color:inherit;text-decoration:underline">{source}</a>' if href else source
        published = format_published(item.get("published", ""))
        meta = " · ".join(filter(None, [source_html, published]))
        related = []
        for entry in item.get("related") or []:
            related_href = link(entry.get("link"))
            if related_href:
                publisher = text(entry.get("source") or ("Source" if lang == "en" else "Kaynak"))
                related.append((related_href, publisher))
        if related:
            # All original destinations remain in the email itself. Keep publisher
            # names available to assistive tech without repeating a long source list.
            # A single additional source gets a literal label; groups get short links.
            other = "Other source" if lang == "en" else "Diğer kaynak"
            others = "Other sources" if lang == "en" else "Diğer kaynaklar"
            if len(related) == 1:
                destination, publisher = related[0]
                extra = (f'<a href="{destination}" title="{publisher}" '
                         f'aria-label="{other}: {publisher}" style="color:inherit;text-decoration:underline">{other}</a>')
            else:
                options = []
                for number, (destination, publisher) in enumerate(related, 1):
                    options.append(
                        f'<a href="{destination}" title="{publisher}" '
                        f'aria-label="{other} {number}: {publisher}" '
                        f'style="color:inherit;text-decoration:underline;display:inline-block;padding:0 4px">{number}</a>')
                extra = f'{others}: {" ".join(options)}'
            meta += " · " + extra
        heading = "h2" if large else "h3"
        font_size = 23 if large else 20
        # Explicitly sized inline divs avoid provider/client default margins on h2/h3.
        # Heading roles restore the structure for clients that support ARIA.
        level = "2" if heading == "h2" else "3"
        return (
            f'<tr><td lang="{lang}" class="ed-rule" style="color:#202124;border-bottom:1px solid #d6d6d6;padding:15px 0">'
            f'<div role="heading" aria-level="{level}" style="color:inherit;font:bold {font_size}px/1.32 Georgia,serif;margin-bottom:6px">{title}</div>'
            f'<div class="ed-meta" style="color:#55595f;font-size:13px;line-height:1.5;margin-bottom:7px">{meta}</div>'
            f'{text(item.get("summary"))}'
            '</td></tr>'
        )

    grouped = {"tr": [], "en": []}
    for item in categorized_news:
        grouped["en" if item.get("lang") == "en" else "tr"].append(item)
    site_url = link(os.getenv("NEWSLETTER_SITE_URL", "https://mithdreamer.github.io/ai-news-system/")) or "https://mithdreamer.github.io/ai-news-system/"
    sections = []
    for lang, items in grouped.items():
        label = "Türkiye" if lang == "tr" else "English"
        if not items:
            sections.append(f'<tr><td class="ed-meta" style="padding:16px 0;color:#55595f;font-size:14px">{"Bu bültende Türkçe haber yok." if lang == "tr" else "Bu bültende İngilizce haber yok."}</td></tr>')
            continue
        section_name = "Türkiye, Türkçe kaynaklar" if lang == "tr" else "English news"
        sections.append(f'<tr><td lang="{lang}" class="ed-rule ed-accent" style="padding:13px 0 5px;border-top:2px solid #862f32;color:#862f32;font-size:15px;font-weight:bold"><div role="heading" aria-level="1" aria-label="{section_name}">{label}</div></td></tr>')
        lead = max(items, key=lambda x:(x.get("source_count") or 1, x.get("importance_score") or 0))
        sections.append(story(lead, lang, True))
        categories = {}
        for item in items:
            if item is lead:
                continue
            category = str(item.get("category") or "genel").strip().lower()
            if category not in ("genel", "dünya", "ekonomi", "teknoloji", "gümrük", "spor"):
                category = "genel"
            categories.setdefault(category, []).append(item)
        for category, entries in categories.items():
            sections.append(f'<tr><td lang="{lang}" class="ed-rule" style="padding:12px 0 3px"><div role="heading" aria-level="2" class="ed-accent" style="color:#862f32;font-family:Arial,sans-serif;font-size:14px;line-height:1.4;font-weight:bold">{text(category_label(category, lang))}</div></td></tr>')
            sections.extend(story(item, lang) for item in entries)

    # Buttondown extracts the body into its own email wrapper. Do not add a second
    # background, border, or horizontal inset: the provider can already be narrow.
    # Inline critical layout and typography survive clients that strip style blocks.
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>AI Haber</title></head>
<body style="margin:0;padding:0">
<style>
@media (prefers-color-scheme:dark) {{
 .ed-paper,.ed-paper td {{ color:#f2f2f2 !important; }}
 .ed-paper .ed-meta,.ed-paper .ed-meta a {{ color:#c3c5c8 !important; }}
 .ed-paper .ed-accent,.ed-paper .ed-link {{ color:#efb2b4 !important; }}
 .ed-rule {{ border-color:#57595c !important; }}
}}
</style>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" class="ed-paper" style="width:100%;border:0;background:transparent;color:#202124;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5">
<tr><td align="center" style="border:0;padding:0">
<!--[if mso]><table role="presentation" width="600"><tr><td><![endif]-->
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;border:0;background:transparent;table-layout:fixed;color:inherit;font:15px/1.5 Arial,Helvetica,sans-serif;overflow-wrap:break-word">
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
