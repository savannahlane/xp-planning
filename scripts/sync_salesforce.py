#!/usr/bin/env python3
"""Stamp today's Salesforce XP and CSC on the model's accounts, and report every difference.

Inputs   tiering/xp_map.json rows, data/salesforce.json (scripts/import_salesforce.py)
Outputs  sf* fields on each matched row of tiering/xp_map.json:
           sfid     Salesforce Account ID
           sfxp     the XP on the account team in Salesforce (model spelling)
           sfcsc    the CSC on the Salesforce roster ("" when the roster has none)
           sfcterr  that CSC's territory
           sfseg    the Salesforce market segment
         data/salesforce_reconcile.json and .md

The page's Current view reads sfxp and sfcsc where they exist (common.current_xp and
common.current_csc), so Current is Salesforce today. The model's own `cur`, `newxp`, `person`,
segment and ARR are not changed. Proposed is not changed.

Matching is one to one, US market segments only (State, Local ENT, Local SMG, Federal), tried in
this order: same normalized name and state; same name with the trailing state removed, same state;
for Federal only, same name in any state (the model puts every Federal account in DC). Anything
else is reported, not guessed.

Run:  python3 scripts/sync_salesforce.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    BOOK_OF_SEGMENT, SALESFORCE, SALESFORCE_RECONCILE, SALESFORCE_RECONCILE_MD, XP_MAP, core_name, norm, read_page,
)

# Salesforce spelling -> the model's spelling of the same person.
XP_ALIAS = {"Andrew OBrien": "Andy O'Brien"}
FIELDS = ("sfid", "sfxp", "sfcsc", "sfcterr", "sfseg")


def match(rows: list[dict], accounts: list[dict]) -> tuple[dict[int, dict], Counter]:
    keys = [
        ("name_state", lambda n, s, seg: (norm(n), s)),
        ("name_state_suffix", lambda n, s, seg: (core_name(n, s), s)),
        ("federal_name", lambda n, s, seg: (norm(n),) if seg == "Federal" else None),
    ]
    taken: set[str] = set()
    out: dict[int, dict] = {}
    how: Counter = Counter()
    for label, key in keys:
        index = defaultdict(list)
        for a in accounts:
            if a["id"] not in taken:
                k = key(a["acct"], a["state"], a["market_segment"])
                if k:
                    index[k].append(a)
        for i, r in enumerate(rows):
            if i in out:
                continue
            k = key(r["acct"], r["state"], r["segment"])
            hits = [a for a in index.get(k, []) if a["id"] not in taken] if k else []
            if len(hits) == 1:
                out[i] = hits[0]
                taken.add(hits[0]["id"])
                how[label] += 1
    return out, how


def main() -> int:
    if not SALESFORCE.exists():
        print(f"{SALESFORCE.name} not found; Current stays on the model. Run scripts/import_salesforce.py first.")
        return 0
    sf = json.loads(SALESFORCE.read_text())
    us = [a for a in sf["accounts"] if a["market_segment"] in BOOK_OF_SEGMENT]
    page = read_page()
    rows = page["rows"]
    for r in rows:
        for f in FIELDS:
            r.pop(f, None)

    hit, how = match(rows, us)
    for i, a in hit.items():
        r = rows[i]
        r.update(sfid=a["id"], sfxp=XP_ALIAS.get(a["xp"], a["xp"]), sfcsc=a["csc"], sfcterr=a["csc_territory"],
                 sfseg=a["market_segment"])
    XP_MAP.write_text(json.dumps(page, separators=(", ", ": ")) + "\n")

    used = {a["id"] for a in hit.values()}
    changed = [{"acct": rows[i]["acct"], "state": rows[i]["state"], "segment": rows[i]["segment"],
                "model_cur": rows[i]["cur"], "salesforce_xp": rows[i]["sfxp"], "model_proposed": rows[i]["newxp"]}
               for i in sorted(hit) if rows[i]["sfxp"] != rows[i]["cur"]]
    segment = [{"acct": rows[i]["acct"], "state": rows[i]["state"], "model": rows[i]["segment"], "salesforce": a["market_segment"]}
               for i, a in sorted(hit.items()) if a["market_segment"] != rows[i]["segment"]]
    model_only = [{"acct": r["acct"], "state": r["state"], "segment": r["segment"], "cur": r["cur"], "alloc": bool(r.get("alloc"))}
                  for i, r in enumerate(rows) if i not in hit]
    sf_only = [{k: a[k] for k in ("id", "acct", "state", "market_segment", "customer_segment", "xp", "csc", "arr")}
               for a in us if a["id"] not in used]
    csc_added = sum(1 for i in hit if rows[i]["sfcsc"])
    moves = Counter((c["model_cur"], c["salesforce_xp"]) for c in changed)

    out = {
        "source": sf["source"],
        "counts": {"model_rows": len(rows), "salesforce_us_accounts": len(us), "matched": len(hit),
                   "matched_by": dict(how), "xp_changed": len(changed), "with_salesforce_csc": csc_added,
                   "segment_differs": len(segment), "model_only": len(model_only), "salesforce_only": len(sf_only),
                   "salesforce_non_us": len(sf["accounts"]) - len(us)},
        "xp_moves": [{"from": a, "to": b, "accounts": n} for (a, b), n in moves.most_common()],
        "xp_changed": changed,
        "segment_differs": segment,
        "model_only": model_only,
        "salesforce_only": sf_only,
    }
    SALESFORCE_RECONCILE.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    SALESFORCE_RECONCILE_MD.write_text(render_md(out))
    c = out["counts"]
    print(f"Salesforce: matched {c['matched']} of {c['model_rows']} model accounts; {c['xp_changed']} have a different XP "
          f"today; {c['with_salesforce_csc']} have a roster CSC; {c['salesforce_only']} Salesforce XP accounts are not in the model.")
    return 0


def render_md(v: dict) -> str:
    c, s = v["counts"], v["source"]
    L = ["# Salesforce reconciliation", "",
         f"XP report {s['xp_report']} (as of {s['xp_as_of']}); CSC roster {s['csc_roster']} (as of {s['csc_as_of']}).", "",
         f"- Model accounts matched to Salesforce: {c['matched']} of {c['model_rows']} ({', '.join(f'{k} {n}' for k, n in c['matched_by'].items())}).",
         f"- Current XP now follows Salesforce. It differs from the model's `cur` on {c['xp_changed']} accounts.",
         f"- Matched accounts with a CSC on the Salesforce roster: {c['with_salesforce_csc']}.",
         f"- Market segment differs on {c['segment_differs']} accounts. Not changed; the model's segment decides the book.",
         f"- In the model, not found in the Salesforce XP report: {c['model_only']}.",
         f"- In the Salesforce XP report (US), not in the model: {c['salesforce_only']}. Not added: the model has no AE for them.",
         f"- Non-US accounts in the XP report, left out: {c['salesforce_non_us']}.", "",
         "## XP moves (model `cur` to Salesforce)", "", "| From | To | Accounts |", "|---|---|---:|"]
    L += [f"| {m['from']} | {m['to']} | {m['accounts']} |" for m in v["xp_moves"]]
    L += ["", "## Accounts whose XP differs", "", "| Account | State | Model cur | Salesforce | Model proposed |", "|---|---|---|---|---|"]
    L += [f"| {x['acct']} | {x['state']} | {x['model_cur']} | {x['salesforce_xp']} | {x['model_proposed']} |" for x in v["xp_changed"]]
    L += ["", "## Segment differs", "", "| Account | State | Model | Salesforce |", "|---|---|---|---|"]
    L += [f"| {x['acct']} | {x['state']} | {x['model']} | {x['salesforce']} |" for x in v["segment_differs"]]
    L += ["", "## In the model, not in the Salesforce XP report", "", "| Account | State | Segment | Model cur |", "|---|---|---|---|"]
    L += [f"| {x['acct']} | {x['state']} | {x['segment']} | {x['cur']} |" for x in v["model_only"]]
    L += ["", "## In Salesforce, not in the model", "", "| Account | State | Segment | XP | CSC |", "|---|---|---|---|---|"]
    L += [f"| {x['acct']} | {x['state']} | {x['market_segment']} | {x['xp']} | {x['csc'] or '-'} |" for x in v["salesforce_only"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
