# step3_tts.py — Senaryoları ÜCRETSİZ olarak sese çevirir (edge-tts, API anahtarı gerekmez).
# Girdi: scripts/*.txt   Çıktı: audio/YYYY-AA-GG_tr.mp3, audio/YYYY-AA-GG_en.mp3
import asyncio, os
from datetime import date

import edge_tts

# Sesi beğenmezsen buradan değiştir:
#   Türkçe:   tr-TR-EmelNeural (kadın), tr-TR-AhmetNeural (erkek)
#   İngilizce: en-US-AndrewNeural, en-US-AvaNeural, en-GB-RyanNeural, en-GB-SoniaNeural
VOICES = {
    "tr": "tr-TR-EmelNeural",
    "en": "en-GB-SoniaNeural",
}
RATE = "+5%"  # konuşma hızı; daha yavaş için "-5%"


async def synthesize(text, lang, out_path):
    communicate = edge_tts.Communicate(text, VOICES[lang], rate=RATE)
    await communicate.save(out_path)


async def main():
    today = date.today().isoformat()
    os.makedirs("audio", exist_ok=True)
    for lang in VOICES:
        with open(f"scripts/{today}_{lang}.txt", encoding="utf-8") as f:
            script = f.read()
        out = f"audio/{today}_{lang}.mp3"
        await synthesize(script, lang, out)
        print(f"{out} hazır ({os.path.getsize(out) // 1024} KB)")


if __name__ == "__main__":
    asyncio.run(main())
