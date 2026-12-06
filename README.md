# First Boot — Otomatik Günlük Teknoloji ve Güvenlik Podcast'i

Her sabah: haberleri toplar → önemine göre sıralar → Türkçe ve İngilizce senaryo yazar →
ücretsiz olarak seslendirir (kadın sesi; İngilizce İngiliz aksanlı) → RSS ile Spotify, Apple ve YouTube'a yayınlar.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `step1_news.py` | Haberleri toplar ve önemine göre sıralar (Anthropic kullanır) |
| `step2_script.py` | Türkçe + İngilizce senaryo yazar (Anthropic kullanır) |
| `step3_tts.py` | Senaryoyu ücretsiz seslendirir (edge-tts, anahtar gerekmez) |
| `step4_publish.py` | Ses dosyasını yükler, RSS akışını günceller |
| `.github/workflows/daily.yml` | Her sabah hepsini sırayla çalıştırır |
| `requirements.txt` | Gerekli Python paketleri |
| `.gitignore` | Depoya gitmemesi gereken dosyalar |

## Ücretler

Tek ücretli kalem Anthropic API'si (haber puanlama ve senaryo). Yeni hesaba verilen deneme kredisi
başlangıç için yeterli. GitHub, seslendirme ve podcast platformları ücretsiz.

## Kurulum (bir kerelik)

1. **API anahtarı:** console.anthropic.com → API Keys → Create Key. `sk-ant-` ile başlayan uzun kodu kopyala.
   Kimseyle paylaşma, koda yazma.
2. **Depo herkese açık olsun:** Settings → en alt → Change visibility → Public.
3. **Dosyaları yükle:** Add file → Upload files → bu klasördeki dosyaları sürükle → Commit changes.
4. **daily.yml:** Add file → Create new file → ad kutusuna `.github/workflows/daily.yml` yaz →
   dosyanın içeriğini yapıştır → Commit changes. (Zaten varsa: dosyayı aç → kalem → içeriği değiştir.)
5. **Anahtarı ekle:** Settings → Secrets and variables → Actions → New repository secret →
   Name: `ANTHROPIC_API_KEY`, Secret: `sk-ant-...` kodun.
6. **Yazma izni:** Settings → Actions → General → Workflow permissions → Read and write permissions → Save.
7. **E-posta:** `step4_publish.py` içindeki iki `senin@mailin.com` yerine kendi adresini yaz.
8. **Kapaklar:** 3000x3000 piksel iki kare görsel hazırla (Canva). `docs/cover_tr.jpg` ve `docs/cover_en.jpg`
   olarak yükle (Upload files ekranında ad kutusuna `docs/` yazarak ya da önce docs klasörünü oluşturarak).
9. **İlk çalıştırma:** Actions sekmesi → Daily Podcast → Run workflow. Yeşil tik bekle (birkaç dakika).
10. **GitHub Pages:** Settings → Pages → Branch: `main`, klasör: `/docs` → Save.
11. **Kontrol:** Şu adresler açılmalı:
    - `https://KULLANICIADIN.github.io/first-boot/feed_tr.xml`
    - `https://KULLANICIADIN.github.io/first-boot/feed_en.xml`
12. **Platformlara bağla (her dil için bir kez):**
    - Spotify: creators.spotify.com → podcast ekle → RSS ile getir → adresi yapıştır → e-postana gelen kodu gir.
    - Apple: podcastsconnect.apple.com → yeni şov → RSS feed → adresi yapıştır.
    - YouTube Music: YouTube Studio → Oluştur → Yeni podcast → RSS ile ekle.

Bundan sonra her sabah 03:00 UTC'de kendiliğinden çalışır.

## Ayarlar

- **Ses:** `step3_tts.py` → `VOICES` (İngilizce alternatifleri: `en-GB-LibbyNeural`, `en-GB-MaisieNeural`)
- **Podcast adı ve açıklaması:** `step4_publish.py` → `PODCASTS`
- **Haber kaynakları:** `step1_news.py` → `FEEDS`
- **Saat:** `daily.yml` → `cron` satırı (UTC)

## Sorun olursa

Actions sekmesinde kırmızı çarpılı işe tıkla, kırmızı adımı aç, hata mesajını kopyala.
