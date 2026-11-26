from collections.abc import Callable
from xml.sax.saxutils import escape

from pydantic import ValidationError

from models import Assessment


CATEGORIES = {
    "teknik_beceri": ("Teknik beceri", 30),
    "deneyim": ("Deneyim", 25),
    "anahtar_kelime": ("Anahtar kelimeler", 15),
    "egitim_sertifika": ("Eğitim ve sertifikalar", 10),
    "basarilar": ("Başarılar ve etki", 10),
    "ats_format": ("ATS formatı", 10),
}


def score_band(score: int) -> tuple[str, str]:
    for threshold, advice, color in [
        (80, "Mülakata çağır", "#16805c"),
        (60, "Değerlendirilebilir", "#ac8300"),
        (40, "Yedek listede tut", "#c25b11"),
    ]:
        if score >= threshold:
            return advice, color
    return "Uygun değil", "#bc3545"


def evaluate(job: str, cv: str, generate: Callable[[str], str]) -> Assessment:
    message = f"<is_ilani>\n{escape(job)}\n</is_ilani>\n<cv>\n{escape(cv)}\n</cv>"
    for attempt in range(2):
        raw = generate(message)
        try:
            result = Assessment.model_validate_json(raw)
            break
        except ValidationError as error:
            if attempt:
                raise ValueError("Model iki denemede de geçerli değerlendirme verisi üretmedi.") from None
            issues = error.errors(include_input=False, include_url=False)
            fields = [f"{'.'.join(map(str, e['loc']))} ({e['type']})" for e in issues[:12]]
            message += "\nJSON şemasına uyarak yeniden değerlendir. Doğrulama hataları: " + ", ".join(fields)

    total = sum(score.puan for _, score in result.alt_puanlar)
    missing = sum(item.durum == "karşılanmıyor" for item in result.zorunlu_kriterler)
    ceiling = 100 if missing == 0 else 59 if missing == 1 else 39
    result.genel_ats_puani = min(total, ceiling)
    result.oneri = score_band(result.genel_ats_puani)[0]
    return result
