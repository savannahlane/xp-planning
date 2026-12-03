"""Assign every account to a territory, from data/territories.json.

Every territory is data: data/territories.json is the one source of truth, read here and
by the page. Local MM (Local SMG) accounts are first sorted into a group by name (core,
special district (SD) or education (Edu)), then placed like any other account among the
territories of that group.

Each account row gets
  book    state | local_ent | local_mm | federal, from its segment ("" for a segment with
          no book, which is reported rather than guessed)
  mterr   the territory id, or "" when the account has no single territory
  mstat   ok | none | ambiguous | substate_unassigned | no_state | no_book
  mcand   the territory ids it could sit in, set only when mstat is ambiguous or
          substate_unassigned

Rules, applied in order
  1. A named_accounts territory takes the accounts its selector names (Ben's SAM accounts)
     out of the geographic territories in the same book.
  2. Otherwise a geographic territory takes an account whose state it lists. A state listed
     by two territories in one book is ambiguous and is not resolved here. A state no
     territory in the book lists is "none".
  3. A state split below state level (California in Local ENT) needs the account's region
     from data/ca_regions.csv. A blank region leaves the account substate_unassigned.
  4. Allocated child records follow the same rules as any account.
  5. A Local MM account only matches territories of its own group (SMG Core, SMG SD, SMG Edu).

Nothing here picks a winner between overlapping territories or guesses a region.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
TERRITORIES_JSON = DATA / "territories.json"
CA_REGIONS_CSV = DATA / "ca_regions.csv"

BOOK_OF_SEGMENT = {
    "State": "state",
    "Local ENT": "local_ent",
    "Local SMG": "local_mm",
    "Federal": "federal",
}
BOOKS = ("state", "local_ent", "local_mm", "federal")

SMG_GROUPS = ("SMG Core", "SMG SD", "SMG Edu")

EDU = re.compile(r"school|universit|college|\bisd\b|independent school|unified|education|campus", re.I)
SD = re.compile(
    r"district|authority|transit|transportation|water|\bport\b|fire|housing|rail|airport|irrigation|"
    r"drainage|mobility|utilit|sanitation|sewer|cemetery|library|park|vector", re.I)

def load_territories(path: Path = TERRITORIES_JSON) -> list[dict]:
    """Read and check the authored territories. Raises on a malformed file."""
    data = json.loads(path.read_text())
    seen = set()
    for t in data["territories"]:
        for key in ("id", "name", "book", "type", "states"):
            if key not in t:
                raise RuntimeError(f"{path.name}: territory {t.get('id', t)!r} has no {key}")
        if t["id"] in seen:
            raise RuntimeError(f"{path.name}: duplicate territory id {t['id']!r}")
        seen.add(t["id"])
        if t["book"] not in BOOKS:
            raise RuntimeError(f"{path.name}: {t['id']} has unknown book {t['book']!r}")
        if t["type"] not in ("geographic", "named_accounts"):
            raise RuntimeError(f"{path.name}: {t['id']} has unknown type {t['type']!r}")
        if t["book"] == "local_mm" and t.get("group") not in SMG_GROUPS:
            raise RuntimeError(f"{path.name}: {t['id']} is local_mm and needs a group in {SMG_GROUPS}")
        if t["type"] == "named_accounts" and "selector" not in t:
            raise RuntimeError(f"{path.name}: {t['id']} is named_accounts and has no selector")
    return data["territories"]


def load_ca_regions(path: Path = CA_REGIONS_CSV) -> dict[str, str]:
    """account -> NorCal or SoCal. Blank regions are left out."""
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        rows = csv.DictReader(l for l in f if not l.startswith("#"))
        out = {}
        for r in rows:
            region = (r["region"] or "").strip()
            if region and region not in ("NorCal", "SoCal"):
                raise RuntimeError(f"{path.name}: {r['account']!r} has region {region!r}; use NorCal or SoCal")
            if region:
                out[r["account"]] = region
        return out


def place(row: dict, book_terrs: list[dict], ca_regions: dict[str, str]) -> tuple[str, str, list[str]]:
    """(mterr, mstat, mcand) for one row in a non-MM book."""
    overlay = [t["id"] for t in book_terrs
               if t["type"] == "named_accounts"
               and row.get(t["selector"]["field"]) == t["selector"]["equals"]]
    if len(overlay) == 1:
        return overlay[0], "ok", []
    if len(overlay) > 1:
        return "", "ambiguous", overlay
    if not row.get("state"):
        return "", "no_state", []
    geo = [t for t in book_terrs if t["type"] == "geographic"]
    hits = [t["id"] for t in geo if row["state"] in t["states"]]
    if not hits:
        split = [t for t in geo if any(s["state"] == row["state"] for s in t.get("substates", []))]
        if split:
            region = ca_regions.get(row["acct"])
            if not region:
                return "", "substate_unassigned", [t["id"] for t in split]
            hits = [t["id"] for t in split
                    if any(s["state"] == row["state"] and s["region"] == region for s in t["substates"])]
    if len(hits) == 1:
        return hits[0], "ok", []
    if not hits:
        return "", "none", []
    return "", "ambiguous", hits


def smg_group(acct: str) -> str:
    return "SMG Edu" if EDU.search(acct) else "SMG SD" if SD.search(acct) else "SMG Core"


def assign(rows: list[dict]) -> None:
    """Stamp book, mterr, mstat and mcand on every row (and smg on Local MM rows)."""
    territories = load_territories()
    ca_regions = load_ca_regions()
    by_book = {b: [t for t in territories if t["book"] == b] for b in BOOKS}

    for r in rows:
        r.pop("csl", None)
        r["book"] = BOOK_OF_SEGMENT.get(r["segment"], "")
        r["mterr"], r["mstat"] = "", "ok"
        r.pop("mcand", None)
        r.pop("smg", None)
        r.pop("pt", None)
        if not r["book"]:
            r["mstat"] = "no_book"
        else:
            terrs = by_book[r["book"]]
            if r["book"] == "local_mm":
                r["smg"] = smg_group(r["acct"])
                terrs = [t for t in terrs if t.get("group") == r["smg"]]
            r["mterr"], r["mstat"], cand = place(r, terrs, ca_regions)
            if cand:
                r["mcand"] = cand
