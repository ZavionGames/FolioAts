# Folio ATS

Folio ATS, Türkçe arayüzlü bir CV değerlendirme uygulamasıdır. **İlan eşleştirme** ile birden fazla CV’yi aynı iş ilanına göre karşılaştırabilirsiniz. **CV okunabilirliği** ile ilan girmeden tek bir CV’nin metninin ve bölümlerinin ne kadar iyi okunabildiğini inceleyebilirsiniz.

Arayüz bilgisayarınızda çalışır. Dosyadan metin çıkarma ve puan hesabı yereldir. Analizi başlattığınızda CV metni ve varsa iş ilanı, seçtiğiniz yapay zekâ sağlayıcısına gönderilir.

## Kurulum

Python 3.11 veya üzeri ve desteklenen sağlayıcılardan birine ait API anahtarı gerekir. Git kullanıyorsanız depoyu aşağıdaki komutlarla indirin. ZIP olarak indirdiyseniz arşivi açıp terminali `app.py` dosyasının bulunduğu klasörde açın.

```sh
git clone https://github.com/ZavionGames/FolioAts.git
cd FolioAts
```

**Windows · PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**macOS veya Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Tarayıcıda [Folio ATS’yi açın](http://127.0.0.1:8766). Uygulama açıkken terminal penceresini açık bırakın. Durdurmak için `Ctrl+C` kullanın. **Sonraki açılışlarda** proje klasöründe yalnızca kendi sisteminize ait komut bloğunun son satırını çalıştırmanız yeterlidir.

## İlk değerlendirme

1. Sağ üstteki **Model ayarları** düğmesinden sağlayıcıyı ve modeli seçin. API anahtarınızı şifre alanına girip **Tamam** düğmesine basın.
2. **İlan eşleştirme** için ilanı yapıştırın veya TXT dosyası yükleyin. Aday CV’lerini seçip **Değerlendir** düğmesine basın. Sonuçlar puana göre sıralanır. Aday raporlarında puan gerekçelerini, zorunlu kriter kanıtlarını ve önerileri inceleyebilir, karşılaştırmayı CSV veya Excel olarak indirebilirsiniz.
3. Yalnızca belgeyi kontrol etmek için **CV okunabilirliği** sekmesini açın, bir CV yükleyin ve **Okunabilirliği kontrol et** düğmesine basın. Raporda beş kontrolün puanını, kaynak alıntılarını ve modele gönderilen metni görebilirsiniz.

CV için **PDF, DOCX veya TXT** kullanın. Dosya başına yükleme sınırı **20 MB**. PDF’nin okunabilir metin katmanı içermesi gerekir. TXT için UTF-8, BOM içeren UTF-16 ve Windows-1254 desteklenir.

## Sağlayıcı ve model ayarları

Anahtarı arayüzden giriyorsanız ek yapılandırma gerekmez. Her açılışta aynı ayarları kullanmak için ortam değişkenlerini veya `app.py` ile aynı klasörde yer alan yerel bir `.env` dosyasını kullanabilirsiniz.

| Sağlayıcı | Anahtar değişkeni | İsteğe bağlı model değişkeni | İlk gösterilen model |
| --- | --- | --- | --- |
| Anthropic | `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL` | `claude-sonnet-5-5` |
| Gemini | `GEMINI_API_KEY` | `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| OpenAI | `OPENAI_API_KEY` | `OPENAI_MODEL` | `gpt-4.1-mini` |
| Groq | `GROQ_API_KEY` | `GROQ_MODEL` | `openai/gpt-oss-20b` |
| OpenRouter | `OPENROUTER_API_KEY` | `OPENROUTER_MODEL` | `baidu/ernie-5.5-flash-preview:free` |

Örneğin OpenRouter üzerinden **ERNIE-5.5-Flash-Preview (free)** kullanmak için aşağıdaki örnekteki anahtar alanını kendi yerel `.env` dosyanızda doldurun. Dosyayı değiştirdikten sonra sayfayı yenileyin.

```dotenv
OPENROUTER_API_KEY=
OPENROUTER_MODEL=baidu/ernie-5.5-flash-preview:free
```

Öncelik sırası, arayüze girilen anahtar → ortam değişkeni → `.env` şeklindedir. Sunucuda tanımladığınız anahtarın değeri tarayıcıya gönderilmez. Arayüzden girdiğiniz anahtar ve yüklediğiniz dosyalar sayfa yenilendiğinde temizlenir. `.env` dosyası Git dışında tutulur. Listede bulunmayan bir model için **Başka model** seçeneğine hesabınızın erişebildiği model kimliğini girin.

## Puanlar nasıl hesaplanır?

**İlan eşleştirme.** Model her alan için puan ve CV’den gerekçe üretir. Uygulama yanıtı Pydantic ile doğrular ve alt puanları Python’da toplar.

| Alan | En yüksek puan |
| --- | ---: |
| Teknik beceri | 30 |
| Deneyim | 25 |
| Anahtar kelimeler | 15 |
| Eğitim ve sertifikalar | 10 |
| Başarılar ve etki | 10 |
| ATS formatı | 10 |
| **Toplam** | **100** |

Açıkça karşılanmayan bir zorunlu kriter varsa genel puan en fazla **59**, iki veya daha fazla varsa en fazla **39** olur. Belirsiz kalan kriterler bu hesabın dışında tutulur. Örneğin alt puanları 82 eden ve bir zorunlu kriteri karşılamayan adayın raporunda genel puan 59 görünür.

**CV okunabilirliği.** Çıkarılan metinde harf içeren ilk 40 sözcük birer puan getirir. Okunabilen bölüm başlığı, bütünlüğü korunan kayıt, kayıtla ilişkilendirilebilen tarih ve anlaşılır açıklama için ayrı ayrı 15 puan verilir. Uygulama modelin döndürdüğü alıntıları kaynak metinde doğrular. Ekrandaki yüzde bu beş belge kontrolünün sonucunu gösterir.

## Sık karşılaşılan durumlar

| Durum | Ne yapmalı? |
| --- | --- |
| Değerlendirme düğmesi pasif | Sağlayıcı için anahtar ve model seçildiğini, en az bir CV yüklendiğini kontrol edin. İlan eşleştirmede ilan metni de gerekir. |
| PDF sayfasından metin okunamıyor | Taranmış belgeye OCR ile metin katmanı ekleyin veya CV’nin DOCX sürümünü yükleyin. |
| Gemini HTTP 503 döndürüyor | Uygulama bir kez daha dener. Hata sürerse model ayarlarından erişebildiğiniz başka bir Gemini modelini seçin veya daha sonra tekrar deneyin. |
| 8766 portu kullanımda | Başlatma komutunun sonuna `--port 8767` ekleyin ve tarayıcıda `http://127.0.0.1:8767` adresini açın. |

Arayüz [web](web/) klasöründeki HTML, CSS ve JavaScript dosyalarından oluşur. Yerel Python sunucusunun giriş noktası [app.py](app.py), bağımlılık listesi [requirements.txt](requirements.txt) dosyasıdır.
