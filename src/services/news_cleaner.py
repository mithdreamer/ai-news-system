import re
from html import unescape


def clean_html(text):
    if not text:
        return ""

    clean_text = re.sub(
        r"<.*?>",
        "",
        text
    )

    return clean_text

def decode_entities(text):
    """&amp;#039; gibi iki kez kodlanmış HTML varlıklarını da çözer."""
    for _ in range(3):
        decoded = unescape(text)
        if decoded == text:
            break
        text = decoded
    return text


def normalize_punctuation(text):
    if not text:
        return ""

    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = text.replace("−", "-")

    return text

def clean_spaces(text):
    if not text:
        return ""

    return " ".join(
        text.split()
    )


def clean_news_item(item):
    item["title"] = clean_spaces(
        normalize_punctuation(
            decode_entities(item.get("title", ""))
    )
)

    item["summary"] = clean_spaces(
        normalize_punctuation(
            decode_entities(
                clean_html(
                    item.get("summary", "")
                )
            )
        )
    )

    return item


def clean_news(news_items):
    cleaned_news = []

    for item in news_items:
        cleaned_item = clean_news_item(item)
        cleaned_news.append(cleaned_item)

    return cleaned_news