from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Schema(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Score(Schema):
    puan: int = Field(ge=0)
    gerekce: Text


class Technical(Score):
    puan: int = Field(ge=0, le=30)


class Experience(Score):
    puan: int = Field(ge=0, le=25)


class Keywords(Score):
    puan: int = Field(ge=0, le=15)


class TenPoints(Score):
    puan: int = Field(ge=0, le=10)


class Scores(Schema):
    teknik_beceri: Technical
    deneyim: Experience
    anahtar_kelime: Keywords
    egitim_sertifika: TenPoints
    basarilar: TenPoints
    ats_format: TenPoints


class Criterion(Schema):
    kriter: Text
    durum: Literal["karşılanıyor", "karşılanmıyor", "belirsiz"]
    kanit: Text


class Assessment(Schema):
    aday_adi: Text
    alt_puanlar: Scores
    zorunlu_kriterler: list[Criterion]
    genel_ats_puani: int = Field(ge=0, le=100)
    eslesen_anahtar_kelimeler: list[Text]
    eksik_anahtar_kelimeler: list[Text]
    toplam_deneyim_yili: float = Field(ge=0)
    guclu_yonler: list[Text]
    zayif_yonler: list[Text]
    format_sorunlari: list[Text]
    oneri: Literal["Mülakata çağır", "Değerlendirilebilir", "Yedek listede tut", "Uygun değil"]
    ozet: Text
    cv_iyilestirme_onerileri: list[Text]
