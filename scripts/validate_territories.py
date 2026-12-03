#!/usr/bin/env python3
"""Check the account data against the territory model and the CSC join.

Inputs   tiering/xp_map.json rows, data/territories.json,
         data/csc_xp_joined.json
Outputs  data/validation.json   what the page's Data quality panel shows
         data/validation.md     the same, readable
         the report on stdout

The script reports; it does not fix, and it does not exit non-zero unless --strict is given.
A "countable" account is one that is not an allocated child record, the same rule the rest
of the project uses.

Coverage uses two scenarios: "current" (the XP in `cur`, the CSC the CS model lists today)
and "proposed" (the XP in `newxp`, the CSC seat the CS model assigns). An open XP seat is not
an XP. An account with no row in the CS model has no CSC for this purpose, and the counts say
how many that is.

Run:  python3 scripts/validate_territories.py [--strict]
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    BOOK_OF_SEGMENT, CSC_JOINED, SALESFORCE_RECONCILE, VALIDATION_JSON, VALIDATION_MD, current_csc, current_xp, is_open_xp, load_territories, money, read_page,
)

KNOWN_STATE_GAP = "ID MT WY ND SD MO AR MS AL TN GA ME".split()
FIFTY = sorted(set(json.loads((Path(__file__).resolve().parent.parent / "data" / "us_states.json").read_text())["names"]) - {"DC"})
# (label, book, Local MM group or None): each set should give every one of the 50 states an owner.
SETS = [("State", "state", None), ("Local ENT", "local_ent", None), ("SMG core", "local_mm", "SMG Core"),
        ("SMG SD", "local_mm", "SMG SD"), ("SMG Edu", "local_mm", "SMG Edu")]
SCENARIOS = ("current", "proposed")


def xp_has(r: dict, scenario: str) -> bool:
    return not is_open_xp(current_xp(r) if scenario == "current" else r["newxp"])


def tally(rows: list[dict], has_csc) -> dict:
    out = {"accounts": 0, "arr": 0.0, "no_cs_record": 0}
    for sc in SCENARIOS:
        for k in ("both", "xp_only", "csc_only", "neither"):
            out[f"{sc}_{k}"] = 0
            out[f"{sc}_{k}_arr"] = 0.0
    for r in rows:
        out["accounts"] += 1
        out["arr"] += r["arr"]
        out["no_cs_record"] += 0 if has_csc(r, None) is not None else 1
        for sc in SCENARIOS:
            if sc == "current" and r.get("pipe"):
                continue
            x, c = xp_has(r, sc), bool(has_csc(r, sc))
            k = "both" if x and c else "xp_only" if x else "csc_only" if c else "neither"
            out[f"{sc}_{k}"] += 1
            out[f"{sc}_{k}_arr"] += r["arr"]
    for k, v in list(out.items()):
        if isinstance(v, float):
            out[k] = round(v, 2)
    return out


def main() -> int:
    strict = "--strict" in sys.argv
    page = read_page()
    rows = page["rows"]
    territories = load_territories()
    by_id = {t["id"]: t for t in territories}
    joined = json.loads(CSC_JOINED.read_text())
    match = {m["acct"]: m for m in joined["matches"]}

    def has_csc(r, scenario):
        m = match.get(r["acct"])
        if scenario is None:
            return m or ({"salesforce_roster": True} if r.get("sfcsc") else None)
        if scenario == "current":
            return bool(current_csc(r, m))
        return bool(m and m["csc_seat"])

    countable = [r for r in rows if not r.get("alloc")]
    checks: list[dict] = []

    def add(cid, title, status, count, detail=""):
        checks.append({"id": cid, "title": title, "status": status, "count": count, "detail": detail})

    # 1. Coverage gaps: states in the account data that no territory in the book lists.
    gaps = {}
    for book in ("state", "local_ent", "federal"):
        listed = set()
        for t in territories:
            if t["book"] == book and t["type"] == "geographic":
                listed |= set(t["states"]) | {s["state"] for s in t.get("substates", [])}
        seen = defaultdict(lambda: {"accounts": 0, "countable": 0, "arr": 0.0})
        for r in rows:
            b = r.get("book") or BOOK_OF_SEGMENT.get(r["segment"], "")
            if b == book and r["state"] and r["state"] not in listed:
                s = seen[r["state"]]
                s["accounts"] += 1
                s["countable"] += 0 if r.get("alloc") else 1
                s["arr"] += r["arr"]
        gaps[book] = [{"state": st, **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in d.items()}}
                      for st, d in sorted(seen.items())]
        total = sum(d["accounts"] for d in seen.values())
        add(f"coverage_gap_{book}", f"States in the data with no {book.replace('_', ' ')} territory",
            "fail" if seen else "pass", len(seen),
            (f"{total} accounts in {', '.join(sorted(seen))}" if seen else "Every state with accounts is listed in a territory"))

    for label, book, group in SETS:
        if group is None:
            continue
        listed = {x for t in territories if t["book"] == book and t.get("group") == group for x in t["states"]}
        seen = Counter(r["state"] for r in rows if r["book"] == book and r.get("smg") == group and r["state"] and r["state"] not in listed)
        gaps.setdefault(book, []).extend({"state": st, "group": group, "accounts": n, "countable": n, "arr": 0.0} for st, n in sorted(seen.items()))
        add(f"coverage_gap_{group.lower().replace(' ', '_')}", f"States in the data with no {label} territory",
            "fail" if seen else "pass", len(seen),
            (f"{sum(seen.values())} accounts in {', '.join(sorted(seen))}" if seen else "Every state with accounts is listed in a territory"))

    def owned(book, group):
        out = set()
        for t in territories:
            if t["book"] == book and t["type"] == "geographic" and t.get("group") == group:
                out |= set(t["states"]) | {x["state"] for x in t.get("substates", [])}
        return out
    no_owner = {label: [st for st in FIFTY if st not in owned(book, group)] for label, book, group in SETS}
    add("every_state_has_a_territory", "Each of the 50 states has a territory in State, Local ENT, SMG core, SMG SD and SMG Edu",
        "fail" if any(no_owner.values()) else "pass", sum(len(v) for v in no_owner.values()),
        "; ".join(f"{k}: {', '.join(v)}" for k, v in no_owner.items() if v) or "No state is without a territory (DC is Federal)")

    def seats(book, kind, group=None):
        return sum(t.get("seats", 1) for t in territories
                   if t["book"] == book and t["type"] == kind and t.get("group") == group)
    heads = {"State AE": seats("state", "geographic"), "State SAM": seats("state", "named_accounts"),
             "Local ENT AE": seats("local_ent", "geographic"), "SMG core": seats("local_mm", "geographic", "SMG Core"),
             "SMG SD": seats("local_mm", "geographic", "SMG SD"), "SMG Edu": seats("local_mm", "geographic", "SMG Edu")}
    add("headcount", "AE seats the territories plan for", "info", sum(heads.values()),
        ", ".join(f"{k} {v}" for k, v in heads.items()))

    state_known = [r for r in rows if r["book"] == "state" and r["state"] in KNOWN_STATE_GAP]
    known = {
        "state_book_states_you_listed_as_uncovered": KNOWN_STATE_GAP,
        "state_segment_accounts": len(state_known),
        "countable": sum(1 for r in state_known if not r.get("alloc")),
        "arr": round(sum(r["arr"] for r in state_known), 2),
        "by_state": {s: sum(1 for r in state_known if r["state"] == s) for s in KNOWN_STATE_GAP
                     if any(r["state"] == s for r in state_known)},
        "states_in_that_list_with_no_state_accounts": [s for s in KNOWN_STATE_GAP if not any(r["state"] == s for r in state_known)],
        "other_uncovered_state_book_states": [g["state"] for g in gaps["state"] if g["state"] not in KNOWN_STATE_GAP],
        "still_uncovered": [g["state"] for g in gaps["state"] if g["state"] in KNOWN_STATE_GAP],
    }

    # 2. States listed by more than one territory in a book.
    dup, overlay_overlap = [], []
    for book, group in (("state", None), ("local_ent", None), ("federal", None),
                        ("local_mm", "SMG Core"), ("local_mm", "SMG SD"), ("local_mm", "SMG Edu")):
        listing = defaultdict(list)
        for t in territories:
            if t["book"] == book and t["type"] == "geographic" and t.get("group") == group:
                for s in t["states"]:
                    listing[s].append(t["id"])
        dup += [{"book": book, "state": s, "territories": ids, "names": [by_id[i]["name"] for i in ids],
                 "accounts": sum(1 for r in rows if r["book"] == book and r["state"] == s and r.get("smg") == group)}
                for s, ids in sorted(listing.items()) if len(ids) > 1]
        for t in territories:
            if t["book"] == book and t["type"] == "named_accounts":
                for s in t["states"]:
                    overlay_overlap.append({"book": book, "state": s, "overlay": t["id"], "geographic": listing.get(s, [])})
    add("duplicate_states", "States assigned to more than one territory in the same book", "fail" if dup else "pass",
        len(dup), "; ".join(f"{d['state']} is listed in {' and in '.join('[' + n + ']' for n in d['names'])} ({d['accounts']} accounts)" for d in dup))

    overlay_detail = []
    for t in territories:
        if t["type"] != "named_accounts" or t["book"] == "local_mm":
            continue
        sel = t["selector"]
        accts = [r for r in rows if r.get(sel["field"]) == sel["equals"]]
        geo_would = {}
        for r in accts:
            geo_would[r["acct"]] = [g["id"] for g in territories
                                    if g["book"] == t["book"] and g["type"] == "geographic" and r["state"] in g["states"]]
        overlay_detail.append({
            "territory": t["id"], "name": t["name"], "selector": sel,
            "accounts": [{"acct": r["acct"], "state": r["state"], "segment": r["segment"], "arr": r["arr"],
                          "assigned": r["mterr"], "would_be_geographic": geo_would[r["acct"]]} for r in accts],
            "declared_states_with_no_overlay_account": sorted(set(t["states"]) - {r["state"] for r in accts}),
            "resolved_by_named_account": all(r["mterr"] == t["id"] for r in accts),
        })
    add("overlay", "Named-account overlay resolves by account, not by state", "info", len(overlay_detail),
        "; ".join(f"{o['name']}: {len(o['accounts'])} accounts ({', '.join(a['state'] for a in o['accounts'])}); "
                  f"declared {', '.join(o['declared_states_with_no_overlay_account']) or 'no'} state(s) with no overlay account"
                  for o in overlay_detail))

    # 3. Accounts in no territory.
    orphans = [r for r in rows if not r["mterr"]]
    orphan_rows = [{"acct": r["acct"], "state": r["state"], "segment": r["segment"], "book": r["book"], "arr": r["arr"],
                    "alloc": bool(r.get("alloc")), "reason": r["mstat"], "candidates": r.get("mcand", [])} for r in orphans]
    reasons = Counter(r["mstat"] for r in orphans)
    add("unassigned", "Accounts that fall into no single territory", "fail" if orphans else "pass", len(orphans),
        ", ".join(f"{k} {v}" for k, v in sorted(reasons.items())))

    # 4. Segment vs the book of the territory.
    mismatch = []
    for r in rows:
        if not r["mterr"]:
            continue
        t = by_id.get(r["mterr"])
        want = BOOK_OF_SEGMENT.get(r["segment"], "")
        if t is None or t["book"] != want:
            mismatch.append({"acct": r["acct"], "segment": r["segment"], "territory": r["mterr"],
                             "territory_book": t["book"] if t else "unknown territory"})
    add("segment_book", "Accounts whose segment does not match the book of their territory",
        "fail" if mismatch else "pass", len(mismatch))
    no_book = [r for r in rows if not r["book"]]
    add("no_book", "Accounts whose segment has no book", "fail" if no_book else "pass", len(no_book),
        "; ".join(f"{r['state']}, segment {r['segment']!r}" for r in no_book))

    # 5. Territories with no accounts.
    load = Counter(r["mterr"] for r in countable if r["mterr"])
    empty = [{"id": t["id"], "name": t["name"], "book": t["book"]} for t in territories if load[t["id"]] == 0]
    add("empty_territories", "Territories with zero accounts", "fail" if empty else "pass", len(empty),
        "; ".join(f"{e['book']}: {e['name']}" for e in empty))

    # 6. Blank state.
    blank = [r for r in rows if not (r["state"] or "").strip()]
    add("blank_state", "Accounts with a blank state", "fail" if blank else "pass", len(blank),
        "")

    # 7. XP and CSC coverage.
    by_terr = {}
    for t in territories:
        by_terr[t["id"]] = tally([r for r in countable if r["mterr"] == t["id"]], has_csc)
    buckets = {}
    for status in sorted({r["mstat"] for r in countable if not r["mterr"]}):
        buckets[status] = tally([r for r in countable if not r["mterr"] and r["mstat"] == status], has_csc)
    total = tally(countable, has_csc)
    add("coverage", "XP and CSC coverage, countable accounts (current; FY2027 pipeline logos not counted)", "info", total["accounts"],
        f"both {total['current_both']}, XP only {total['current_xp_only']}, CSC only {total['current_csc_only']}, "
        f"neither {total['current_neither']}; "
        f"{total['no_cs_record']} have no row in the CS model and no CSC on the Salesforce roster")

    # 8. has_XP flag vs our own XP assignment.
    disagree = [m for m in joined["matches"] if m["xp_flag_disagrees"]]
    csc_csv_only = joined["stats"]["csc_rows_with_xp_flag_unmatched"]
    add("has_xp_flag", "CS model has_XP flag disagrees with our XP assignment (matched accounts)",
        "fail" if disagree else "pass", len(disagree),
        f"plus {csc_csv_only} CS model rows flagged has_XP=1 that match no XP account (see data/join_review.csv)")

    # Salesforce (scripts/sync_salesforce.py). Current XP and CSC follow it where an account matched.
    sf = json.loads(SALESFORCE_RECONCILE.read_text()) if SALESFORCE_RECONCILE.exists() else None
    if sf:
        sc, src = sf["counts"], sf["source"]
        where = lambda xs, f: ", ".join(f"{k} {n}" for k, n in sorted(Counter(f(x) for x in xs).items()))
        add("salesforce", "Current XP and CSC come from Salesforce", "info", sc["matched"],
            f"{sc['matched']} of {sc['model_rows']} accounts matched the XP report of {src['xp_as_of']}; "
            f"XP differs from the model's own current XP on {sc['xp_changed']}; {sc['with_salesforce_csc']} have a CSC on the roster of {src['csc_as_of']}")
        add("salesforce_only", "US accounts with an XP in Salesforce that the model does not have", "fail" if sc["salesforce_only"] else "pass",
            sc["salesforce_only"], where(sf["salesforce_only"], lambda x: x["market_segment"]))
        add("salesforce_missing", "Model accounts not found in the Salesforce XP report", "info", sc["model_only"],
            where(sf["model_only"], lambda x: x["segment"]))
        add("salesforce_segment", "Market segment differs from Salesforce (the model's segment is kept)", "info",
            sc["segment_differs"], where(sf["segment_differs"], lambda x: f"model {x['model']}, Salesforce {x['salesforce']}"))

    # Join summary.
    st = joined["stats"]
    add("join", "CSC to XP join", "info", st["matched"],
        f"{st['matched']} matched of {st['xp_rows']} XP accounts ({st['match_rate_of_xp_rows']:.1%}); "
        f"{st['xp_unmatched']} XP and {st['csc_unmatched']} CS rows unmatched; "
        f"{st['csc_rows_canada_not_joined']} Canada rows left out")

    out = {
        "checks": checks,
        "failing": [c["id"] for c in checks if c["status"] == "fail"],
        "coverage_gaps": gaps,
        "known_conflicts": known,
        "duplicate_states": dup,
        "overlay_states": overlay_overlap,
        "overlay": overlay_detail,
        "unassigned": orphan_rows,
        "segment_book_mismatch": mismatch,
        "empty_territories": empty,
        "states_with_no_territory": no_owner,
        "headcount": heads,
        "blank_state": [r["acct"] for r in blank],
        "coverage": {"total": total, "by_territory": by_terr, "unassigned_by_status": buckets},
        "join": {**{k: st[k] for k in ("xp_rows", "csc_rows_in_scope", "matched", "matched_by_type", "xp_unmatched",
                                         "csc_unmatched", "arr_disagreements", "xp_flag_disagreements",
                                         "csc_rows_canada_not_joined", "match_rate_of_xp_rows")},
                 "arr_disagreement_rows": [{k: m[k] for k in ("acct", "state", "xp_arr", "csc_arr", "arr_delta")}
                                           for m in joined["matches"] if m["arr_delta"]]},
        "counts": {"accounts": len(rows), "countable": len(countable), "allocated": len(rows) - len(countable),
                   "arr": round(sum(r["arr"] for r in rows), 2)},
    }
    VALIDATION_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    VALIDATION_MD.write_text(render_md(out, by_id))
    print(VALIDATION_MD.read_text())
    return 1 if strict and out["failing"] else 0


def render_md(v: dict, by_id: dict) -> str:
    L = ["# Territory validation", "",
         f"{v['counts']['accounts']} account records ({v['counts']['countable']} countable, "
         f"{v['counts']['allocated']} allocated children), {money(v['counts']['arr'])} ARR.", "",
         "| Check | Result | Count | Detail |", "|---|---|---:|---|"]
    for c in v["checks"]:
        L.append(f"| {c['title']} | {c['status'].upper()} | {c['count']} | {c['detail']} |")
    k = v["known_conflicts"]
    L += ["", "## Conflicts you already knew about", "",
          f"- The team's State lists left out {', '.join(k['state_book_states_you_listed_as_uncovered'])}. "
          f"State-segment accounts there: {k['state_segment_accounts']} ({k['countable']} countable), {money(k['arr'])} ARR. "
          f"By state: {', '.join(f'{s} {n}' for s, n in k['by_state'].items())}. "
          f"No State accounts in: {', '.join(k['states_in_that_list_with_no_state_accounts']) or 'none'}. "
          f"Still without a State territory: {', '.join(k['still_uncovered']) or 'none'}. "
          f"Also uncovered and not on that list: {', '.join(k['other_uncovered_state_book_states']) or 'none'}."]
    for d in v["duplicate_states"]:
        L.append(f"- {d['state']} is listed in {' and in '.join('[' + n + ']' for n in d['names'])} ({d['book']} book): {d['accounts']} accounts, not assigned to either.")
    for o in v["overlay"]:
        L.append(f"- Overlay {o['name']} takes accounts by selector {o['selector']['field']} = {o['selector']['equals']!r}: "
                 + "; ".join(f"{a['acct']} ({a['state']}) would otherwise be {', '.join(a['would_be_geographic']) or 'unassigned'}" for a in o["accounts"])
                 + f". Resolved by named account: {o['resolved_by_named_account']}.")
    L += ["", "## Coverage gaps by book", ""]
    for book, g in v["coverage_gaps"].items():
        L.append(f"- {book}: " + (", ".join(f"{x['state']} ({x['accounts']}, {money(x['arr'])})" for x in g) or "none"))
    L += ["", "## Unassigned accounts", "", "| Account | State | Book | ARR | Why |", "|---|---|---|---:|---|"]
    for r in v["unassigned"]:
        L.append(f"| {r['acct']} | {r['state']} | {r['book'] or '(none)'} | {money(r['arr'])} | {r['reason']}"
                 + (f" ({', '.join(r['candidates'])})" if r["candidates"] else "") + " |")
    L += ["", "## Coverage by territory (current: XP today, CSC today)", "",
          "| Territory | Book | Accts | ARR | Both | XP only | CSC only | Neither | Neither ARR | No CS row |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for tid, t in v["coverage"]["by_territory"].items():
        if t["accounts"]:
            L.append(f"| {by_id[tid]['name']} | {by_id[tid]['book']} | {t['accounts']} | {money(t['arr'])} | {t['current_both']} | "
                     f"{t['current_xp_only']} | {t['current_csc_only']} | {t['current_neither']} | {money(t['current_neither_arr'])} | {t['no_cs_record']} |")
    t = v["coverage"]["total"]
    L.append(f"| **All countable** | | {t['accounts']} | {money(t['arr'])} | {t['current_both']} | {t['current_xp_only']} | "
             f"{t['current_csc_only']} | {t['current_neither']} | {money(t['current_neither_arr'])} | {t['no_cs_record']} |")
    j = v["join"]
    L += ["", "## CSC join", "",
          f"Matched {j['matched']} of {j['xp_rows']} XP accounts ({j['match_rate_of_xp_rows']:.1%}), {j['matched_by_type']}. "
          f"Unmatched: {j['xp_unmatched']} XP rows, {j['csc_unmatched']} CS rows in scope. "
          f"{j['csc_rows_canada_not_joined']} Canada rows are left out.", "",
          f"ARR disagreements ({j['arr_disagreements']}), CS minus XP:", "", "| Account | State | XP ARR | CS ARR | Delta |", "|---|---|---:|---:|---:|"]
    for x in j["arr_disagreement_rows"]:
        L.append(f"| {x['acct']} | {x['state']} | ${x['xp_arr']:,.0f} | ${x['csc_arr']:,.0f} | {x['arr_delta']:+,.0f} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
