# First Boot — Automated Daily Tech and Security Podcast

Every morning it: collects the news → ranks it by importance → writes Turkish and English scripts →
converts them to speech for free (female voices; British accent for English) → publishes via RSS to Spotify, Apple and YouTube.

## Files

| File | Purpose |
|---|---|
| `step1_news.py` | Collects news and ranks it by importance (uses Anthropic) |
| `step2_script.py` | Writes the Turkish + English scripts (uses Anthropic) |
| `step3_tts.py` | Converts the scripts to speech for free (edge-tts, no key needed) |
| `step4_publish.py` | Uploads the audio and updates the RSS feeds |
| `.github/workflows/daily.yml` | Runs everything in order every morning |
| `requirements.txt` | Required Python packages |
| `.gitignore` | Files that should not be committed |
| `docs/cover.jpg` | Podcast cover (3000x3000), used by both feeds |

## Costs

The only paid item is the Anthropic API (news scoring and scripts). The free trial credit on a new
account is enough to get started. GitHub, text-to-speech and the podcast platforms are free.

## Setup (one time)

1. **API key:** console.anthropic.com → API Keys → Create Key. Copy the long key starting with `sk-ant-`.
   Never share it or put it in the code.
2. **Make the repo public:** Settings → bottom of the page → Change visibility → Public.
3. **Upload the files:** Add file → Upload files → drag the files in → Commit changes.
4. **daily.yml:** Add file → Create new file → type `.github/workflows/daily.yml` in the name box →
   paste the file's content → Commit changes. (If it already exists: open it → pencil icon → replace the content.)
5. **Add the key:** Settings → Secrets and variables → Actions → New repository secret →
   Name: `ANTHROPIC_API_KEY`, Secret: your `sk-ant-...` key.
6. **Write permission:** Settings → Actions → General → Workflow permissions → Read and write permissions → Save.
7. **Email:** add another repository secret: Name `PODCAST_EMAIL`, Secret: your email address.
   It is not visible in the code, but it does appear in the public RSS feed (platforms need it for verification).
8. **Cover:** upload a 3000x3000 square image as `docs/cover.jpg`.
9. **First run:** Actions tab → Daily Podcast → Run workflow. Wait for the green tick (a few minutes).
10. **GitHub Pages:** Settings → Pages → Branch: `main`, folder: `/docs` → Save.
11. **Check:** these addresses should open:
    - `https://USERNAME.github.io/first-boot/feed_tr.xml`
    - `https://USERNAME.github.io/first-boot/feed_en.xml`
12. **Connect to platforms (once per language):**
    - Spotify: creators.spotify.com → add podcast → import via RSS → paste the address → enter the code sent to your email.
    - Apple: podcastsconnect.apple.com → new show → RSS feed → paste the address.
    - YouTube Music: YouTube Studio → Create → New podcast → add via RSS.

After that it runs on its own every day at 03:00 UTC.

## Settings

- **Voices:** `step3_tts.py` → `VOICES`
- **Podcast name and description:** `step4_publish.py` → `PODCASTS`
- **News sources:** `step1_news.py` → `FEEDS`
- **Schedule:** `daily.yml` → `cron` line (UTC)

## Troubleshooting

In the Actions tab, click the run with the red X, open the red step, and copy the error message.
