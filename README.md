# Folio ATS

Tarayıcıda çalışan Türkçe CV inceleme uygulaması. Özel HTML, CSS ve JavaScript arayüzünü Python standart kütüphanesindeki yerel HTTP sunucusu sunar. Uygulama açılışında CV ayrıştırıcıları veya model SDK’ları yüklenmez. Plotly yalnızca bir aday raporunda grafik gerektiğinde yerel sunucudan alınır.

## Başlatma

Python 3.11 veya üstü ile Windows PowerShell'de proje klasöründe:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

macOS veya Linux için:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

[Folio ATS’yi aç](http://127.0.0.1:8766). Farklı port için `app.py --port 8767` kullanın. Sunucu yalnızca yerel bilgisayardan gelen isteklere açıktır.

## Model ayarları

Sağ üstten **Model ayarları** düğmesine basın. Anthropic, Gemini, OpenAI, Groq veya OpenRouter seçin. Gemini için ilk seçenek `gemini-3.5-flash-lite`, Anthropic için `claude-sonnet-5-5`. Hesabınızda etkin başka bir modeli **Başka model** ile girebilirsiniz.

Groq ve OpenRouter için isteğe bağlı ortam veya yerel `.env` ayarları:

```dotenv
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
OPENROUTER_API_KEY=
OPENROUTER_MODEL=baidu/ernie-5.5-flash-preview:free
```

`*_MODEL` uygulamada sağlayıcı seçildiğinde ilk gösterilecek modeli belirler. Ayarları değiştirdikten sonra sayfayı yenileyin. Sağlayıcı anahtarlarını arayüzden de girebilirsiniz. Groq istekleri doğrudan Groq API’ye, OpenRouter istekleri OpenRouter API’ye gönderilir.

API anahtarını şifre alanına girin. Sayfaya girilen anahtar yalnızca bellekte tutulur. Sunucuda önceden tanımlı `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` veya `OPENAI_API_KEY` ortam değişkenleri veya yerel `.env` değerleri de kullanılabilir. Sunucudaki anahtarın değeri tarayıcıya gönderilmez. Anahtar ve belgeler kalıcı olarak saklanmaz. Analiz düğmesine basıldığında ilgili metin seçtiğiniz sağlayıcıya gönderilir.

## Araçlar

- **İlan eşleştirme** — İlanı yapıştırın veya TXT yükleyin. Birden fazla aday için PDF, DOCX veya TXT seçebilirsiniz. Alt puanların toplamını Python hesaplar. Karşılanmayan tek bir zorunlu kriter tavanı 59’a, iki veya daha fazlası 39’a indirir. Belirsiz kriterler tavanı etkilemez. Sıralı karşılaştırmayı CSV ve Excel olarak indirebilirsiniz.
- **CV okunabilirliği** — İlan gerektirmez. Metin çıkarma kontrolü en fazla 40 puan, dört yapısal kontrol ise 15’er puan getirir. Her alıntı kaynak metinde doğrulanır. Sonuçta puan dökümü, öneriler ve modele gönderilen metin yer alır.

Dosya başına sınır 20 MB’dir. PDF için metin katmanı gerekir. Türkçe TXT için UTF-8, BOM içeren UTF-16 ve Windows-1254 desteklenir. Araç değiştirirken dosyalar ve sonuçlar sayfa belleğinde korunur. Sayfayı yeniden yüklemek oturumu temizler.

Gemini geçici 502, 503 veya 504 yanıtı verirse uygulama kısa bir beklemenin ardından aynı modeli bir kez daha dener. Devam eden 503 durumunda ayarlardan başka bir model seçebilirsiniz.
