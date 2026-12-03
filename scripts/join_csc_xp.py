#!/usr/bin/env python3
"""Join the CSC coverage extract to the XP account data on account name.

Inputs   data/csc_coverage.json   (scripts/extract_csc.py)
         index.html PAGE.rows     (the XP account data; XP side is authoritative for ARR and segment)
         data/join_overrides.csv  optional, one row per match you resolved by hand
Outputs  data/csc_xp_joined.json  exact, normalized and manual matches only
         data/join_review.csv     every near-miss and unmatched row from both sides

A match needs the same state and either the same name or the same name after normalizing case,
punctuation, "&" and a trailing own-state suffix ("Miami FL" and "Miami, FL" both become
"miami"). A key held by more than one row on either side is ambiguous and is not matched.
Nothing fuzzy is accepted: similar names, a shared ARR, or the same name in another state
are listed in join_review.csv for you to resolve, and are not joined.

To accept a review row, add it to data/join_overrides.csv (xp_account, csc_account) and re-run.

Canada rows stay in data/csc_coverage.json and are left out of the join and the review file.

Run:  python3 scripts/join_csc_xp.py
"""

from __future__ import annotations

import csv
import difflib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CSC_COVERAGE, CSC_JOINED, JOIN_OVERRIDES, JOIN_REVIEW, core_name, is_open_xp, read_page,
)

SIMILAR = 0.8
MAX_CANDIDATES = 3
SELECT_FLOOR = 50_000


def load_overrides() -> list[tuple[str, str]]:
    if not JOIN_OVERRIDES.exists():
        return []
    with JOIN_OVERRIDES.open(newline="") as f:
        rows = csv.DictReader(l for l in f if not l.startswith("#"))
        return [(r["xp_account"].strip(), r["csc_account"].strip()) for r in rows if r.get("xp_account")]


def main() -> int:
    page = read_page()
    xp_rows = page["rows"]
    csc_all = json.loads(CSC_COVERAGE.read_text())["accounts"]
    csc_rows = [dict(a, idx=i) for i, a in enumerate(c for c in csc_all if c["branch"] != "Canada")]
    canada = sum(1 for c in csc_all if c["branch"] == "Canada")

    xp_by_key, csc_by_key = defaultdict(list), defaultdict(list)
    for i, r in enumerate(xp_rows):
        xp_by_key[(core_name(r["acct"], r["state"]), r["state"])].append(i)
    for c in csc_rows:
        csc_by_key[(core_name(c["account"], c["state"]), c["state"])].append(c["idx"])
    csc_by_idx = {c["idx"]: c for c in csc_rows}
    csc_by_name = defaultdict(list)
    for c in csc_rows:
        csc_by_name[c["account"]].append(c["idx"])

    pairs: dict[int, tuple[int, str]] = {}
    used_csc: set[int] = set()

    for xp_name, csc_name in load_overrides():
        xi = [i for i, r in enumerate(xp_rows) if r["acct"] == xp_name]
        ci = csc_by_name.get(csc_name, [])
        if len(xi) != 1 or len(ci) != 1:
            raise SystemExit(f"join_overrides.csv: {xp_name!r} / {csc_name!r} does not name exactly one row on each side")
        pairs[xi[0]] = (ci[0], "manual")
        used_csc.add(ci[0])

    ambiguous_keys = set()
    for key, xs in xp_by_key.items():
        cs = csc_by_key.get(key, [])
        if not cs:
            continue
        free_x = [i for i in xs if i not in pairs]
        free_c = [c for c in cs if c not in used_csc]
        if len(free_x) == 1 and len(free_c) == 1 and len(xs) == 1 and len(cs) == 1:
            xi, ci = free_x[0], free_c[0]
            same = xp_rows[xi]["acct"] == csc_by_idx[ci]["account"]
            pairs[xi] = (ci, "exact" if same else "normalized")
            used_csc.add(ci)
        elif free_x and free_c:
            ambiguous_keys.add(key)

    matches = []
    for xi, (ci, kind) in sorted(pairs.items()):
        r, c = xp_rows[xi], csc_by_idx[ci]
        delta = round(c["arr"] - r["arr"], 2)
        xp_today = not is_open_xp(r["cur"])
        matches.append({
            "acct": r["acct"], "state": r["state"], "segment": r["segment"], "match": kind,
            "csc_account": c["account"], "csc_state": c["state"],
            "xp_arr": r["arr"], "csc_arr": c["arr"], "arr_delta": delta if abs(delta) >= 1 else 0,
            "csc_today": c["csc_today"], "csc_seat": c["csc_seat"], "seat_id": c["seat_id"],
            "manager": c["manager"], "branch": c["branch"], "se": c["se"],
            "is_sam": c["is_sam"], "csc_has_xp": c["has_xp"],
            "xp_today_named": int(xp_today),
            "xp_flag_disagrees": int(c["has_xp"] != int(xp_today)),
        })

    matched_x, matched_c = set(pairs), set(used_csc)
    review = []

    def candidates_for_xp(r):
        out = []
        key = core_name(r["acct"], r["state"])
        for c in csc_rows:
            if c["idx"] in matched_c:
                continue
            ck = core_name(c["account"], c["state"])
            if c["state"] == r["state"] and abs(c["arr"] - r["arr"]) < 1:
                out.append((c, "same state and ARR", 1.0))
            elif ck == key and c["state"] != r["state"]:
                out.append((c, "same name, different state", 1.0))
            elif c["state"] == r["state"]:
                score = difflib.SequenceMatcher(None, key, ck).ratio()
                if score >= SIMILAR:
                    out.append((c, "similar name, same state", round(score, 2)))
        order = {"same state and ARR": 0, "same name, different state": 1, "similar name, same state": 2}
        out.sort(key=lambda t: (order[t[1]], -t[2], t[0]["account"]))
        return out[:MAX_CANDIDATES]

    def candidates_for_csc(c):
        out = []
        ck = core_name(c["account"], c["state"])
        for i, r in enumerate(xp_rows):
            if i in matched_x:
                continue
            key = core_name(r["acct"], r["state"])
            if r["state"] == c["state"] and abs(c["arr"] - r["arr"]) < 1:
                out.append((r, "same state and ARR", 1.0))
            elif key == ck and r["state"] != c["state"]:
                out.append((r, "same name, different state", 1.0))
            elif r["state"] == c["state"]:
                score = difflib.SequenceMatcher(None, key, ck).ratio()
                if score >= SIMILAR:
                    out.append((r, "similar name, same state", round(score, 2)))
        order = {"same state and ARR": 0, "same name, different state": 1, "similar name, same state": 2}
        out.sort(key=lambda t: (order[t[1]], -t[2], t[0]["acct"]))
        return out[:MAX_CANDIDATES]

    def note_xp(r):
        bits = []
        if r.get("alloc"):
            bits.append("allocated child record")
        if r["segment"] in ("State", "Federal", "Private Sector"):
            bits.append(f"{r['segment']} accounts are not in the CS model rows")
        elif r["arr"] < SELECT_FLOOR:
            bits.append("ARR under $50K; the CS model lists Strategic ($50K and up) accounts")
        return "; ".join(bits)

    for i, r in enumerate(xp_rows):
        if i in matched_x:
            continue
        key = (core_name(r["acct"], r["state"]), r["state"])
        cands = candidates_for_xp(r)
        reason = "ambiguous key (more than one row)" if key in ambiguous_keys else ("near miss" if cands else "unmatched")
        base = {"side": "xp", "account": r["acct"], "state": r["state"], "arr": r["arr"],
                "scope": f"{r['segment']}", "owner": r["person"], "reason": reason, "note": note_xp(r)}
        if cands:
            for c, basis, score in cands:
                review.append({**base, "candidate_account": c["account"], "candidate_state": c["state"],
                               "candidate_arr": c["arr"], "basis": basis, "score": score})
        else:
            review.append({**base, "candidate_account": "", "candidate_state": "", "candidate_arr": "",
                           "basis": "", "score": ""})
    for c in csc_rows:
        if c["idx"] in matched_c:
            continue
        key = (core_name(c["account"], c["state"]), c["state"])
        cands = candidates_for_csc(c)
        reason = "ambiguous key (more than one row)" if key in ambiguous_keys else ("near miss" if cands else "unmatched")
        base = {"side": "csc", "account": c["account"], "state": c["state"], "arr": c["arr"],
                "scope": c["branch"], "owner": c["csc_seat"], "reason": reason, "note": ""}
        if cands:
            for r, basis, score in cands:
                review.append({**base, "candidate_account": r["acct"], "candidate_state": r["state"],
                               "candidate_arr": r["arr"], "basis": basis, "score": score})
        else:
            review.append({**base, "candidate_account": "", "candidate_state": "", "candidate_arr": "",
                           "basis": "", "score": ""})

    fields = ["side", "account", "state", "arr", "scope", "owner", "reason", "candidate_account",
              "candidate_state", "candidate_arr", "basis", "score", "note"]
    with JOIN_REVIEW.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(review)

    by_seg = defaultdict(lambda: [0, 0])
    for i, r in enumerate(xp_rows):
        by_seg[r["segment"]][1] += 1
        by_seg[r["segment"]][0] += i in matched_x
    unmatched_xp = [r for i, r in enumerate(xp_rows) if i not in matched_x]
    unmatched_csc = [c for c in csc_rows if c["idx"] not in matched_c]
    stats = {
        "xp_rows": len(xp_rows),
        "csc_rows_in_scope": len(csc_rows),
        "csc_rows_canada_not_joined": canada,
        "matched": len(matches),
        "matched_by_type": dict(Counter(m["match"] for m in matches)),
        "match_rate_of_xp_rows": round(len(matches) / len(xp_rows), 4),
        "match_rate_of_csc_in_scope_rows": round(len(matches) / len(csc_rows), 4),
        "xp_unmatched": len(unmatched_xp),
        "xp_unmatched_arr": round(sum(r["arr"] for r in unmatched_xp), 2),
        "csc_unmatched": len(unmatched_csc),
        "csc_unmatched_arr": round(sum(c["arr"] for c in unmatched_csc), 2),
        "match_rate_by_xp_segment": {k: {"matched": v[0], "of": v[1]} for k, v in sorted(by_seg.items())},
        "review_rows": len(review),
        "review_by_reason": dict(Counter(f"{x['side']}: {x['reason']}" for x in review)),
        "csc_rows_with_xp_flag_unmatched": sum(1 for c in unmatched_csc if c["has_xp"]),
        "arr_disagreements": sum(1 for m in matches if m["arr_delta"]),
        "xp_flag_disagreements": sum(m["xp_flag_disagrees"] for m in matches),
    }
    CSC_JOINED.write_text(json.dumps({
        "inputs": ["data/csc_coverage.json", "index.html PAGE.rows", "data/join_overrides.csv (optional)"],
        "rule": "Same state and the same name after normalizing; manual overrides on top. No fuzzy matches.",
        "stats": stats,
        "matches": matches,
    }, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(stats, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
