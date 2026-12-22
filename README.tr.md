<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm: Hyprland için yerel yapay zekâ merceği" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh.md">中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <b>Türkçe</b> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم (Chashm) — ekranın için yapay zekâ merceği

**Ekranındaki herhangi bir şeyi işaret et. Ne istersen sor.**

Chashm, **Wayland üzerinde Hyprland / Omarchy** için an AI screen lens tarzı, yerel öncelikli bir kaplamadır. `SUPER + SHIFT + Z` tuşlarına bas, bir bölge seç (ya da tüm ekranı al / panodaki görseli yapıştır); yanıt buzlu cam panelde kelime kelime görünür — **OpenAI uyumlu herhangi bir görüntü API'si** ile (varsayılan GapGPT). API anahtarın yalnızca bilgisayarında kalır.

> Durum: **v2.0** — hesaplar, abonelikler, yönetici onaylı ödemeler, web paneli/PWA, masaüstünde hesap modu ve Windows/Android sürümleri. Backend/frontend/paketleme testleri, offscreen Qt testleri ve yerel sahte sunucularla doğrulandı; sürüm hazırlanırken kaplama canlı olarak, gerçek bir API veya üretim sunucusu çalıştırılmadı.

![Seçim kaplaması](docs/preview-select.png)

![Farsça (RTL) yanıt paneli](docs/preview-result.png)

*Birinci görsel: büyüteçle grafik seçimi (İngilizce arayüz). İkinci: araçlar ve hızlı düğmelerle akışlı yanıt (Farsça RTL arayüz). Önizlemeler gerçek bileşenlerden ekran dışında oluşturuldu; masaüstüne dokunulmaz.*

---

## 🆕 2.0'da yenilikler

Sürüm 2.0, kendi barındırdığınız sunucuda **Chashm hesapları** ekler: haftalık veya aylık kotalı Free / Plus / Pro planları, yönetici onaylı karttan karta ödeme ve fiş yükleme, iki dilli web paneli (`(desktop account panel)`), yönetim paneli (`(desktop admin panel)`), PWA ve masaüstünde **Kendi API anahtarım (BYOK)** yanında **Chashm hesabı (abonelik)** modu. Ayrıca **Windows** (`Chashm.exe`) ve **Android** (`Chashm-Android.apk`) sürümleri de var.

> **Abonelikler için dağıtılmış bir sunucu gerekir.** Kılavuz: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md). Hiçbir uygulama yapay zekâ anahtarı veya ödeme bilgisi içermez; BYOK sunucusuz çalışmaya devam eder.

---

## ✨ Özellikler

- **Tek tuşla kaplama** — `SUPER + SHIFT + Z` çerçevesiz, yarı saydam koyu kaplamayı açar/kapatır; «چشم» uygulama menüsünde de vardır ve ayrı bir **Chashm Settings** eylemi bulunur.
- **Bölge, tam ekran veya pano** — sürükleyip bırakınca otomatik analiz; `Ctrl+A` tüm ekran; `Ctrl+V` panodaki görsel.
- **Büyüteç** — fare tekerleği veya `+` / `-` ile **1,5× – 5,0×** yakınlaştırma; geçerli oran imlecin yanında görünür.
- **Akışlı yanıtlar** — metin kelime kelime gelir; Markdown başlıkları, listeler, numaralı listeler, alıntılar, bağlantılar ve kod blokları desteklenir. Model düşünürken hareketli göz ve görsel kartı tarama animasyonu gösterir.
- **Takip soruları** — sohbet bağlamı korur; seçilen görsel ilk tura bağlı kalır.
- **Hızlı düğmeler** — *Bu nedir?*, *Metni oku* (OCR), *Çevir* (seçilen yanıt diline), *Ayrıntılar*, *Özetle*.
- **Araçlar** — yanıtı kopyala, görseli kopyala, görseli kaydet (PNG/JPEG), hatadan sonra yeniden dene, yeni bölge seç, ayarları aç.
- **Kalıcı Wayland panosu** — Wayland'de `wl-copy` kullanılır; böylece metin/görsel kaplama kapandıktan sonra da panoda kalır (Qt panosu yedek).
- **42 yanıt dili, 19 arayüz dili** — arayüz ve yanıt dili ayrı; RTL/LTR desteği, yanıt başına otomatik yön, her yazı sistemine uygun yazı tipi.
- **Kendi sağlayıcın** — varsayılan Base URL `https://api.gapgpt.ir/v1`; OpenAI uyumlu her görüntü uç noktası çalışır. Model listesini tek tıkla al veya adı elle yaz.
- **Yerel ve gizli** — API anahtarı yalnızca `~/.config/lens-eye/config.json` içinde (mod `600`, atomik yazma); telemetri yok, diskte geçmiş yok; ekran görüntüleri yalnızca ayarladığın sağlayıcıya gider.
- **Sağlam ağ katmanı** — SSE ve normal yanıtlar, yanlış `Content-Type`, liste biçimli içerik, anlaşılır hata mesajları, eski isteklerin iptali ve hata durumunda geçmişin geri alınması.

---

## 🧠 Diller

**Yanıt dilleri (42):** Farsça, İngilizce, Arapça, Türkçe, Rusça, Çince (basitleştirilmiş), Japonca, Korece, İspanyolca, Fransızca, Almanca, İtalyanca, Portekizce, Hintçe, Endonezce, Felemenkçe, Ukraynaca, İbranice, Urduca, Vietnamca, Lehçe, İsveççe, Danca, Norveççe, Fince, Çekçe, Slovakça, Romence, Macarca, Yunanca, Bulgarca, Hırvatça, Sırpça, Katalanca, Bengalce, Tayca, Malayca, Filipince, Svahili, Azerbaycanca, Kürtçe (Sorani), Peştuca.

**Arayüz dilleri (19, eksiksiz çeviri):** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

- **Yanıt dili = Otomatik** (varsayılan): son mesajının dilinde yanıtlar; uygulamanın oluşturduğu istemlerde arayüz dilini kullanır.
- **Yanıt dili = sabit**: her zaman seçilen dilde yanıtlar, görseldeki metni özgün dilinde alıntılar.
- Arayüz yönü (RTL/LTR) yalnızca **arayüz diline** bağlıdır; her yanıtın kendi yönü vardır; kod blokları daima LTR kalır.
- `□□□` kutuları mı görüyorsun? O yazı sistemi için Noto yazı tiplerini kur (bkz. [Gereksinimler](#-gereksinimler)).

---

## 📦 Gereksinimler

| Bileşen | Ne için | Notlar |
|---|---|---|
| **Wayland üzerinde Hyprland** | Tam ekran kaplama, pencere kuralları, monitör algılama | Omarchy'de geliştirildi; kurulum betiği hem Lua yapılandırmasını hem klasik `hyprland.conf` dosyasını destekler |
| **Python ≥ 3.9** | Uygulama çalışma zamanı | `overlay.py` tek dosyalık bir PySide6 uygulamasıdır |
| **PySide6 (Qt 6)** | Arayüz | Arch paketi `pyside6` veya pip paketi `PySide6` |
| **grim** | Ekran görüntüsü | `grim -o <monitor> -` etkin monitörü yakalar |
| **wl-clipboard** (`wl-copy`) | Kalıcı pano | Kesinlikle önerilir; yoksa Qt panosu yalnızca kaplama açıkken çalışır |
| **Noto yazı tipleri + JetBrains Mono Nerd** | Net çok dilli metin | Önerilen: `noto-fonts`, `ttf-jetbrains-mono-nerd`; Çince/Japonca/Korece için CJK yazı tipleri ekle |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# CJK glifleri için isteğe bağlı (Omarchy'de: noto-fonts-cjk-vf)
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu (paket adları sürüme göre değişir)

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> Kurulum betiği `python3`, `PySide6`, `grim` ve `wl-copy` öğelerini denetler ve eksikse bu komutları gösterir. Denetimi atlamak için: `./install.sh --skip-deps`.

---

## 🚀 Kurulum

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

Hepsi bu. Kurulum betiği kullanıcı olarak çalışır (root gerekmez) ve şunları yapar:

1. `overlay.py` dosyasını `~/.local/share/lens-eye/overlay.py` konumuna kopyalar.
2. Başlatıcıyı `~/.local/bin/lens-eye` konumuna kurar.
3. Simgeyi `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg` konumuna kurar.
4. Masaüstü girdisini (**Settings** eylemiyle) `~/.local/share(desktop account panel)lications/lens-eye.desktop` konumuna kurar.
5. Hyprland yapılandırmasına işaretli ve tekrarlanabilir bir blok ekler:
   - Lua/Omarchy: `~/.config/hypr/bindings.lua` ve `~/.config/hypr/looknfeel.lua`
   - Klasik: `~/.config/hypr/hyprland.conf`
   - Değiştirilen her dosyanın zaman damgalı yedeği `~/.local/state/lens-eye/backups/` altına kaydedilir.
6. `hyprctl reload` çalıştırır ve `hyprctl configerrors` denetler (Hyprland çalışıyorsa).

Seçenekler:

| Seçenek | Etkisi |
|---|---|
| `--skip-deps` | Bağımlılık denetimi başarısız olsa da dosyaları kur |
| `--no-hypr` | Hyprland yapılandırmasına dokunma (`hypr/` içinden parçayı kendin ekle) |
| `--no-reload` | `hyprctl reload` çalıştırma |
| `--help` | Yardımı göster |

**Elle yapılandırma:** [`hypr/`](hypr/) klasöründen uygun dosyayı kopyala: Lua/Omarchy için `bindings.lua.snippet` + `looknfeel.lua.snippet`, klasik yapılandırma için `hyprland.conf.snippet`. `@LAUNCHER@` ifadesini `~/.local/bin/lens-eye` tam yoluyla değiştir ve Hyprland'i yeniden yükle.

### İlk çalıştırma

1. **`SUPER + SHIFT + Z`** tuşlarına bas veya uygulama menüsünden **چشم / Chashm (AI Lens)** öğesini aç.
2. İlk açılışta **Ayarlar** penceresi otomatik açılır:
   - **API Base URL** — varsayılan `https://api.gapgpt.ir/v1` (OpenAI, OpenRouter, yerel sunucu vb. için değiştir).
   - **API anahtarı** — kendi anahtarını yapıştır (yalnızca yerelde saklanır).
   - **Model** — **Modelleri getir** düğmesine bas veya görüntü destekli bir model adı yaz (ör. `gpt-4o-mini`).
   - **Arayüz dili** ve **Yanıt dili** — önizleme anında güncellenir.
3. **Kaydet** düğmesine bas; kaplama açılır.

Ayarları istediğin zaman paneldaki **Ayarlar** düğmesinden, uygulama menüsündeki **Chashm Settings** eyleminden veya şu komutla açabilirsin:

```bash
lens-eye --settings
```

> Ayarları açmak, zaten açık olan bir kaplamayı asla kapatmaz.

---

## 🕹️ Kullanım

### Seçim ekranı

| Eylem | Ne yapar |
|---|---|
| **Sol fare düğmesiyle sürükle** | Bölge seçer; bırakınca otomatik analiz eder |
| **Enter** | Geçerli seçimi onaylar |
| **`Ctrl + A`** | Tüm ekranı analiz eder |
| **`Ctrl + V`** | Panodaki görseli analiz eder |
| **`R`** veya **sağ tık** | Seçimi sıfırlar |
| **Fare tekerleği** veya **`+` / `-`** | Büyüteci yakınlaştırır (1,5×–5,0×) |
| **`Esc`** | Kaplamayı kapatır |

24×24 px'den küçük seçimler yok sayılır.

### Sonuç paneli

- **Hızlı düğmeler:** Bu nedir? / Metni oku / Çevir / Ayrıntılar / Özetle — tek tıkla istemi gönderir.
- **Takip kutusu:** Sorunu yaz ve `Enter` veya **Gönder** tuşuna bas; görsel sohbet boyunca bağlamda kalır.
- **Yanıtı kopyala / Görseli kopyala:** Wayland'de `wl-copy` kullanır; kaplama kapandıktan sonra da panoda kalır.
- **Görseli kaydet:** Seçilen kırpmayı PNG veya JPEG olarak kaydeder; varsayılan klasör `~/Pictures` (varsa), yoksa ev dizini; ad `chashm-YYYYMMDD-HHMMSS.png` biçimindedir.
- **Yeniden dene:** Hatadan sonra görünür ve son soruyu yeniden gönderir.
- **Yeniden seç / Ayarlar / ×:** Yeni bölge seç, yapılandırmayı düzenle veya kaplamayı kapat.
- **`Esc`** kaplamayı kapatır.

---

## 🔑 Yapılandırma

Ayarlar `~/.config/lens-eye/config.json` dosyasında saklanır (ilk kayıtta oluşturulur, her zaman mod `600`):

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "tr",
  "answerLang": "auto"
}
```

| Anahtar | Anlamı | Değerler |
|---|---|---|
| `baseUrl` | OpenAI uyumlu API tabanı (sağlayıcının beklediği sürüm yolunu ekle) | `http://` veya `https://` URL |
| `apiKey` | Sağlayıcı anahtarın | metin; yalnızca bu yerel dosyada kalır |
| `model` | Görüntü destekli model adı | metin, ör. `gpt-4o-mini` |
| `uiLang` | Arayüz dili | 19 koddan biri (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | Yanıt dili | `"auto"` veya 42 dil kodundan biri |

- **Modelleri getir** düğmesi anahtarınla `GET <baseUrl>/models` çağrısı yapar.
- Elle düzenlenen dosyadaki geçersiz değerler güvenli varsayılanlara döner; izinleri geniş eski dosyalar yüklenirken `600` yapılır.
- Şablon: [`config/config.example.json`](config/config.example.json). Gerçek anahtarı asla commit etme.
- Kurulum hiçbir yapılandırma dosyası oluşturmaz; Ayarlar'da **Kaydet**'e basılana kadar hiçbir şey yazılmaz.

---

## 🔒 Gizlilik

- **Ekran görüntün** yalnızca senin yapılandırdığın API uç noktasına, senin anahtarınla gönderilir.
- **API anahtarı** yalnızca `~/.config/lens-eye/config.json` içinde saklanır (mod `600`); uygulama günlüklerine yazılmaz ve bu depoda yer almaz.
- **Sohbet geçmişi** yalnızca bellekte tutulur; kaplama kapanınca veya yeni bölge seçilince silinir. Görsel diske yalnızca **Görseli kaydet**'e bastığında yazılır.
- **Telemetri, analiz, hesap veya arka plan ağ etkinliği yoktur.** Tek ağ çağrıları yapılandırdığın Base URL'ye gider (`/chat/completions` ve istek üzerine `/models`).
- Varsayılan sağlayıcı GapGPT'dir (`https://api.gapgpt.ir/v1`); `baseUrl` değerini herhangi bir uyumlu sağlayıcıya veya yerel sunucuya yönlendirebilirsin.

---

## 🛠️ Sorun giderme

| Sorun | Çözüm |
|---|---|
| `SUPER + SHIFT + Z` bir şey yapmıyor | `./install.sh` betiğini yeniden çalıştır, `hyprctl reload` yap, `hyprctl configerrors` ve `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` günlüğünü denetle |
| Günlük `overlay.py not found` diyor | `./install.sh` betiğini yeniden çalıştır; başlatıcı `~/.local/share/lens-eye/overlay.py` bekler |
| Kaplamada ekran siyah | Hyprland oturumunda `grim` ve `hyprctl` çalışıyor mu denetle |
| Ayarlar penceresi tam ekran veya çerçeveli açılıyor | Hyprland kuralları yüklenmemiş; işaretli blokları denetle ve yeniden yükle |
| Kısayol açık kaplamayı kapatıyor | Tasarım gereği: kısayol açar/kapatır. Açıkken **Ayarlar** düğmesini kullan |
| Harfler yerine `□□□` | O yazı sistemi için Noto yazı tiplerini kur (Çince/Japonca/Korece için CJK) |
| `HTTP 401/403` | API anahtarı yanlış veya boş; Ayarlar'da yeniden gir |
| `HTTP 404` veya «model bulunamadı» | `baseUrl` değerini denetle (genellikle `/v1` gerekir), **Modelleri getir**'e bas ve görüntü destekli bir model seç |
| Boş yanıt veya akış kesiliyor | Sağlayıcı kotasını/ağı denetle ve **Yeniden dene**'ye bas; başarısız tur geçmişten çıkarılır |
| Kopyalama yalnızca kaplama açıkken çalışıyor | Wayland'de `wl-copy` için `wl-clipboard` kur |
| `lens-eye: command not found` | `~/.local/bin` yolunu `PATH`'e ekle veya `~/.local/bin/lens-eye` dosyasını doğrudan çalıştır |
| Hyprland dışında kaplama görünmüyor | Desteklenen hedef Hyprland/Wayland; algılama `hyprctl`, yakalama `grim` kullanır |

---

## 🧪 Testler

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

Offscreen test paketi 19 arayüz çeviri tablosunu, RTL/LTR mantığını, Markdown oluşturma ve kaçışlamayı, yapılandırma güvenliği ve doğrulamasını, yerel sahte HTTP sunucusuna karşı akış ve model getirmeyi, tüm dillerde Ayarlar penceresini, panel araçlarını (kopyala/kaydet/yeniden dene/RTL) ve boş yanıt/boş pano durumlarını denetler. **Kaplamayı asla açmaz, ekranı asla yakalamaz ve gerçek bir API'yi asla çağırmaz.**

---

## 🧹 Kaldırma

```bash
./uninstall.sh            # uygulama dosyalarını ve Hyprland bloklarını kaldırır, yapılandırmayı/anahtarı korur
./uninstall.sh --purge    # ~/.config/lens-eye ve yedekleri de siler
```

Kaldırıcı yalnızca kendi eklediği işaretli blokları siler, gerekirse Hyprland'i yeniden yükler, çalışan kaplamayı yalnızca PID dosyası kurulu `overlay.py` dosyasını gösteriyorsa durdurur ve yapılandırmanın geri kalanına dokunmaz.

---

## 📄 Lisans

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm bağımsız bir projedir; an AI screen lens veya GapGPT ile bağlantılı değildir. «OpenAI uyumlu», yaygın `/chat/completions` biçimini kullanmak anlamına gelir; sağlayıcıyı sen seçersin.
