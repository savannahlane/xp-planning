"""Assign every account to a territory, from data/territories.json.

State, Local ENT and Federal territories are data: data/territories.json is the one
source of truth, read here and by the page. Local MM (Local SMG) territories are not part
of that hypothesis and keep the definition they had: accounts split into core, special
district (SD) and education (Edu) by name, then grouped by balanced k-means on the state
each account sits in, into the planned counts in SMG_GROUPS. Their records are written to
data/territories_local_mm.json so every consumer reads territories from files.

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

Nothing here picks a winner between overlapping territories or guesses a region.
"""

from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
TERRITORIES_JSON = DATA / "territories.json"
LOCAL_MM_JSON = DATA / "territories_local_mm.json"
CA_REGIONS_CSV = DATA / "ca_regions.csv"
AE_CSV = HERE / "ae_territories.csv"

BOOK_OF_SEGMENT = {
    "State": "state",
    "Local ENT": "local_ent",
    "Local SMG": "local_mm",
    "Federal": "federal",
}
BOOKS = ("state", "local_ent", "local_mm", "federal")

# SMG groups: (group, planned count, id prefix, label)
SMG_GROUPS = [
    ("SMG Core", 24, "smg", "SMG"),
    ("SMG SD", 7, "sd", "SD"),
    ("SMG Edu", 2, "edu", "Edu"),
]

SEAT_COUNTS = {"Local SMG CA (Ter 8)": 4, "Local SMG Ter 6 (TX/OK/AR)": 3, "Local SMG FL (Ter 4)": 2}
NOT_A_SEAT = {"Not on maps provided"}

EDU = re.compile(r"school|universit|college|\bisd\b|independent school|unified|education|campus", re.I)
SD = re.compile(
    r"district|authority|transit|transportation|water|\bport\b|fire|housing|rail|airport|irrigation|"
    r"drainage|mobility|utilit|sanitation|sewer|cemetery|library|park|vector", re.I)

# Approximate state centers (lat, lon). Alaska and Hawaii are placed off the West
# Coast so they group with it.
CENTER = {
    "AL": (32.8, -86.8), "AK": (50.0, -128.0), "AZ": (34.2, -111.7), "AR": (34.9, -92.4),
    "CA": (37.2, -119.5), "CO": (39.0, -105.5), "CT": (41.6, -72.7), "DE": (39.0, -75.5),
    "DC": (38.9, -77.0), "FL": (28.6, -82.4), "GA": (32.7, -83.4), "HI": (34.0, -127.0),
    "ID": (44.4, -114.6), "IL": (40.0, -89.2), "IN": (39.9, -86.3), "IA": (42.1, -93.5),
    "KS": (38.5, -98.4), "KY": (37.5, -85.3), "LA": (31.0, -92.0), "ME": (45.3, -69.0),
    "MD": (39.0, -76.8), "MA": (42.3, -71.8), "MI": (44.3, -85.4), "MN": (46.3, -94.3),
    "MS": (32.7, -89.7), "MO": (38.4, -92.5), "MT": (47.0, -109.6), "NE": (41.5, -99.8),
    "NV": (39.3, -116.6), "NH": (43.7, -71.6), "NJ": (40.2, -74.7), "NM": (34.4, -106.1),
    "NY": (42.9, -75.5), "NC": (35.5, -79.4), "ND": (47.4, -100.5), "OH": (40.3, -82.8),
    "OK": (35.6, -97.5), "OR": (43.9, -120.6), "PA": (40.9, -77.8), "RI": (41.7, -71.5),
    "SC": (33.9, -80.9), "SD": (44.4, -100.2), "TN": (35.8, -86.3), "TX": (31.5, -99.3),
    "UT": (39.3, -111.7), "VT": (44.1, -72.7), "VA": (37.5, -78.8), "WA": (47.4, -120.5),
    "WV": (38.6, -80.6), "WI": (44.6, -89.9), "WY": (43.0, -107.5),
}
LON_SCALE = math.cos(math.radians(38))


def dist(a, b):
    return math.hypot((a[1] - b[1]) * LON_SCALE, a[0] - b[0])


def wmean(pts, weights=None):
    weights = weights or [1] * len(pts)
    w = sum(weights)
    return (sum(p[0] * x for p, x in zip(pts, weights)) / w, sum(p[1] * x for p, x in zip(pts, weights)) / w)


def load_assigned() -> dict[str, list[str]]:
    with AE_CSV.open(newline="") as f:
        rows = csv.DictReader(l for l in f if not l.startswith("#"))
        return {r["ae"]: [s.strip() for s in r["states"].split(",") if s.strip()] for r in rows}


def balanced_groups(items, seeds, iters=40, slack=1.0):
    """Group weighted items around seeds so the weight in each group stays near even.

    items: list of (weight, point). Returns (labels, centers).
    """
    k = len(seeds)
    total = sum(w for w, _ in items)
    cap = math.ceil(total / k * slack)
    centers = list(seeds)
    labels = [0] * len(items)
    for _ in range(iters):
        pairs = sorted((dist(p, c), i, j) for i, (_, p) in enumerate(items) for j, c in enumerate(centers))
        load = [0] * k
        done = [False] * len(items)
        for _, i, j in pairs:
            if not done[i] and load[j] + items[i][0] <= cap:
                labels[i] = j
                load[j] += items[i][0]
                done[i] = True
        for i, d in enumerate(done):
            if not d:
                j = min(range(k), key=lambda j: load[j])
                labels[i] = j
                load[j] += items[i][0]
        new = []
        for j in range(k):
            mine = [(w, p) for (w, p), lab in zip(items, labels) if lab == j]
            new.append(wmean([p for _, p in mine], [w for w, _ in mine]) if mine else centers[j])
        if all(dist(a, b) < 1e-6 for a, b in zip(new, centers)):
            break
        centers = new
    return labels, centers


def extra_seeds(points, seeds, n):
    """Add seeds where points sit farthest from every seed until there are n."""
    seeds = list(seeds)
    while len(seeds) < n:
        seeds.append(max(points, key=lambda p: min(dist(p, s) for s in seeds)))
    return seeds


def seat_seeds(rs, assigned):
    by_person = defaultdict(list)
    for r in rs:
        by_person[r["person"]].append(r)
    out = []
    for p, l in by_person.items():
        if p in NOT_A_SEAT:
            continue
        states = [s for s in assigned.get(p, []) if s in CENTER]
        pt = wmean([CENTER[s] for s in states]) if states else wmean([r["pt"] for r in l])
        out += [(len(l), pt)] * SEAT_COUNTS.get(p, 1)
    return out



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


def assign_local_mm(rows: list[dict]) -> list[dict]:
    """Group Local SMG accounts into the planned SMG territories and return their records."""
    assigned = load_assigned()
    mm = {g[0]: [] for g in SMG_GROUPS}
    for r in rows:
        if r["book"] == "local_mm" and not r.get("alloc") and r["state"] in CENTER:
            mm["SMG Edu" if EDU.search(r["acct"]) else "SMG SD" if SD.search(r["acct"]) else "SMG Core"].append(r)

    records, mm_ids = [], {}
    for g, n, prefix, text in SMG_GROUPS:
        rs = mm[g]
        pts = [r["pt"] for r in rs]
        seats = sorted(seat_seeds(rs, assigned), key=lambda s: -s[0])
        seeds = extra_seeds(pts, [pt for _, pt in seats[:n]], n)
        labels, centers = balanced_groups([(1, p) for p in pts], seeds)
        used = sorted(set(labels), key=lambda j: centers[j][1])
        rank = {j: i for i, j in enumerate(used)}
        built = sorted({rank[j] for j in labels})
        if len(built) != n:
            raise RuntimeError(f"{g}: planned {n} territories, built {len(built)}")
        for i in built:
            tid = f"{prefix}-{i + 1:02d}"
            mine = [r for r, j in zip(rs, labels) if rank[j] == i]
            for r in mine:
                r["mterr"], r["mstat"] = tid, "ok"
            mm_ids[tid] = mine
            records.append({
                "id": tid, "name": f"{text} {i + 1}", "book": "local_mm", "type": "named_accounts",
                "states": sorted({r["state"] for r in mine}), "group": g,
                "managed_by": "tiering/territory_hypothesis.py",
                "notes": f"Accounts grouped by balanced k-means on state, west to east. {g}: {n} planned.",
            })

    by_state = defaultdict(Counter)
    for r in rows:
        if r["book"] == "local_mm" and not r.get("alloc") and r["mterr"]:
            by_state[r["state"]][r["mterr"]] += 1
    for r in rows:
        if r["book"] == "local_mm" and r.get("alloc") and not r["mterr"]:
            hits = by_state.get(r["state"])
            if hits:
                r["mterr"], r["mstat"] = hits.most_common(1)[0][0], "ok"
    return records


def assign(rows: list[dict]) -> dict:
    """Stamp book, mterr, mstat and mcand on every row. Return the Local MM records."""
    territories = load_territories()
    ca_regions = load_ca_regions()
    by_book = {b: [t for t in territories if t["book"] == b] for b in BOOKS}

    for r in rows:
        r.pop("csl", None)
        r["book"] = BOOK_OF_SEGMENT.get(r["segment"], "")
        r["mterr"], r["mstat"] = "", "ok"
        r.pop("mcand", None)
        if r["state"] in CENTER and not r.get("alloc") and r["book"] != "federal":
            r["pt"] = CENTER[r["state"]]
        if not r["book"]:
            r["mstat"] = "no_book"
        elif r["book"] != "local_mm":
            r["mterr"], r["mstat"], cand = place(r, by_book[r["book"]], ca_regions)
            if cand:
                r["mcand"] = cand

    records = assign_local_mm(rows)
    for r in rows:
        if r["book"] == "local_mm" and not r["mterr"]:
            r["mstat"] = "no_state" if not r["state"] else "none"
    return {"local_mm": records}
