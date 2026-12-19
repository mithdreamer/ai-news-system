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
}
URL_CATEGORY_PATTERN = re.compile(
    r"(?:trthaber\.com/haber|aa\.com\.tr/tr)/([a-z\-]+)/"
)

# İngilizce yayın yapan kaynaklar: Türkçe anahtar kelime tutmaz,
# varsayılan olarak dünya haberi sayılır.
SOURCE_DEFAULTS = {
    "cnn": "dünya",
}

TITLE_WEIGHT = 3
SUMMARY_WEIGHT = 1
URL_WEIGHT = 5
SOURCE_DEFAULT_WEIGHT = 1

APOSTROPHES = "'’`´"


def turkish_lower(text: str) -> str:
    text = (text or "").replace("İ", "i").replace("I", "ı")
    text = text.lower()
    # Bazı kaynaklarda "i̇" (i + birleşik nokta) olarak gelen harfi düzelt
    return text.replace("\u0307", "")


def _compile_keyword(keyword: str) -> re.Pattern:
    whole_word = keyword.startswith("=")
    word = turkish_lower(keyword.lstrip("="))
    pattern = r"(?<!\w)" + re.escape(word)
    if whole_word:
        pattern += r"(?:[" + APOSTROPHES + r"]\w*)?(?!\w)"
    return re.compile(pattern)


COMPILED_KEYWORDS = {
    category: [_compile_keyword(k) for k in keywords]
    for category, keywords in CATEGORY_KEYWORDS.items()
}


COMPILED_CUSTOMS_TITLE_TERMS = [_compile_keyword(k) for k in CUSTOMS_TITLE_TERMS]


def _keyword_hits(category: str, text: str) -> int:
    return sum(1 for pattern in COMPILED_KEYWORDS[category] if pattern.search(text))


def score_categories(item) -> dict:
    title = turkish_lower(item.get("title", ""))
    summary = turkish_lower(item.get("summary", ""))

    scores = {category: 0 for category in CATEGORY_PRIORITY}

    for category in CATEGORY_PRIORITY:
        scores[category] += TITLE_WEIGHT * _keyword_hits(category, title)
        scores[category] += SUMMARY_WEIGHT * _keyword_hits(category, summary)

    match = URL_CATEGORY_PATTERN.search(item.get("link", "") or "")
    if match and match.group(1) in URL_CATEGORY_HINTS:
        scores[URL_CATEGORY_HINTS[match.group(1)]] += URL_WEIGHT

    source = turkish_lower(item.get("source", "")).strip()
    for source_key, category in SOURCE_DEFAULTS.items():
        if source.startswith(source_key):
            scores[category] += SOURCE_DEFAULT_WEIGHT

    return scores


def detect_category(item) -> str:
    # Gümrük/dış ticaret ekonominin özel bir alt alanı: başlıkta açıkça geçiyorsa
    # genel ekonomi kelimelerine (lira, ticaret...) puanla yenilmesin.
    title = turkish_lower(item.get("title", ""))
    if any(pattern.search(title) for pattern in COMPILED_CUSTOMS_TITLE_TERMS):
        return "gümrük"

    scores = score_categories(item)
    best_score = max(scores.values())

    if best_score <= 0:
        return "genel"

    for category in CATEGORY_PRIORITY:
        if scores[category] == best_score:
            return category

    return "genel"


def add_categories(news_items):
    categorized_news = []

    for item in news_items:
        item["category"] = detect_category(item)
        categorized_news.append(item)

    return categorized_news
