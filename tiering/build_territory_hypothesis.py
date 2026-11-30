#!/usr/bin/env python3
"""Write territory_hypothesis.html: today's territories regrouped into the 2027 counts.

The 2027 plan fixes how many territories there are, not their shape:
  State 19 (14 AEs, 5 SAMs), Local ENT 13, SMG 33 (24 core, 7 SD, 2 Edu).
This script proposes a shape from the accounts on the XP map in index.html.

Method
  1. State SAM territories stay as the five named-account lists on the map today.
  2. Every other account is grouped with its neighbors into the planned count for
     its segment: balanced k-means on the state it sits in, so territories come out close in size. Each group starts at
     a current seat (the states assigned to it in tiering/ae_territories.csv, or
     where its accounts sit), so the proposal follows today's map where it can.
     Alaska and Hawaii sit with the West Coast.
  3. SMG accounts split three ways first. Education is a school district, college
     or university. SD is a special district (water, transit, fire, housing, port
     and similar). Core is the rest. This reading of SD and Edu is an assumption.
  4. Territories are numbered west to east.

Accounts under one state are split among territories by count only. The page says
which states are shared; where to draw the line inside a state is not decided.

Run:  python3 tiering/build_territory_hypothesis.py
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
AE_CSV = ROOT / "tiering" / "ae_territories.csv"
OUT = ROOT / "territory_hypothesis.html"

PLAN = {"State SAM": 5, "State AE": 14, "Local ENT": 13, "SMG Core": 24, "SMG SD": 7, "SMG Edu": 2}
SAM_PERSONS = {
    "Bill Anderson", "State SAM – Farnham seat (open)", "Gil Roy",
    "Benjamin Shor", "TX State SAM (unconfirmed)",
}
SEAT_COUNTS = {"Local SMG CA (Ter 8)": 4, "Local SMG Ter 6 (TX/OK/AR)": 3, "Local SMG FL (Ter 4)": 2}
NOT_A_SEAT = {"Not on maps provided"}

EDU = re.compile(r"school|universit|college|\bisd\b|independent school|unified|education|campus", re.I)
SD = re.compile(
    r"district|authority|transit|transportation|water|\bport\b|fire|housing|rail|airport|irrigation|"
    r"drainage|mobility|utilit|sanitation|sewer|cemetery|library|park|vector", re.I)

# Approximate state centers (lat, lon). Alaska and Hawaii are placed off the West
# Coast so they group with it.
CENTER = {
    "AL": (32.8, -86.8), "AK": (50.0, -128.0), "AZ": (34.2, -111.7), "AR": (34.9, -92.4),
    "CA": (37.2, -119.5), "CO": (39.0, -105.5), "CT": (41.6, -72.7), "DE": (39.0, -75.5),
    "DC": (38.9, -77.0), "FL": (28.6, -82.4), "GA": (32.7, -83.4), "HI": (34.0, -127.0),
    "ID": (44.4, -114.6), "IL": (40.0, -89.2), "IN": (39.9, -86.3), "IA": (42.1, -93.5),
    "KS": (38.5, -98.4), "KY": (37.5, -85.3), "LA": (31.0, -92.0), "ME": (45.3, -69.0),
    "MD": (39.0, -76.8), "MA": (42.3, -71.8), "MI": (44.3, -85.4), "MN": (46.3, -94.3),
    "MS": (32.7, -89.7), "MO": (38.4, -92.5), "MT": (47.0, -109.6), "NE": (41.5, -99.8),
    "NV": (39.3, -116.6), "NH": (43.7, -71.6), "NJ": (40.2, -74.7), "NM": (34.4, -106.1),
    "NY": (42.9, -75.5), "NC": (35.5, -79.4), "ND": (47.4, -100.5), "OH": (40.3, -82.8),
    "OK": (35.6, -97.5), "OR": (43.9, -120.6), "PA": (40.9, -77.8), "RI": (41.7, -71.5),
    "SC": (33.9, -80.9), "SD": (44.4, -100.2), "TN": (35.8, -86.3), "TX": (31.5, -99.3),
    "UT": (39.3, -111.7), "VT": (44.1, -72.7), "VA": (37.5, -78.8), "WA": (47.4, -120.5),
    "WV": (38.6, -80.6), "WI": (44.6, -89.9), "WY": (43.0, -107.5),
}
LON_SCALE = math.cos(math.radians(38))


def dist(a, b):
    return math.hypot((a[1] - b[1]) * LON_SCALE, a[0] - b[0])


def mean(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def load_page() -> dict:
    m = re.search(r"const PAGE = (\{.*?\});\nconst ROWS_ALL", INDEX.read_text(), re.S)
    if not m:
        sys.exit("Could not find the PAGE literal in index.html")
    return json.loads(m.group(1))


def load_assigned() -> dict[str, list[str]]:
    with AE_CSV.open(newline="") as f:
        rows = csv.DictReader(l for l in f if not l.startswith("#"))
        return {r["ae"]: [s.strip() for s in r["states"].split(",") if s.strip()] for r in rows}


def balanced_kmeans(points, seeds, iters=40):
    """Group points around seeds so group sizes stay within one account of each other or close to it."""
    k = len(seeds)
    cap = math.ceil(len(points) / k)
    centers = list(seeds)
    labels = [0] * len(points)
    for _ in range(iters):
        pairs = sorted((dist(p, c), i, j) for i, p in enumerate(points) for j, c in enumerate(centers))
        size = [0] * k
        done = [False] * len(points)
        for _, i, j in pairs:
            if not done[i] and size[j] < cap:
                labels[i] = j
                size[j] += 1
                done[i] = True
        new = []
        for j in range(k):
            mine = [points[i] for i in range(len(points)) if labels[i] == j]
            new.append(mean(mine) if mine else centers[j])
        if all(dist(a, b) < 1e-6 for a, b in zip(new, centers)):
            break
        centers = new
    return labels, centers


def extra_seeds(points, seeds, n):
    """Add seeds where accounts sit farthest from every seed until there are n."""
    seeds = list(seeds)
    while len(seeds) < n:
        far = max(points, key=lambda p: min(dist(p, s) for s in seeds))
        seeds.append(far)
    return seeds


def build() -> dict:
    page = load_page()
    assigned = load_assigned()
    rows = [r for r in page["rows"] if not r.get("alloc") and r["segment"] != "Federal" and r["state"] in CENTER]
    for r in rows:
        r["pt"] = CENTER[r["state"]]

    seg_rows = {g: [] for g in PLAN}
    for r in rows:
        if r["segment"] == "State":
            seg_rows["State SAM" if r["person"] in SAM_PERSONS else "State AE"].append(r)
        elif r["segment"] == "Local ENT":
            seg_rows["Local ENT"].append(r)
        elif r["segment"] == "Local SMG":
            if EDU.search(r["acct"]):
                seg_rows["SMG Edu"].append(r)
            elif SD.search(r["acct"]):
                seg_rows["SMG SD"].append(r)
            else:
                seg_rows["SMG Core"].append(r)

    def seat_seeds(rs, exclude=()):
        by_person = defaultdict(list)
        for r in rs:
            by_person[r["person"]].append(r)
        out = []
        for p, l in by_person.items():
            if p in exclude or p in NOT_A_SEAT:
                continue
            states = [s for s in assigned.get(p, []) if s in CENTER]
            pt = mean([CENTER[s] for s in states]) if states else mean([r["pt"] for r in l])
            out += [(len(l), pt)] * SEAT_COUNTS.get(p, 1)
        return out

    groups = {}
    for g, n in PLAN.items():
        rs = seg_rows[g]
        if g == "State SAM":
            names = sorted({r["person"] for r in rs})
            order = {p: i for i, p in enumerate(sorted(names, key=lambda p: mean([r["pt"] for r in rs if r["person"] == p])[1]))}
            for r in rs:
                r["tid"] = order[r["person"]]
            groups[g] = {"n": n, "rows": rs}
            continue
        pts = [r["pt"] for r in rs]
        seats = sorted(seat_seeds(rs), key=lambda s: -s[0])
        seeds = [pt for _, pt in seats[:n]]
        if g == "State AE":
            for p, st in assigned.items():
                if p == "Grant Samson" and len(seeds) < n:
                    seeds.append(mean([CENTER[s] for s in st if s in CENTER]))
        seeds = extra_seeds(pts, seeds, n)
        labels, centers = balanced_kmeans(pts, seeds)
        used = sorted(set(labels), key=lambda j: centers[j][1])
        rank = {j: i for i, j in enumerate(used)}
        for r, j in zip(rs, labels):
            r["tid"] = rank[j]
        groups[g] = {"n": n, "rows": rs}

    seats_today = {
        "State": 19,
        "Local ENT": len({r["person"] for r in rows if r["segment"] == "Local ENT"}),
        "Local SMG": sum(SEAT_COUNTS.get(p, 1) for p in {r["person"] for r in rows if r["segment"] == "Local SMG"}
                         if p not in NOT_A_SEAT and not p.startswith("Michelle Cooper")),
    }

    out_rows, terrs = [], []
    for g, info in groups.items():
        tids = sorted({r["tid"] for r in info["rows"]})
        for t in tids:
            mine = [r for r in info["rows"] if r["tid"] == t]
            terrs.append({"g": g, "i": t + 1, "id": f"{g}|{t + 1}"})
        for r in info["rows"]:
            out_rows.append({
                "tid": f"{g}|{r['tid'] + 1}", "a": r["acct"], "st": r["state"], "arr": round(r["arr"]),
                "from": r["person"], "xp": r["cur"], "xn": r["newxp"],
            })
    return {"rows": out_rows, "terrs": terrs, "plan": PLAN, "today": seats_today}


def report(data: dict) -> None:
    by = defaultdict(list)
    for r in data["rows"]:
        by[r["tid"]].append(r)
    for g, n in PLAN.items():
        got = [t for t in by if t.startswith(g + "|")]
        sizes = sorted((len(by[t]) for t in got), reverse=True)
        flag = "" if len(got) == n else f"  <-- {len(got)} built, {n} planned"
        print(f"{g:10} planned {n:2}; accounts per territory {sizes[-1]} to {sizes[0]}{flag}")
    print(f"seats on the map today: {data['today']}")


def render(data: dict) -> str:
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", dump(data))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>2027 territory hypothesis</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Fraunces:opsz,wght@9..144,500&display=swap" rel="stylesheet">
<style>
:root{--bg:#f4f3ef;--card:#fff;--ink:#1c1c1c;--muted:#5e5e5e;--faint:#8a8a85;--line:#e3e1da;--chip:#efede7;
 --state:#8a5a12;--ent:#1e4e8c;--smg:#2c7a5f;--sd:#7a4a8c;--edu:#a0412d;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1c1c1b;--ink:#f3f1ea;--muted:#a8a59c;--faint:#7d7a72;--line:#2e2e2b;--chip:#262624;
 --state:#e0b46a;--ent:#9ebff0;--smg:#7fd0b0;--sd:#cfa6e0;--edu:#eba08e;color-scheme:dark}}
*,*::before,*::after{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.45 Barlow,"Segoe UI",Helvetica,Arial,sans-serif}
button{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--ent);outline-offset:2px}
.page{max-width:1240px;margin:0 auto;padding:0 24px 72px}
h1{font-family:Fraunces,Georgia,serif;font-weight:500;font-size:42px;letter-spacing:-.03em;line-height:1.1;margin:26px 0 0}
.lede{margin:8px 0 0;color:var(--muted);max-width:46rem;font-size:16px;line-height:1.5}
.note{margin:6px 0 0;color:var(--faint);max-width:46rem;font-size:13.5px}
.figures{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:22px 0 4px}
.figure{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.figure b{display:block;font-size:34px;line-height:1.05;font-weight:600;letter-spacing:-.02em}
.figure span{display:block;margin-top:4px;font-size:14px}
.figure em{display:block;margin-top:4px;font-style:normal;font-size:12.5px;color:var(--muted)}
.bar{position:sticky;top:0;z-index:20;display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:14px -24px 8px;padding:12px 24px;background:var(--bg);border-bottom:1px solid var(--line)}
.seg{display:flex;flex-wrap:wrap;gap:4px}
.seg button{border:0;background:transparent;border-radius:999px;padding:7px 14px;cursor:pointer;color:var(--muted);font-size:14.5px}
.seg button[aria-pressed="true"]{background:var(--ink);color:var(--bg);font-weight:600}
.tools{margin-left:auto;display:flex;gap:8px}
.tools button{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 11px;cursor:pointer;font-size:14px}
.sec{margin-top:26px}
.sec>header{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 14px;padding:8px 14px;border-radius:8px;background:var(--chip)}
.sec h2{margin:0;font-family:Fraunces,Georgia,serif;font-weight:500;font-size:24px}
.sec header span{color:var(--muted);font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(19rem,1fr));gap:12px;margin-top:12px}
.t{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--c);border-radius:8px;padding:12px 14px;min-width:0}
.t h3{margin:0;font-size:18px;font-weight:600}
.t .num{color:var(--muted);font-size:13px;margin-top:1px}
.lbl{margin:10px 0 4px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.chips{display:flex;flex-wrap:wrap;gap:4px}
.chip{background:var(--chip);border-radius:999px;padding:1px 9px;font-size:13px;white-space:nowrap}
.chip i{font-style:normal;color:var(--faint);margin-left:5px}
.chip.shared{border:1px dashed var(--faint)}
.keep{margin-top:8px;color:var(--faint);font-size:12.5px}
details{margin-top:10px;border-top:1px solid var(--line)}
summary{cursor:pointer;padding:8px 0 2px;color:var(--c);font-size:13px;list-style:none}
summary::-webkit-details-marker{display:none}
.tw{overflow-x:auto;margin:6px -14px -12px;border-top:1px solid var(--line)}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{padding:6px 10px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{font-size:11px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--faint);background:var(--bg)}
th:first-child,td:first-child{padding-left:14px}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:0}
td small{display:block;color:var(--faint);font-size:11.5px}
.method{margin-top:30px;padding:16px 18px;background:var(--card);border:1px solid var(--line);border-radius:14px;max-width:46rem}
.method h2{margin:0 0 6px;font-size:16px}
.method p,.method li{color:var(--muted);font-size:14px}
.method ul{margin:6px 0 0;padding-left:18px}
@media (max-width:820px){.figures{grid-template-columns:1fr}h1{font-size:34px}}
@media (max-width:480px){.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="page">
<h1>2027 territory hypothesis</h1>
<p class="lede" id="lede"></p>
<p class="note">These are territories drawn from today's accounts on the XP map, so they show where the planned counts would land, not a final map. Where a state holds more than one territory, the line inside the state is not drawn. Federal is left out.</p>
<div class="figures" id="figures"></div>
<div class="bar"><div class="seg" id="seg" role="group" aria-label="Group"></div>
<span class="tools"><button type="button" id="toggle">Show all accounts</button><button type="button" id="csv">Download CSV</button></span></div>
<div id="list"></div>
<section class="method"><h2>How these were drawn</h2>
<ul>
<li>State SAM: the five named-account lists on the map today stay as they are.</li>
<li>Everything else is grouped by geography into the planned count for its segment, with each group starting at a current seat and kept close in size. Alaska and Hawaii sit with the West Coast.</li>
<li>SMG splits into three. Edu is a school district, college or university. SD is a special district: water, transit, fire, housing, port and similar. Core is the rest. This reading of SD and Edu is an assumption, so check it against how you mean them.</li>
<li>Only accounts on the XP map are counted, so sizes show the XP workload, not the whole sales book.</li>
</ul></section>
</div>
<script>
const D = __DATA__;
const META = {
  "State SAM":{label:"State SAM", color:"--state"}, "State AE":{label:"State AE", color:"--state"},
  "Local ENT":{label:"Local ENT", color:"--ent"}, "SMG Core":{label:"SMG core", color:"--smg"},
  "SMG SD":{label:"SMG SD", color:"--sd"}, "SMG Edu":{label:"SMG Edu", color:"--edu"}
};
const FAMILY = {"State":["State AE","State SAM"], "Local ENT":["Local ENT"], "SMG":["SMG Core","SMG SD","SMG Edu"]};
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const money = n => n >= 1e6 ? "$" + (n/1e6).toFixed(2) + "M" : "$" + Math.round(n/1000) + "K";
const plural = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;
const tally = (list, f) => { const m = new Map(); list.forEach(r => { const v = f(r); if (v) m.set(v, (m.get(v) || 0) + 1); });
  return [...m.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])); };
const byT = new Map(); D.rows.forEach(r => (byT.get(r.tid) || byT.set(r.tid, []).get(r.tid)).push(r));
const stateTerrs = new Map();
byT.forEach((list, tid) => new Set(list.map(r => r.st)).forEach(s => {
  const g = tid.split("|")[0], k = g + "|" + s;
  stateTerrs.set(k, (stateTerrs.get(k) || 0) + 1);
}));
const counts = g => [...byT.keys()].filter(t => t.startsWith(g + "|")).length;
const sum = (list, f) => list.reduce((a, r) => a + f(r), 0);
const total = D.rows.length;
const todayEnt = D.today["Local ENT"], todaySmg = D.today["Local SMG"];

document.getElementById("lede").textContent =
  `The plan has 65 territories: State 19, Local ENT 13 and SMG 33. Today's map has ${D.today.State} State seats, ${todayEnt} Local ENT seats and ${todaySmg} SMG seats. State holds at 19: the 5 SAM lists stay and the 14 AE territories are regrouped by geography. Local ENT folds ${todayEnt} seats into 13. SMG grows from ${todaySmg} to 33.`;
const fig = (n, l, e) => `<div class="figure"><b>${n}</b><span>${l}</span><em>${e}</em></div>`;
const per = g => { const ts = [...byT.keys()].filter(t => t.startsWith(g + "|")).map(t => byT.get(t).length); return `${Math.min(...ts)} to ${Math.max(...ts)} accounts each`; };
document.getElementById("figures").innerHTML =
  fig("19", "State territories", `Same as today's ${D.today.State} seats. 14 AE (${per("State AE")}) and 5 SAM.`) +
  fig("13", "Local ENT territories", `Down from ${todayEnt} seats. ${per("Local ENT")}.`) +
  fig("33", "SMG territories", `Up from ${todaySmg} seats. Core ${per("SMG Core")}, SD ${per("SMG SD")}, Edu ${per("SMG Edu")}.`);

const state = {fam:"all", all:false, open:new Set()};
const seg = document.getElementById("seg");
seg.innerHTML = ['<button type="button" data-f="all" aria-pressed="true">All 65</button>']
  .concat(Object.keys(FAMILY).map(f => `<button type="button" data-f="${f}" aria-pressed="false">${f === "SMG" ? "SMG 33" : f === "State" ? "State 19" : "Local ENT 13"}</button>`)).join("");

function card(g, i) {
  const tid = `${g}|${i}`, list = byT.get(tid), m = META[g];
  const states = tally(list, r => r.st).slice(0, 8).map(([s, n]) => {
    const shared = stateTerrs.get(g + "|" + s) > 1 && g !== "State SAM";
    return `<span class="chip${shared ? " shared" : ""}" title="${shared ? "Shared with other territories in this group" : ""}">${esc(s)}<i>${n}</i></span>`;
  }).join("");
  const from = tally(list, r => r.from).slice(0, 6).map(([p, n]) => `<span class="chip">${esc(p)}<i>\u00d7${n}</i></span>`).join("");
  const top = tally(list, r => r.from)[0];
  const open = state.all || state.open.has(tid);
  const body = list.slice().sort((a, b) => b.arr - a.arr).map(r => `<tr><td>${esc(r.a)}<small>${esc(r.st)} \u00b7 ${esc(r.from)}</small></td><td class="r">${money(r.arr)}</td><td>${esc(r.xp)}</td></tr>`).join("");
  return `<article class="t" style="--c:var(${m.color})">
    <h3>${m.label} ${i}</h3>
    <div class="num">${plural(list.length, "account")} \u00b7 ${money(sum(list, r => r.arr))}</div>
    <div class="lbl">States</div><div class="chips">${states}</div>
    <div class="lbl">Built from today's</div><div class="chips">${from}</div>
    <div class="keep">${top ? `${top[1]} of ${list.length} accounts come from ${esc(top[0])}.` : ""}</div>
    <details data-key="${esc(tid)}"${open ? " open" : ""}><summary>Show ${plural(list.length, "account")}</summary>
      <div class="tw"><table><thead><tr><th>Account</th><th class="r">ARR</th><th>XP today</th></tr></thead><tbody>${body}</tbody></table></div></details>
  </article>`;
}
function render() {
  const groups = state.fam === "all" ? Object.keys(META) : FAMILY[state.fam];
  const order = ["State AE", "State SAM", "Local ENT", "SMG Core", "SMG SD", "SMG Edu"];
  document.getElementById("list").innerHTML = order.filter(g => groups.includes(g)).map(g => {
    const n = counts(g), list = D.rows.filter(r => r.tid.startsWith(g + "|"));
    const cards = Array.from({length: n}, (_, k) => card(g, k + 1)).join("");
    return `<section class="sec"><header><h2>${META[g].label}</h2><span>${n} of ${D.plan[g]} planned \u00b7 ${plural(list.length, "account")} \u00b7 ${money(sum(list, r => r.arr))}</span></header><div class="grid">${cards}</div></section>`;
  }).join("");
  document.getElementById("toggle").textContent = state.all ? "Hide all accounts" : "Show all accounts";
}
seg.addEventListener("click", e => { const b = e.target.closest("button[data-f]"); if (!b) return; state.fam = b.dataset.f;
  seg.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", String(x === b))); render(); });
document.getElementById("toggle").addEventListener("click", () => { state.all = !state.all; if (!state.all) state.open.clear(); render(); });
document.getElementById("list").addEventListener("toggle", e => { const d = e.target; if (!d.dataset || !d.dataset.key) return;
  d.open ? state.open.add(d.dataset.key) : state.open.delete(d.dataset.key); }, true);
document.getElementById("csv").addEventListener("click", () => {
  const q = v => '"' + String(v ?? "").replace(/"/g, '""') + '"';
  const lines = [["Group","Territory","Account","State","ARR","Today's owner","XP today","XP proposed"].map(q).join(",")].concat(
    D.rows.map(r => { const [g, i] = r.tid.split("|"); return [META[g].label, `${META[g].label} ${i}`, r.a, r.st, r.arr, r.from, r.xp, r.xn].map(q).join(","); }));
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([lines.join("\n")], {type:"text/csv"}));
  a.download = "territory_hypothesis_2027.csv"; a.click(); URL.revokeObjectURL(a.href);
});
render();
</script>
</body>
</html>
"""


def main() -> None:
    data = build()
    report(data)
    OUT.write_text(render(data))
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
