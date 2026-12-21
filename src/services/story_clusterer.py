"""
Aynı olayı anlatan haberleri gruplar ("hikâye") ve kaç farklı kaynağın
o olayı verdiğini sayar.

Neden: RSS akışları okunma/paylaşım sayısı vermez. Bir olayı birden çok
kaynak aynı gün veriyorsa o gün en çok konuşulan haberlerden biridir.

Nasıl:
1. Başlık + özetin başı kelimelere ayrılır, Türkçe ekler için kelimenin
   ilk 5 harfi alınır ("Ukrayna'ya", "Ukrayna'nın" -> "ukray"), bağlaçlar atılır.
2. Kelimeler TF-IDF ile ağırlıklanır: o gün çok sık geçen kelimeler
   ("türkiye", "bakan") az, nadir kelimeler ("hürmüz", "tanker") çok sayılır.
3. Aynı dildeki, farklı kaynaklardan iki haberin kosinüs benzerliği eşiği geçerse aynı hikâye sayılır.
4. Her hikâyeden bir temsilci haber kalır; diğerleri "related" listesine girer.
"""

import math
import re
from collections import Counter, defaultdict

# 19.12.2026 verisiyle ayarlandı: 0.42 üstü çiftlerin hepsi gerçekten aynı olaydı;
# 0.30-0.40 arasında "Rusya/Ukrayna saldırısı" gibi farklı olaylar karışıyordu.
SIMILARITY_THRESHOLD = 0.42
SUMMARY_WORDS = 35
STEM_LENGTH = 5
TITLE_REPEAT = 2  # başlık kelimeleri özete göre iki kat sayılır

# Kaynak başına puan: hikâyeyi veren her ek kaynak öne çıkma puanına eklenir
EXTRA_SOURCE_BONUS = 4

STOPWORDS = {
    # Türkçe
    "ve", "ile", "bir", "bu", "şu", "da", "de", "ki", "mi", "mı", "için", "gibi",
    "olan", "olarak", "oldu", "olduğu", "en", "çok", "daha", "ne", "son", "ilk",
    "yeni", "ise", "her", "sonra", "önce", "kadar", "göre", "üzere", "ait", "dedi",
    "açıkladı", "yaptı", "etti", "eden", "edildi", "ilgili", "yönelik", "nedir",
    "nasıl", "neden", "kim", "kimdir", "haber", "haberi",
    # İngilizce
    "the", "and", "of", "to", "in", "is", "for", "with", "on", "was", "has", "have",
    "are", "be", "at", "by", "from", "as", "an", "it", "its", "that", "this", "after",
    "says", "said", "say", "over", "into", "about", "more", "than", "who", "what",
    "how", "why", "will", "can", "could", "would", "new", "his", "her", "their",
    "they", "he", "she", "we", "you", "not", "but", "been", "were", "had", "live",
}

WORD_PATTERN = re.compile(r"\w+", re.UNICODE)


def _fold(text: str) -> str:
    text = (text or "").replace("İ", "i").replace("I", "ı").lower()
    return text.replace("\u0307", "")


def _tokens(text: str) -> list:
    result = []
    for word in WORD_PATTERN.findall(_fold(text)):
        if word in STOPWORDS:
            continue
        if word.isdigit():
            if len(word) >= 2:  # "19", "2027" gibi sayılar güçlü ipucu
                result.append(word)
            continue
        if len(word) < 3:
            continue
        result.append(word[:STEM_LENGTH])
    return result


def _item_terms(item) -> Counter:
    summary_words = (item.get("summary", "") or "").split()[:SUMMARY_WORDS]
    terms = Counter()
    for token in set(_tokens(item.get("title", ""))):
        terms[token] += TITLE_REPEAT
    for token in set(_tokens(" ".join(summary_words))):
        terms[token] += 1
    return terms


def _vectors(items):
    term_sets = [_item_terms(item) for item in items]
    document_frequency = Counter()
    for terms in term_sets:
        document_frequency.update(terms.keys())

    total = len(items)
    vectors = []
    for terms in term_sets:
        vector = {
            term: weight * math.log((1 + total) / (1 + document_frequency[term]))
            for term, weight in terms.items()
        }
        norm = math.sqrt(sum(v * v for v in vector.values())) or 1.0
        vectors.append({term: v / norm for term, v in vector.items()})
    return vectors


def _cosine(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(value * b.get(term, 0.0) for term, value in a.items())


def _outlet(item) -> str:
    return item.get("outlet") or item.get("source", "")


def similarity_pairs(items):
    """Eşiği geçen (i, j, benzerlik) çiftlerini döndürür (aynı dil içinde)."""
    vectors = _vectors(items)
    pairs = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i].get("lang", "tr") != items[j].get("lang", "tr"):
                continue
            # Aynı kaynağın iki haberi ayrı makaledir (ör. günlük bülten serileri)
            if _outlet(items[i]) == _outlet(items[j]):
                continue
            score = _cosine(vectors[i], vectors[j])
            if score >= SIMILARITY_THRESHOLD:
                pairs.append((i, j, score))
    return pairs


def cluster_news(news_items):
    """
    Haberleri hikâyelere ayırır ve her hikâyeden tek bir temsilci döndürür.

    Temsilciye eklenen alanlar:
      source_count : hikâyeyi veren farklı yayın kuruluşu sayısı (outlet)
      related      : aynı hikâyeyi veren diğer haberler [{source, title, link}]
    importance_score her ek kaynak için EXTRA_SOURCE_BONUS kadar artar.
    """
    items = list(news_items)
    if not items:
        return []

    parent = list(range(len(items)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j, _score in similarity_pairs(items):
        parent[find(i)] = find(j)

    groups = defaultdict(list)
    for index in range(len(items)):
        groups[find(index)].append(items[index])

    stories = []
    for members in groups.values():
        # Temsilci: en uzun özetli haber (genelde en açıklayıcı olan)
        members.sort(key=lambda it: len(it.get("summary", "") or ""), reverse=True)
        lead = dict(members[0])

        sources = []
        for member in members:
            if _outlet(member) not in sources:
                sources.append(_outlet(member))

        lead["source_count"] = len(sources)
        # Her yayın kuruluşu bir kez listelenir (AA Güncel + AA Ekonomi = tek
        # "Anadolu Ajansı"); temsilcinin kendi kuruluşu tekrar gösterilmez.
        lead["related"] = []
        shown = {_outlet(lead)}
        for member in members[1:]:
            outlet = _outlet(member)
            if outlet in shown:
                continue
            shown.add(outlet)
            lead["related"].append({
                "source": outlet,
                "title": member.get("title", ""),
                "link": member.get("link", ""),
            })
        lead["importance_score"] = (
            lead.get("importance_score", 0)
            + EXTRA_SOURCE_BONUS * (len(sources) - 1)
        )
        stories.append(lead)

    stories.sort(
        key=lambda it: (it["source_count"], it.get("importance_score", 0)),
        reverse=True,
    )
    return stories


def select_stories(stories, per_source=10):
    """
    Sayfada gösterilecek hikâyeleri seçer:
    - Birden çok kaynağın verdiği hikâyelerin hepsi kalır.
    - Tek kaynaklı hikâyelerden her akıştan, akışın kendi sırasına göre
      ilk `per_source` tanesi kalır.
    Sıra korunur (cluster_news'in sıralaması).
    """
    kept_per_source = defaultdict(int)
    selected = []

    single_source = sorted(
        (s for s in stories if s.get("source_count", 1) == 1),
        key=lambda s: s.get("feed_rank", 0),
    )
    allowed = set()
    for story in single_source:
        source = story.get("source", "")
        if kept_per_source[source] < per_source:
            kept_per_source[source] += 1
            allowed.add(id(story))

    for story in stories:
        if story.get("source_count", 1) > 1 or id(story) in allowed:
            selected.append(story)

    return selected
