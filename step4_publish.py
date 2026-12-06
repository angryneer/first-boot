# step4_publish.py — Uploads the audio files to GitHub Releases and updates the RSS feeds.
# Runs only inside GitHub Actions (requires the gh command and GITHUB_REPOSITORY).
# Output: docs/feed_tr.xml, docs/feed_en.xml, episodes.json
import json, os, subprocess
from datetime import date, datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape

from mutagen.mp3 import MP3

REPO = os.environ["GITHUB_REPOSITORY"]  # e.g. emrehan/first-boot
OWNER, NAME = REPO.split("/")
SITE = f"https://{OWNER.lower()}.github.io/{NAME}"
EPISODES_FILE = "episodes.json"
KEEP = 100  # number of episodes to keep in the feed
EMAIL = os.environ.get("PODCAST_EMAIL", "")  # stored as a GitHub secret, not in the code

# >>> Edit this section to suit you <<<
# (The Turkish podcast's description and episode titles are shown to Turkish listeners,
#  so they are intentionally kept in Turkish.)
PODCASTS = {
    "tr": {"title": "First Boot | Türkçe",
           "description": "Her sabah teknoloji ve siber güvenlik dünyasının en önemli haberleri.",
           "language": "tr", "author": "Emrehan", "email": EMAIL},
    "en": {"title": "First Boot",
           "description": "The most important tech and cybersecurity news, every morning.",
           "language": "en", "author": "Emrehan", "email": EMAIL},
}


def upload_release(today, files):
    tag = f"ep-{today}"
    subprocess.run(["gh", "release", "create", tag, *files,
                    "--title", f"Episode {today}", "--notes", "Daily episode"], check=True)
    return {f: f"https://github.com/{REPO}/releases/download/{tag}/{os.path.basename(f)}"
            for f in files}


def summary_from_script(path, limit=400):
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\n", " ")
    return text[:limit].rsplit(" ", 1)[0] + "..."


def build_feed(lang, episodes):
    p = PODCASTS[lang]
    items = []
    for ep in episodes[:KEEP]:
        items.append(f"""    <item>
      <title>{escape(ep['title'])}</title>
      <description>{escape(ep['description'])}</description>
      <guid isPermaLink="false">{ep['guid']}</guid>
      <pubDate>{ep['pubDate']}</pubDate>
      <enclosure url="{escape(ep['url'])}" length="{ep['size']}" type="audio/mpeg"/>
      <itunes:duration>{ep['duration']}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
    </item>""")
    items_xml = "\n".join(items)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>{escape(p['title'])}</title>
    <link>{SITE}</link>
    <language>{p['language']}</language>
    <description>{escape(p['description'])}</description>
    <itunes:author>{escape(p['author'])}</itunes:author>
    <itunes:owner>
      <itunes:name>{escape(p['author'])}</itunes:name>
      <itunes:email>{p['email']}</itunes:email>
    </itunes:owner>
    <itunes:image href="{SITE}/cover.jpg"/>
    <itunes:category text="Technology"/>
    <itunes:explicit>false</itunes:explicit>
{items_xml}
  </channel>
</rss>
"""


if __name__ == "__main__":
    today = date.today().isoformat()
    files = [f"audio/{today}_{lang}.mp3" for lang in PODCASTS]
    urls = upload_release(today, files)

    if os.path.exists(EPISODES_FILE):
        with open(EPISODES_FILE, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {lang: [] for lang in PODCASTS}
    now = format_datetime(datetime.now(timezone.utc))

    os.makedirs("docs", exist_ok=True)
    for lang in PODCASTS:
        f = f"audio/{today}_{lang}.mp3"
        secs = int(MP3(f).info.length)
        title = f"{today} | " + ("Günün Özeti" if lang == "tr" else "Daily Briefing")
        data[lang].insert(0, {
            "title": title, "guid": f"{lang}-{today}", "url": urls[f], "pubDate": now,
            "size": os.path.getsize(f), "duration": f"{secs // 60:02d}:{secs % 60:02d}",
            "description": summary_from_script(f"scripts/{today}_{lang}.txt"),
        })
        with open(f"docs/feed_{lang}.xml", "w", encoding="utf-8") as out:
            out.write(build_feed(lang, data[lang]))
        print(f"docs/feed_{lang}.xml updated")

    with open(EPISODES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
