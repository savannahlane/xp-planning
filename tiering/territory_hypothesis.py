"""The 2027 territory hypothesis: today's accounts grouped into the territories the team proposed.

State and Local ENT territories are the regions in the hypothesis. State AE territories
are the state pods, each owning the AE accounts in its states. Ben's SAM accounts are the
one State SAM territory. Local ENT regions split California into northern and southern
by county or city. SMG is grouped by geography into the planned counts.

update_whole_team_map.py calls assign() to stamp `mterr` on each account, to pack the
territories into XP seats, and to name the CSC manager on each account from the Local CS
capacity model.

Method
  1. State AE: an account takes the territory whose state list holds its state. A state
     listed by a named AE's pod goes to that pod even where another row lists it too (OH
     goes to the OH, IN, PA pod, not the IA, KY, MI row). A state no row lists goes to the
     nearest row. The other State SAM lists (Anderson, Farnham, Roy, TX unconfirmed) are not
     in the hypothesis, so their accounts are grouped by state like any AE account.
  2. State SAM: Benjamin Shor's accounts, the one SAM territory in the hypothesis.
  3. Local ENT: an account takes the region that holds its state. California splits into
     northern and southern by county or city name.
  4. SMG accounts split three ways first. Edu is a school district, college or university.
     SD is a special district (water, transit, fire, housing, port and similar). Core is the
     rest. This reading of SD and Edu is an assumption. Core, SD and Edu are grouped by
     balanced k-means on the state each account sits in, starting at a current seat, and
     numbered west to east.
  5. A territory with no accounts on the XP map is not built.
  6. Enterprise territories (State and Local ENT) are packed into 12 XP seats and
     midmarket territories into 12, by balanced grouping on where the territories sit.
  7. An account on the map takes the CS leader of the CS roster account it matches: the
     same name, or failing that the same state and the same ARR to the dollar. A Local
     account under $50K ARR that is not on the roster is on an open Select seat, whose
     leader is named.

Accounts under one state are split among territories by count only; where to draw the
line inside a state is not decided.
"""

from __future__ import annotations

import csv
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
AE_CSV = HERE / "ae_territories.csv"
CS_CSV = HERE / "local_cs_accounts.csv"

# State AE rows: (name, states, named AE or None). A named AE's row claims its states
# first, so it keeps a state another row also lists.
STATE_TERRITORIES = [
    ("AK, WA, OR", ["AK", "WA", "OR"], None),
    ("CA, HI", ["CA", "HI"], None),
    ("AZ, NM, NV", ["AZ", "NM", "NV"], None),
    ("CO, UT", ["CO", "UT"], None),
    ("KS, NE, OK", ["KS", "NE", "OK"], None),
    ("WI, MN", ["WI", "MN"], None),
    ("IA, KY, MI", ["IA", "KY", "MI"], None),
    ("TX", ["TX"], None),
    ("OH, IN, PA", ["OH", "IN", "PA"], "Bettsy Desjarlais"),
    ("FL, LA", ["FL", "LA"], "Demi Washington"),
    ("VA, MD, WV, NC, SC", ["VA", "MD", "WV", "NC", "SC"], "Grant Samson"),
    ("NY, NJ, DE, MA, RI, VT, CT, NH", ["NY", "NJ", "DE", "MA", "RI", "VT", "CT", "NH"], "Stephanie DelSignore"),
]
SAM_TERRITORY = ("NY, VA, MD (Ben's SAM accounts)", ["NY", "VA", "MD"], "Benjamin Shor")

LOCAL_ENT_TERRITORIES = [
    ("AK, WA, OR", ["AK", "WA", "OR"]),
    ("Northern California, HI", ["CA-N", "HI"]),
    ("Southern California, AZ, NV, NM", ["CA-S", "AZ", "NV", "NM"]),
    ("CO, UT, ID, MT, WY", ["CO", "UT", "ID", "MT", "WY"]),
    ("ND, SD, NE, KS, OK", ["ND", "SD", "NE", "KS", "OK"]),
    ("MN, WI, IA", ["MN", "WI", "IA"]),
    ("IL, IN, MI", ["IL", "IN", "MI"]),
    ("OH, WV, VA, DE, MD, KY", ["OH", "WV", "VA", "DE", "MD", "KY"]),
    ("NY, NJ, PA, CT, RI, MA, VT, NH, ME", ["NY", "NJ", "PA", "CT", "RI", "MA", "VT", "NH", "ME"]),
    ("FL, GA", ["FL", "GA"]),
    ("NC, SC", ["NC", "SC"]),
    ("LA, MO, MS, AL, TN, AR", ["LA", "MO", "MS", "AL", "TN", "AR"]),
    ("TX", ["TX"]),
]
SOUTH_CA = re.compile(
    r"Los Angeles|Glendale|Riverside|Orange|San Diego|Long Beach|Pasadena|Santa Ana|Anaheim|"
    r"Irvine|Newport Beach|Ventura|Santa Barbara|San Bernardino|Imperial|Burbank", re.I)

# SMG groups: (group, planned count, id prefix, label)
SMG_GROUPS = [
    ("SMG Core", 24, "smg", "SMG"),
    ("SMG SD", 7, "sd", "SD"),
    ("SMG Edu", 2, "edu", "Edu"),
]
SEATS = {"ent": 12, "smg": 12}
SEAT_LABEL = {"ent": "Enterprise", "smg": "Midmarket"}

SAM_PERSONS = {
    "Bill Anderson", "State SAM – Farnham seat (open)", "Gil Roy",
    "Benjamin Shor", "TX State SAM (unconfirmed)",
}
SEAT_COUNTS = {"Local SMG CA (Ter 8)": 4, "Local SMG Ter 6 (TX/OK/AR)": 3, "Local SMG FL (Ter 4)": 2}
NOT_A_SEAT = {"Not on maps provided"}
STRATEGIC_FLOOR = 50_000
SELECT_LEADER = {"Local ENT": "Jessica Hurst", "Local SMG": "Michelle Middleton"}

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


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def attach_cs_leaders(rows: list[dict]) -> None:
    """Set row["csl"] to the CS leader of the account, or "" when there is none."""
    with CS_CSV.open(newline="") as f:
        cs = [dict(r, arr=float(r["arr"])) for r in csv.DictReader(f)]
    by_name = {norm(c["account"]): c for c in cs if c["segment"] != "Canada"}
    by_state_arr = defaultdict(list)
    for c in cs:
        if c["segment"] != "Canada":
            by_state_arr[(c["state"], round(c["arr"]))].append(c)
    used: set[int] = set()
    pending = []
    for r in rows:
        r["csl"] = ""
        if r["segment"] not in ("State", "Local ENT", "Local SMG") or r.get("alloc"):
            continue
        c = by_name.get(norm(r["acct"]))
        if c is not None and id(c) not in used:
            used.add(id(c))
            r["csl"] = c["leader"]
        else:
            pending.append(r)
    for r in pending:
        hits = [c for c in by_state_arr.get((r["state"], round(r["arr"])), []) if id(c) not in used]
        if len(hits) == 1:
            used.add(id(hits[0]))
            r["csl"] = hits[0]["leader"]
        elif r["segment"] in SELECT_LEADER and r["arr"] < STRATEGIC_FLOOR:
            r["csl"] = SELECT_LEADER[r["segment"]]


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


def local_key(r: dict) -> str:
    if r["state"] == "CA":
        return "CA-S" if SOUTH_CA.search(r["acct"]) else "CA-N"
    return r["state"]


def state_ae_index(rows_ae: list[dict]) -> list[str]:
    claim = {}
    for name, states, owner in sorted(STATE_TERRITORIES, key=lambda t: t[2] is None):
        for st in states:
            claim.setdefault(st, name)
    centroid = {name: wmean([CENTER[s] for s in states]) for name, states, _ in STATE_TERRITORIES}
    out = []
    for r in rows_ae:
        name = claim.get(r["state"])
        if name is None:
            name = min(centroid, key=lambda n: dist(centroid[n], CENTER[r["state"]]))
        out.append(name)
    return out


def assign(rows: list[dict]) -> dict:
    """Stamp `mterr` on every row and return the territory list and the XP seats."""
    assigned = load_assigned()
    for r in rows:
        r["mterr"] = "fed" if r["segment"] == "Federal" else ""
    attach_cs_leaders(rows)

    state_ae, state_sam, local, smg = [], [], [], {g[0]: [] for g in SMG_GROUPS}
    for r in rows:
        if r.get("alloc") or r["segment"] == "Federal" or r["state"] not in CENTER:
            continue
        r["pt"] = CENTER[r["state"]]
        if r["segment"] == "State":
            (state_sam if r["person"] == SAM_TERRITORY[2] else state_ae).append(r)
        elif r["segment"] == "Local ENT":
            local.append(r)
        elif r["segment"] == "Local SMG":
            smg["SMG Edu" if EDU.search(r["acct"]) else "SMG SD" if SD.search(r["acct"]) else "SMG Core"].append(r)

    order, label, seg, group_of = [], {}, {}, {}
    built_count = {}

    def adopt(tid, rs, text, model_seg, group):
        if not rs:
            return
        order.append(tid)
        label[tid] = text
        seg[tid] = model_seg
        group_of[tid] = group
        for r in rs:
            r["mterr"] = tid

    names = [t[0] for t in STATE_TERRITORIES]
    by_state_name = defaultdict(list)
    for r, n in zip(state_ae, state_ae_index(state_ae)):
        by_state_name[n].append(r)
    for i, name in enumerate(names):
        adopt(f"st-{i + 1}", by_state_name.get(name, []), f"State · {name}", "State", "State AE")
    built_count["State AE"] = (sum(1 for n in names if by_state_name.get(n)), len(names))
    adopt("st-sam", state_sam, f"State SAM · {SAM_TERRITORY[0]}", "State", "State SAM")
    built_count["State SAM"] = (1 if state_sam else 0, 1)

    claim = {}
    for name, states in LOCAL_ENT_TERRITORIES:
        for k in states:
            claim[k] = name
    by_local = defaultdict(list)
    for r in local:
        key = local_key(r)
        if key not in claim:
            raise RuntimeError(f"No Local ENT region for {r['acct']!r} ({key})")
        by_local[claim[key]].append(r)
    for i, (name, _) in enumerate(LOCAL_ENT_TERRITORIES):
        adopt(f"lent-{i + 1}", by_local.get(name, []), f"Local ENT · {name}", "Local enterprise", "Local ENT")
    built_count["Local ENT"] = (sum(1 for n, _ in LOCAL_ENT_TERRITORIES if by_local.get(n)), len(LOCAL_ENT_TERRITORIES))

    for g, n, prefix, text in SMG_GROUPS:
        rs = smg[g]
        pts = [r["pt"] for r in rs]
        seats = sorted(seat_seeds(rs, assigned), key=lambda s: -s[0])
        seeds = extra_seeds(pts, [pt for _, pt in seats[:n]], n)
        labels, centers = balanced_groups([(1, p) for p in pts], seeds)
        used = sorted(set(labels), key=lambda j: centers[j][1])
        rank = {j: i for i, j in enumerate(used)}
        built = sorted({rank[j] for j in labels})
        if len(built) != n:
            raise RuntimeError(f"{g}: planned {n} territories, built {len(built)}")
        built_count[g] = (len(built), n)
        for i in built:
            tid = f"{prefix}-{i + 1}"
            mine = [r for r, j in zip(rs, labels) if rank[j] == i]
            adopt(tid, mine, f"{text} {i + 1}", "Midmarket", g)
    order.append("fed")
    label["fed"] = "Federal"
    seg["fed"] = "Federal"

    by_state = defaultdict(Counter)
    for r in rows:
        if not r.get("alloc") and r["mterr"] and r["mterr"] != "fed":
            by_state[(r["segment"], r["state"])][r["mterr"]] += 1
    for r in rows:
        if r.get("alloc") and r["segment"] != "Federal" and not r["mterr"]:
            hits = by_state.get((r["segment"], r["state"]))
            if hits:
                r["mterr"] = hits.most_common(1)[0][0]

    info = {}
    for tid in order:
        if tid == "fed":
            continue
        mine = [r for r in rows if r["mterr"] == tid and not r.get("alloc")]
        states = Counter(r["state"] for r in mine)
        # A SAM list is not a place, so it sits where most of its accounts do.
        pt = CENTER[states.most_common(1)[0][0]] if group_of[tid] == "State SAM" else wmean([r["pt"] for r in mine])
        info[tid] = {"n": len(mine), "band": "smg" if seg[tid] == "Midmarket" else "ent", "states": states, "pt": pt}

    seats = []
    for band, k in SEATS.items():
        ids = [t for t in order if t in info and info[t]["band"] == band]
        items = [(info[t]["n"], info[t]["pt"]) for t in ids]
        seeds = extra_seeds([p for _, p in items], [max(items)[1]], k)
        labels, centers = balanced_groups(items, seeds, slack=1.05)
        members = defaultdict(list)
        for t, j in zip(ids, labels):
            members[j].append(t)
        used = sorted((j for j in range(k) if members[j]), key=lambda j: centers[j][1])
        if len(used) != k:
            raise RuntimeError(f"{band}: planned {k} seats, built {len(used)}")
        for pos, j in enumerate(used):
            seats.append({"id": f"{band}{pos + 1}", "band": band, "label": f"{SEAT_LABEL[band]} {pos + 1}",
                          "terr": sorted(members[j], key=order.index)})
    return {"order": order, "label": label, "seg": seg, "seats": seats, "built": built_count}
