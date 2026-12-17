"""Validate new uploads in a time-bounded child process. Input travels only through a pipe."""

from io import BytesIO
from pathlib import Path
import subprocess
import sys


class InvalidDocument(ValueError):
    pass


ALLOWED_UPLOAD_MIMES = frozenset({"application/pdf", "image/png", "image/jpeg"})


def inspect_upload(mime: str, data: bytes) -> None:
    if mime not in ALLOWED_UPLOAD_MIMES:
        raise InvalidDocument("Document structure is invalid or unsupported")
    result = subprocess.run(  # noqa: S603  # Fixed argv with allowlisted MIME; isolates parser from API process.
        [sys.executable, "-m", "app.phr.file_validation", mime],
        cwd=Path(__file__).resolve().parents[2],
        input=data,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=12,
    )
    if result.returncode == 1:
        raise InvalidDocument("Document structure is invalid or unsupported")
    if result.returncode:
        raise RuntimeError("Document parser unavailable")


def validate_stream(mime: str, raw: bytes) -> None:
    stream = BytesIO(raw)
    if mime == "application/pdf":
        from pypdf import PdfReader

        pdf = PdfReader(stream, strict=True)
        if (
            pdf.is_encrypted
            or pdf.root_object.get("/Type") != "/Catalog"
            or not pdf.get_num_pages()
            or not pdf.pages[0]
        ):
            raise ValueError("Unreadable document")
        return
    from PIL import Image

    formats = {"image/png": "PNG", "image/jpeg": "JPEG"}
    fmt = formats[mime]
    with Image.open(stream, formats=[fmt]) as img:
        if img.width * img.height > 20_000_000 or getattr(img, "n_frames", 1) != 1:
            raise ValueError("Unsupported image dimensions or frame count")
        img.verify()
    with Image.open(BytesIO(raw), formats=[fmt]) as img:
        img.load()


if __name__ == "__main__":
    try:
        data = sys.stdin.buffer.read((64 << 20) + 1)
        if len(data) > 64 << 20:
            raise ValueError("Oversized input")
        validate_stream(sys.argv[1], data)
    except ImportError:
        sys.exit(2)
    except Exception:
        sys.exit(1)
