from time import sleep
import anthropic
import httpx
import openai
from urllib.parse import quote

from prompts import SYSTEM_PROMPT


class ProviderError(Exception):
    def __init__(self, message: str, *, stop_batch: bool = False):
        super().__init__(message)
        self.stop_batch = stop_batch


def status_error(provider, status, body):
    details = str(body).lower()
    if status == 401 or any(s in details for s in ("api_key_invalid", "api key not valid", "api key expired")):
        detail = "API anahtarı geçersiz veya süresi dolmuş. Anahtarınızı kontrol edin."
    elif status == 403:
        detail = "Erişim reddedildi. API anahtarının proje ve model izinlerini kontrol edin."
    elif status == 404:
        detail = "Model bulunamadı. Hesabınızın erişebildiği bir model seçin."
    elif status == 429:
        detail = "İstek sınırına ulaşıldı. Kotanızı kontrol edip daha sonra deneyin."
    elif status >= 500:
        detail = "Model şu anda hizmet veremiyor. Model ayarlarından başka bir model seçebilir veya daha sonra yeniden deneyebilirsiniz."
    elif "location" in details or "region" in details:
        detail = "Sağlayıcı bu bölgeden gelen isteğe izin vermedi."
    elif status == 413 or any(s in details for s in ("context_length", "input token", "context window")):
        detail = "CV metni modelin giriş sınırını aşıyor."
    elif "temperature" in details:
        detail = "Model bu sıcaklık ayarını desteklemiyor. Farklı bir model seçin."
    else:
        detail = "Sağlayıcı istek biçimini kabul etmedi. Seçili modelin metin üretimini desteklediğini kontrol edin."
    return ProviderError(f"{provider} (HTTP {status}): {detail}", stop_batch=status in (401, 403, 404, 429))


def gemini_text(model, key, message, system_prompt, sampling):
    model_id = quote(model.removeprefix("models/"), safe="")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": message}]}],
        "generationConfig": {"responseMimeType": "application/json", **sampling},
    }
    with httpx.Client(timeout=120) as client:
        for attempt in range(2):
            response = client.post(url, headers={"x-goog-api-key": key}, json=payload)
            if attempt or response.status_code not in (502, 503, 504):
                break
            sleep(1)
    if not response.is_success:
        raise status_error("Gemini", response.status_code, response.text)
    result = response.json()
    candidates = result.get("candidates") or []
    if not candidates:
        raise ProviderError("Gemini bu belge için yanıt üretmedi. Belgenin çıkarılabilir metnini kontrol edin.")
    parts = candidates[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def generate(provider: str, model: str, api_key: str, message: str, *, system_prompt: str = SYSTEM_PROMPT,
             temperature: float | None = 0) -> str:
    user = {"role": "user", "content": message}
    sampling = {} if temperature is None else {"temperature": temperature}
    try:
        if provider == "Gemini":
            return gemini_text(model, api_key, message, system_prompt, sampling)
        if provider == "Anthropic":
            with anthropic.Anthropic(api_key=api_key, timeout=120, max_retries=0) as client:
                response = client.messages.create(
                    model=model, system=system_prompt, messages=[user],
                    **sampling, max_tokens=8192,
                )
                return "".join(block.text for block in response.content if block.type == "text")
        endpoints = {"OpenAI": "https://api.openai.com/v1", "Groq": "https://api.groq.com/openai/v1",
                     "OpenRouter": "https://openrouter.ai/api/v1"}
        if provider not in endpoints:
            raise ProviderError("Bilinmeyen sağlayıcı.", stop_batch=True)
        token_limit = {"max_tokens": 8192} if provider == "OpenRouter" else {"max_completion_tokens": 8192}
        with openai.OpenAI(api_key=api_key, base_url=endpoints[provider], timeout=120, max_retries=0) as client:
            response = client.chat.completions.create(
                model=model, **sampling, **token_limit,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system_prompt}, user],
            )
            return (response.choices[0].message.content or "") if response.choices else ""
    except (anthropic.APIStatusError, openai.APIStatusError) as error:
        raise status_error(provider, error.status_code, error.body) from None
    except (anthropic.APIError, openai.APIError, httpx.RequestError, UnicodeError, ValueError):
        raise ProviderError("API bağlantısı kurulamadı. Anahtarı, bağlantıyı ve sağlayıcı ayarlarını kontrol edin.", stop_batch=True) from None
