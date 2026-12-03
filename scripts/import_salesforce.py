#!/usr/bin/env python3
"""Read two Salesforce report exports into data/salesforce.json.

    python3 scripts/import_salesforce.py <Account Team-Experience Partners.xlsx> <Acct Roster-For Updating Territories.xlsx>

  XP report      "Account Team-Experience Partners": one row per account with its XP team member,
                 market segment, customer segment, state and Account ID. Grouped by team member with
                 subtotal rows, which are skipped.
  CSC roster     "Acct Roster-For Updating Territories": one row per account with its Customer Success
                 Consultant and CSC territory. No state column; it joins the XP report on Account ID.

Only the accounts in the XP report are kept, and only the fields the model uses. The output holds
account names and ARR, so like tiering/xp_map.json it is never served. Run it when there is a new
export, then scripts/build_all.py. Needs openpyxl (pip install openpyxl); nothing else in the build does.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SALESFORCE  # noqa: E402


def sheet_rows(path: str):
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    return list(ws.iter_rows(values_only=True))


def header(rows, must: str):
    for i, r in enumerate(rows):
        cells = [re.sub(r"\s*[↑↓]\s*$", "", str(c)).strip() if c is not None else "" for c in r]
        if must in cells:
            return i, {c: j for j, c in enumerate(cells) if c}
    raise SystemExit(f"no header row with {must!r}")


def as_of(rows) -> str:
    for r in rows[:6]:
        for c in r:
            m = re.search(r"As of (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", str(c or ""))
            if m:
                return m.group(1)
    return ""


def read_xp(path: str) -> tuple[list[dict], str]:
    rows = sheet_rows(path)
    hi, col = header(rows, "Account ID - 18")
    out, member = [], ""
    for r in rows[hi + 1:]:
        name = r[col["Team Member Name"]]
        if name and name != "Subtotal" and name != "Total":
            member = str(name).strip()
        aid = r[col["Account ID - 18"]]
        if not (aid and str(aid).startswith("001")):
            continue
        out.append({
            "id": str(aid), "acct": str(r[col["Account Name"]] or "").strip(),
            "state": str(r[col["State/Province"]] or "").strip(),
            "market_segment": str(r[col["Market Segment"]] or "").strip(),
            "customer_segment": str(r[col["Customer Segment"]] or "").strip(),
            "xp": member, "arr": float(r[col["Annual Recurring Revenue (A)"]] or 0),
        })
    return out, as_of(rows)


def read_roster(path: str) -> tuple[dict[str, dict], str]:
    rows = sheet_rows(path)
    hi, col = header(rows, "Account ID - 18")
    out = {}
    for r in rows[hi + 1:]:
        aid = r[col["Account ID - 18"]]
        if not (aid and str(aid).startswith("001")):
            continue
        out.setdefault(str(aid), {"csc": str(r[col["Team Member Name"]] or "").strip(),
                                  "csc_territory": str(r[col["CSC Territory Name"]] or "").strip()})
    return out, as_of(rows)


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    xp, xp_as_of = read_xp(sys.argv[1])
    roster, roster_as_of = read_roster(sys.argv[2])
    for a in xp:
        a.update(roster.get(a["id"], {"csc": "", "csc_territory": ""}))
    SALESFORCE.write_text(json.dumps({
        "source": {"xp_report": Path(sys.argv[1]).name, "xp_as_of": xp_as_of,
                   "csc_roster": Path(sys.argv[2]).name, "csc_as_of": roster_as_of},
        "accounts": xp,
    }, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(xp)} XP accounts, {sum(1 for a in xp if a['csc'])} with a CSC on the roster -> {SALESFORCE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
