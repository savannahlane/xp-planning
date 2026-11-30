"""The 2027 territory hypothesis: today's accounts regrouped into the planned counts.

The 2027 plan fixes how many territories there are, not their shape:
  State 19 (14 AEs, 5 SAMs), Local ENT 13, SMG 33 (24 core, 7 SD, 2 Edu).
update_whole_team_map.py calls assign() to propose a shape from the accounts on the
map, to pack those territories into XP seats, and to name the CSC manager on each
account from the Local CS capacity model.

Method
  1. State SAM territories stay as the five named-account lists on the map today.
  2. State AE territories are the state pods from the State session table. A pod
     is one territory, and it owns the AE accounts in its states. Where a pod has
     a named AE, that AE's pod keeps a state another pod also lists (OH goes to
     Bettsy's pod, not the IA/KY/MI/OH pod). A state no pod lists goes to the
     nearest pod. A pod with no AE accounts is not a territory. The count is
     therefore set by the pods, not by the planned 14, and the gap is reported.
  3. Every other account is grouped with its neighbors into the planned count for
     its segment: balanced k-means on the state it sits in, so territories come
     out close in size. Each group starts at a current seat (the states assigned
     to it in ae_territories.csv, or where its accounts sit), so the proposal
     follows today's map where it can. Alaska and Hawaii sit with the West Coast.
  4. SMG accounts split three ways first. Edu is a school district, college or
     university. SD is a special district (water, transit, fire, housing, port and
     similar). Core is the rest. This reading of SD and Edu is an assumption.
  5. Territories are numbered west to east.
  6. Enterprise territories (State and Local ENT) are packed into 12 XP seats and
     midmarket territories into 12, by the same balanced grouping on where the
     territories sit. A SAM list is placed where most of its accounts are.
  7. An account on the map takes the CS leader of the CS roster account it matches:
     the same name, or failing that the same state and the same ARR to the dollar.
     A Local account under $50K ARR that is not on the roster is on an open Select
     seat, whose leader is named.

Accounts under one state are split among territories by count only; where to draw
the line inside a state is not decided.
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

# (group, planned count, model segment, id prefix, label)
GROUPS = [
    ("State AE", 14, "State", "sae", "State AE"),
    ("State SAM", 5, "State", "ssam", "State SAM"),
    ("Local ENT", 13, "Local enterprise", "lent", "Local ENT"),
    ("SMG Core", 24, "Midmarket", "smg", "SMG"),
    ("SMG SD", 7, "Midmarket", "sd", "SD"),
    ("SMG Edu", 2, "Midmarket", "edu", "Edu"),
]
SEATS = {"ent": 12, "smg": 12}

# The State session table: one pod per row, as the CS team runs them. A named owner
# is the AE whose pod it is; their state is theirs even where another pod also lists it.
STATE_PODS = [
    ("CA, HI", ["CA", "HI"], None),
    ("AZ, NM, NV", ["AZ", "NM", "NV"], None),
    ("TX", ["TX"], None),
    ("IA, KY, MI", ["IA", "KY", "MI"], None),
    ("KS, NE, OK", ["KS", "NE", "OK"], None),
    ("AK, OR, WA", ["AK", "OR", "WA"], None),
    ("CO, UT", ["CO", "UT"], None),
    ("WI, MN", ["WI", "MN"], None),
    ("NY, NJ, DE, MA, RI, VT, CT, NH", ["NY", "NJ", "DE", "MA", "RI", "VT", "CT", "NH"], "Stephanie DelSignore"),
    ("OH, IN, PA", ["OH", "IN", "PA"], "Bettsy Desjarlais"),
    ("FL, LA", ["FL", "LA"], "Demi Washington"),
    ("VA, MD, WV, NC, SC", ["VA", "MD", "WV", "NC", "SC"], "Grant Samson"),
]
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


def state_pod_index(rs):
    """Map each State AE row to its pod. Returns (pod names west to east, index per row)."""
    pod_of_state = {}
    for name, states, _owner in STATE_PODS:
        for st in states:
            pod_of_state[st] = name
    centroid = {}
    for name, states, _owner in STATE_PODS:
        centroid[name] = wmean([CENTER[s] for s in states])
    keyed = []
    for r in rs:
        name = pod_of_state.get(r["state"])
        if name is None:
            name = min(centroid, key=lambda n: dist(centroid[n], CENTER[r["state"]]))
        keyed.append(name)
    present = sorted(set(keyed), key=lambda n: centroid[n][1])
    rank = {n: i for i, n in enumerate(present)}
    return present, [rank[n] for n in keyed]


def assign(rows: list[dict]) -> dict:
    """Stamp `mterr` on every row and return the territory list and the XP seats."""
    assigned = load_assigned()
    for r in rows:
        r["mterr"] = "fed" if r["segment"] == "Federal" else ""
    attach_cs_leaders(rows)

    pool = {g[0]: [] for g in GROUPS}
    for r in rows:
        if r.get("alloc") or r["segment"] == "Federal" or r["state"] not in CENTER:
            continue
        r["pt"] = CENTER[r["state"]]
        if r["segment"] == "State":
            pool["State SAM" if r["person"] in SAM_PERSONS else "State AE"].append(r)
        elif r["segment"] == "Local ENT":
            pool["Local ENT"].append(r)
        elif r["segment"] == "Local SMG":
            pool["SMG Edu" if EDU.search(r["acct"]) else "SMG SD" if SD.search(r["acct"]) else "SMG Core"].append(r)

    order, label, seg, group_of = [], {}, {}, {}
    built_count = {}
    for g, n, model_seg, prefix, text in GROUPS:
        rs = pool[g]
        names = None
        if g == "State SAM":
            people = sorted({r["person"] for r in rs}, key=lambda p: wmean([r["pt"] for r in rs if r["person"] == p])[1])
            tid_of = {p: i for i, p in enumerate(people)}
            idx = [tid_of[r["person"]] for r in rs]
        elif g == "State AE":
            names, idx = state_pod_index(rs)
        else:
            pts = [r["pt"] for r in rs]
            seats = sorted(seat_seeds(rs, assigned), key=lambda s: -s[0])
            seeds = [pt for _, pt in seats[:n]]
            if g == "State AE" and len(seeds) < n:
                states = assigned.get("Grant Samson", [])
                seeds.append(wmean([CENTER[s] for s in states if s in CENTER]))
            seeds = extra_seeds(pts, seeds, n)
            labels, centers = balanced_groups([(1, p) for p in pts], seeds)
            used = sorted(set(labels), key=lambda j: centers[j][1])
            rank = {j: i for i, j in enumerate(used)}
            idx = [rank[j] for j in labels]
        built = sorted(set(idx))
        if names is None and len(built) != n:
            raise RuntimeError(f"{g}: planned {n} territories, built {len(built)}")
        built_count[g] = (len(built), n)
        for r, i in zip(rs, idx):
            r["mterr"] = f"{prefix}-{i + 1}"
        for i in built:
            tid = f"{prefix}-{i + 1}"
            order.append(tid)
            label[tid] = f"{text} {i + 1}" if names is None else f"{text} · {names[i]}"
            seg[tid] = model_seg
            group_of[tid] = g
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
