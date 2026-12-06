# step1_news.py — Haberleri toplar, aynı olayı anlatanları gruplar, önemine göre sıralar.
# Çıktı: news.json
import calendar, json, os, re
from datetime import datetime, timedelta, timezone

import feedparser
from anthropic import Anthropic

MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")

FEEDS = [
    # (kaynak, url, kategori)
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "security"),
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "security"),
    ("Krebs on Security", "https://krebsonsecurity.com/feed/", "security"),
    ("SecurityWeek", "https://www.securityweek.com/feed/", "security"),
    ("The Verge", "https://www.theverge.com/rss/index.xml", "tech"),
    ("TechCrunch", "https://techcrunch.com/feed/", "tech"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "tech"),
    ("Webtekno", "https://www.webtekno.com/rss.xml", "tech"),
]


def fetch_news(hours=24):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    items = []
    for source, url, cat in FEEDS:
        try:
            entries = feedparser.parse(url).entries
        except Exception as e:
            print(f"[uyarı] {source} okunamadı: {e}")
            continue
        for e in entries:
            t = e.get("published_parsed") or e.get("updated_parsed")
            if not t:
                continue
            pub = datetime.fromtimestamp(calendar.timegm(t), tz=timezone.utc)
            if pub >= cutoff:
                items.append({
                    "source": source,
                    "category": cat,
                    "title": e.get("title", "").strip(),
                    "summary": re.sub("<[^>]+>", "", e.get("summary", ""))[:400],
                    "link": e.get("link", ""),
                    "published": pub.isoformat(),
                })
    return items


def words(s):
    return {w for w in re.findall(r"\w+", s.lower()) if len(w) > 3}


def cluster(items, threshold=0.35):
    """Aynı olayı anlatan haberleri gruplar."""
    clusters = []
    for it in items:
        w = words(it["title"])
        for c in clusters:
            inter = len(w & c["words"])
            union = len(w | c["words"]) or 1
            if inter / union >= threshold:
                c["items"].append(it)
                c["words"] |= w
                break
        else:
            clusters.append({"words": w, "items": [it]})
    return [{
        "title": c["items"][0]["title"],
        "category": c["items"][0]["category"],
        "coverage": len({i["source"] for i in c["items"]}),
        "items": c["items"],
    } for c in clusters]


def ai_scores(stories):
    client = Anthropic()  # ANTHROPIC_API_KEY ortam değişkeninden okunur
    listing = "\n".join(f"{i}. {s['title']}" for i, s in enumerate(stories))
    prompt = (
        "Aşağıdaki teknoloji ve siber güvenlik haberlerini, genel kamuoyunda "
        "yaratacağı ilgi ve etkiye göre 1-10 arası puanla. Geniş kitleleri etkileyen "
        "olaylar, büyük saldırılar ve çok beklenen lansmanlar yüksek puan alsın. "
        'Sadece JSON döndür: {"0": 7, "1": 3, ...}\n\n' + listing
    )
    msg = client.messages.create(model=MODEL, max_tokens=3000,
                                 messages=[{"role": "user", "content": prompt}])
    text = msg.content[0].text
    try:
        return json.loads(text[text.find("{"): text.rfind("}") + 1])
    except json.JSONDecodeError:
        print("[uyarı] Puanlar okunamadı, herkese 5 verildi.")
        return {}


def rank(stories):
    if not stories:
        return []
    scores = ai_scores(stories)
    for i, s in enumerate(stories):
        s["ai_score"] = int(scores.get(str(i), 5))
        # yapay zekâ puanı ağırlıklı, her ek kaynak +1.5 bonus
        s["score"] = s["ai_score"] + 1.5 * (s["coverage"] - 1)
    return sorted(stories, key=lambda s: s["score"], reverse=True)


if __name__ == "__main__":
    stories = rank(cluster(fetch_news()))
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(stories, f, ensure_ascii=False, indent=2)
    print(f"{len(stories)} haber grubu bulundu. İlk 10:")
    for s in stories[:10]:
        print(f"  {s['score']:.1f} [{s['category']}] ({s['coverage']} kaynak) {s['title']}")
