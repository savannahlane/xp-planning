#!/usr/bin/env python3
"""Write local_pods.html: every SE book in the Local CS model with its XPs and CSCs.

A sales pod is one sales territory: an SE book from the Local CS capacity model.
Each shows the XP or XPs and the CSC or CSCs who work its accounts, and opens to
the accounts. Territories with no XP accounts are listed too.

Sources
  tiering/local_cs_accounts.csv    the Local CS capacity model (SE book, CSC seat, CS leader)
  index.html                       the XP map (AE or SAM, XP today, XP proposed, AE territory label)

The CSV is extracted from the CS model's HTML file with --cs-doc. Run that once
when a new version of the CS model arrives, then run the script without
arguments after any change to index.html or the CSV.

How accounts line up
  - An XP-map account matches a CS roster account on name. When a name differs,
    the same state and the same ARR (to the dollar) is treated as a match.
  - An XP-map account that is not on the roster joins the territory of its AE
    when the AE's last name is an SE book. Otherwise it sits in a territory named
    for its AE group.
  - An account under $50K ARR that is not on the roster shows the open Select seat
    for its segment. At $50K or more it shows as not on the CS roster.

Run:  python3 tiering/build_local_pods.py [--cs-doc path/to/local_cs_se_alignment.html]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
CS_CSV = ROOT / "tiering" / "local_cs_accounts.csv"
OUT = ROOT / "local_pods.html"

STRATEGIC_FLOOR = 50_000

# CS leader and book label for each list in the CS model's data block, and the
# segment each book belongs to.
CS_BOOKS = {
    "mel": ("Melissa Haak", "ENT East", "ENT"),
    "moya": ("Jessica Hurst", "ENT East seat", "ENT"),
    "jes": ("Jessica Hurst", "ENT West", "ENT"),
    "can": ("Melissa Haak", "Canada", "Canada"),
    "alx": ("Paola Picado", "SMG East", "SMG"),
    "pao": ("Alexandra Herrera", "SMG West", "SMG"),
}
# The CS model shortens two seat names in its header cards.
CS_FULL_NAMES = {"Blaine Pinch": "Blaine Franklin Pinch", "Josef Vargas": "Josef Vargas Alvarado"}

# Sales leaders as the CS model's header cards name them.
SALES_LEADERS = {"ENT": "Scott Neufeld", "SMG": "Andrew Burns, Michelle Stephens"}

SELECT_SEATS = {
    "ENT": ("ENT Select", "Jessica Hurst"),
    "SMG": ("SMG Select", "Michelle Middleton"),
}

# Last names the XP map spells differently from the CS model.
SE_ALIASES = {"steelmann": "steelman", "herrschel": "henschel"}

SEG_OF_XP_MAP = {"Local ENT": "ENT", "Local SMG": "SMG"}

CSV_FIELDS = ["account", "state", "arr", "se", "csc", "leader", "book", "csc_today", "has_xp", "sam", "segment"]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def load_page() -> dict:
    src = INDEX.read_text()
    i = src.find("const PAGE = ")
    if i < 0:
        sys.exit("Could not find the PAGE literal in index.html")
    page, _ = json.JSONDecoder().raw_decode(src, i + len("const PAGE = "))
    return page


def extract_cs_doc(doc_path: Path) -> None:
    src = doc_path.read_text()
    m = re.search(r"const D=(\{.*?\});\nconst SPEC", src, re.S)
    if not m:
        sys.exit(f"Could not find the data block in {doc_path}")
    data = json.loads(m.group(1))
    out = []
    for key, (leader, book, segment) in CS_BOOKS.items():
        for seat in data[key]:
            csc = CS_FULL_NAMES.get(seat["n"], seat["n"])
            for a in seat["acc"]:
                out.append({
                    "account": a[0], "state": a[3], "arr": a[1], "se": a[2], "csc": csc,
                    "leader": leader, "book": book, "csc_today": a[4],
                    "has_xp": a[5], "sam": a[6], "segment": segment,
                })
    with CS_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        w.writerows(out)
    print(f"Wrote {len(out)} CS rows to {CS_CSV.relative_to(ROOT)}")


def load_cs() -> list[dict]:
    with CS_CSV.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["arr"] = float(r["arr"])
    return rows


def territory_label(person: str, terr: str) -> str:
    """The AE territory an XP-map account sits in, as one readable name."""
    main, _, _ = terr.partition(" — ")
    if main.startswith("Local "):
        return main
    if re.match(r"^(T\d|SAM )", main):
        return "Local ENT " + main
    if person.startswith("Local SMG"):
        return person
    if "(open)" in person:
        return person
    if person == "Not on maps provided":
        return "Not on the Local SMG map"
    return main


def majority(values):
    c = Counter(v for v in values if v)
    return c.most_common(1)[0][0] if c else ""


def build() -> dict:
    page = load_page()
    meta = page["meta"]
    local = [r for r in page["rows"] if r["side"] == "Local" and not r.get("alloc")]
    cs = load_cs()

    by_name = {norm(c["account"]): c for c in cs}
    by_state_arr = defaultdict(list)
    for c in cs:
        by_state_arr[(c["state"], round(c["arr"]))].append(c)

    used: set[int] = set()
    xp_of: dict[int, dict] = {}
    for r in local:
        c = by_name.get(norm(r["acct"]))
        if c is not None and id(c) not in used:
            used.add(id(c))
            xp_of[id(c)] = r
    unmatched = [r for r in local if not any(xp_of.get(id(c)) is r for c in cs)]
    still = []
    for r in unmatched:
        hits = [c for c in by_state_arr.get((r["state"], round(r["arr"])), []) if id(c) not in used]
        if len(hits) == 1:
            used.add(id(hits[0]))
            xp_of[id(hits[0])] = r
            hits[0]["_alias"] = r["acct"]
        else:
            still.append(r)

    se_names = {norm(c["se"]): c["se"] for c in cs if c["se"]}
    last_of_person = {}
    for p in sorted({r["person"] for r in page["rows"]}):
        toks = norm(p).split()
        if toks:
            last_of_person.setdefault(SE_ALIASES.get(toks[-1], toks[-1]), p)

    def ae_for_se(se: str) -> str:
        return last_of_person.get(norm(se), "")

    def se_for_person(person: str) -> str:
        toks = norm(person).split()
        if not toks:
            return ""
        return se_names.get(SE_ALIASES.get(toks[-1], toks[-1]), "")

    rows = []
    for c in cs:
        r = xp_of.get(id(c))
        rows.append({
            "k": "se:" + (c["se"] or "none"), "se": c["se"], "seg": c["segment"],
            "a": c["account"], "st": c["state"], "arr": round(c["arr"]),
            "csc": c["csc"], "ld": c["leader"], "bk": c["book"], "ck": "named", "sam": c["sam"] == "1",
            "xp": r["cur"] if r else "", "xn": r["newxp"] if r else "",
            "lab": territory_label(r["person"], r["terr"]) if r else "",
            "alias": c.get("_alias", ""),
        })
    for r in still:
        seg = SEG_OF_XP_MAP[r["segment"]]
        se = se_for_person(r["person"])
        lab = territory_label(r["person"], r["terr"])
        if r["arr"] < STRATEGIC_FLOOR:
            seat, leader = SELECT_SEATS[seg]
            csc, ld, bk, ck = f"Open seat · {seat}", leader, seat, "select"
        else:
            csc, ld, bk, ck = "Not on the CS roster", "", "", "none"
        rows.append({
            "k": ("se:" + se) if se else ("grp:" + lab), "se": se, "seg": seg,
            "a": r["acct"], "st": r["state"], "arr": round(r["arr"]),
            "csc": csc, "ld": ld, "bk": bk, "ck": ck, "sam": False,
            "xp": r["cur"], "xn": r["newxp"], "lab": lab, "alias": "",
        })

    terrs: dict[str, dict] = {}
    for k in {r["k"] for r in rows}:
        mine = [r for r in rows if r["k"] == k]
        se = mine[0]["se"]
        named = [r for r in mine if r["ck"] == "named"]
        seg = majority(r["seg"] for r in named) or majority(r["seg"] for r in mine)
        ae = ae_for_se(se) if se else ""
        if ae and "(open)" in ae:
            ae = ""
        terrs[k] = {
            "k": k, "n": se if se else ("No SE named" if k == "se:none" else k[4:]), "lab": majority(r["lab"] for r in mine) if se else "",
            "ae": ae, "seg": seg,
            "team": majority(f"{r['ld']} · {r['bk']}" for r in named),
            "sam": any(r["sam"] for r in named),
        }

    team_order = {"ENT East": 0, "ENT East seat": 1, "ENT West": 2, "SMG East": 3, "SMG West": 4, "Canada": 5}
    seg_order = {"ENT": 0, "SMG": 1, "Canada": 2}
    counts = Counter(r["k"] for r in rows)

    def tkey(t):
        book = t["team"].split(" · ")[-1] if t["team"] else ""
        return (seg_order[t["seg"]], team_order.get(book, 9), -counts[t["k"]], t["n"])

    terr_list = sorted(terrs.values(), key=tkey)
    order = {t["k"]: i for i, t in enumerate(terr_list)}
    rows.sort(key=lambda r: (order[r["k"]], -r["arr"], r["a"]))
    xpl = {n: m[2] for n, m in meta.items()}
    aliases = [(c["_alias"], c["account"]) for c in cs if c.get("_alias")]
    return {"rows": rows, "terrs": terr_list, "xpl": xpl, "aliases": aliases}


def report(data: dict) -> None:
    rows, terrs = data["rows"], data["terrs"]
    kinds = Counter(r["ck"] for r in rows)
    with_xp = {r["k"] for r in rows if r["xp"]}
    segs = Counter(t["seg"] for t in terrs)
    print(f"{len(rows)} accounts in {len(terrs)} sales territories ({dict(segs)}); "
          f"{len(with_xp)} have XP accounts")
    print(f"  {kinds['named']} named CSC, {kinds['select']} open Select seat, {kinds['none']} not on the CS roster")
    for repo_name, cs_name in data["aliases"]:
        print(f"  matched on state and ARR: {repo_name!r} = {cs_name!r}")
    for t in terrs:
        if t["k"].startswith("grp:"):
            n = sum(1 for r in rows if r["k"] == t["k"])
            print(f"  XP-map group with no SE book: {t['n']!r} ({n} accounts)")
    for r in rows:
        if r["ck"] == "none":
            print(f"  not on CS roster: {r['seg']:<6} {r['st']} ${r['arr']:>9,}  {r['a']}")


def render(data: dict) -> str:
    def dump(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    return (TEMPLATE.replace("__ROWS__", dump(data["rows"]))
            .replace("__TERRS__", dump(data["terrs"]))
            .replace("__XPL__", dump(data["xpl"]))
            .replace("__SALES__", dump(SALES_LEADERS)))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Sales pods today</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Fraunces:opsz,wght@9..144,500&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#f4f3ef;--card:#fff;--ink:#1c1c1c;--muted:#5e5e5e;--faint:#8a8a85;--line:#e3e1da;
  --ent:#1e4e8c;--smg:#2c7a5f;--can:#7a4a8c;--gap:#8a3b12;--gapbg:#f6e9e1;--chip:#efede7;
  color-scheme:light;box-sizing:border-box;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#141413;--card:#1c1c1b;--ink:#f3f1ea;--muted:#a8a59c;--faint:#7d7a72;--line:#2e2e2b;
  --ent:#9ebff0;--smg:#7fd0b0;--can:#cfa6e0;--gap:#e0a07a;--gapbg:#33251c;--chip:#262624;color-scheme:dark;}}
*,*::before,*::after{box-sizing:inherit}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.45 Barlow,"Segoe UI",Helvetica,Arial,sans-serif}
button,input{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--ent);outline-offset:2px}
.page{max-width:1240px;margin:0 auto;padding:0 24px 72px}
h1{font-family:Fraunces,Georgia,serif;font-weight:500;font-size:42px;letter-spacing:-.03em;line-height:1.1;margin:26px 0 0}
.lede{margin:8px 0 0;color:var(--muted);max-width:46rem;font-size:16px;line-height:1.5}
.note{margin:6px 0 0;color:var(--faint);max-width:46rem;font-size:13.5px}
.figures{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:22px 0 4px}
.figure{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.figure b{display:block;font-size:34px;line-height:1.05;font-weight:600;letter-spacing:-.02em}
.figure span{display:block;margin-top:4px;font-size:14px}
.figure em{display:block;margin-top:4px;font-style:normal;font-size:12.5px;color:var(--muted)}
.figure.gap b{color:var(--gap)}
.bar{position:sticky;top:0;z-index:20;display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin:14px -24px 8px;padding:12px 24px;background:var(--bg);border-bottom:1px solid var(--line)}
.seg{display:flex;gap:4px}
.seg button{border:0;background:transparent;border-radius:999px;padding:7px 14px;cursor:pointer;color:var(--muted);font-size:14.5px}
.seg button[aria-pressed="true"]{background:var(--ink);color:var(--bg);font-weight:600}
input[type="search"]{flex:1 1 14rem;max-width:22rem;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 11px}
.check{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:14px;cursor:pointer;white-space:nowrap}
.tools{margin-left:auto;display:flex;align-items:center;gap:8px}
.tools button{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 11px;cursor:pointer;font-size:14px}
.count{margin:12px 2px 0;color:var(--muted);font-size:14px}
.sec{margin-top:26px}
.sec>header{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 14px;padding:8px 14px;border-radius:8px;background:var(--chip)}
.sec h2{margin:0;font-family:Fraunces,Georgia,serif;font-weight:500;font-size:24px;letter-spacing:-.01em}
.sec header span{color:var(--muted);font-size:14px}
.sec header .lead{margin-left:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(21rem,1fr));gap:12px;margin-top:12px}
.pod{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--ent);border-radius:8px;padding:12px 14px;min-width:0}
.pod.smg{border-top-color:var(--smg)}
.pod.canada{border-top-color:var(--can)}
.phead{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.phead h3{margin:0;font-size:18px;font-weight:600}
.role{font-size:11px;font-weight:600;letter-spacing:.06em;color:var(--ent)}
.smg .role{color:var(--smg)}.canada .role{color:var(--can)}
.sub{color:var(--muted);font-size:13px;margin-top:1px}
.pnum{color:var(--muted);font-size:13px;margin-top:1px}
.lbl{margin:10px 0 4px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.chips{display:flex;flex-wrap:wrap;gap:4px}
.chip{background:var(--chip);border-radius:999px;padding:1px 9px;font-size:13px;white-space:nowrap}
.chip i{font-style:normal;color:var(--faint);margin-left:5px}
.chip.dark{background:var(--ink);color:var(--bg)}
.chip.dark i{color:inherit;opacity:.7}
.chip.gap{background:var(--gapbg);color:var(--gap)}
.chip.gap i{color:inherit;opacity:.75}
.chip.none{background:transparent;border:1px dashed var(--line);color:var(--faint)}
.st{margin-top:8px;color:var(--faint);font-size:12.5px}
details.acc{margin-top:10px;border-top:1px solid var(--line)}
details.acc>summary{cursor:pointer;padding:8px 0 2px;color:var(--ent);font-size:13px;list-style:none}
.smg details.acc>summary{color:var(--smg)}.canada details.acc>summary{color:var(--can)}
details.acc>summary::-webkit-details-marker{display:none}
.tw{overflow-x:auto;margin:6px -14px -12px;border-top:1px solid var(--line)}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{padding:6px 10px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{font-size:11px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--faint);background:var(--bg)}
th:first-child,td:first-child{padding-left:14px}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:0}
td small{display:block;color:var(--faint);font-size:11.5px}
td.gap{color:var(--gap)}
.tag{display:inline-block;margin-left:6px;padding:0 6px;border-radius:4px;background:var(--ink);color:var(--bg);font-size:10px;font-weight:600;letter-spacing:.04em;vertical-align:1px}
.empty{margin:40px 0;color:var(--muted);text-align:center}
@media (max-width:820px){.figures{grid-template-columns:repeat(2,1fr)}h1{font-size:34px}.sec header .lead{margin-left:0}}
@media (max-width:480px){.figure{padding:12px 14px}.figure b{font-size:28px}.figure em{display:none}.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="page">
<h1>Sales pods today</h1>
<p class="lede" id="lede"></p>
<p class="note">A pod is one SE book from the Local CS capacity model, the sales territories as the CS team has them today. The 2027 plan has 19 State, 13 Local ENT and 33 SMG territories, but their shape is not set, so this page does not map to them. The ENT books mix State and Local ENT. CSC and SE come from the CS model. XP today and XP proposed come from the XP map, so a territory shows an XP only for accounts on the XP map. The Select seats are open, so accounts under $50K ARR show them as open.</p>
<div class="figures" id="figures"></div>
<div class="bar">
  <div class="seg" id="seg" role="group" aria-label="Segment">
    <button type="button" data-seg="all" aria-pressed="true">All books</button>
    <button type="button" data-seg="ENT" aria-pressed="false">ENT</button>
    <button type="button" data-seg="SMG" aria-pressed="false">SMG</button>
    <button type="button" data-seg="Canada" aria-pressed="false">Canada</button>
  </div>
  <input type="search" id="q" placeholder="Search SE, account, AE, CSC, or XP" aria-label="Search">
  <label class="check"><input type="checkbox" id="noxp"> No XP accounts</label>
  <label class="check"><input type="checkbox" id="gaps"> No named CSC</label>
  <span class="tools"><button type="button" id="toggle">Show all accounts</button><button type="button" id="csv">Download CSV</button></span>
</div>
<p class="count" id="count"></p>
<div id="list"></div>
</div>
<script>
const ROWS = __ROWS__;
const TERRS = __TERRS__;
const XPL = __XPL__;
const SALES = __SALES__;
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const money = n => n >= 1e6 ? "$" + (n/1e6).toFixed(2) + "M" : "$" + Math.round(n/1000) + "K";
const plural = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;
const state = {seg:"all", q:"", gaps:false, noxp:false, all:false, open:new Set()};
const isGap = v => v.startsWith("Open seat") || v === "Not on the CS roster";
const tally = (list, f) => {
  const m = new Map();
  list.forEach(r => { const v = f(r); if (v) m.set(v, (m.get(v) || 0) + 1); });
  return [...m.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
};
const byTerr = rows => {
  const m = new Map();
  rows.forEach(r => (m.get(r.k) || m.set(r.k, []).get(r.k)).push(r));
  return m;
};

const all = byTerr(ROWS);
const stats = TERRS.map(t => {
  const list = all.get(t.k);
  return {t, xps: tally(list, r => r.xp).length, cscs: tally(list.filter(r => r.ck === "named"), r => r.csc).length,
          xpAcc: list.filter(r => r.xp).length};
});
const withXp = stats.filter(s => s.xps > 0);
const avgXp = (withXp.reduce((a, s) => a + s.xps, 0) / withXp.length).toFixed(1);
const withCsc = stats.filter(s => s.cscs > 0);
const avgCsc = (withCsc.reduce((a, s) => a + s.cscs, 0) / withCsc.length).toFixed(1);
const manyXp = withXp.filter(s => s.xps >= 3);
const manyCsc = stats.filter(s => s.cscs >= 2);
const segCount = s => TERRS.filter(t => t.seg === s).length;

document.getElementById("lede").textContent =
  `The CS model has ${TERRS.length} SE books. ${withXp.length} have accounts on the XP map, with ${avgXp} XPs each on average. Books have ${avgCsc} CSCs on average. ${manyXp.length} books have 3 or more XPs.`;
const fig = (n, label, em, cls = "") => `<div class="figure ${cls}"><b>${esc(n)}</b><span>${esc(label)}</span><em>${esc(em)}</em></div>`;
document.getElementById("figures").innerHTML = [
  fig(TERRS.length, "SE books", `${segCount("ENT")} ENT, ${segCount("SMG")} SMG, ${segCount("Canada")} Canada.`),
  fig(withXp.length, "With accounts on the XP map", `${TERRS.length - withXp.length} have none, so no XP is named.`, "gap"),
  fig(manyXp.length, "Books with 3 or more XPs", manyXp.slice().sort((a, b) => b.xps - a.xps).slice(0, 5).map(s => `${s.t.n} ${s.xps}`).join(", "), "gap"),
  fig(manyCsc.length, "Books with 2 or more CSCs", manyCsc.map(s => `${s.t.n} ${s.cscs}`).join(", ") || "None")
].join("");

const HAY = new Map(ROWS.map(r => [r, [r.a, r.st, r.csc, r.ld, r.xp, r.xn, r.se, r.lab, r.alias].join(" ").toLowerCase()]));
const THAY = new Map(TERRS.map(t => [t.k, [t.n, t.ae, t.lab, t.team].join(" ").toLowerCase()]));
const xpTerr = new Set(withXp.map(s => s.t.k));
const visible = () => ROWS.filter(r =>
  (state.seg === "all" || TERRS_BY_K.get(r.k).seg === state.seg) &&
  (!state.gaps || r.ck !== "named") &&
  (!state.noxp || !xpTerr.has(r.k)) &&
  (!state.q || HAY.get(r).includes(state.q) || THAY.get(r.k).includes(state.q)));
const TERRS_BY_K = new Map(TERRS.map(t => [t.k, t]));

const xpChip = ([v, n]) => `<span class="chip dark">${esc(v)}${XPL[v] ? `<i>${esc(XPL[v])}</i>` : ""}<i>\u00d7${n}</i></span>`;
const chipsOf = (entries, render) => entries.length
  ? `<div class="chips">${entries.map(render).join("")}</div>`
  : '<div class="chips"><span class="chip none">No XP accounts</span></div>';

function card(t, list) {
  const arr = list.reduce((a, r) => a + r.arr, 0);
  const nXp = list.filter(r => r.xp).length;
  const named = tally(list.filter(r => r.ck === "named"), r => r.csc);
  const lead = (named[0] || [null])[0];
  const cscs = tally(list, r => r.csc).sort((a, b) => (b[0] === lead) - (a[0] === lead) || isGap(a[0]) - isGap(b[0]));
  const states = tally(list, r => r.st).slice(0, 8).map(([s, n]) => `${s} ${n}`).join(", ");
  const showAcc = state.all || state.q || state.gaps || state.open.has(t.k);
  const sub = [t.lab, t.ae ? `AE ${t.ae}` : "", t.sam ? "SAM" : "", t.team].filter(Boolean).join(" · ");
  const body = list.map(r => `<tr>
    <td>${esc(r.a)}${r.sam ? '<span class="tag">SAM</span>' : ""}<small>${esc(r.st)}${r.alias ? " · CS roster: " + esc(r.alias) : ""}</small></td>
    <td class="r">${money(r.arr)}</td>
    <td class="${r.ck === "named" ? "" : "gap"}">${esc(r.csc)}${r.ck === "named" ? `<small>${esc(r.ld)} · ${esc(r.bk)}</small>` : ""}${r.ck === "select" ? `<small>${esc(r.ld)}</small>` : ""}</td>
    <td>${r.xp ? esc(r.xp) : "\u2014"}${r.xp && r.xn !== r.xp ? `<small>Proposed: ${esc(r.xn)}</small>` : ""}</td></tr>`).join("");
  const cls = t.seg.toLowerCase();
  return `<article class="pod ${cls}">
    <div class="phead"><h3>${esc(t.n)}</h3><span class="role">${esc(t.seg)}</span></div>
    ${sub ? `<div class="sub">${esc(sub)}</div>` : ""}
    <div class="pnum">${plural(list.length, "account")} · ${money(arr)}${nXp ? ` · ${nXp} on the XP map` : ""}</div>
    <div class="lbl">XP today</div>${chipsOf(tally(list, r => r.xp), xpChip)}
    <div class="lbl">XP proposed</div>${chipsOf(tally(list, r => r.xp ? r.xn : ""), xpChip)}
    <div class="lbl">CSC</div>${chipsOf(cscs, ([v, n]) => `<span class="chip ${isGap(v) ? "gap" : v === lead ? "dark" : ""}">${esc(v)}<i>\u00d7${n}</i></span>`)}
    <div class="st">${esc(states)}</div>
    <details class="acc" data-key="${esc(t.k)}"${showAcc ? " open" : ""}><summary>Show ${plural(list.length, "account")}</summary>
      <div class="tw"><table><thead><tr><th>Account</th><th class="r">ARR</th><th>CSC</th><th>XP today</th></tr></thead><tbody>${body}</tbody></table></div></details>
  </article>`;
}

function render() {
  const rows = visible();
  const terrMap = byTerr(rows);
  const segs = ["ENT", "SMG", "Canada"];
  document.getElementById("count").textContent = `${plural(terrMap.size, "book")} \u00b7 ${plural(rows.length, "account")}`;
  const html = segs.map(seg => {
    const ts = TERRS.filter(t => t.seg === seg && terrMap.has(t.k));
    if (!ts.length) return "";
    const n = ts.reduce((a, t) => a + terrMap.get(t.k).length, 0);
    const lead = SALES[seg] ? `<span class="lead">Sales: ${esc(SALES[seg])}</span>` : "";
    return `<section class="sec"><header><h2>${seg === "SMG" ? "SMG books" : seg === "ENT" ? "ENT books" : "Canada books"}</h2><span>${plural(ts.length, "book")} \u00b7 ${plural(n, "account")}</span>${lead}</header>
      <div class="grid">${ts.map(t => card(t, terrMap.get(t.k))).join("")}</div></section>`;
  }).join("");
  document.getElementById("list").innerHTML = rows.length ? html : '<p class="empty">No accounts match.</p>';
  document.getElementById("toggle").textContent = state.all ? "Hide all accounts" : "Show all accounts";
}

document.getElementById("seg").addEventListener("click", e => {
  const b = e.target.closest("button[data-seg]"); if (!b) return;
  state.seg = b.dataset.seg;
  document.querySelectorAll("#seg button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
  render();
});
document.getElementById("q").addEventListener("input", e => { state.q = e.target.value.trim().toLowerCase(); render(); });
document.getElementById("gaps").addEventListener("change", e => { state.gaps = e.target.checked; render(); });
document.getElementById("noxp").addEventListener("change", e => { state.noxp = e.target.checked; render(); });
document.getElementById("toggle").addEventListener("click", () => { state.all = !state.all; if (!state.all) state.open.clear(); render(); });
document.getElementById("list").addEventListener("toggle", e => {
  const d = e.target; if (!d.dataset || !d.dataset.key) return;
  if (d.open) state.open.add(d.dataset.key); else state.open.delete(d.dataset.key);
}, true);
document.getElementById("csv").addEventListener("click", () => {
  const head = ["Segment","SE book","AE territory","AE","Account","State","ARR","CSC","CSC status","CS leader","XP today","XP proposed"];
  const status = {named:"Named CSC", select:"Open Select seat", none:"Not on the CS roster"};
  const q = v => '"' + String(v ?? "").replace(/"/g, '""') + '"';
  const lines = [head.map(q).join(",")].concat(visible().map(r => {
    const t = TERRS_BY_K.get(r.k);
    return [t.seg, t.n, t.lab, t.ae, r.a, r.st, r.arr, r.csc, status[r.ck], r.ld, r.xp, r.xp ? r.xn : ""].map(q).join(",");
  }));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\n")], {type:"text/csv"}));
  a.download = "sales_pods_today.csv"; a.click(); URL.revokeObjectURL(a.href);
});
render();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cs-doc", type=Path, help="Local CS capacity model HTML to extract into the CSV")
    args = ap.parse_args()
    if args.cs_doc:
        extract_cs_doc(args.cs_doc)
    data = build()
    report(data)
    OUT.write_text(render(data))
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
