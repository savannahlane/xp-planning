#!/usr/bin/env python3
"""Write local_pods.html: every Local account with its AE, SE, CSC and XP.

Sources
  index.html                       the XP map (AE or SAM, XP today, XP proposed)
  tiering/local_cs_accounts.csv    the Local CS capacity model (SE, CSC seat, CS manager)

The CSV is extracted from the CS model's HTML file with --cs-doc. Run that once
when a new version of the CS model arrives, then run the script without
arguments after any change to index.html or the CSV.

Accounts are matched on name. When a name differs, an account in the same state
with the same ARR (to the dollar) is treated as the same account. An account
under $50K ARR that is not on the CS roster sits in the open Select seat for its
segment. An account at $50K or more that is not on the roster is shown as not on
the CS roster.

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

# CS leader and book label for each list in the CS model's data block.
CS_BOOKS = {
    "mel": ("Melissa Haak", "ENT East"),
    "moya": ("Jessica Hurst", "ENT East seat"),
    "jes": ("Jessica Hurst", "ENT West"),
    "can": ("Melissa Haak", "Canada"),
    "alx": ("Paola Picado", "SMG East"),
    "pao": ("Alexandra Herrera", "SMG West"),
}
# The CS model shortens two seat names in its header cards.
CS_FULL_NAMES = {"Blaine Pinch": "Blaine Franklin Pinch", "Josef Vargas": "Josef Vargas Alvarado"}

SELECT_SEATS = {
    "Local ENT": ("ENT Select", "Jessica Hurst"),
    "Local SMG": ("SMG Select", "Michelle Middleton"),
}

CSV_FIELDS = ["account", "state", "arr", "se", "csc", "leader", "book", "csc_today", "has_xp", "sam"]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def load_page() -> dict:
    src = INDEX.read_text()
    m = re.search(r"const PAGE = (\{.*?\});\nconst ROWS_ALL", src, re.S)
    if not m:
        sys.exit("Could not find the PAGE literal in index.html")
    return json.loads(m.group(1))


def extract_cs_doc(doc_path: Path) -> None:
    src = doc_path.read_text()
    m = re.search(r"const D=(\{.*?\});\nconst SPEC", src, re.S)
    if not m:
        sys.exit(f"Could not find the data block in {doc_path}")
    data = json.loads(m.group(1))
    out = []
    for key, (leader, book) in CS_BOOKS.items():
        for seat in data[key]:
            csc = CS_FULL_NAMES.get(seat["n"], seat["n"])
            for a in seat["acc"]:
                out.append({
                    "account": a[0], "state": a[3], "arr": a[1], "se": a[2], "csc": csc,
                    "leader": leader, "book": book, "csc_today": a[4],
                    "has_xp": a[5], "sam": a[6],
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


def territory_label(person: str, terr: str) -> tuple[str, str, str]:
    """Return (title, detail, AE or SAM text) for one AE group."""
    main, _, rest = terr.partition(" — ")
    if main.startswith("Local "):
        return main, rest, person
    if re.match(r"^(T\d|SAM )", main):
        return "Local ENT " + main, "", person
    if person.startswith("Local SMG"):
        return person, "", terr
    if "(open)" in person:
        return person, terr, "Open seat"
    if person == "Not on maps provided":
        return "Not on the Local SMG map", terr, "None"
    return main, rest, person


def natural(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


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
    matched: dict[int, tuple[dict, str]] = {}
    for i, r in enumerate(local):
        c = by_name.get(norm(r["acct"]))
        if c is not None and id(c) not in used:
            used.add(id(c))
            matched[i] = (c, "name")
    for i, r in enumerate(local):
        if i in matched:
            continue
        hits = [c for c in by_state_arr.get((r["state"], round(r["arr"])), []) if id(c) not in used]
        if len(hits) == 1:
            used.add(id(hits[0]))
            matched[i] = (hits[0], "arr")

    rows = []
    for i, r in enumerate(local):
        seg = r["segment"]
        title, detail, ae = territory_label(r["person"], r["terr"])
        out = {
            "a": r["acct"], "st": r["state"], "seg": seg, "arr": round(r["arr"]),
            "t": title, "td": detail, "ae": ae,
            "xp": r["cur"], "xn": r["newxp"],
            "xl": (meta.get(r["cur"]) or ["", "", "", ""])[2],
            "xnl": (meta.get(r["newxp"]) or ["", "", "", ""])[2],
        }
        if i in matched:
            c, how = matched[i]
            out.update({
                "se": c["se"], "csc": c["csc"], "ld": c["leader"], "bk": c["book"], "ck": "named",
                "ct": c["csc_today"], "sam": c["sam"] == "1",
            })
            if how == "arr":
                out["alias"] = c["account"]
        elif r["arr"] < STRATEGIC_FLOOR:
            seat, leader = SELECT_SEATS[seg]
            out.update({"se": "", "csc": f"Open seat · {seat}", "ld": leader, "bk": seat, "ck": "select",
                        "ct": "", "sam": False})
        else:
            out.update({"se": "", "csc": "Not on the CS roster", "ld": "", "bk": "", "ck": "none",
                        "ct": "", "sam": False})
        rows.append(out)

    def group_rank(title: str) -> int:
        if title.startswith("Local ENT"):
            return 0
        return 1 if title.startswith("Local SMG") else 2

    rows.sort(key=lambda r: (group_rank(r["t"]), natural(r["t"]), -r["arr"], r["a"]))
    return {"rows": rows, "aliases": [(local[i]["acct"], c["account"]) for i, (c, h) in matched.items() if h == "arr"]}


def report(data: dict) -> None:
    rows = data["rows"]
    kinds = Counter(r["ck"] for r in rows)
    print(f"{len(rows)} Local accounts: {kinds['named']} named CSC, {kinds['select']} open Select seat, "
          f"{kinds['none']} not on the CS roster")
    for repo_name, cs_name in data["aliases"]:
        print(f"  matched on state and ARR: {repo_name!r} = {cs_name!r}")
    for r in rows:
        if r["ck"] == "none":
            print(f"  not on CS roster: {r['seg']:<9} {r['st']} ${r['arr']:>9,}  {r['a']}")


def render(data: dict) -> str:
    payload = json.dumps(data["rows"], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return TEMPLATE.replace("__ROWS__", payload)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Local pods</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Fraunces:opsz,wght@9..144,500&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#f4f3ef;--card:#fff;--ink:#1c1c1c;--muted:#5e5e5e;--faint:#8a8a85;--line:#e3e1da;
  --accent:#1e4e8c;--gap:#8a3b12;--gapbg:#f6e9e1;--chip:#efede7;--xp:#1c1c1c;--xpText:#fff;
  color-scheme:light;box-sizing:border-box;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#141413;--card:#1c1c1b;--ink:#f3f1ea;--muted:#a8a59c;--faint:#7d7a72;--line:#2e2e2b;
  --accent:#9ebff0;--gap:#e0a07a;--gapbg:#33251c;--chip:#262624;--xp:#f3f1ea;--xpText:#141413;color-scheme:dark;}}
*,*::before,*::after{box-sizing:inherit}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.45 Barlow,"Segoe UI",Helvetica,Arial,sans-serif}
button,input{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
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
input[type="search"]{flex:1 1 16rem;max-width:26rem;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 11px}
.check{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:14px;cursor:pointer}
.tools{margin-left:auto;display:flex;align-items:center;gap:8px}
.tools button{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 11px;cursor:pointer;font-size:14px}
.count{margin:12px 2px 0;color:var(--muted);font-size:14px}
details.terr{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:10px 0;overflow:hidden}
details.terr>summary{list-style:none;cursor:pointer;padding:14px 18px}
details.terr>summary::-webkit-details-marker{display:none}
.th{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 14px}
.th h2{margin:0;font-family:Fraunces,Georgia,serif;font-weight:500;font-size:22px;letter-spacing:-.01em}
.th .sub{color:var(--muted);font-size:14px}
.th .num{margin-left:auto;color:var(--muted);font-size:14px;white-space:nowrap}
.th .num::after{content:"  +";color:var(--faint)}
details[open]>summary .th .num::after{content:"  \2212"}
.pod{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:8px 22px;margin-top:10px}
.pod div{min-width:0}
.pod h3{margin:0 0 4px;font-size:11.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.chips{display:flex;flex-wrap:wrap;gap:4px}
.chip{background:var(--chip);border-radius:999px;padding:2px 9px;font-size:13px;white-space:nowrap}
.chip i{font-style:normal;color:var(--faint);margin-left:5px}
.chip.xp{background:var(--xp);color:var(--xpText)}
.chip.xp i{color:inherit;opacity:.7}
.chip.gap{background:var(--gapbg);color:var(--gap)}
.chip.gap i{color:inherit;opacity:.75}
.tw{overflow-x:auto;border-top:1px solid var(--line)}
table{border-collapse:collapse;width:100%;min-width:900px;font-size:14px}
th,td{padding:8px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{font-size:11.5px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--faint);background:var(--bg)}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:0}
td small{display:block;color:var(--faint);font-size:12px}
td.gap{color:var(--gap)}
.tag{display:inline-block;margin-left:6px;padding:0 6px;border-radius:4px;background:var(--ink);color:var(--bg);font-size:10.5px;font-weight:600;letter-spacing:.04em;vertical-align:1px}
.empty{margin:40px 0;color:var(--muted);text-align:center}
@media (max-width:820px){.figures{grid-template-columns:repeat(2,1fr)}h1{font-size:34px}.th .num{margin-left:0}}
@media (max-width:480px){.figure{padding:12px 14px}.figure b{font-size:28px}.figure em{display:none}}
</style>
</head>
<body>
<div class="page">
<h1>Local pods</h1>
<p class="lede" id="lede"></p>
<p class="note">AE or SAM and XP come from the XP map. SE and CSC come from the Local CS capacity model of Nov 13, 2026. The Select seats are open, so accounts under $50K ARR show them as open.</p>
<div class="figures" id="figures"></div>
<div class="bar">
  <div class="seg" id="seg" role="group" aria-label="Segment">
    <button type="button" data-seg="all" aria-pressed="true">All Local</button>
    <button type="button" data-seg="Local ENT" aria-pressed="false">Local ENT</button>
    <button type="button" data-seg="Local SMG" aria-pressed="false">Local SMG</button>
  </div>
  <input type="search" id="q" placeholder="Search account, state, AE, SE, CSC, or XP" aria-label="Search">
  <label class="check"><input type="checkbox" id="gaps"> No named CSC</label>
  <span class="tools"><button type="button" id="toggle">Expand all</button><button type="button" id="csv">Download CSV</button></span>
</div>
<p class="count" id="count"></p>
<div id="list"></div>
</div>
<script>
const ROWS = __ROWS__;
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const money = n => n >= 1e6 ? "$" + (n/1e6).toFixed(2) + "M" : "$" + Math.round(n/1000) + "K";
const plural = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;
const state = {seg:"all", q:"", gaps:false, open:new Set(), all:false};

const kinds = ROWS.reduce((m, r) => (m[r.ck]++, m), {named:0, select:0, none:0});
const noneArr = ROWS.filter(r => r.ck === "none").reduce((a, r) => a + r.arr, 0);
const nEnt = ROWS.filter(r => r.seg === "Local ENT").length;
document.getElementById("lede").textContent =
  `${ROWS.length} Local accounts, each with its AE, SE, CSC, and XP. ${kinds.named} have a named CSC, ${kinds.select} sit in an open Select seat, and ${kinds.none} are not on the CS roster yet. State follows in the same format.`;
const fig = (n, label, em, cls = "") => `<div class="figure ${cls}"><b>${n.toLocaleString()}</b><span>${esc(label)}</span><em>${esc(em)}</em></div>`;
document.getElementById("figures").innerHTML = [
  fig(ROWS.length, "Local accounts", `${nEnt} Local ENT and ${ROWS.length - nEnt} Local SMG.`),
  fig(kinds.named, "With a named CSC", "On the CS roster at $50K ARR or more."),
  fig(kinds.select, "In an open Select seat", "Under $50K ARR. The four Select seats are open.", "gap"),
  fig(kinds.none, "Not on the CS roster", `${money(noneArr)} ARR at $50K or more with no CSC yet.`, "gap")
].join("");

const hay = r => [r.a, r.st, r.ae, r.se, r.csc, r.ld, r.xp, r.xn, r.t, r.td, r.alias].join(" ").toLowerCase();
const HAY = new Map(ROWS.map(r => [r, hay(r)]));
const visible = () => ROWS.filter(r =>
  (state.seg === "all" || r.seg === state.seg) &&
  (!state.gaps || r.ck !== "named") &&
  (!state.q || HAY.get(r).includes(state.q)));

function tally(list, key, lvl) {
  const m = new Map();
  list.forEach(r => {
    const v = r[key]; if (!v) return;
    const e = m.get(v) || {n:0, l:lvl ? r[lvl] : "", ck:r.ck};
    e.n++; m.set(v, e);
  });
  return [...m.entries()].sort((a, b) => b[1].n - a[1].n || a[0].localeCompare(b[0]));
}
const chips = (entries, cls = "", gapOf = null) => entries.length
  ? `<div class="chips">${entries.map(([v, e]) => `<span class="chip ${gapOf && gapOf(e) ? "gap" : cls}">${esc(v)}${e.l ? `<i>${esc(e.l)}</i>` : ""}<i>\u00d7${e.n}</i></span>`).join("")}</div>`
  : `<div class="chips"><span class="chip">None</span></div>`;
const podBlock = (title, body) => `<div><h3>${title}</h3>${body}</div>`;

function section(key, list) {
  const first = list[0];
  const arr = list.reduce((a, r) => a + r.arr, 0);
  const aeSet = [...new Set(list.map(r => r.ae))];
  const open = state.all || state.q || state.gaps || state.open.has(key);
  const sub = [first.td, `AE or SAM: ${aeSet.join(", ")}`].filter(Boolean).join(" · ");
  const pod = [
    podBlock("CSC", chips(tally(list, "csc"), "", e => e.ck !== "named")),
    podBlock("SE", chips(tally(list, "se"))),
    podBlock("XP today", chips(tally(list, "xp", "xl"), "xp")),
    podBlock("XP proposed", chips(tally(list, "xn", "xnl"), "xp"))
  ].join("");
  const body = list.slice().sort((a, b) => b.arr - a.arr).map(r => `<tr>
    <td>${esc(r.a)}${r.sam ? '<span class="tag">SAM</span>' : ""}${r.alias ? `<small>CS roster: ${esc(r.alias)}</small>` : ""}</td>
    <td>${esc(r.st)}</td><td class="r">${money(r.arr)}</td>
    <td>${esc(r.ae)}</td><td>${esc(r.se)}</td>
    <td class="${r.ck === "named" ? "" : "gap"}">${esc(r.csc)}${r.ld && r.ck === "named" ? `<small>${esc(r.ld)} · ${esc(r.bk)}</small>` : ""}${r.ck === "select" ? `<small>${esc(r.ld)}</small>` : ""}</td>
    <td>${esc(r.xp)}${r.xl ? `<small>${esc(r.xl)}</small>` : ""}</td>
    <td>${esc(r.xn)}${r.xnl ? `<small>${esc(r.xnl)}</small>` : ""}</td></tr>`).join("");
  return `<details class="terr" data-key="${esc(key)}"${open ? " open" : ""}><summary>
    <div class="th"><h2>${esc(first.t)}</h2><span class="sub">${esc(sub)}</span><span class="num">${plural(list.length, "account")} · ${money(arr)}</span></div>
    <div class="pod">${pod}</div></summary>
    <div class="tw"><table><thead><tr><th>Account</th><th>State</th><th class="r">ARR</th><th>AE or SAM</th><th>SE</th><th>CSC</th><th>XP today</th><th>XP proposed</th></tr></thead><tbody>${body}</tbody></table></div></details>`;
}

function render() {
  const rows = visible();
  const groups = new Map();
  rows.forEach(r => { (groups.get(r.t) || groups.set(r.t, []).get(r.t)).push(r); });
  document.getElementById("count").textContent = `${plural(rows.length, "account")} in ${groups.size} ${groups.size === 1 ? "territory" : "territories"}`;
  document.getElementById("list").innerHTML = rows.length
    ? [...groups.entries()].map(([k, list]) => section(k, list)).join("")
    : '<p class="empty">No accounts match.</p>';
  document.getElementById("toggle").textContent = state.all ? "Collapse all" : "Expand all";
}

document.getElementById("seg").addEventListener("click", e => {
  const b = e.target.closest("button[data-seg]"); if (!b) return;
  state.seg = b.dataset.seg;
  document.querySelectorAll("#seg button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
  render();
});
document.getElementById("q").addEventListener("input", e => { state.q = e.target.value.trim().toLowerCase(); render(); });
document.getElementById("gaps").addEventListener("change", e => { state.gaps = e.target.checked; render(); });
document.getElementById("toggle").addEventListener("click", () => { state.all = !state.all; if (!state.all) state.open.clear(); render(); });
document.getElementById("list").addEventListener("toggle", e => {
  const d = e.target; if (!d.dataset || !d.dataset.key) return;
  if (d.open) state.open.add(d.dataset.key); else state.open.delete(d.dataset.key);
}, true);
document.getElementById("csv").addEventListener("click", () => {
  const head = ["Account","State","Segment","ARR","Territory","AE or SAM","SE","CSC","CSC status","CS leader","XP today","XP proposed"];
  const status = {named:"Named CSC", select:"Open Select seat", none:"Not on the CS roster"};
  const q = v => '"' + String(v ?? "").replace(/"/g, '""') + '"';
  const lines = [head.map(q).join(",")].concat(visible().map(r =>
    [r.a, r.st, r.seg, r.arr, r.t, r.ae, r.se, r.csc, status[r.ck], r.ld, r.xp, r.xn].map(q).join(",")));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\n")], {type:"text/csv"}));
  a.download = "local_pods.csv"; a.click(); URL.revokeObjectURL(a.href);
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
