"""Shared paths and helpers for the scripts in this folder."""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
HTML = ROOT / "index.html"
REFERENCE = ROOT / "reference" / "local_cs_se_alignment.html"
TERRITORIES = DATA / "territories.json"
TERRITORIES_MM = DATA / "territories_local_mm.json"
CSC_COVERAGE = DATA / "csc_coverage.json"
CSC_JOINED = DATA / "csc_xp_joined.json"
JOIN_REVIEW = DATA / "join_review.csv"
JOIN_OVERRIDES = DATA / "join_overrides.csv"
VALIDATION_JSON = DATA / "validation.json"
VALIDATION_MD = DATA / "validation.md"

sys.path.insert(0, str(ROOT / "tiering"))

BOOK_OF_SEGMENT = {
    "State": "state",
    "Local ENT": "local_ent",
    "Local SMG": "local_mm",
    "Federal": "federal",
}

# An AE name that is a placeholder, an open seat or an unconfirmed seat rather than a person.
OPEN_AE = re.compile(
    r"^(No State AE|State AE –|State SAM –|Territory 4a|Carrie Breedlove|Not on maps|TX State SAM|"
    r"Michelle Cooper seat|Local SMG CA|Local SMG Ter 6|Dallas SAM)"
)
SAM_AE = re.compile(r"SAM", re.I)


def read_page() -> dict:
    """The PAGE literal inside index.html (the account data)."""
    source = HTML.read_text()
    start = source.index("const PAGE = ") + len("const PAGE = ")
    page, _end = json.JSONDecoder().raw_decode(source, start)
    return page


def is_open_xp(name: str) -> bool:
    return not name or name.startswith("Open")


def is_open_ae(name: str) -> bool:
    return bool(OPEN_AE.match(name or ""))


def load_territories() -> list[dict]:
    """Authored territories plus the Local MM records the pipeline writes."""
    out = json.loads(TERRITORIES.read_text())["territories"]
    if TERRITORIES_MM.exists():
        out = out + json.loads(TERRITORIES_MM.read_text())["territories"]
    return out


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def core_name(name: str, state: str) -> str:
    """Normalized name with a trailing own-state suffix removed ('Miami FL' -> 'miami')."""
    n = norm(name)
    st = (state or "").lower()
    if st and n.endswith(" " + st):
        n = n[: -len(st) - 1].strip()
    return n


def money(v: float) -> str:
    return f"${v / 1e6:.2f}M" if v >= 1e6 else f"${round(v / 1e3)}K"
