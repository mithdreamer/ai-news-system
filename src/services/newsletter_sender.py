import html
import os
import re
from datetime import datetime
from typing import Any
from collections import Counter

import requests

BUTTONDOWN_EMAILS_URL = "https://api.buttondown.com/v1/emails"


def build_newsletter_html(
    categorized_news: list[dict[str, Any]],
    stats: dict[str, Any],
) -> str:
    """Haberleri kategorilere ayırarak profesyonel HTML bülteni oluşturur."""

    category_settings = {
        "teknoloji": {
            "label": "Teknoloji",
            "icon": "🤖",
            "color": "#2563eb",
            "background": "#eff6ff",
        },
        "ekonomi": {
            "label": "Ekonomi",
            "icon": "💰",
            "color": "#047857",
            "background": "#ecfdf5",
        },
        "dünya": {
            "label": "Dünya",
            "icon": "🌍",
            "color": "#4338ca",
            "background": "#eef2ff",
        },
        "spor": {
            "label": "Spor",
            "icon": "⚽",
            "color": "#b91c1c",
            "background": "#fef2f2",
        },
        "gümrük": {
            "label": "Gümrük",
            "icon": "🛃",
            "color": "#c2410c",
            "background": "#fff7ed",
        },
        "genel": {
            "label": "Genel",
            "icon": "📰",
            "color": "#374151",
            "background": "#f3f4f6",
        },
    }

    normalized_news: list[dict[str, Any]] = []
    grouped_news: dict[str, list[dict[str, Any]]] = {}

    for item in categorized_news:
        category = str(
            item.get("category", "genel")
        ).strip().lower()

        if category not in category_settings:
            category = "genel"

        normalized_item = {
            **item,
            "normalized_category": category,
        }

        normalized_news.append(normalized_item)

        grouped_news.setdefault(category, [])
        grouped_news[category].append(normalized_item)

    category_counts = Counter(
        item["normalized_category"]
        for item in normalized_news
    )

    category_order = [
        "teknoloji",
        "ekonomi",
        "dünya",
        "spor",
        "gümrük",
        "genel",
    ]

    summary_cards: list[str] = []

    total_news = len(normalized_news)

    summary_cards.append(
        f"""
        <td style="padding: 4px;" width="__CARD_WIDTH__">
            <div style="
                background-color: #111827;
                border-radius: 10px;
                color: #ffffff !important;
                padding: 12px 4px;
                text-align: center;
            ">
                <div style="
                    color: #ffffff !important;
                    font-size: 22px;
                    font-weight: 700;
                    line-height: 1;
                ">
                    {total_news}
                </div>

                <div style="
                    color: #ffffff !important;
                    font-size: 11px;
                    margin-top: 7px;
                    opacity: 0.85;
                ">
                    Toplam
                </div>
            </div>
        </td>
        """
    )

    for category_key in category_order:
        count = category_counts.get(category_key, 0)

        if count == 0:
            continue

        settings = category_settings[category_key]

        summary_cards.append(
            f"""
            <td style="padding: 4px;" width="__CARD_WIDTH__">
                <div style="
                    background-color: {settings["background"]};
                    border-radius: 10px;
                    color: {settings["color"]} !important;
                    padding: 12px 4px;
                    text-align: center;
                ">
                    <div style="
                        font-size: 20px;
                        line-height: 1;
                    ">
                        {settings["icon"]}
                    </div>

                    <div style="
                        color: {settings["color"]} !important;
                        font-size: 18px;
                        font-weight: 700;
                        margin-top: 6px;
                    ">
                        {count}
                    </div>

                    <div style="
                        color: {settings["color"]} !important;
                        font-size: 11px;
                        margin-top: 5px;
                    ">
                        {settings["label"]}
                    </div>
                </div>
            </td>
            """
        )

    card_width = f"{100 // len(summary_cards)}%"
    summary_cards = [
        card.replace("__CARD_WIDTH__", card_width)
        for card in summary_cards
    ]

    category_sections: list[str] = []

    for category_key in category_order:
        category_news = grouped_news.get(category_key, [])

        if not category_news:
            continue

        settings = category_settings[category_key]
        news_cards: list[str] = []

        for item in category_news:
            title = html.escape(
                str(item.get("title", "Başlıksız haber"))
            )

            summary = html.escape(
                str(item.get("summary", ""))
            )

            url = html.escape(
                str(item.get("link", "#")),
                quote=True,
            )

            source = html.escape(
                str(item.get("source", ""))
            )

            source_html = ""

            if source:
                source_html = f"""
                <div style="
                    color: #9ca3af !important;
                    font-size: 12px;
                    margin-bottom: 8px;
                ">
                    Kaynak: {source}
                </div>
                """

            news_cards.append(
                f"""
                <tr>
                    <td style="
                        border-bottom: 1px solid #e5e7eb;
                        padding: 22px 0;
                    ">
                        {source_html}

                        <a
                            href="{url}"
                            style="
                                color: #111827 !important;
                                display: block;
                                font-size: 18px;
                                font-weight: 700;
                                line-height: 1.45;
                                margin-bottom: 10px;
                                text-decoration: none;
                            "
                        >
                            <span style="color: #111827 !important;">{title}</span>
                        </a>

                        <p style="
                            color: #4b5563 !important;
                            font-size: 14px;
                            line-height: 1.75;
                            margin: 0 0 16px;
                        ">
                            {summary}
                        </p>

                        <a
                            href="{url}"
                            style="
                                background-color: {settings["color"]};
                                border-radius: 7px;
                                color: #ffffff !important;
                                display: inline-block;
                                font-size: 13px;
                                font-weight: 700;
                                padding: 10px 17px;
                                text-decoration: none;
                            "
                        >
                            <span style="color: #ffffff !important;">Haberi Oku →</span>
                        </a>
                    </td>
                </tr>
                """
            )

        category_sections.append(
            f"""
            <table
                role="presentation"
                width="100%"
                cellspacing="0"
                cellpadding="0"
                border="0"
                style="margin-top: 34px;"
            >
                <tr>
                    <td style="
                        background-color: {settings["background"]};
                        border-left: 5px solid {settings["color"]};
                        border-radius: 8px;
                        color: {settings["color"]} !important;
                        font-size: 21px;
                        font-weight: 700;
                        padding: 14px 16px;
                    ">
                        {settings["icon"]} {settings["label"]}
                    </td>
                </tr>

                {''.join(news_cards)}
            </table>
            """
        )

    generated_at = html.escape(
        str(stats.get("generated_at", ""))
    )

    site_url = html.escape(
        os.getenv(
            "NEWSLETTER_SITE_URL",
            "https://mithdreamer.github.io/ai-news-system/",
        ),
        quote=True,
    )

    return f"""
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <meta
            name="viewport"
            content="width=device-width, initial-scale=1.0"
        >
        <title>AI Haber Bülteni</title>
    </head>

    <body style="
        background-color: #eef2f7;
        font-family: Arial, Helvetica, sans-serif;
        margin: 0;
        padding: 24px 10px;
    ">
        <table
            role="presentation"
            width="100%"
            cellspacing="0"
            cellpadding="0"
            border="0"
        >
            <tr>
                <td align="center">
                    <table
                        role="presentation"
                        width="100%"
                        cellspacing="0"
                        cellpadding="0"
                        border="0"
                        style="
                            background-color: #ffffff;
                            border-radius: 16px;
                            box-shadow: 0 8px 30px rgba(15, 23, 42, 0.08);
                            max-width: 700px;
                            overflow: hidden;
                        "
                    >
                        <tr>
                            <td style="
                                background-color: #111827;
                                padding: 38px 32px;
                                text-align: center;
                            ">
                                <div style="
                                    color: #93c5fd !important;
                                    font-size: 13px;
                                    font-weight: 700;
                                    letter-spacing: 1.6px;
                                    text-transform: uppercase;
                                ">
                                    AI Haber Yayın Sistemi
                                </div>

                                <h1 style="
                                    color: #ffffff !important;
                                    font-size: 34px;
                                    line-height: 1.2;
                                    margin: 12px 0;
                                ">
                                    🧠 Günün Haber Bülteni
                                </h1>

                                <p style="
                                    color: #d1d5db !important;
                                    font-size: 15px;
                                    line-height: 1.6;
                                    margin: 0;
                                ">
                                    Dünyanın önemli gelişmeleri,
                                    tek bir günlük özette.
                                </p>

                                <p style="
                                    color: #9ca3af !important;
                                    font-size: 13px;
                                    margin: 12px 0 0;
                                ">
                                    {generated_at}
                                </p>
                            </td>
                        </tr>

                        <tr>
                            <td style="padding: 26px 26px 8px;">
                                <h2 style="
                                    color: #111827 !important;
                                    font-size: 18px;
                                    margin: 0 0 12px;
                                ">
                                    Bugünün Özeti
                                </h2>

                                <table
                                    role="presentation"
                                    width="100%"
                                    cellspacing="0"
                                    cellpadding="0"
                                    border="0"
                                >
                                    <tr>
                                        {''.join(summary_cards)}
                                    </tr>
                                </table>
                            </td>
                        </tr>

                        <tr>
                            <td style="padding: 0 32px 36px;">
                                {''.join(category_sections)}
                            </td>
                        </tr>

                        <tr>
                            <td style="
                                background-color: #f9fafb;
                                border-top: 1px solid #e5e7eb;
                                padding: 30px 24px;
                                text-align: center;
                            ">
                                <div style="
                                    color: #111827 !important;
                                    font-size: 17px;
                                    font-weight: 700;
                                    margin-bottom: 12px;
                                ">
                                    AI Haber Yayın Sistemi
                                </div>

                                <p style="
                                    color: #6b7280 !important;
                                    font-size: 13px;
                                    line-height: 1.6;
                                    margin: 0 0 18px;
                                ">
                                    Günlük haberleri, arşivi ve
                                    arama sayfasını web sitemizde
                                    inceleyebilirsin.
                                </p>

                                <a
                                    href="{site_url}"
                                    style="
                                        background-color: #2563eb;
                                        border-radius: 8px;
                                        color: #ffffff !important;
                                        display: inline-block;
                                        font-size: 14px;
                                        font-weight: 700;
                                        padding: 12px 20px;
                                        text-decoration: none;
                                    "
                                >
                                    <span style="color: #ffffff !important;">Haber Sitesini Ziyaret Et</span>
                                </a>

                                <p style="
                                    color: #9ca3af !important;
                                    font-size: 11px;
                                    line-height: 1.6;
                                    margin: 22px 0 0;
                                ">
                                    Bu e-posta AI Haber Yayın Sistemi
                                    tarafından otomatik oluşturuldu.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """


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
