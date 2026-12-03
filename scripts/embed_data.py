#!/usr/bin/env python3
"""Refresh the data literals embedded in index.html.

index.html is a static page. It reads its data from one <script> block between
/*DATA-BEGIN*/ and /*DATA-END*/. The first literal, `const PAGE = {...};`, belongs to the
account pipeline (tiering/update_whole_team_map.py rewrites it). This script rewrites
everything after it from the files in data/:

  TERRITORIES   data/territories.json + data/territories_local_mm.json
  CSC_JOINED    data/csc_xp_joined.json
  VALIDATION    data/validation.json
  US_DATA       data/us_states.json
  DASH          lists derived from PAGE: open XP seats, open AE seats, SAM books

Run:  python3 scripts/embed_data.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CSC_JOINED, DATA, HTML, SAM_AE, VALIDATION_JSON, is_open_ae, is_open_xp, load_territories,
)

BEGIN, END = "/*DATA-BEGIN*/", "/*DATA-END*/"


def compact(obj) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def build_blocks(page: dict) -> str:
    rows = page["rows"]
    dash = {
        "open_xp": sorted({r[k] for r in rows for k in ("cur", "newxp") if r[k] and is_open_xp(r[k])}),
        "open_ae": sorted({r["person"] for r in rows if is_open_ae(r["person"])}),
        "sam_ae": sorted({r["person"] for r in rows if SAM_AE.search(r["terr"] or "")}),
    }
    joined = json.loads(CSC_JOINED.read_text())
    return "\n".join([
        f"const TERRITORIES = {compact(load_territories())};",
        f"const CSC_JOINED = {compact({'stats': joined['stats'], 'matches': joined['matches']})};",
        f"const VALIDATION = {compact(json.loads(VALIDATION_JSON.read_text()))};",
        f"const US_DATA = {compact(json.loads((DATA / 'us_states.json').read_text()))};",
        f"const DASH = {compact(dash)};",
    ])


def main() -> int:
    source = HTML.read_text()
    if BEGIN not in source or END not in source:
        raise SystemExit(f"index.html has no {BEGIN} ... {END} block")
    start = source.index("const PAGE = ")
    page, page_end = json.JSONDecoder().raw_decode(source, start + len("const PAGE = "))
    tail = source.index(END)
    new = source[:page_end] + ";\n" + build_blocks(page) + "\n" + source[tail:]
    HTML.write_text(new)
    print(f"embedded {len(new) - len(source):+,d} bytes into index.html ({len(new):,d} total)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
