"""ATS yerel web sunucusu. Arayüzün ilk isteğinde analiz paketlerini yüklemez."""
import argparse
import base64
import csv
import io
import json
import os
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}
MODELS = {
    "Anthropic": ["claude-sonnet-5-5", "claude-opus-5-5"],
    "Gemini": ["gemini-3.5-flash-lite", "gemini-3.8-flash"],
    "OpenAI": ["gpt-4.1-mini", "gpt-4.1"],
    "Groq": ["openai/gpt-oss-20b", "openai/gpt-oss-120b"],
    "OpenRouter": ["baidu/ernie-5.5-flash-preview:free"],
}
MAX_BYTES = 32 * 1024 * 1024


def settings():
    from dotenv import dotenv_values
    values = dotenv_values(ROOT / ".env")
    def value(name):
        return (os.getenv(name) or values.get(name) or "").strip()
    keys = {p: value(p.upper() + "_API_KEY") for p in MODELS}
    models = {}
    for provider, options in MODELS.items():
        preferred = value(provider.upper() + "_MODEL")
        models[provider] = list(dict.fromkeys([preferred, *options])) if preferred else options
    return keys, models


def read_upload(data):
    from parsers import read_text
    return read_text(data["name"], base64.b64decode(data["data"], validate=True))


def analyze(data, reading):
    from llm_client import generate
    provider = data["provider"]
    model = data["model"].strip()
    if provider not in MODELS or not model:
        raise ValueError("Sağlayıcı ve model seçin.")
    key = data.get("key", "").strip() or settings()[0][provider]
    if not key:
        raise ValueError("Seçili sağlayıcının API anahtarını girin.")
    text = read_upload(data["file"])
    request = partial(generate, provider, model, key)
    if reading:
        from readability import PROMPT, assess_readability
        points, rows, tips = assess_readability(text, partial(request, system_prompt=PROMPT, temperature=None))
        return dict(points=points, rows=rows, tips=tips, text=text)
    from evaluator import evaluate
    job = data["job"].strip()
    if not job:
        raise ValueError("İş ilanını girin.")
    return evaluate(job, text, request).model_dump()


def export(data, excel):
    from evaluator import CATEGORIES
    from models import Assessment
    rows = [["Sıra", "Aday", "Dosya", "ATS puanı", "Öneri", "Deneyim (yıl)",
             *(label for label, _ in CATEGORIES.values())]]
    for i, candidate in enumerate(data["results"], 1):
        item = Assessment.model_validate(candidate["item"])
        rows.append([i, item.aday_adi, str(candidate["name"]), item.genel_ats_puani, item.oneri,
                     item.toplam_deneyim_yili, *(getattr(item.alt_puanlar, field).puan for field in CATEGORIES)])
    if excel:
        import xlsxwriter
        buffer = io.BytesIO()
        with xlsxwriter.Workbook(buffer, {"in_memory": True, "strings_to_urls": False, "strings_to_formulas": False}) as book:
            sheet = book.add_worksheet("Karşılaştırma")
            header = book.add_format({"bold": True, "font_color": "white", "bg_color": "#183836"})
            for i, row in enumerate(rows):
                sheet.write_row(i, 0, row, header if i == 0 else None)
            sheet.freeze_panes(1, 2)
            sheet.autofilter(0, 0, len(rows)-1, len(rows[0])-1)
            sheet.autofit(320)
        return buffer.getvalue()
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=";")
    for row in rows:
        writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for v in row])
    return output.getvalue().encode("utf-8-sig")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, status, mime, body):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def reply(self, data, status=200):
        self.send_data(status, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode())

    def local_request(self):
        host = self.headers.get("Host", "")
        allowed = {f"{name}:{self.server.server_port}" for name in ("localhost", "127.0.0.1")}
        return host in allowed and self.headers.get("Origin", f"http://{host}") == f"http://{host}"

    def do_GET(self):
        if not self.local_request():
            return self.reply({"error": "Yerel adresi kullanın."}, 403)
        route = urlsplit(self.path).path
        if route in ASSETS:
            name, mime = ASSETS[route]
            return self.send_data(200, mime + "; charset=utf-8", (ROOT / "web" / name).read_bytes())
        if route == "/api/config":
            keys, models = settings()
            return self.reply({"models": models, "configured": [p for p,k in keys.items() if k]})
        if route == "/plotly.js":
            import plotly
            path = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
            return self.send_data(200, "text/javascript", path.read_bytes())
        self.reply({"error": "Bulunamadı."}, 404)

    def do_POST(self):
        if not self.local_request() or self.headers.get_content_type() != "application/json":
            return self.reply({"error": "Yerel arayüzden işlem yapın."}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BYTES:
                return self.reply({"error": "İstek boyutu geçersiz. Tek dosya için en fazla 20 MB yükleyin."}, 413)
            data = json.loads(self.rfile.read(size))
            if self.path == "/api/job":
                return self.reply({"text": read_upload(data)})
            if self.path in ("/api/match", "/api/read"):
                return self.reply(analyze(data, self.path == "/api/read"))
            if self.path in ("/api/csv", "/api/xlsx"):
                excel = self.path.endswith("xlsx")
                mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if excel else "text/csv"
                return self.send_data(200, mime, export(data, excel))
            self.reply({"error": "Bulunamadı."}, 404)
        except Exception as error:
            from llm_client import ProviderError
            if isinstance(error, ProviderError):
                return self.reply({"error": str(error), "stop": error.stop_batch}, 502)
            if type(error) is ValueError or type(error).__name__ == "DocumentError":
                return self.reply({"error": str(error)}, 400)
            self.reply({"error": "İstek işlenemedi. Dosyayı ve giriş alanlarını kontrol edin."}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"ATS: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
