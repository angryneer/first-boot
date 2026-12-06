# step1_news.py — Collects news, groups stories about the same event, and ranks them by importance.
# Output: news.json
import calendar, json, os, re
from datetime import datetime, timedelta, timezone

import feedparser
from anthropic import Anthropic

MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")

FEEDS = [
    # (source, url, category)
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "security"),
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "security"),
    ("Krebs on Security", "https://krebsonsecurity.com/feed/", "security"),
    ("SecurityWeek", "https://www.securityweek.com/feed/", "security"),
    ("The Verge", "https://www.theverge.com/rss/index.xml", "tech"),
    ("TechCrunch", "https://techcrunch.com/feed/", "tech"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "tech"),
    ("Webtekno", "https://www.webtekno.com/rss.xml", "tech"),
]


def get_text(msg):
    """Collects only the text parts of the answer (skips thinking blocks)."""
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()


def fetch_news(hours=24):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    items = []
    for source, url, cat in FEEDS:
        try:
            entries = feedparser.parse(url).entries
        except Exception as e:
            print(f"[warning] Could not read {source}: {e}")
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
    """Groups news items that cover the same event."""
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
    client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    listing = "\n".join(f"{i}. {s['title']}" for i, s in enumerate(stories))
    prompt = (
        "Score each of the following tech and cybersecurity headlines from 1 to 10 "
        "based on how much public interest and impact it is likely to generate. "
        "Events affecting large numbers of people, major attacks and highly anticipated "
        "launches should score high. "
        'Return only JSON: {"0": 7, "1": 3, ...}\n\n' + listing
    )
    msg = client.messages.create(model=MODEL, max_tokens=8000,
                                 messages=[{"role": "user", "content": prompt}])
    text = get_text(msg)
    try:
        return json.loads(text[text.find("{"): text.rfind("}") + 1])
    except json.JSONDecodeError:
        print("[warning] Could not read scores; every story gets 5.")
        return {}


def rank(stories):
    if not stories:
        return []
    scores = ai_scores(stories)
    for i, s in enumerate(stories):
        s["ai_score"] = int(scores.get(str(i), 5))
        # AI score weighted most; each extra source adds a +1.5 bonus
        s["score"] = s["ai_score"] + 1.5 * (s["coverage"] - 1)
    return sorted(stories, key=lambda s: s["score"], reverse=True)


if __name__ == "__main__":
    stories = rank(cluster(fetch_news()))
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(stories, f, ensure_ascii=False, indent=2)
    print(f"Found {len(stories)} story groups. Top 10:")
    for s in stories[:10]:
        print(f"  {s['score']:.1f} [{s['category']}] ({s['coverage']} sources) {s['title']}")
