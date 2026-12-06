# step2_script.py — Haberleri seçer ve Türkçe + İngilizce podcast senaryosu yazar.
# Girdi: news.json   Çıktı: scripts/YYYY-AA-GG_tr.txt, scripts/YYYY-AA-GG_en.txt, history.json
import json, os
from datetime import date

from anthropic import Anthropic

client = Anthropic()
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
HISTORY_FILE = "history.json"
MIN_SCORE, MAX_STORIES, MIN_PER_CAT = 5, 8, 2
WORDS_PER_MIN = 150

LANG = {
    "tr": {"name": "Türkçe", "intro": "Günaydın, bugünün teknoloji ve siber güvenlik özeti"},
    "en": {"name": "English", "intro": "Good morning, here's today's tech and security briefing"},
}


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
    # her kategoriden en az MIN_PER_CAT haber
    for cat in ("security", "tech"):
        picked += [s for s in fresh if s["category"] == cat][:MIN_PER_CAT]
    # kalan yerleri puana göre doldur
    for s in fresh:
        if len(picked) >= MAX_STORIES:
            break
        if s not in picked:
            picked.append(s)
    return sorted(picked, key=lambda s: s["score"], reverse=True)


def pick_concept(history):
    prompt = (
        "Teknoloji ve siber güvenlik dinleyicileri için bugün anlatılacak tek bir "
        "kavram öner (ör. fidye yazılımı, sıfırıncı gün açığı). Şunlar daha önce "
        f"anlatıldı, tekrar etme: {history['concepts'][-60:]}. "
        "Sadece kavramın İngilizce adını yaz."
    )
    msg = client.messages.create(model=MODEL, max_tokens=50,
                                 messages=[{"role": "user", "content": prompt}])
    return msg.content[0].text.strip()


def write_script(lang, stories, concept):
    minutes = 12 if len(stories) >= 5 else 7  # haber azsa kısa bölüm
    target = minutes * WORDS_PER_MIN
    news = "\n\n".join(
        f"[{i + 1}] ({s['category']}, {s['coverage']} kaynak) {s['title']}\n"
        + "\n".join(f"- {it['source']}: {it['summary']}" for it in s["items"][:3])
        for i, s in enumerate(stories)
    ) or "(Bugün kayda değer yeni haber yok; bölümü kısa tut ve günün kavramına ağırlık ver.)"

    prompt = f"""Sen günlük bir teknoloji ve siber güvenlik podcast'inin sunucususun.
Dil: {LANG[lang]['name']}. Hedef uzunluk: yaklaşık {target} kelime.

Kurallar:
- "{LANG[lang]['intro']}" benzeri kısa bir açılışla başla.
- Haberleri verilen sırayla anlat; ilk 2-3 haberi ayrıntılı, diğerlerini kısa anlat.
- Kaynak metinleri kopyalama, kendi cümlelerinle özetle ve kaynağı adıyla an.
- Verilmeyen hiçbir bilgiyi uydurma; emin olmadığın şeyi söyleme.
- Haberlerden sonra "Günün kavramı" bölümünde '{concept}' kavramını
  herkesin anlayacağı şekilde 1-2 dakikada anlat.
- Kısa bir kapanışla bitir.
- Sadece okunacak düz metni yaz: başlık, madde işareti, emoji kullanma.

Haberler:
{news}"""
    msg = client.messages.create(model=MODEL, max_tokens=8000,
                                 messages=[{"role": "user", "content": prompt}])
    return msg.content[0].text.strip()


if __name__ == "__main__":
    with open("news.json", encoding="utf-8") as f:
        stories = json.load(f)
    history = load_history()
    picked = select_stories(stories, history)
    concept = pick_concept(history)
    print(f"{len(picked)} haber seçildi, günün kavramı: {concept}")

    today = date.today().isoformat()
    os.makedirs("scripts", exist_ok=True)
    for lang in LANG:
        text = write_script(lang, picked, concept)
        path = f"scripts/{today}_{lang}.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{path}: {len(text.split())} kelime")

    history["stories"] += [s["title"] for s in picked]
    history["concepts"].append(concept)
    save_history(history)
