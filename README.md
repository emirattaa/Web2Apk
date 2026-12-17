# HTML2APK (GitHub Pages + GitHub Actions)

Tek dosyalik HTML/CSS/JS uygulamalarini dogrudan tarayicidan yukleyip GitHub Actions uzerinde imzali Android `.apk` olarak derleyen sistem.

## Klasor Yapisi

- `.github/workflows/deploy-pages.yml` — `web/` klasorunu GitHub Pages'e yayinlar.
- `.github/workflows/build-apk.yml` — Android WebView sablonunu Gradle ile derleyip GitHub Releases'a `.apk` olarak yukler.
- `web/index.html` — GitHub Pages uzerinde calisan derleyici arayuzu.
- `android-template/` — Hafif, bagimliliksiz Java WebView Android sablonu (minSdk 24, targetSdk 34).
- `scripts/prepare_build.py` — Kullanicinin HTML, ikon ve yapilandirma dosyalarini Android projesine yerlestirir.

## Kurulum (3 Adim)

1. **Dosyalari repoya yukle**
   ZIP icerigini dogrudan GitHub reponun kok dizinine (`main` dalina) cikartip yukle.

2. **GitHub Pages kaynagini Actions yap**
   Repo -> **Settings** -> **Pages** -> **Build and deployment** -> **Source** secenegini **GitHub Actions** yap.
   Ardindan **Actions** sekmesinden `Deploy GitHub Pages` is akisini calistir (veya `web/` altinda bir degisiklik gonder).

3. **GitHub Token olustur ve panele gir**
   GitHub -> **Settings** -> **Developer settings** -> **Personal access tokens** -> **Fine-grained tokens** -> **Generate new token**:
   - **Repository access**: Sadece bu repoyu sec.
   - **Repository permissions**:
     - `Actions`: **Read and write**
     - `Contents`: **Read and write**
   
   GitHub Pages siteni ac, sag ustteki **GitHub Ayarlari** butonuna tikla, kullanici adi, repo adi ve token'i kaydedip test et.

## Opsiyonel: Sabit Imza Anahtari (Keystore)

Varsayilan olarak her derlemede gecici bir imza anahtari uretilir. Ayni paket adina sahip uygulamanin uzerine guncelleme kurabilmek icin kendi `.jks` anahtarini Base64'e cevirip repo **Secrets** alanina ekleyebilirsin:
- `KEYSTORE_BASE64`
- `KEYSTORE_PASSWORD`
- `KEY_ALIAS`
- `KEY_PASSWORD`
