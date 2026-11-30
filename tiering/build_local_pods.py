#!/usr/bin/env python3
"""Write local_pods.html: the Local pods, with the XP, CSCs, AEs and SEs on each.

A pod is a pod seat from the XP map: one XP seat on a segment (ENT or MM) in a
named territory. Every Local account sits in exactly one pod.

Sources
  index.html                       the XP map (pod seat, pod XP, AE or SAM, AE territory)
  tiering/local_cs_accounts.csv    the Local CS capacity model (SE, CSC seat, CS leader)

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


def territory_label(person: str, terr: str) -> str:
    """The AE territory an account sits in, as one readable name."""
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

    terr_order = {t: i for i, t in enumerate(page["territories"])}
    pod_order = {p: i for i, p in enumerate(page["podOrder"])}

    rows = []
    for i, r in enumerate(local):
        seg = r["segment"]
        pod = r["podseat"]
        xp_meta = meta.get(r["podxp"]) or ["", "", "", ""]
        out = {
            "a": r["acct"], "st": r["state"], "seg": seg, "arr": round(r["arr"]),
            "t": territory_label(r["person"], r["terr"]), "ae": r["person"],
            "pt": r["podterr"], "p": pod, "pl": page["podLabel"][pod], "pr": page["podRole"][pod],
            "px": r["podxp"], "pxl": xp_meta[2], "pxz": xp_meta[1],
            "po": [terr_order[r["podterr"]], pod_order[pod]],
        }
        if i in matched:
            c, how = matched[i]
            out.update({
                "se": c["se"], "csc": c["csc"], "ld": c["leader"], "bk": c["book"], "ck": "named",
                "sam": c["sam"] == "1",
            })
            if how == "arr":
                out["alias"] = c["account"]
        elif r["arr"] < STRATEGIC_FLOOR:
            seat, leader = SELECT_SEATS[seg]
            out.update({"se": "", "csc": f"Open seat · {seat}", "ld": leader, "bk": seat, "ck": "select",
                        "sam": False})
        else:
            out.update({"se": "", "csc": "Not on the CS roster", "ld": "", "bk": "", "ck": "none",
                        "sam": False})
        rows.append(out)

    rows.sort(key=lambda r: (r["po"], -r["arr"], r["a"]))
    aliases = [(local[i]["acct"], c["account"]) for i, (c, h) in matched.items() if h == "arr"]
    return {"rows": rows, "aliases": aliases}


def report(data: dict) -> None:
    rows = data["rows"]
    kinds = Counter(r["ck"] for r in rows)
    pods = {r["p"] for r in rows}
    print(f"{len(rows)} Local accounts in {len(pods)} pods: {kinds['named']} named CSC, "
          f"{kinds['select']} open Select seat, {kinds['none']} not on the CS roster")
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
  --ent:#1e4e8c;--mm:#2c7a5f;--gap:#8a3b12;--gapbg:#f6e9e1;--chip:#efede7;
  color-scheme:light;box-sizing:border-box;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#141413;--card:#1c1c1b;--ink:#f3f1ea;--muted:#a8a59c;--faint:#7d7a72;--line:#2e2e2b;
  --ent:#9ebff0;--mm:#7fd0b0;--gap:#e0a07a;--gapbg:#33251c;--chip:#262624;color-scheme:dark;}}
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
input[type="search"]{flex:1 1 16rem;max-width:26rem;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 11px}
.check{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:14px;cursor:pointer}
.tools{margin-left:auto;display:flex;align-items:center;gap:8px}
.tools button{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 11px;cursor:pointer;font-size:14px}
.count{margin:12px 2px 0;color:var(--muted);font-size:14px}
.terr{margin-top:26px}
.terr>header{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 14px;padding:8px 14px;border-radius:8px;background:var(--chip)}
.terr h2{margin:0;font-family:Fraunces,Georgia,serif;font-weight:500;font-size:24px;letter-spacing:-.01em}
.terr header span{color:var(--muted);font-size:14px}
.terr header .xps{margin-left:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(21rem,1fr));gap:12px;margin-top:12px}
.pod{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--ent);border-radius:8px;padding:12px 14px;min-width:0}
.pod.mm{border-top-color:var(--mm)}
.pod.open{border-top-color:var(--gap)}
.phead{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.phead h3{margin:0;font-size:17px;font-weight:600}
.role{font-size:11px;font-weight:600;letter-spacing:.06em;color:var(--ent)}
.mm .role{color:var(--mm)}
.pnum{color:var(--muted);font-size:13px;margin-top:1px}
.xp{display:flex;align-items:center;gap:8px;margin:10px 0 2px;padding:7px 10px;border-radius:8px;background:var(--ink);color:var(--bg)}
.xp b{font-weight:600}
.xp small{opacity:.7;font-size:12px}
.xp.open{background:var(--gapbg);color:var(--gap)}
.lbl{margin:10px 0 4px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.chips{display:flex;flex-wrap:wrap;gap:4px}
.chip{background:var(--chip);border-radius:999px;padding:1px 9px;font-size:13px;white-space:nowrap}
.chip i{font-style:normal;color:var(--faint);margin-left:5px}
.chip.lead{background:var(--ink);color:var(--bg);font-weight:600}
.chip.lead i{color:inherit;opacity:.7}
.chip.gap{background:var(--gapbg);color:var(--gap)}
.chip.gap i{color:inherit;opacity:.75}
.st{margin-top:8px;color:var(--faint);font-size:12.5px}
details.acc{margin-top:10px;border-top:1px solid var(--line)}
details.acc>summary{cursor:pointer;padding:8px 0 2px;color:var(--ent);font-size:13px;list-style:none}
.mm details.acc>summary{color:var(--mm)}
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
@media (max-width:820px){.figures{grid-template-columns:repeat(2,1fr)}h1{font-size:34px}.terr header .xps{margin-left:0}}
@media (max-width:480px){.figure{padding:12px 14px}.figure b{font-size:28px}.figure em{display:none}.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="page">
<h1>Local pods</h1>
<p class="lede" id="lede"></p>
<p class="note">A pod is one XP seat on ENT or MM in a named territory, from the XP map's pod model. Each account sits in one pod. SE and CSC come from the Local CS capacity model of Nov 13, 2026. The Select seats are open, so accounts under $50K ARR show them as open.</p>
<div class="figures" id="figures"></div>
<div class="bar">
  <div class="seg" id="seg" role="group" aria-label="Segment">
    <button type="button" data-seg="all" aria-pressed="true">All pods</button>
    <button type="button" data-seg="ENT" aria-pressed="false">ENT</button>
    <button type="button" data-seg="MM" aria-pressed="false">MM</button>
  </div>
  <input type="search" id="q" placeholder="Search pod, account, state, AE, SE, CSC, or XP" aria-label="Search">
  <label class="check"><input type="checkbox" id="gaps"> No named CSC</label>
  <span class="tools"><button type="button" id="toggle">Show all accounts</button><button type="button" id="csv">Download CSV</button></span>
</div>
<p class="count" id="count"></p>
<div id="list"></div>
</div>
<script>
const ROWS = __ROWS__;
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const money = n => n >= 1e6 ? "$" + (n/1e6).toFixed(2) + "M" : "$" + Math.round(n/1000) + "K";
const plural = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;
const state = {seg:"all", q:"", gaps:false, all:false, open:new Set()};

const tally = (list, key) => {
  const m = new Map();
  list.forEach(r => { const v = r[key]; if (v) m.set(v, (m.get(v) || 0) + 1); });
  return [...m.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
};
const byPod = rows => {
  const m = new Map();
  rows.forEach(r => (m.get(r.p) || m.set(r.p, []).get(r.p)).push(r));
  return m;
};
const namedTally = list => tally(list.filter(r => r.ck === "named"), "csc");

const pods = byPod(ROWS);
const leadOf = list => (namedTally(list)[0] || [null])[0];
let named = 0, leadN = 0, cscSum = 0;
pods.forEach(list => {
  const lead = leadOf(list);
  list.filter(r => r.ck === "named").forEach(r => { named++; if (r.csc === lead) leadN++; });
  cscSum += namedTally(list).length;
});
const terrs = new Set(ROWS.map(r => r.pt));
const gapRows = ROWS.filter(r => r.ck !== "named");
const noneRows = ROWS.filter(r => r.ck === "none");
const openPods = [...pods.values()].filter(l => l[0].px.startsWith("Open"));
const nEnt = [...pods.values()].filter(l => l[0].pr === "ENT").length;
const avg = (cscSum / pods.size).toFixed(1);

document.getElementById("lede").textContent =
  `Local has ${pods.size} pods in ${terrs.size} named territories. Each pod has one XP seat, and its accounts sit with ${avg} CSCs on average. The lead CSC in a pod holds ${leadN} of the ${named} accounts that have a named CSC. ${gapRows.length} accounts have no named CSC yet. State follows in the same format.`;
const fig = (n, label, em, cls = "") => `<div class="figure ${cls}"><b>${esc(n)}</b><span>${esc(label)}</span><em>${esc(em)}</em></div>`;
document.getElementById("figures").innerHTML = [
  fig(pods.size, "Local pods", `${nEnt} ENT and ${pods.size - nEnt} MM, in ${terrs.size} named territories.`),
  fig(openPods.length, "Pods with an open XP seat", openPods.map(l => l[0].pl).join(", "), "gap"),
  fig(Math.round(leadN / named * 100) + "%", "Accounts with their pod's lead CSC", `${named - leadN} of ${named} sit with another CSC.`),
  fig(gapRows.length, "Accounts without a named CSC", `${gapRows.length - noneRows.length} in open Select seats. ${noneRows.length} not on the CS roster (${money(noneRows.reduce((a, r) => a + r.arr, 0))} ARR).`, "gap")
].join("");

const HAY = new Map(ROWS.map(r => [r, [r.a, r.st, r.ae, r.se, r.csc, r.ld, r.px, r.pl, r.pt, r.t, r.alias].join(" ").toLowerCase()]));
const visible = () => ROWS.filter(r =>
  (state.seg === "all" || r.pr === state.seg) &&
  (!state.gaps || r.ck !== "named") &&
  (!state.q || HAY.get(r).includes(state.q)));

const isGap = v => v.startsWith("Open seat") || v === "Not on the CS roster";
const chips = (entries, lead) => entries.length
  ? `<div class="chips">${entries.map(([v, n]) => `<span class="chip ${isGap(v) ? "gap" : v === lead ? "lead" : ""}">${esc(v)}<i>\u00d7${n}</i></span>`).join("")}</div>`
  : `<div class="chips"><span class="chip">None</span></div>`;

function podCard(list) {
  const f = list[0];
  const arr = list.reduce((a, r) => a + r.arr, 0);
  const open = f.px.startsWith("Open");
  const key = f.p;
  const showAcc = state.all || state.q || state.gaps || state.open.has(key);
  const states = tally(list, "st").map(([s, n]) => `${s} ${n}`).join(", ");
  const csc = tally(list, "csc");
  const lead = leadOf(list);
  const cscEntries = csc.slice().sort((a, b) => (b[0] === lead) - (a[0] === lead) || isGap(a[0]) - isGap(b[0]));
  const body = list.map(r => `<tr>
    <td>${esc(r.a)}${r.sam ? '<span class="tag">SAM</span>' : ""}<small>${esc(r.st)} · ${esc(r.ae)}${r.alias ? " · CS roster: " + esc(r.alias) : ""}</small></td>
    <td class="r">${money(r.arr)}</td>
    <td class="${r.ck === "named" ? "" : "gap"}">${esc(r.csc)}${r.ck === "named" ? `<small>SE ${esc(r.se)} · ${esc(r.ld)}</small>` : ""}${r.ck === "select" ? `<small>${esc(r.ld)}</small>` : ""}</td></tr>`).join("");
  return `<article class="pod ${f.pr === "MM" ? "mm" : ""} ${open ? "open" : ""}">
    <div class="phead"><h3>${esc(f.pl)}</h3><span class="role">${f.pr}</span></div>
    <div class="pnum">${plural(list.length, "account")} · ${money(arr)}</div>
    <div class="xp ${open ? "open" : ""}"><b>${esc(f.px)}</b>${open ? "<small>Open XP seat</small>" : `<small>${esc(f.pxl)} · ${esc(f.pxz)}</small>`}</div>
    <div class="lbl">CSC</div>${chips(cscEntries, lead)}
    <div class="lbl">AE or SAM</div>${chips(tally(list, "ae"))}
    <div class="lbl">SE</div>${chips(tally(list, "se"))}
    <div class="st">${esc(states)}</div>
    <details class="acc" data-key="${esc(key)}"${showAcc ? " open" : ""}><summary>Show ${plural(list.length, "account")}</summary>
      <div class="tw"><table><thead><tr><th>Account</th><th class="r">ARR</th><th>CSC</th></tr></thead><tbody>${body}</tbody></table></div></details>
  </article>`;
}

function render() {
  const rows = visible();
  const podMap = byPod(rows);
  const byTerr = new Map();
  [...podMap.values()].sort((a, b) => a[0].po[0] - b[0].po[0] || a[0].po[1] - b[0].po[1]).forEach(list => {
    const t = list[0].pt;
    (byTerr.get(t) || byTerr.set(t, []).get(t)).push(list);
  });
  document.getElementById("count").textContent = `${plural(podMap.size, "pod")} · ${plural(rows.length, "account")}`;
  document.getElementById("list").innerHTML = rows.length
    ? [...byTerr.entries()].map(([t, lists]) => {
        const n = lists.reduce((a, l) => a + l.length, 0);
        const xps = [...new Set(lists.map(l => l[0].px))].join(", ");
        return `<section class="terr"><header><h2>${esc(t)}</h2><span>${plural(lists.length, "pod")} · ${plural(n, "account")}</span><span class="xps">XP: ${esc(xps)}</span></header>
          <div class="grid">${lists.map(podCard).join("")}</div></section>`;
      }).join("")
    : '<p class="empty">No accounts match.</p>';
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
document.getElementById("toggle").addEventListener("click", () => { state.all = !state.all; if (!state.all) state.open.clear(); render(); });
document.getElementById("list").addEventListener("toggle", e => {
  const d = e.target; if (!d.dataset || !d.dataset.key) return;
  if (d.open) state.open.add(d.dataset.key); else state.open.delete(d.dataset.key);
}, true);
document.getElementById("csv").addEventListener("click", () => {
  const head = ["Territory","Pod","Pod XP","Account","State","Segment","ARR","AE territory","AE or SAM","SE","CSC","CSC status","CS leader"];
  const status = {named:"Named CSC", select:"Open Select seat", none:"Not on the CS roster"};
  const q = v => '"' + String(v ?? "").replace(/"/g, '""') + '"';
  const lines = [head.map(q).join(",")].concat(visible().map(r =>
    [r.pt, r.pl, r.px, r.a, r.st, r.seg, r.arr, r.t, r.ae, r.se, r.csc, status[r.ck], r.ld].map(q).join(",")));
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
