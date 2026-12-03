#!/usr/bin/env python3
"""Write the data the dashboard reads into index.html, with no customer names and no ARR.

The account payload (tiering/xp_map.json) holds account names and ARR. They decide which
territory an account belongs to, but they are never written to index.html or anything else
the site serves. The page gets:

  GROUPS        accounts collapsed to counts. One record per distinct combination of state,
                segment, AE, XP today, XP proposed, CSC today, CSC seat, CS manager, territory
                and flags, with `n` accounts. No name, no dollar figure, no account id.
  TERRITORIES   data/territories.json
  VALIDATION    data/validation.json reduced to counts, states and territory names
  US_DATA       data/us_states.json
  DASH          open XP seats, open AE seats, SAM books, XP display order

Run:  python3 scripts/embed_data.py
tests/test_data.py fails if a customer name or a dollar figure reaches index.html or assets/.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CSC_JOINED, DATA, HTML, SALESFORCE, SAM_AE, VALIDATION_JSON, current_csc, current_xp, is_open_ae, is_open_xp,
    load_territories, read_page,
)

BEGIN, END = "/*DATA-BEGIN*/", "/*DATA-END*/"


def compact(obj) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def build_groups(rows: list[dict]) -> list[dict]:
    joined = json.loads(CSC_JOINED.read_text())
    match = {(m["acct"], m["state"]): m for m in joined["matches"]}
    groups: Counter = Counter()
    for r in rows:
        m = match.get((r["acct"], r["state"]))
        key = (
            r["state"] or "", r["segment"] or "", r["side"] or "", r["person"] or "", current_xp(r) or "",
            r["newxp"] or "", r["book"] or "", r["mterr"] or "", r["mstat"] or "",
            1 if r.get("alloc") else 0, 1 if r.get("pipe") else 0,
            1 if (m or r.get("sfcsc")) else 0, current_csc(r, m), (m or {}).get("csc_seat", "") or "",
            (m or {}).get("manager", "") or "",
        )
        groups[key] += 1
    names = ("state", "segment", "side", "person", "cur", "newxp", "book", "mterr", "mstat",
             "alloc", "pipe", "cs", "ct", "cq", "mg")
    return [dict(zip(names, k), n=n) for k, n in sorted(groups.items())]


def public_validation(v: dict) -> dict:
    """The validation report without account names or dollar amounts."""
    unassigned = Counter((u["state"], u["book"], u["reason"]) for u in v["unassigned"])
    k = v["known_conflicts"]
    return {
        "checks": v["checks"],
        "failing": v["failing"],
        "coverage_gaps": {b: [{"state": g["state"], "group": g.get("group", ""), "accounts": g["accounts"], "countable": g["countable"]} for g in gs]
                          for b, gs in v["coverage_gaps"].items()},
        "known_conflicts": {key: k[key] for key in (
            "state_book_states_you_listed_as_uncovered", "state_segment_accounts", "countable", "by_state",
            "states_in_that_list_with_no_state_accounts", "other_uncovered_state_book_states", "still_uncovered")},
        "duplicate_states": [{key: d[key] for key in ("book", "state", "names", "accounts")} for d in v["duplicate_states"]],
        "unassigned_summary": [{"state": s, "book": b, "reason": r, "n": n} for (s, b, r), n in sorted(unassigned.items())],
        "empty_territories": v["empty_territories"],
        "states_with_no_territory": v["states_with_no_territory"],
        "headcount": v["headcount"],
        "join": {key: v["join"][key] for key in (
            "xp_rows", "csc_rows_in_scope", "matched", "xp_unmatched", "csc_unmatched",
            "csc_rows_canada_not_joined", "match_rate_of_xp_rows")},
        "counts": {key: v["counts"][key] for key in ("accounts", "countable", "allocated")},
    }


def build_blocks(page: dict) -> str:
    rows = page["rows"]
    dash = {
        "open_xp": sorted({x for r in rows for x in (current_xp(r), r["newxp"]) if x and is_open_xp(x)}),
        "open_ae": sorted({r["person"] for r in rows if is_open_ae(r["person"])}),
        "sam_ae": sorted({r["person"] for r in rows if SAM_AE.search(r["terr"] or "")}),
        "xp_order": page.get("order", []),
        "as_of": json.loads((DATA / "territories.json").read_text())["as_of"],
        "salesforce_as_of": json.loads(SALESFORCE.read_text())["source"]["xp_as_of"][:10] if SALESFORCE.exists() else "",
    }
    return "\n".join([
        f"const GROUPS = {compact(build_groups(rows))};",
        f"const TERRITORIES = {compact(load_territories())};",
        f"const VALIDATION = {compact(public_validation(json.loads(VALIDATION_JSON.read_text())))};",
        f"const US_DATA = {compact(json.loads((DATA / 'us_states.json').read_text()))};",
        f"const DASH = {compact(dash)};",
    ])


ASSETS = ("assets/dashboard.css", "assets/dashboard.js")


def stamp_assets(html: str) -> str:
    """Point each asset link at a content hash, so a browser never pairs a new page with an old cached file."""
    for name in ASSETS:
        digest = hashlib.sha256((HTML.parent / name).read_bytes()).hexdigest()[:10]
        html, n = re.subn(re.escape(name) + r'(\?v=[0-9a-f]+)?"', f'{name}?v={digest}"', html)
        if n != 1:
            raise SystemExit(f"index.html should reference {name} once, found {n}")
    return html


def main() -> int:
    source = HTML.read_text()
    if BEGIN not in source or END not in source:
        raise SystemExit(f"index.html has no {BEGIN} ... {END} block")
    head, rest = source.split(BEGIN, 1)
    tail = rest.split(END, 1)[1]
    new = stamp_assets(head + BEGIN + "\n" + build_blocks(read_page()) + "\n" + END + tail)
    HTML.write_text(new)
    print(f"wrote the data block of index.html ({len(new):,d} bytes total)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
