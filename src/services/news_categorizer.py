"""
Haberleri kategorilere ayırır.

Nasıl karar verilir:
1. Kaynağın linkinde kategori varsa (TRT: /haber/ekonomi/, AA: /tr/dunya/) güçlü ipucu sayılır.
2. Başlık ve özette anahtar kelimeler aranır; başlıktaki eşleşme daha değerlidir.
3. Başlığında açık bir gümrük / dış ticaret terimi (CUSTOMS_TITLE_TERMS) geçen haber doğrudan "gümrük" olur.
4. Değilse en yüksek puanı alan kategori seçilir; puan yoksa "genel".
   Eşitlikte CATEGORY_PRIORITY sırası belirler.

Anahtar kelime kuralları:
- Metin Türkçe kurallarıyla küçük harfe çevrilir ("İran" -> "iran", "IRAK" -> "ırak").
- Kelime yalnızca kelime BAŞINDA aranır: "liman" -> "limanı" eşleşir, "havalimanı" eşleşmez;
  "çin" -> "için" eşleşmez.
- İngilizce haberler (kaynakta "lang": "en") CATEGORY_KEYWORDS_EN ile aranır;
  hiçbir kelime tutmazsa İngilizce haber "dünya", Türkçe haber "genel" olur.
- "=" ile başlayan kelime tam kelime olarak aranır (kesme işaretli ek serbest):
  "=abd" -> "ABD", "ABD'nin" eşleşir, "Abdullah" eşleşmez.
"""

import re


CATEGORY_PRIORITY = ["gümrük", "spor", "teknoloji", "ekonomi", "dünya"]

CATEGORY_KEYWORDS = {
    "gümrük": [
        "gümrük", "dış ticaret", "ithalat", "ihracat", "ihracatçı", "ithalatçı",
        "lojistik", "navlun", "konteyner", "antrepo", "serbest bölge",
        "liman işlet", "konteyner gemisi",
        "ek vergi", "ek gümrük", "gümrük vergisi", "gümrük tarife", "ithalat kota",
        "kaçakçılık", "transit", "tır kuyruğu", "sınır kapısı", "denizyolu taşımacılığı",
    ],
    "spor": [
        "spor", "futbol", "basketbol", "voleybol", "tenis", "atletizm", "güreş",
        "olimpiyat", "dünya kupası", "avrupa şampiyonası", "şampiyonlar ligi",
        "süper lig", "=lig", "=maç", "maçı", "maçta", "maçında", "=gol", "golle",
        "teknik direktör", "milli takım", "millî takım", "a milli",
        "galatasaray", "fenerbahçe", "beşiktaş", "trabzonspor", "fifa", "uefa",
        "formula 1", "=f1", "çeyrek final", "yarı final", "son 16",
    ],
    "teknoloji": [
        "teknoloji", "yapay zeka", "yapay zekâ", "robot", "yazılım", "akıllı telefon",
        "uydu", "siber", "internet", "sosyal medya", "uzay", "nasa", "roket",
        "openai", "chatgpt", "google", "apple", "microsoft", "=meta", "tesla",
        "=çip", "yarı iletken", "elektrikli araç", "bilim", "algoritma",
        "veri merkezi", "kuantum", "dijital", "5g", "uygulama mağaza",
    ],
    "ekonomi": [
        "ekonomi", "enflasyon", "dolar", "euro", "faiz", "merkez bankası", "borsa",
        "piyasa", "endeks", "sanayi", "büyüme", "ticaret", "fiyat", "=zam", "zammı", "zamlı",
        "asgari ücret", "maaş", "emekli", "vergi", "bütçe", "kredi", "=banka",
        "bankası", "bankacılık", "türk lirası", "lira", "işsizlik", "istihdam",
        "yatırım", "şirket", "=hisse", "hissesi", "hisseleri", "hisse senedi", "tahvil", "cari açık", "gram altın", "altın fiyat",
        "petrol", "doğalgaz", "doğal gaz", "akaryakıt", "benzin", "motorin",
        "konut", "kira",
    ],
    "dünya": [
        "=abd", "amerika", "=ab", "avrupa birliği", "avrupa", "rusya", "=çin", "çinli",
        "ukrayna", "israil", "iran", "=ırak", "suriye", "lübnan", "gazze", "filistin",
        "=nato", "=bm", "birleşmiş milletler", "trump", "putin", "zelenski", "netanyahu",
        "almanya", "fransa", "ingiltere", "birleşik krallık", "japonya", "hindistan",
        "pakistan", "afganistan", "azerbaycan", "ermenistan", "yunanistan", "mısır",
        "suudi arabistan", "katar", "venezuela", "brezilya", "meksika", "kanada",
        "washington", "moskova", "pekin", "tahran", "kudüs", "brüksel", "londra",
        "beyaz saray", "kremlin", "dışişleri", "büyükelçi", "ateşkes", "hamas",
        "hizbullah", "kıbrıs", "yemen", "=husi", "husiler", "odessa",
    ],
}

# Başlıkta geçerse haberi doğrudan "gümrük" yapan açık terimler
CUSTOMS_TITLE_TERMS = [
    "gümrük", "dış ticaret", "ithalat", "ihracat", "ihracatçı", "ithalatçı",
    "navlun", "antrepo", "serbest bölge", "kaçakçılık", "sınır kapısı",
]

# Kaynak linkindeki kategori yolu -> bizim kategorimiz
URL_CATEGORY_HINTS = {
    "dunya": "dünya",
    "ekonomi": "ekonomi",
    "bilim-teknoloji": "teknoloji",
    "teknoloji": "teknoloji",
    "spor": "spor",
    "economy": "ekonomi",
    "business": "ekonomi",
    "sports": "spor",
    "sport": "spor",
    "technology": "teknoloji",
    "science-and-technology": "teknoloji",
}
URL_CATEGORY_PATTERN = re.compile(
    r"(?:trthaber\.com/haber|aa\.com\.tr/tr|dunya\.com|aljazeera\.com)/([a-z\-]+)/"
)

# İngilizce haberler için ayrı anahtar kelimeler (kategori adları aynı kalır)
CATEGORY_KEYWORDS_EN = {
    "gümrük": [
        "customs", "tariff", "tariffs", "=import", "=imports", "=export", "=exports",
        "trade deal", "trade war", "trade talks", "free trade", "supply chain",
        "shipping", "freight", "container ship", "port of", "smuggling", "border crossing",
    ],
    "spor": [
        "sport", "football", "soccer", "basketball", "tennis", "cricket", "rugby",
        "olympic", "world cup", "premier league", "champions league", "=nba", "=nfl",
        "formula 1", "=f1", "=fifa", "=uefa", "grand slam", "=coach", "striker", "=match",
        "tournament", "championship",
    ],
    "teknoloji": [
        "technology", "tech", "artificial intelligence", "=ai", "robot", "software",
        "smartphone", "satellite", "cyber", "internet", "social media", "space",
        "=nasa", "rocket", "openai", "chatgpt", "google", "apple", "microsoft", "=meta",
        "tesla", "=chip", "=chips", "chipmaker", "semiconductor", "electric vehicle", "data centre", "data center",
        "quantum", "science", "scientists", "algorithm", "app store",
    ],
    "ekonomi": [
        "economy", "economic", "inflation", "interest rate", "central bank",
        "federal reserve", "=stock", "=stocks", "stock market", "shares", "market", "markets", "investors", "gdp",
        "recession", "budget", "debt", "bank of", "banking", "lender", "oil price", "prices",
        "unemployment", "jobs report", "wages", "=tax", "=taxes", "currency", "dollar",
        "company", "profit", "revenue", "billion",
    ],
    "dünya": [],  # İngilizce kaynakların varsayılanı zaten "dünya"
}

CUSTOMS_TITLE_TERMS_EN = [
    "customs", "tariff", "tariffs", "trade deal", "trade war", "=import", "=imports",
    "=export", "=exports", "smuggling",
]

# Bir kategoride anahtar kelime tutmazsa dile göre varsayılan kategori
DEFAULT_CATEGORY = {
    "tr": "genel",
    "en": "dünya",  # yabancı kaynakların genel haberi Türk okur için dünya haberidir
}

TITLE_WEIGHT = 3
SUMMARY_WEIGHT = 1
URL_WEIGHT = 5
SOURCE_CATEGORY_WEIGHT = 4

APOSTROPHES = "'’`´"

TURKISH_CHARS = set("çğıöşüÇĞİÖŞÜ")
TURKISH_WORDS = re.compile(r"(?<!\w)(ve|bir|bu|için|ile|da|de|olarak|olan|ilk|yeni)(?!\w)")
ENGLISH_WORDS = re.compile(r"(?<!\w)(the|and|of|to|in|is|for|with|on|was|has|after|says)(?!\w)")


def turkish_lower(text: str) -> str:
    text = (text or "").replace("İ", "i").replace("I", "ı")
    text = text.lower()
    # Bazı kaynaklarda "i̇" (i + birleşik nokta) olarak gelen harfi düzelt
    return text.replace("\u0307", "")


def lower_text(text: str, lang: str = "tr") -> str:
    # İngilizcede "AI" -> "ai" olmalı; Türkçe kural "aı" yapardı
    return turkish_lower(text) if lang == "tr" else (text or "").lower()


def _compile_keyword(keyword: str, lang: str = "tr") -> re.Pattern:
    whole_word = keyword.startswith("=")
    word = lower_text(keyword.lstrip("="), lang)
    pattern = r"(?<!\w)" + re.escape(word)
    if whole_word:
        pattern += r"(?:[" + APOSTROPHES + r"]\w*)?(?!\w)"
    return re.compile(pattern)


COMPILED_KEYWORDS = {
    "tr": {c: [_compile_keyword(k) for k in kws] for c, kws in CATEGORY_KEYWORDS.items()},
    "en": {c: [_compile_keyword(k, "en") for k in kws] for c, kws in CATEGORY_KEYWORDS_EN.items()},
}

COMPILED_CUSTOMS_TITLE_TERMS = {
    "tr": [_compile_keyword(k) for k in CUSTOMS_TITLE_TERMS],
    "en": [_compile_keyword(k, "en") for k in CUSTOMS_TITLE_TERMS_EN],
}


def detect_language(item) -> str:
    """
    Haberin dilini döndürür ("tr" / "en").
    Kaynak ayarında "lang" varsa o kullanılır; yoksa (eski arşiv kayıtları)
    metindeki Türkçe harf ve sık kelimelere bakılır.
    """
    lang = item.get("lang")
    if lang in COMPILED_KEYWORDS:
        return lang

    text = f"{item.get('title', '')} {item.get('summary', '')}"
    if any(ch in TURKISH_CHARS for ch in text):
        return "tr"

    lowered = text.lower()
    if len(ENGLISH_WORDS.findall(lowered)) > len(TURKISH_WORDS.findall(lowered)):
        return "en"
    return "tr"


def _keyword_hits(category: str, text: str, lang: str = "tr") -> int:
    return sum(1 for pattern in COMPILED_KEYWORDS[lang][category] if pattern.search(text))


def score_categories(item, lang: str = None) -> dict:
    lang = lang or detect_language(item)
    title = lower_text(item.get("title", ""), lang)
    summary = lower_text(item.get("summary", ""), lang)

    scores = {category: 0 for category in CATEGORY_PRIORITY}

    for category in CATEGORY_PRIORITY:
        scores[category] += TITLE_WEIGHT * _keyword_hits(category, title, lang)
        scores[category] += SUMMARY_WEIGHT * _keyword_hits(category, summary, lang)

    match = URL_CATEGORY_PATTERN.search(item.get("link", "") or "")
    if match and match.group(1) in URL_CATEGORY_HINTS:
        scores[URL_CATEGORY_HINTS[match.group(1)]] += URL_WEIGHT

    # Kaynak ayarında konu belirtilmişse (ör. "AA Ekonomi" -> ekonomi)
    source_category = item.get("source_category")
    if source_category in scores:
        scores[source_category] += SOURCE_CATEGORY_WEIGHT

    return scores


def detect_category(item) -> str:
    lang = detect_language(item)

    # Gümrük/dış ticaret ekonominin özel bir alt alanı: başlıkta açıkça geçiyorsa
    # genel ekonomi kelimelerine (lira, ticaret...) puanla yenilmesin.
    title = lower_text(item.get("title", ""), lang)
    if any(pattern.search(title) for pattern in COMPILED_CUSTOMS_TITLE_TERMS[lang]):
        return "gümrük"

    scores = score_categories(item, lang)
    best_score = max(scores.values())

    if best_score <= 0:
        return DEFAULT_CATEGORY[lang]

    for category in CATEGORY_PRIORITY:
        if scores[category] == best_score:
            return category

    return DEFAULT_CATEGORY[lang]


def add_categories(news_items):
    categorized_news = []

    for item in news_items:
        item["lang"] = detect_language(item)
        item["category"] = detect_category(item)
        categorized_news.append(item)

    return categorized_news
