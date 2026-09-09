"""URL-friendly slugs for member and event detail pages.

Member slugs embed the first 8 hex chars of the member UUID, so URLs like
``08d6c7e1-angel-fowler`` are non-guessable (a sequential integer id such as
``/members/1`` would let anyone enumerate profiles by incrementing the id).
Event slugs combine the title with a short random suffix: ``ai-workshop-3f9a2c``
(computed before INSERT, since the autoincrement id only exists after flush).

Slugs are stable identifiers: they are generated once at creation and are
NOT regenerated when the name changes (existing links must keep working).
"""
from __future__ import annotations

import re
import uuid


def slugify(text: str) -> str:
    """Lowercase, ASCII-word slug. Empty/symbol-only input becomes ``x``."""
    text = (text or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "x"


def derive_member_slug(member_id: uuid.UUID, prenom: str, nom: str) -> str:
    """``<uuid8>-<prenom-nom>`` — uuid prefix makes the URL non-guessable."""
    prefix = str(member_id).replace("-", "")[:8]
    return f"{prefix}-{slugify(f'{prenom} {nom}')}"


def derive_event_slug(titre: str, suffix: str | None = None) -> str:
    """``<title>-<suffix>`` — random 6-hex suffix unless one is given (seed
    passes the row id so reseeds produce identical slugs)."""
    sfx = suffix or uuid.uuid4().hex[:6]
    return f"{slugify(titre)}-{sfx}"
