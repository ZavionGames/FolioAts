from io import BytesIO
from pathlib import Path

import pdfplumber
from docx import Document
from docx.table import Table


class DocumentError(ValueError):
    pass


def read_text(name: str, data: bytes) -> str:
    extension = Path(name).suffix.lower()
    try:
        if extension == ".txt":
            if data.startswith((b"\xff\xfe", b"\xfe\xff")):
                text = data.decode("utf-16")
            else:
                try:
                    text = data.decode("utf-8-sig")
                except UnicodeDecodeError:
                    text = data.decode("cp1254")
        elif extension == ".docx":
            document = Document(BytesIO(data))
            lines = []
            for block in document.iter_inner_content():
                if isinstance(block, Table):
                    lines.extend(" | ".join(cell.text for cell in row.cells) for row in block.rows)
                else:
                    lines.append(block.text)
            text = "\n".join(lines)
        elif extension == ".pdf":
            with pdfplumber.open(BytesIO(data)) as pdf:
                pages = [page.extract_text() or "" for page in pdf.pages]
            if any(not page.strip() for page in pages):
                raise DocumentError("Metni okunamayan PDF sayfası var. Metin katmanlı bir PDF yükleyin.")
            text = "\n".join(pages)
        else:
            raise DocumentError("Dosya biçimi desteklenmiyor.")
    except DocumentError:
        raise
    except Exception:
        raise ValueError("Dosya açılamadı. Sağlam ve parolasız bir dosya yükleyin.") from None
    if not text.strip() or "\x00" in text:
        raise ValueError("Dosyada okunabilir metin bulunamadı.")
    return text.strip()
