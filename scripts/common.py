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
XP_MAP = ROOT / "tiering" / "xp_map.json"
REFERENCE = ROOT / "reference" / "local_cs_se_alignment.html"
TERRITORIES = DATA / "territories.json"
CSC_COVERAGE = DATA / "csc_coverage.json"
CSC_JOINED = DATA / "csc_xp_joined.json"
JOIN_REVIEW = DATA / "join_review.csv"
JOIN_OVERRIDES = DATA / "join_overrides.csv"
VALIDATION_JSON = DATA / "validation.json"
VALIDATION_MD = DATA / "validation.md"
SALESFORCE = DATA / "salesforce.json"
SALESFORCE_RECONCILE = DATA / "salesforce_reconcile.json"
SALESFORCE_RECONCILE_MD = DATA / "salesforce_reconcile.md"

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
    """The account payload (tiering/xp_map.json). Holds customer names and ARR; never served."""
    return json.loads(XP_MAP.read_text())


def current_xp(row: dict) -> str:
    """Today's XP: Salesforce where the account matched an export, otherwise the model's `cur`."""
    return row.get("sfxp") or row["cur"]


def current_csc(row: dict, match: dict | None) -> str:
    """Today's CSC: the Salesforce CSC roster where it has one, otherwise the CS alignment doc."""
    return row.get("sfcsc") or (match or {}).get("csc_today", "") or ""


def is_open_xp(name: str) -> bool:
    return not name or name.startswith("Open")


def is_open_ae(name: str) -> bool:
    return bool(OPEN_AE.match(name or ""))


def load_territories() -> list[dict]:
    return json.loads(TERRITORIES.read_text())["territories"]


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
