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

    def headline(item, large=False):
        title = text(item.get("title") or "Başlıksız haber")
        href = link(item.get("link"))
        style = "color:inherit;text-decoration:underline"
        return f'<a href="{href}" style="{style}">{title}</a>' if href else f'<span style="{style}">{title}</span>'

    def story(item, lang, large=False):
        source_count = item.get("source_count", 1)
        count = f'{source_count} {"sources" if lang == "en" else "kaynak"}' if isinstance(source_count, int) and source_count > 1 else ""
        meta = " · ".join(filter(None, [text(item.get("source")), text(category_label(item.get("category") or "genel", lang)) if large else "", format_published(item.get("published", "")), text(count)]))
        related = []
        for entry in item.get("related") or []:
            href = link(entry.get("link"))
            if href:
                related.append(f'<a style="color:inherit" href="{href}">{text(entry.get("source"))}</a>')
        related_html = f'<p class="ed-meta" style="color:#59534b;font-size:12px;margin:7px 0 0">{"Also:" if lang == "en" else "Ayrıca:"} {" · ".join(related)}</p>' if related else ""
        heading = "h2" if large else "h3"
        font = "bold 27px" if large else "bold 21px"
        return f'<tr><td lang="{lang}" style="border-bottom:1px solid #d7d1c4;padding:13px 0"><{heading} style="color:#894337;margin:0 0 6px;font:{font}/1.18 Georgia,serif">{headline(item,large)}</{heading}><p class="ed-meta" style="color:#59534b;font-size:12px;margin:0 0 6px">{meta}</p><p style="margin:0">{text(item.get("summary"))}</p>{related_html}</td></tr>'

    grouped = {"tr": [], "en": []}
    for item in categorized_news:
        grouped["en" if item.get("lang") == "en" else "tr"].append(item)
    total = len(categorized_news)
    site_url = link(os.getenv("NEWSLETTER_SITE_URL", "https://mithdreamer.github.io/ai-news-system/")) or "https://mithdreamer.github.io/ai-news-system/"
    sections = []
    for lang, items in grouped.items():
        label = "Türkçe" if lang == "tr" else "English"
        if not items:
            sections.append(f'<tr><td class="ed-meta" style="padding:16px 0;color:#59534b;font-size:14px">{"Bu bültende Türkçe haber yok." if lang == "tr" else "Bu bültende İngilizce haber yok."}</td></tr>')
            continue
        sections.append(f'<tr><td lang="{lang}" class="ed-rule ed-accent" style="padding:14px 0 6px;border-top:2px solid #894337;color:#894337;font-size:12px;font-weight:bold;letter-spacing:1px">{label} · {len(items)} {"stories" if lang == "en" else "haber"}</td></tr>')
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
            sections.append(f'<tr><td lang="{lang}" class="ed-rule" style="padding:21px 0 6px;border-bottom:1px solid #d7d1c4"><h2 class="ed-accent" style="color:#894337;font:bold 14px/1.4 Arial,sans-serif;margin:0">{text(category_label(category, lang))} <span class="ed-meta" style="color:#59534b;font-weight:normal">· {len(entries)}</span></h2></td></tr>')
            sections.extend(story(item, lang) for item in entries)

    # Buttondown extracts the body and adds its own sender/subscribe/unsubscribe chrome.
    # Keep base colors and dimensions inline; clients which support media queries can use
    # the color-adjusted body styles. Do not add a second marketing banner or footer.
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>AI Haber</title></head>
<body style="margin:0;padding:0;background:#f7f4ec">
<style>
.ed-paper h2 a,.ed-paper h3 a {{ text-decoration-thickness:1px; text-underline-offset:3px; }}
@media (prefers-color-scheme: dark) {{
 .ed-paper {{ background-color:#24231f !important; color:#f2ece1 !important; }}
 .ed-title, .ed-body {{ color:#f2ece1 !important; }}
 .ed-meta {{ color:#cbc2b2 !important; }}
 .ed-accent,.ed-link,.ed-paper h2,.ed-paper h3 {{ color:#edb3a0 !important; }}
 .ed-rule,.ed-paper td {{ border-color:#655b50 !important; }}
}}
</style>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" class="ed-paper" bgcolor="#f7f4ec" style="width:100%;background:#f7f4ec;color:#25231f;font:15px/1.6 Arial,Helvetica,sans-serif">
<tr><td align="center" style="padding:0 12px">
<!--[if mso]><table role="presentation" width="600"><tr><td><![endif]-->
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;font:15px/1.6 Arial,sans-serif;color:inherit">
<tr><td style="padding:10px 0 13px">
<p class="ed-meta" style="color:#59534b;margin:0;font-size:13px;line-height:1.6"><strong class="ed-accent" style="color:#894337">AI Haber</strong> · {total} haber · <a class="ed-link" style="color:#894337;text-decoration:underline" href="{site_url}">Web'de oku</a></p>
</td></tr>
{"".join(sections)}
<tr><td class="ed-meta ed-rule" style="border-top:2px solid #d7d1c4;padding:18px 0 24px;color:#59534b;font-size:12px;line-height:1.5">RSS kaynaklarından otomatik derlenir. <a class="ed-link" style="color:#894337;text-decoration:underline" href="{site_url}">Bülten ve arşiv</a></td></tr>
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
