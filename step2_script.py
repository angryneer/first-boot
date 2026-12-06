# step2_script.py — Picks the stories and writes Turkish + English podcast scripts.
# Input: news.json   Output: scripts/YYYY-MM-DD_tr.txt, scripts/YYYY-MM-DD_en.txt, history.json
import json, os
from datetime import date

from anthropic import Anthropic

client = Anthropic()
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
HISTORY_FILE = "history.json"
MIN_SCORE, MAX_STORIES, MIN_PER_CAT = 5, 8, 2
WORDS_PER_MIN = 150

LANG = {"tr": {"name": "Turkish"}, "en": {"name": "English"}}

# Month and weekday names, so the date is always correct (not left to the AI)
TR_MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
             "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
TR_DAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]
EN_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def opening_line(lang, d):
    """The fixed first sentence of every episode."""
    if lang == "tr":
        return (f"Günaydın, First Boot'a hoş geldiniz. "
                f"Bugün {d.day} {TR_MONTHS[d.month - 1]} {d.year}, {TR_DAYS[d.weekday()]}. "
                f"İşte teknoloji ve siber güvenlik dünyasında bugünün özeti.")
    return (f"Good morning, and welcome to First Boot. "
            f"It's {EN_DAYS[d.weekday()]}, {d.day} {EN_MONTHS[d.month - 1]} {d.year}. "
            f"Here's your tech and cybersecurity briefing for today.")


def get_text(msg):
    """Collects only the text parts of the answer (skips thinking blocks)."""
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()


def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"stories": [], "concepts": []}


def save_history(h):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, indent=2)


def select_stories(stories, history):
    seen = set(history["stories"][-200:])
    fresh = [s for s in stories if s["title"] not in seen and s["score"] >= MIN_SCORE]
    picked = []
    # at least MIN_PER_CAT stories from each category
    for cat in ("security", "tech"):
        picked += [s for s in fresh if s["category"] == cat][:MIN_PER_CAT]
    # fill the remaining slots by score
    for s in fresh:
        if len(picked) >= MAX_STORIES:
            break
        if s not in picked:
            picked.append(s)
    return sorted(picked, key=lambda s: s["score"], reverse=True)


def pick_concept(history):
    prompt = (
        "Suggest one concept to explain today to a tech and cybersecurity audience "
        "(e.g. ransomware, zero-day vulnerability). These were already covered, "
        f"do not repeat them: {history['concepts'][-60:]}. "
        "Reply with only the concept's name in English."
    )
    msg = client.messages.create(model=MODEL, max_tokens=2000,
                                 messages=[{"role": "user", "content": prompt}])
    concept = get_text(msg).splitlines()[0].strip() if get_text(msg) else ""
    return concept or "Phishing"


def write_script(lang, stories, concept, today):
    minutes = 12 if len(stories) >= 5 else 7  # shorter episode on slow news days
    target = minutes * WORDS_PER_MIN
    news = "\n\n".join(
        f"[{i + 1}] ({s['category']}, {s['coverage']} sources) {s['title']}\n"
        + "\n".join(f"- {it['source']}: {it['summary']}" for it in s["items"][:3])
        for i, s in enumerate(stories)
    ) or "(No significant new stories today; keep the episode short and focus on the concept of the day.)"

    prompt = f"""You are the host of a daily tech and cybersecurity podcast called First Boot.
Write the episode script in {LANG[lang]['name']}. Target length: about {target} words.

Rules:
- Start with exactly these sentences, word for word: "{opening_line(lang, today)}"
  Then briefly say what today's episode covers.
- Cover the stories in the given order; go into detail on the first 2-3, keep the rest brief.
- Do not copy the source text; summarise in your own words and mention each source by name.
- Do not invent anything that is not in the material; do not state things you are unsure of.
- After the news, add a "concept of the day" segment explaining '{concept}'
  in 1-2 minutes so that anyone can understand it.
- End with a short sign-off.
- Write plain text to be read aloud only: no headings, bullet points or emoji.

Stories:
{news}"""
    msg = client.messages.create(model=MODEL, max_tokens=16000,
                                 messages=[{"role": "user", "content": prompt}])
    return get_text(msg)


if __name__ == "__main__":
    with open("news.json", encoding="utf-8") as f:
        stories = json.load(f)
    history = load_history()
    picked = select_stories(stories, history)
    concept = pick_concept(history)
    print(f"Picked {len(picked)} stories, concept of the day: {concept}")

    today_date = date.today()
    today = today_date.isoformat()
    os.makedirs("scripts", exist_ok=True)
    for lang in LANG:
        text = write_script(lang, picked, concept, today_date)
        path = f"scripts/{today}_{lang}.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{path}: {len(text.split())} words")

    history["stories"] += [s["title"] for s in picked]
    history["concepts"].append(concept)
    save_history(history)
