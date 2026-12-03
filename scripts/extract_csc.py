#!/usr/bin/env python3
"""Extract the Customer Success capacity model into data/csc_coverage.json.

Reads reference/local_cs_se_alignment.html. Its `const D={...}` literal holds the CSC seats.
Account rows are positional tuples:

    [account_name, ARR, SE_last_name, state, CSC_today, has_XP, is_SAM]

The shape is checked on every row; any row that deviates is listed in the output and
the script exits non-zero. The file does not store the CS manager or the branch as data. They
are read from the page's own markup and script: the `<section class="branch ...">` each column
sits in, the `mgr("Name", "role", D.key ...)` call that fills the column, and the
`<div class="sub">` label above each group of seats.

Run:  python3 scripts/extract_csc.py [path/to/local_cs_se_alignment.html]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CSC_COVERAGE, REFERENCE  # noqa: E402

ROW_KEYS = ("mel", "moya", "jes", "alx", "pao", "can")
SELECT_KEYS = ("entsel", "smgsel")
SEAT_FIELDS = {
    "n": "csc",
    "a": "accounts",
    "r": "arr_m",
    "k": "pct_already_theirs",
    "kn": "n_already_theirs",
    "ses": "ses",
    "sam": "sam_ses",
    "st": "states_line",
    "x": "with_xp",
    "role": "role",
}


def read_d(html: str) -> dict:
    marker = "const D="
    start = html.index(marker) + len(marker)
    d, _end = json.JSONDecoder().raw_decode(html[start:])
    return d


def check_row(a) -> list[str]:
    problems = []
    if not isinstance(a, list) or len(a) != 7:
        return [f"expected a list of 7, got {a!r}"]
    if not isinstance(a[0], str) or not a[0]:
        problems.append("account_name is not a non-empty string")
    if not isinstance(a[1], (int, float)) or isinstance(a[1], bool):
        problems.append("ARR is not a number")
    for i, label in ((2, "SE_last_name"), (3, "state"), (4, "CSC_today")):
        if not isinstance(a[i], str):
            problems.append(f"{label} is not a string")
    for i, label in ((5, "has_XP"), (6, "is_SAM")):
        if a[i] not in (0, 1) or isinstance(a[i], bool):
            problems.append(f"{label} is not 0 or 1")
    return problems


def read_structure(html: str) -> dict:
    """Branch, branch sales leader and column manager for each D key, read from the markup."""
    branch_of_col, branch_sales = {}, {}
    for m in re.finditer(r'<section class="branch (\w+)" aria-label="([^"]+)">(.*?)</section>', html, re.S):
        label, body = m.group(2), m.group(3)
        sales = re.search(r'<div class="bh"><b>[^<]+</b><span>([^<]+)</span>', body)
        branch_sales[label] = re.sub(r"^Sales:\s*", "", sales.group(1).strip()) if sales else ""
        for col in re.findall(r'<div id="(\w+)">', body):
            branch_of_col[col] = label

    overseer = re.search(r'<div class="mich"><div><b>([^<]+)</b><span>([^<]+)</span>', html)

    script = html[html.index("const SPEC") :]
    structure = {}
    chunks = re.split(r'(?=document\.getElementById\(")', script)
    for chunk in chunks:
        head = re.match(r'document\.getElementById\("(\w+)"\)', chunk)
        if not head:
            continue
        col = head.group(1)
        mgr = re.search(r'mgr\("([^"]+)","([^"]+)"', chunk)
        subs = re.findall(r'<div class="sub">([^<]+)</div>`\+D\.(\w+)\.map', chunk)
        keys = re.findall(r"D\.(\w+)\.map", chunk)
        for key in (k for k in keys if k in ROW_KEYS):
            sub = next((s for s, k in subs if k == key), "")
            structure[key] = {
                "column": col,
                "manager": mgr.group(1) if mgr else "",
                "manager_role": mgr.group(2) if mgr else "",
                "sub_label": sub,
                "branch": "Canada" if sub.lower().startswith("canada") else branch_of_col.get(col, ""),
            }
    for key, info in structure.items():
        if info["branch"] in branch_sales:
            info["branch_sales_leader"] = branch_sales[info["branch"]]
    return {
        "keys": structure,
        "branch_sales_leader": branch_sales,
        "smg_overseer": {"name": overseer.group(1), "role": overseer.group(2)} if overseer else None,
    }


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else REFERENCE
    html = path.read_text()
    d = read_d(html)
    structure = read_structure(html)

    deviants, accounts, seats = [], [], []
    for key in ROW_KEYS:
        info = structure["keys"].get(key)
        if info is None:
            raise SystemExit(f"{path.name}: no manager or branch found for D.{key}; the page layout changed")
        for si, seat in enumerate(d[key]):
            seat_id = f"{key}-{si + 1:02d}"
            rec = {"seat_id": seat_id, "key": key, "manager": info["manager"], "branch": info["branch"],
                   "group": info["sub_label"]}
            for src, dst in SEAT_FIELDS.items():
                if src in seat:
                    rec[dst] = seat[src]
            seats.append(rec)
            for ri, a in enumerate(seat["acc"]):
                problems = check_row(a)
                if problems:
                    deviants.append({"key": key, "seat": seat["n"], "row": ri, "values": a, "problems": problems})
                    continue
                accounts.append({
                    "account": a[0], "arr": a[1], "se": a[2], "state": a[3],
                    "csc_today": a[4], "has_xp": a[5], "is_sam": a[6],
                    "csc_seat": seat["n"], "seat_id": seat_id, "manager": info["manager"],
                    "branch": info["branch"], "group": info["sub_label"],
                })

    select = {k: d[k] for k in SELECT_KEYS}
    out = {
        "source": {
            "file": str(path.relative_to(path.parents[1])) if path.is_absolute() else str(path),
            "snapshot": "Nov 13 2026 (as stated in the request; the file itself carries no date)",
            "row_shape": ["account_name", "ARR", "SE_last_name", "state", "CSC_today", "has_XP", "is_SAM"],
        },
        "shape_check": {
            "rows_read": len(accounts) + len(deviants),
            "rows_valid": len(accounts),
            "deviants": deviants,
            "blank_csc_today": sum(1 for a in accounts if not a["csc_today"]),
            "blank_state": sum(1 for a in accounts if not a["state"]),
        },
        "structure": {
            "branch_sales_leader": structure["branch_sales_leader"],
            "smg_overseer": structure["smg_overseer"],
            "columns": {k: {kk: vv for kk, vv in v.items() if kk != "branch_sales_leader"}
                        for k, v in structure["keys"].items()},
        },
        "seats": seats,
        "accounts": accounts,
        "select_seats": {
            "note": "Select seats are aggregates in the file: no account rows, so they cannot be joined. Out of scope for the territory model.",
            **select,
        },
        "averages": d.get("avg"),
        "totals": d.get("tot"),
        "unassigned": d.get("un"),
        "out_of_scope": {
            "canada_accounts": sum(1 for a in accounts if a["branch"] == "Canada"),
            "note": "Canada and Select are kept here and left out of territory rollups.",
        },
    }
    CSC_COVERAGE.parent.mkdir(exist_ok=True)
    CSC_COVERAGE.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(accounts)} of {out['shape_check']['rows_read']} rows valid, {len(seats)} seats -> {CSC_COVERAGE}")
    for dv in deviants:
        print("DEVIANT ROW", dv)
    return 1 if deviants else 0


if __name__ == "__main__":
    raise SystemExit(main())
