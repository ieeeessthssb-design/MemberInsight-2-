"""Image normalization for uploads stored as data URIs.

Banners/photos used to be stored verbatim: a single multi-megabyte phone
photo became a multi-megabyte JSON payload on every list response (measured:
1.87 MB events list). This module downscales large uploads to a sane display
size before they reach the database.

Design rules:
- Small payloads pass through byte-perfect (keeps the photo contract tests
  green and avoids needless JPEG re-encode quality loss).
- Anything decodable as an image is resized to MAX_BANNER_WIDTH and encoded
  as JPEG quality 80. If encoding somehow grows the payload, keep the input.
- Non-image strings (e.g. URLs, tiny test payloads) pass through unchanged —
  we never 500 on an upload because Pillow couldn't parse it.
"""
import base64
import io
import re

from PIL import Image

MAX_BANNER_WIDTH = 800  # px — detail page renders banners < 900px wide
JPEG_QUALITY = 80
# Below this many chars (~110 KB binary) treat the upload as already small.
SIZE_THRESHOLD = 150_000

_DATA_URI_RE = re.compile(r"^data:image/[a-zA-Z0-9.+-]+;base64,(.*)$", re.DOTALL)


def _reencode(raw: bytes, max_width: int) -> str | None:
    """Resize + JPEG-encode raw image bytes into a data URI, or None on failure."""
    try:
        with Image.open(io.BytesIO(raw)) as img:
            img = img.convert("RGB")
            if img.width > max_width:
                ratio = max_width / img.width
                img = img.resize(
                    (max_width, max(1, round(img.height * ratio))),
                    Image.LANCZOS,
                )
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
            return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:  # noqa: BLE001 — any decode failure keeps the original
        return None


def shrink_data_uri(value: str | None) -> str | None:
    """Return a display-sized version of ``value`` when it is a large image.

    Passes through: None, non-data-URI strings (URLs), small data URIs, and
    anything Pillow cannot decode.
    """
    if not value or len(value) < SIZE_THRESHOLD:
        return value
    match = _DATA_URI_RE.match(value)
    if not match:
        return value
    try:
        raw = base64.b64decode(match.group(1))
    except Exception:  # noqa: BLE001 — malformed base64 keeps the original
        return value
    shrunk = _reencode(raw, MAX_BANNER_WIDTH)
    if shrunk is None or len(shrunk) >= len(value):
        return value
    return shrunk
