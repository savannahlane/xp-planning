#!/usr/bin/env python3
"""Propose a territory plan that hits a headcount and leaves no state without a territory.

THIS IS A GUESS, written down so it can be reviewed. It does not change data/territories.json
and the dashboard does not read it. It is for a conversation about the plan.

Targets (as given)
  State       14 AEs and 5 SAMs
  Local ENT   13 AEs
  Local SMG   24 core, 7 SD, 2 Edu

What is data and what is guessed
  State SAMs    Data. The account data holds exactly five State SAM seats, each with a named list
                (Ben Shor: MD NY VA; the open Farnham seat: CT IA KY ME MA MI OH; Gil Roy: AR LA TX;
                Bill Anderson: CA TX WA; the unconfirmed TX State SAM, which splits the Anderson and
                Roy lists). They are named-account territories, so they take accounts by seat name.
  State AEs     Guess. 14 groups of neighbouring states, written out in STATE_AE below. Built from
                the team's own state lists, with the states those lists left out added, and checked
                against the number of State accounts each AE would hold once the SAM accounts are
                taken out. Every change from the team's lists is printed in the report.
  Local ENT     Not changed. The existing 13 lists already cover all 50 states.
  Federal       Not changed. DC.
  Local SMG     The account-based territories from tiering/territory_hypothesis.py (24 + 7 + 2) with
                one change: each state that has no accounts in a group is added to the nearest
                territory of that group, so every state has an owner in core, in SD and in Edu.
                Added states are listed in `states_added` and hold no accounts today.

Run:  python3 scripts/propose_territories.py
Out:  data/territories_proposed.json, data/territories_proposed.md
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, TERRITORIES, TERRITORIES_MM, read_page  # noqa: E402

import territory_hypothesis as th  # noqa: E402  (tiering/ is on sys.path via common)

OUT_JSON = DATA / "territories_proposed.json"
OUT_MD = DATA / "territories_proposed.md"


STATE_SAMS = [
    # seat name in the account data, territory label, states on its list (from the data's own text)
    ("Benjamin Shor", "SAM: Ben Shor", ["MD", "NY", "VA"], "State SAM list: MD, NY, VA named accounts."),
    ("State SAM – Farnham seat (open)", "SAM: open seat (Farnham list)", ["CT", "IA", "KY", "ME", "MA", "MI", "OH"],
     "State SAM list: CT, IA, KY, ME, MA, MI, OH named accounts. Matthew Farnham termed 4/29/26, so the seat is open."),
    ("Gil Roy", "SAM: Gil Roy", ["AR", "LA", "TX"], "State SAM list: AR, LA, TX named accounts."),
    ("Bill Anderson", "SAM: Bill Anderson", ["CA", "TX", "WA"], "State SAM list: CA, TX, WA named accounts."),
    ("TX State SAM (unconfirmed)", "SAM: TX State SAM (unconfirmed)", ["TX"],
     "Unconfirmed seat. The data says it splits the Bill Anderson and Gil Roy lists, which both include TX."),
]

# The team's State lists (hypothesis), minus the SAM overlay. Only used to report what changed.
HYPOTHESIS = [
    "AK WA OR", "CA HI", "AZ NM NV", "CO UT", "KS NE OK", "WI MN", "IA KY MI OH", "TX", "OH IN PA", "FL LA",
    "VA MD WV NC SC", "NY NJ DE MA RI VT CT NH",
]

# The proposal. 14 State AE territories, every one of the 50 states exactly once.
STATE_AE = [
    "AK WA", "OR ID NV", "CA HI", "AZ UT", "NM TX", "CO WY MT", "KS NE OK ND SD", "MN WI IA", "MO IL AR",
    "GA AL TN MS NC SC", "FL LA", "KY MI OH IN WV VA MD DE PA", "NY NJ", "CT MA RI VT NH ME",
]


def load_geo():
    us = json.loads((DATA / "us_states.json").read_text())
    adj = defaultdict(set)
    for a, b in us["borders"]:
        adj[a].add(b)
        adj[b].add(a)
    states = sorted(s for s in us["names"] if s != "DC")
    return states, adj, us["names"]


def name_group(group: set[str]) -> str:
    return ", ".join(sorted(group))


def centroid(states: list[str]):
    pts = [th.CENTER[s] for s in states] or [(39.0, -98.0)]
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def extend_mm(all50: list[str]):
    """Give every state an owner in each Local SMG group; return records and what was added."""
    mm = json.loads(TERRITORIES_MM.read_text())["territories"]
    out, added_report = [], {}
    for group in ("SMG Core", "SMG SD", "SMG Edu"):
        recs = [dict(t) for t in mm if t["group"] == group]
        covered = {s for t in recs for s in t["states"]}
        missing = [s for s in all50 if s not in covered]
        for t in recs:
            t["states_with_accounts"] = list(t["states"])
            t["states_added"] = []
        for s in missing:
            nearest = min(recs, key=lambda t: th.dist(centroid(t["states_with_accounts"]), th.CENTER[s]))
            nearest["states_added"].append(s)
        for t in recs:
            t["states"] = sorted(set(t["states_with_accounts"]) | set(t["states_added"]))
            t["notes"] = ("Accounts-based group from tiering/territory_hypothesis.py. "
                          + (f"States added so no state is uncovered (no accounts in this group today): {', '.join(t['states_added'])}."
                             if t["states_added"] else "No states added."))
        added_report[group] = {t["id"]: t["states_added"] for t in recs if t["states_added"]}
        out += recs
    return out, added_report


def main() -> int:
    rows = read_page()["rows"]
    states, adj, names = load_geo()
    sam_names = {s[0] for s in STATE_SAMS}
    ae_held = Counter(r["state"] for r in rows if r["book"] == "state" and not r.get("alloc") and r["person"] not in sam_names)

    groups = [set(g.split()) for g in STATE_AE]
    assert sorted(s for g in groups for s in g) == sorted(states), "STATE_AE must list every state once"
    base = json.loads(TERRITORIES.read_text())

    terrs = []
    for i, g in enumerate(groups, 1):
        load = sum(ae_held.get(s, 0) for s in g)
        terrs.append({"id": f"st-a{i:02d}", "name": name_group(g), "book": "state", "type": "geographic", "role": "AE",
                      "states": sorted(g), "notes": f"Proposed State AE territory. {load} State accounts held by AEs today (SAM-held accounts excluded)."})
    for i, (seat, label, sts, note) in enumerate(STATE_SAMS, 1):
        terrs.append({"id": f"st-s{i:02d}", "name": label, "book": "state", "type": "named_accounts", "role": "SAM",
                      "states": sts, "selector": {"field": "person", "equals": seat}, "notes": note})
    keep = [t for t in base["territories"] if t["book"] in ("local_ent", "federal")]
    terrs += [dict(t, role="AE") for t in keep]
    mm, mm_added = extend_mm([s for s in states])
    terrs += [dict(t, role=("SD" if t["group"] == "SMG SD" else "Edu" if t["group"] == "SMG Edu" else "AE")) for t in mm]

    out = {"version": 1, "status": "PROPOSAL. A guess for review. Not read by the page or the pipeline.",
           "as_of": base["as_of"], "targets": {"state_ae": 14, "state_sam": 5, "local_ent_ae": 13, "smg_core": 24, "smg_sd": 7, "smg_edu": 2},
           "territories": terrs}
    OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    return report(out, rows, states, ae_held, mm_added, sam_names)


def report(out, rows, states, ae_held, mm_added, sam_names) -> int:
    T = out["territories"]
    by_role = Counter((t["book"], t["role"]) for t in T)
    want = {("state", "AE"): 14, ("state", "SAM"): 5, ("local_ent", "AE"): 13, ("local_mm", "AE"): 24, ("local_mm", "SD"): 7, ("local_mm", "Edu"): 2}
    L = ["# Proposed territories (a guess, for review)", "",
         "Written by `scripts/propose_territories.py`. Not read by the page or the pipeline. `data/territories.json` is unchanged.", "",
         "## Headcount", "", "| Book | Role | Target | Proposed | |", "|---|---|---:|---:|---|"]
    for k, n in want.items():
        L.append(f"| {k[0]} | {k[1]} | {n} | {by_role[k]} | {'OK' if by_role[k] == n else 'MISMATCH'} |")
    L += ["", "## Every state has a territory", "", "| Book | Rule | States with no territory | States in 2+ territories |", "|---|---|---|---|"]
    checks = {}
    for label, book, role in (("State AE", "state", "AE"), ("Local ENT", "local_ent", "AE"), ("SMG core", "local_mm", "AE"),
                              ("SMG SD", "local_mm", "SD"), ("SMG Edu", "local_mm", "Edu")):
        ts = [t for t in T if t["book"] == book and t["role"] == role and t["type"] in ("geographic", "named_accounts")
              and t.get("selector") is None]
        c = Counter(s for t in ts for s in set(t["states"]) | {x["state"] for x in t.get("substates", [])})
        missing = [s for s in states if s not in c]
        multi = sorted(s for s, n in c.items() if n > 1)
        checks[label] = (missing, multi)
        shared = "shared by design (accounts split by list, not by state)" if book == "local_mm" and multi else ""
        L.append(f"| {label} | all 50 states | {', '.join(missing) or 'none'} | {', '.join(multi) or 'none'} {shared} |")
    L.append("")
    L.append("DC is Federal (`fed`). Federal and DC are not part of the 50-state test.")

    # State AE loads
    L += ["", "## State AE territories (14)", "", "| Territory | States | State accounts held by AEs | Of which no accounts today |", "|---|---|---:|---|"]
    for t in T:
        if t["book"] == "state" and t["role"] == "AE":
            load = sum(ae_held.get(s, 0) for s in t["states"])
            empty = [s for s in t["states"] if not ae_held.get(s, 0)]
            L.append(f"| {t['id']} | {t['name']} | {load} | {', '.join(empty) or '-'} |")
    L += ["", "State SAM seats (data, not guessed): " + "; ".join(f"{t['name']} ({', '.join(t['states'])})" for t in T if t["book"] == "state" and t["role"] == "SAM") + ".",
          "", "Reading the loads: the SAM accounts are removed first, so an AE territory's number is what is left for its AE. "
          "California is one state with 14 AE-held accounts, so any territory that holds it is heavy; splitting it needs a county or city rule the data does not have."]
    left_out = [s for s in states if s not in {x for l in HYPOTHESIS for x in l.split()}]
    L += ["", "### What changed from the team's State lists", "",
          f"- Added, because no list had them: {', '.join(left_out)}.",
          "- Ohio was in two lists (IA KY MI OH and OH IN PA). It stays with KY MI OH IN here.",
          "- Iowa moves from IA KY MI OH to MN WI IA. Arizona, New Mexico and Nevada are split three ways (AZ UT, NM TX, OR ID NV) because AZ NM NV held 17 accounts.",
          "- TX joins NM so Texas has an AE territory; every TX State account is SAM-held today.",
          "- Allocated child accounts are left out of the loads; they follow their parent agreement.",
          "- Virginia, Maryland, West Virginia, the Carolinas and Pennsylvania had no AE-held State accounts. NC and SC go with GA AL TN MS; VA WV MD DE PA go with KY MI OH IN."]
    L += ["", "## Local ENT (13, unchanged) and Local SMG: accounts per territory today", "",
          "| Territory | Book | Role | Accounts |", "|---|---|---|---:|"]
    load = Counter(r["mterr"] for r in rows if r["mterr"] and not r.get("alloc"))
    for t in T:
        if t["book"] in ("local_ent", "local_mm"):
            L.append(f"| {t['name']} | {t['book']} | {t['role']} | {load.get(t['id'], 0)} |")
    L += ["", "## Local SMG: states added so every state has an owner", ""]
    for g, d in mm_added.items():
        L.append(f"- **{g}**: " + (", ".join(f"{k} +{'/'.join(v)}" for k, v in d.items()) or "none"))
    L += ["", "## Assumptions to confirm", "",
          "- The State AE grouping is a guess. Loads count State accounts per state today; they do not know how hard each state is to cover.",
          "- Starting point is the team's own State lists. The OH conflict is resolved by keeping OH with KY MI IN IL, which is a choice, not data.",
          "- SMG territories are groups of accounts, not states. Adding an empty state to the nearest territory only says who owns an account that appears there later.",
          "- SD and Edu are read from account names (school, college and similar are Edu; water, transit, fire, housing, port and similar are SD). That reading is an assumption.",
          "- Local ENT and Federal are as they are in `data/territories.json`."]
    OUT_MD.write_text("\n".join(L) + "\n")
    bad = [k for k, n in want.items() if by_role[k] != n]
    gaps = {k: m for k, (m, _) in checks.items() if m}
    if bad or gaps:
        print(f"\nPROBLEM: headcount mismatch {bad}; uncovered states {gaps}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
