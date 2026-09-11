"""Tests for upload image normalization (services/images.py) and its
integration into the event create/update routes.

Background: a single 1.87 MB base64 banner made the /events list response
~1.9 MB and the endpoint 3-15x slower than every other route. Large banners
are now downscaled server-side before storage.
"""
import base64
import io
import os

import pytest
from PIL import Image

from src.api.services.images import MAX_BANNER_WIDTH, shrink_data_uri


def _png_data_uri(width: int, height: int, quality_source: str = "PNG") -> str:
    """Build a realistic in-memory image and return it as a data URI."""
    # Raw random bytes = incompressible noise (JPEG/PNG can't collapse it),
    # allocated as a single buffer instead of width*height Python tuples
    # (the tuple approach OOM'd the test runner on memory-tight machines).
    img = Image.frombytes("RGB", (width, height), os.urandom(width * height * 3))
    buf = io.BytesIO()
    img.save(buf, format=quality_source)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


class TestShrinkDataUri:
    def test_small_payload_passes_through_byte_perfect(self):
        tiny = "data:image/png;base64,AAAA"
        assert shrink_data_uri(tiny) is tiny

    def test_none_and_empty_pass_through(self):
        assert shrink_data_uri(None) is None
        assert shrink_data_uri("") == ""

    def test_url_passes_through(self):
        url = "https://example.com/" + "x" * 200_000
        assert shrink_data_uri(url) == url

    def test_large_image_is_shrunk(self):
        big = _png_data_uri(3000, 1600)
        assert len(big) > 150_000
        out = shrink_data_uri(big)
        assert len(out) < 150_000
        assert out.startswith("data:image/jpeg;base64,")

    def test_shrunk_image_respects_max_width(self):
        out = shrink_data_uri(_png_data_uri(3000, 1600))
        raw = base64.b64decode(out.split(",", 1)[1])
        with Image.open(io.BytesIO(raw)) as img:
            assert img.width <= MAX_BANNER_WIDTH
            assert img.width == MAX_BANNER_WIDTH

    def test_malformed_base64_passes_through(self):
        bad = "data:image/png;base64," + "!!!not-base64!!!" * 40_000
        assert shrink_data_uri(bad) == bad

    def test_undecodable_image_bytes_pass_through(self):
        junk = "data:image/png;base64," + base64.b64encode(b"junk" * 50_000).decode()
        assert shrink_data_uri(junk) == junk

    def test_never_grows_payload(self):
        # A highly compressible image could re-encode larger than the input;
        # the service must keep the original in that case.
        big = _png_data_uri(2000, 1200)
        out = shrink_data_uri(big)
        assert len(out) <= len(big)


@pytest.mark.asyncio
class TestEventBannerIntegration:
    async def test_create_event_with_huge_banner_stores_shrunk(self, auth_client):
        big = _png_data_uri(2600, 1400)
        r = await auth_client.post("/api/v1/events/", json={
            "titre": "Banner Bash", "date": "2026-10-01", "type": "Workshop",
            "banner": big,
        })
        assert r.status_code == 201
        stored = r.json()["banner"]
        assert len(stored) < len(big) / 2
        assert stored.startswith("data:image/jpeg;base64,")

    async def test_create_event_without_banner_unchanged(self, auth_client):
        r = await auth_client.post("/api/v1/events/", json={
            "titre": "No Banner Event", "date": "2026-10-02", "type": "Meetup",
        })
        assert r.status_code == 201
        assert r.json()["banner"] is None

    async def test_update_event_banner_shrinks(self, auth_client):
        r = await auth_client.post("/api/v1/events/", json={
            "titre": "Update Me", "date": "2026-10-03", "type": "Workshop",
        })
        event_id = r.json()["id"]
        big = _png_data_uri(4200, 2800)  # phone-camera scale
        r2 = await auth_client.put(f"/api/v1/events/{event_id}", json={"banner": big})
        assert r2.status_code == 200
        stored = r2.json()["banner"]
        # Substantially smaller, JPEG, and capped at the display width.
        assert len(stored) < len(big) / 2
        assert stored.startswith("data:image/jpeg;base64,")
