/* XP and CSC coverage dashboard. Reads the data literals embedded in index.html
   (GROUPS, TERRITORIES, VALIDATION, US_DATA, DASH). They hold counts only: no customer
   names and no dollar figures. No network, no libraries. */
(function () {
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const pct = (a, b) => b ? Math.round(a / b * 100) : 0;
const plural = (n, w) => n + " " + w + (n === 1 ? "" : "s");
const sum = (xs, f) => xs.reduce((a, x) => a + f(x), 0);

const BOOKS = {state: "State", local_ent: "Local ENT", local_mm: "Local SMG", federal: "Federal"};
const ENT = ["state", "local_ent", "federal"];
const ALL_BOOKS = ["state", "local_ent", "local_mm", "federal"];
/* Local SMG has three sets of territories over the same states; the map shows one at a time. */
const LAYER_GROUP = {local_mm: "SMG Core", mm_sd: "SMG SD", mm_edu: "SMG Edu"};
const LAYER_LABEL = {state: "State", local_ent: "Local ENT", local_mm: "SMG core", mm_sd: "SMG SD", mm_edu: "SMG Edu", federal: "Federal"};
const layerBook = l => LAYER_GROUP[l] ? "local_mm" : l;
const groupOf = r => r.mterr && TBY[r.mterr] ? TBY[r.mterr].group || "" : "";
const ALLOWED = {
  book: ["all", "mm", "ent", "fed"], sub: ["all", "state", "local_ent", "federal"],
  role: ["both", "xp", "csc"], scn: ["cur", "prop"], shade: ["terr", "unc"],
  sort: ["n", "xp", "csc", "unc", "name"],
};
const DEFAULTS = {book: "all", sub: "all", role: "both", scn: "cur", mb: "", shade: "terr",
                  sort: "n", terr: "", st: "", node: "", q: ""};
const S = Object.assign({}, DEFAULTS);

/* Data */
const TBY = Object.fromEntries(TERRITORIES.map(t => [t.id, t]));
const OPEN_XP = new Set(DASH.open_xp), OPEN_AE = new Set(DASH.open_ae), SAM_AE = new Set(DASH.sam_ae);
const ROWS = GROUPS;
let SB = ALL_BOOKS;

const xpOf = r => S.scn === "cur" ? r.cur : r.newxp;
const hasXp = r => { const x = xpOf(r); return !!x && !OPEN_XP.has(x); };
const cscOf = r => r.cs ? (S.scn === "cur" ? r.ct : r.cq) : "";
const hasCsc = r => !!cscOf(r);
const uncovered = r => S.role === "xp" ? !hasXp(r) : S.role === "csc" ? !hasCsc(r) : (!hasXp(r) && !hasCsc(r));
const uncLabel = () => S.role === "xp" ? "No XP" : S.role === "csc" ? "No CSC" : "Neither XP nor CSC";

function scopeBooks() {
  if (S.book === "mm") return ["local_mm"];
  if (S.book === "fed") return ["federal"];
  if (S.book === "ent") return S.sub === "all" ? ENT : [S.sub];
  return ALL_BOOKS;
}
const inScope = r => !(S.scn === "cur" && r.pipe) && (r.book ? SB.includes(r.book) : S.book === "all");

function metrics(rs) {
  const c = rs.filter(r => !r.alloc);
  const m = {n: sum(c, r => r.n), alloc: sum(rs, r => r.alloc ? r.n : 0), xp: 0, csc: 0, both: 0,
             neither: 0, noRec: 0, unc: 0, openAe: 0};
  for (const r of c) {
    const x = hasXp(r), k = hasCsc(r);
    if (x) m.xp += r.n;
    if (k) m.csc += r.n;
    if (x && k) m.both += r.n;
    if (!x && !k) m.neither += r.n;
    if (!r.cs) m.noRec += r.n;
    if (uncovered(r)) m.unc += r.n;
    if (OPEN_AE.has(r.person)) m.openAe += r.n;
  }
  return m;
}
function counts(rs, f) {
  const o = new Map();
  for (const r of rs) { const k = f(r); if (k) o.set(k, (o.get(k) || 0) + r.n); }
  return [...o.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

/* URL state */
function readUrl() {
  const p = new URLSearchParams(location.search);
  for (const k of Object.keys(DEFAULTS)) {
    const v = p.get(k);
    if (v == null) continue;
    if (ALLOWED[k] && !ALLOWED[k].includes(v)) continue;
    S[k] = k === "q" ? v.slice(0, 60) : v;
  }
  normalize();
}
function writeUrl() {
  const p = new URLSearchParams();
  for (const k of Object.keys(DEFAULTS)) if (S[k] !== DEFAULTS[k]) p.set(k, S[k]);
  const q = p.toString();
  try { history.replaceState(null, "", location.pathname + (q ? "?" + q : "")); } catch (e) { /* file:// can refuse */ }
}
function normalize() {
  if (S.book !== "ent") S.sub = "all";
  SB = scopeBooks();
  if (S.mb && !mapLayers().includes(S.mb)) S.mb = "";
  if (!mapBook()) S.st = "";
  if (S.terr && !TBY[S.terr] && !S.terr.startsWith("b:")) S.terr = "";
}
function set(patch, scroll) {
  Object.assign(S, patch);
  normalize();
  writeUrl();
  render();
  if (scroll) $("#cards").scrollIntoView({block: "start"});
}

/* Filter bar */
function renderFilters() {
  const group = (id, label, key, opts) =>
    `<div class="fgroup" id="g-${id}"><span class="flabel" id="l-${id}">${label}</span>` +
    `<div class="seg" role="group" aria-labelledby="l-${id}">` +
    opts.map(([v, t]) => `<button type="button" data-f="${key}" data-v="${v}" aria-pressed="${S[key] === v}">${t}</button>`).join("") +
    `</div></div>`;
  $("#filterbar").innerHTML =
    group("book", "Book", "book", [["all", "All"], ["mm", "Local (MM)"], ["ent", "Enterprise"], ["fed", "Federal"]]) +
    (S.book === "ent" ? group("sub", "Within Enterprise", "sub", [["all", "All"], ["state", "State"], ["local_ent", "Local ENT"], ["federal", "Federal"]]) : "") +
    group("role", "Coverage role", "role", [["both", "Both"], ["xp", "XP only"], ["csc", "CSC only"]]) +
    group("scn", "Assignment", "scn", [["cur", "Current"], ["prop", "Proposed"]]) +
    `<span class="linkhint">The address bar holds these choices. Copy it to share this view.</span>`;
}

/* Hero figures and summary tiles */
function renderKpis() {
  const rs = ROWS.filter(inScope);
  const m = metrics(rs);
  const gapLabel = S.role === "both" ? "with neither an XP nor a CSC" : S.role === "xp" ? "with no XP" : "with no CSC";
  const hero = (title, big, unit, foot, cls) =>
    `<div class="stat${cls ? " " + cls : ""}"><div class="stat-h">${title}</div><div class="stat-b"><b>${big}</b> <span>${unit}</span>${foot ? `<small>${foot}</small>` : ""}</div></div>`;
  $("#herostats").innerHTML =
    hero("Accounts in view", m.n.toLocaleString(), "accounts", m.alloc ? `plus ${m.alloc} allocated records` : "") +
    (S.role === "csc" ? hero("Covered by a CSC", m.csc, `${pct(m.csc, m.n)}%`, "") : hero("Covered by an XP", m.xp, `${pct(m.xp, m.n)}%`, "")) +
    hero(S.role === "both" ? "Neither XP nor CSC" : S.role === "xp" ? "No XP" : "No CSC", m.unc, `${pct(m.unc, m.n)}%`, gapLabel, "gap");
  const cell = (b, s, cls) => `<div${cls ? ` class="${cls}"` : ""}><b>${b}</b><span>${s}</span></div>`;
  const small = t => `<small>${t}</small>`;
  let h = cell(m.n.toLocaleString(), "accounts" + (m.alloc ? ` (plus ${m.alloc} allocated records)` : ""));
  if (S.role !== "csc") h += cell(`${m.xp} ${small(pct(m.xp, m.n) + "%")}`, "with an XP");
  if (S.role !== "xp") h += cell(`${m.csc} ${small(pct(m.csc, m.n) + "%")}`, "with a CSC");
  if (S.role === "both") h += cell(m.both, "with both");
  h += cell(`${m.unc} ${small(pct(m.unc, m.n) + "%")}`, gapLabel, "gap");
  if (S.role !== "xp") h += cell(m.noRec, "not in the CS model (counted as no CSC)");
  $("#kpis").innerHTML = h;
}

/* Checks */
function renderQuality() {
  const host = $("#dq");
  try {
    const V = VALIDATION, fails = V.checks.filter(c => c.status === "fail");
    const row = c => `<tr><td><span class="pill ${c.status}">${c.status === "fail" ? "Fail" : c.status === "pass" ? "OK" : "Info"}</span></td>` +
      `<td>${esc(c.title)}</td><td class="n">${c.count}</td><td>${esc(c.detail)}</td></tr>`;
    const list = (title, items, head, rowf) => items.length ? `<div><h3>${title} (${items.length})</h3><div class="tw"><table><thead><tr>${head}</tr></thead><tbody>${items.map(rowf).join("")}</tbody></table></div></div>` : "";
    const gaps = Object.entries(V.coverage_gaps).flatMap(([b, g]) => g.map(x => ({b, ...x})));
    const k = V.known_conflicts;
    host.innerHTML =
      `<summary><span>Checks</span><span class="${fails.length ? "count-fail" : ""}">${fails.length ? `\u2715 ${plural(fails.length, "check")} failing` : "\u2713 All checks pass"}</span>` +
      `<span style="font-weight:400;color:var(--text-muted)">Computed by scripts/validate_territories.py</span></summary>` +
      `<div class="body"><table class="checks"><thead><tr><th>Result</th><th>Check</th><th class="n">Count</th><th>Detail</th></tr></thead><tbody>${V.checks.map(row).join("")}</tbody></table>` +
      `<p>The team's earlier State lists left out ${esc(k.state_book_states_you_listed_as_uncovered.join(", "))} (${plural(k.state_segment_accounts, "State account")}). ` +
      `${(k.still_uncovered || []).length ? `Still without a State territory: ${esc(k.still_uncovered.join(", "))}.` : "Each now has a State territory."}` +
      `${k.other_uncovered_state_book_states.length ? ` Also uncovered: ${esc(k.other_uncovered_state_book_states.join(", "))}.` : ""}` +
      `${V.duplicate_states.length ? " " + V.duplicate_states.map(d => esc(d.state) + " is listed in " + d.names.map(esc).join(" and ") + " (" + plural(d.accounts, "account") + ")").join("; ") + "." : ""}</p>` +
      list("States with accounts but no territory", gaps, "<th>Book</th><th>State</th><th class=\"r\">Accounts</th>",
        x => `<tr><td>${BOOKS[x.b]}</td><td>${esc(x.state)}</td><td class="r">${x.accounts}</td></tr>`) +
      list("Accounts in no single territory, by state and reason", V.unassigned_summary, "<th>State</th><th>Book</th><th>Why</th><th class=\"r\">Accounts</th>",
        x => `<tr><td>${esc(x.state)}</td><td>${esc(BOOKS[x.book] || "no book")}</td><td>${esc(x.reason)}</td><td class="r">${x.n}</td></tr>`) +
      list("Territories with no accounts", V.empty_territories, "<th>Territory</th><th>Book</th>", x => `<tr><td>${esc(x.name)}</td><td>${esc(BOOKS[x.book])}</td></tr>`) +
      `</div>`;
    const link = $("#dqlink");
    if (link) link.textContent = fails.length ? `${plural(fails.length, "check")} failing` : "All checks pass";
    if (fails.length) host.open = host.dataset.touched ? host.open : false;
  } catch (err) {
    host.innerHTML = `<summary>Checks</summary><div class="body"><p class="note">Validation results could not be read: ${esc(err.message)}. Run scripts/validate_territories.py.</p></div>`;
  }
}

/* View 1: coverage flow (XP only) */
function renderFlow() {
  const host = $("#flowhost"), note = $("#flownote");
  if (S.role === "csc") {
    host.innerHTML = "";
    note.hidden = false; note.className = "note off";
    note.textContent = "The flow models XP to AE alignment, so it is off while Coverage role is CSC only. Choose Both or XP only to see it.";
    return;
  }
  note.hidden = S.role !== "both"; note.className = "note off";
  note.textContent = "The flow shows XP to AE alignment only. It follows Book and Assignment, and ignores Coverage role.";

  const rows = ROWS.filter(r => inScope(r) && !r.alloc && xpOf(r));
  const links = new Map();
  for (const r of rows) {
    const x = xpOf(r), key = x + "|" + r.person + "|" + r.side;
    let l = links.get(key);
    if (!l) { l = {xp: x, ae: r.person, side: r.side, n: 0, mm: 0}; links.set(key, l); }
    l.n += r.n; if (r.book === "local_mm") l.mm += r.n;
  }
  const L = [...links.values()];
  if (!L.length) { host.innerHTML = `<p class="empty">No accounts with an XP in this view.</p>`; return; }
  const wt = l => l.n;
  const maxW = Math.max(...L.map(wt)) || 1;
  const order = DASH.xp_order || [];
  const xi = n => { const i = order.indexOf(n); return i < 0 ? 999 : i; };
  const xps = [...new Set(L.map(l => l.xp))].sort((a, b) => xi(a) - xi(b) || a.localeCompare(b));
  const xpPos = Object.fromEntries(xps.map((x, i) => [x, i]));
  const aeList = side => {
    const names = [...new Set(L.filter(l => l.side === side).map(l => l.ae))];
    const bary = n => { const ls = L.filter(l => l.ae === n && l.side === side); return sum(ls, l => xpPos[l.xp] * wt(l)) / sum(ls, wt); };
    return names.sort((a, b) => bary(a) - bary(b) || a.localeCompare(b));
  };
  const left = aeList("State"), right = aeList("Local");
  const W = 1100, TOP = 44, PAD = 16, ROW = 22;
  const H = TOP + PAD + Math.max(left.length, right.length, xps.length, 6) * ROW;
  const yFor = (list, i) => TOP + (i + 0.5) * ((H - TOP - PAD) / list.length);
  const LX = 262, XL = 470, XR = 630, RX = 838;
  const nodeStat = (f) => ({n: sum(rows.filter(f), r => r.n)});
  const sel = S.node;
  const isSel = (kind, name) => sel === kind + ":" + name;
  const related = l => !sel || sel === "xp:" + l.xp || sel === "ae:" + l.ae;
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="group" aria-label="Flow of accounts from State AEs, through Experience Partners, to Local AEs and SAMs">`;
  svg += `<text class="flow-col" x="${LX}" y="22" text-anchor="end">State AEs and SAMs</text>` +
         `<text class="flow-col" x="${(XL + XR) / 2}" y="22" text-anchor="middle">Experience Partners</text>` +
         `<text class="flow-col" x="${RX}" y="22">Local AEs and SAMs</text>`;
  for (const l of L) {
    const yx = yFor(xps, xpPos[l.xp]);
    const lw = 1.2 + 11 * Math.sqrt(wt(l) / maxW);
    const dashed = OPEN_XP.has(l.xp) || OPEN_AE.has(l.ae);
    const cls = `flow-link ${l.mm > l.n / 2 ? "mm" : "ent"}${dashed ? " dashed" : ""}${related(l) ? "" : " dim"}`;
    const tip = `${l.ae} to ${l.xp}: ${plural(l.n, "account")}`;
    let d;
    if (l.side === "State") { const y = yFor(left, left.indexOf(l.ae)), m = (LX + 8 + XL) / 2; d = `M${LX + 8},${y} C${m},${y} ${m},${yx} ${XL},${yx}`; }
    else { const y = yFor(right, right.indexOf(l.ae)), m = (XR + RX) / 2; d = `M${XR},${yx} C${m},${yx} ${m},${y} ${RX},${y}`; }
    svg += `<path class="${cls}" d="${d}" stroke-width="${lw.toFixed(1)}" opacity=".6"><title>${esc(tip)}</title></path>`;
  }
  const node = (kind, name, x, y, w, anchor, tx) => {
    const st = nodeStat(r => kind === "xp" ? xpOf(r) === name : r.person === name);
    const open = kind === "xp" ? OPEN_XP.has(name) : OPEN_AE.has(name);
    const lab = `${name}${open && !/\(open\)/i.test(name) ? " (open)" : ""} \u00b7 ${st.n}`;
    return `<g class="flow-node ${kind === "xp" ? "xp" : ""}${open ? " open" : ""}${isSel(kind, name) ? " sel" : ""}" tabindex="0" role="button" ` +
      `data-node="${kind}:${esc(name)}" aria-pressed="${isSel(kind, name)}" aria-label="${esc(lab)}. Filters the territory cards.">` +
      `<title>${esc(lab)}</title>` +
      `<rect x="${x}" y="${y - 9}" width="${w}" height="18" rx="2"/>` +
      `<text x="${tx}" y="${y + 4}" text-anchor="${anchor}">${esc(lab.length > 34 && kind === "xp" ? lab.slice(0, 33) + "\u2026" : lab)}</text></g>`;
  };
  left.forEach((n, i) => { svg += node("ae", n, LX, yFor(left, i), 8, "end", LX - 6); });
  xps.forEach((n, i) => { svg += node("xp", n, XL, yFor(xps, i), XR - XL, "middle", (XL + XR) / 2); });
  right.forEach((n, i) => { svg += node("ae", n, RX, yFor(right, i), 8, "start", RX + 14); });
  svg += `</svg>`;
  host.innerHTML = svg;
}

/* View 2: map */
const ENT_FILLS = [{f: "#3879AF", t: "#FFFFFF"}, {f: "#B7D0E3", t: "#1C1C1C"}, {f: "#38668A", t: "#FFFFFF"}, {f: "#E3EDF5", t: "#1C1C1C"}];
const MM_FILLS = [{f: "#4CA382", t: "#1C1C1C"}, {f: "#B5DAC9", t: "#1C1C1C"}, {f: "#4C7960", t: "#FFFFFF"}, {f: "#EEF7F2", t: "#1C1C1C"}];
const UNC_BINS = [
  {max: 0, f: "#EEEEEE", t: "#1C1C1C", label: "None uncovered"},
  {max: 25, f: "#FBE3E6", t: "#1C1C1C", label: "Up to 25%"},
  {max: 50, f: "#F2A5AF", t: "#1C1C1C", label: "26 to 50%"},
  {max: 75, f: "#E0616F", t: "#1C1C1C", label: "51 to 75%"},
  {max: 100, f: "#C42D3D", t: "#FFFFFF", label: "76 to 100%"},
];
/* Federal is DC alone, so it has no map layer. */
function mapLayers() {
  return SB.flatMap(b => b === "local_mm" ? ["local_mm", "mm_sd", "mm_edu"] : b === "federal" ? [] : [b]);
}
function mapBook() {
  const layers = mapLayers();
  if (S.mb && layers.includes(S.mb)) return S.mb;
  return layers[0] || "";
}
function terrColors(defs) {
  const palette = defs.length && defs[0].book === "local_mm" ? MM_FILLS : ENT_FILLS;
  const B = US_DATA.borders, adj = {};
  for (const [a, b] of B) { (adj[a] = adj[a] || new Set()).add(b); (adj[b] = adj[b] || new Set()).add(a); }
  const touch = (t, u) => t.states.some(s => u.states.some(v => adj[s] && adj[s].has(v)));
  const color = {};
  [...defs].sort((a, b) => b.states.length - a.states.length).forEach(t => {
    const used = new Set(defs.filter(u => color[u.id] != null && touch(t, u)).map(u => color[u.id]));
    let c = 0; while (used.has(c) && c < palette.length - 1) c++;
    color[t.id] = c;
  });
  return {color, palette};
}
function renderMap() {
  const mb = mapBook();
  const layers = mapLayers();
  $("#map").hidden = !mb;
  const tab = document.querySelector('.tabs a[href="#map"]'); if (tab) tab.hidden = !mb;
  if (!mb) { MAPINFO = null; return; }
  const book = layerBook(mb), grp = LAYER_GROUP[mb] || "";
  $("#mapbook").innerHTML = layers.length > 1 ?
    `<span class="flabel" id="l-mb">Map shows</span><div class="seg" role="group" aria-labelledby="l-mb">` +
    layers.map(b => `<button type="button" data-mb="${b}" aria-pressed="${mb === b}">${LAYER_LABEL[b]}</button>`).join("") + `</div>` : "";
  $$("#shadectl button").forEach(b => b.setAttribute("aria-pressed", String(S.shade === b.dataset.v)));

  const defs = TERRITORIES.filter(t => t.book === book && (t.group || "") === grp);
  const geo = defs.filter(t => t.type === "geographic");
  const num = {}; defs.forEach((t, i) => { num[t.id] = i + 1; });
  const {color, palette} = terrColors(geo);
  const st2t = {}, split = {};
  for (const t of geo) {
    for (const s of t.states) (st2t[s] = st2t[s] || []).push(t.id);
    for (const ss of (t.substates || [])) { (st2t[ss.state] = st2t[ss.state] || []).push(t.id); split[ss.state] = true; }
  }
  const rows = ROWS.filter(r => inScope(r) && r.book === book && (!grp || (groupOf(r) || "SMG Core") === grp));
  const byState = {};
  for (const r of rows) (byState[r.state] = byState[r.state] || []).push(r);
  const mst = Object.fromEntries(Object.keys(US_DATA.paths).map(s => [s, metrics(byState[s] || [])]));

  let defsSvg = `<defs>` +
    `<pattern id="hatchRed" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#FBE3E6"/><line x1="0" y1="0" x2="0" y2="7" stroke="#D41F37" stroke-width="3"/></pattern>` +
    `<pattern id="dotGray" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#F7F7F7"/><circle cx="3" cy="3" r="1" fill="#767676"/></pattern>`;
  const shapes = [], labels = [];
  const info = {};
  let nUncAcc = 0, nUncNone = 0, nMulti = 0, uncAccts = 0;
  const grad = {};
  for (const [st, [d, cx, cy, showLabel]] of Object.entries(US_DATA.paths)) {
    const ids = st2t[st] || [], m = mst[st];
    let fill, text = "", tcol = "#1C1C1C", cls = "st", kind;
    if (S.shade === "unc") {
      if (!m.n) { fill = "url(#dotGray)"; kind = "none"; }
      else {
        const share = m.unc / m.n * 100;
        const bin = share === 0 ? UNC_BINS[0] : UNC_BINS.slice(1).find(b => share <= b.max);
        fill = bin.f; tcol = bin.t; text = String(m.unc); kind = "unc";
      }
    } else if (!ids.length) {
      if (m.n) { fill = "url(#hatchRed)"; text = String(m.n); nUncAcc++; uncAccts += m.n; kind = "gap"; }
      else { fill = "url(#dotGray)"; nUncNone++; kind = "none"; }
    } else if (ids.length === 1) {
      const p = palette[color[ids[0]]]; fill = p.f; tcol = p.t; text = String(num[ids[0]]); kind = "terr";
    } else {
      const pa = palette[color[ids[0]]], pb = palette[color[ids[1]]], gid = "g-" + st;
      defsSvg += `<linearGradient id="${gid}" x1="0" y1="1" x2="1" y2="0"><stop offset="0.5" stop-color="${pa.f}"/><stop offset="0.5" stop-color="${pb.f}"/></linearGradient>`;
      fill = `url(#${gid})`; cls += " multi"; nMulti++; kind = "multi";
      text = ids.map(i => num[i]).join("/");
    }
    info[st] = {ids, m, kind};
    const name = US_DATA.names[st] || st;
    const aria = `${name}: ${kind === "gap" ? "no territory, " + plural(m.n, "account") : ids.length ? ids.map(i => TBY[i].name).join(" and ") : "no territory, no accounts"}`;
    if (st === "DC") {
      const x = cx + 26, y = cy + 14;
      shapes.push(`<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#555" stroke-width="1"/>` +
        `<circle class="${cls}${S.st === st ? " selected" : ""}" data-st="${st}" cx="${x}" cy="${y}" r="8" fill="${fill}" tabindex="0" role="button" aria-label="${esc(aria)}"/>`);
      labels.push(`<text x="${x}" y="${y + 3}" text-anchor="middle" fill="${tcol}" font-size="8">DC</text>`);
      continue;
    }
    shapes.push(`<path class="${cls}${S.st === st ? " selected" : ""}" data-st="${st}" d="${d}" fill="${fill}" tabindex="0" role="button" aria-label="${esc(aria)}"/>`);
    if (showLabel && text) labels.push(`<text x="${cx}" y="${cy + 3}" text-anchor="middle" fill="${tcol}">${esc(text)}</text>`);
  }
  defsSvg += `</defs>`;
  $("#maphost").innerHTML = `<svg viewBox="0 0 ${US_DATA.viewBox[0]} ${US_DATA.viewBox[1]}" role="group" aria-label="Map of the United States by ${LAYER_LABEL[mb]} territory">${defsSvg}${shapes.join("")}${labels.join("")}</svg>`;
  MAPINFO = {info, num, mb};

  /* legend */
  const bookM = metrics(rows);
  const terrRows = defs.map(t => {
    const mt = metrics(rows.filter(r => r.mterr === t.id));
    const draw = geo.includes(t);
    const p = draw ? palette[color[t.id]] : null;
    const sw = draw ? `<span class="sw" style="background:${p.f};color:${p.t}">${num[t.id]}</span>` : `<span class="sw">\u2014</span>`;
    const seats = (t.seats || 1) > 1 ? `, ${t.seats} AE seats` : "";
    return `<li>${sw}<button type="button" class="linkbtn" data-terr="${t.id}">${esc(t.name)}</button>` +
      `<span class="cnt">${plural(mt.n, "acct")}${seats}${draw ? "" : ", not drawn"}</span></li>`;
  });
  let leg = "";
  if (S.shade === "unc") {
    leg = `<h3>Share of accounts with ${S.role === "both" ? "neither an XP nor a CSC" : S.role === "xp" ? "no XP" : "no CSC"}</h3><ul>` +
      UNC_BINS.map(b => `<li><span class="sw" style="background:${b.f};color:${b.t}">#</span>${b.label}</li>`).join("") +
      `<li><span class="sw" style="background:radial-gradient(circle,#767676 1px,#F7F7F7 1.5px) 0 0/6px 6px"></span>No accounts in this book</li></ul>` +
      `<p class="cnt">The number on a state is its uncovered accounts.</p>`;
  } else {
    leg = `<h3>${LAYER_LABEL[mb]} territories</h3><ul>${terrRows.join("")}</ul>`;
  }
  leg += `<h3>Not covered</h3><ul>` +
    `<li><span class="sw" style="background:repeating-linear-gradient(45deg,#FBE3E6 0 3px,#D41F37 3px 6px)"></span><span>No ${LAYER_LABEL[mb]} territory, has accounts<br><span class="cnt">${plural(nUncAcc, "state")}, ${plural(uncAccts, "account")}. The number is accounts.</span></span></li>` +
    `<li><span class="sw" style="background:radial-gradient(circle,#767676 1px,#F7F7F7 1.5px) 0 0/6px 6px"></span><span>No territory, no accounts<br><span class="cnt">${plural(nUncNone, "state")}</span></span></li>` +
    `<li><span class="sw" style="background:linear-gradient(135deg,${palette[0].f} 50%,${palette[1].f} 50%);border-style:dashed"></span><span>Split or listed in two territories<br><span class="cnt">${plural(nMulti, "state")}, dashed outline. Numbers are the territories.${split.CA ? " CA is split NorCal and SoCal and is unresolved." : ""}</span></span></li></ul>`;
  $("#maplegend").innerHTML = leg;
}
let MAPINFO = null;

function tipHtml(st) {
  const x = MAPINFO && MAPINFO.info[st]; if (!x) return "";
  const m = x.m, name = US_DATA.names[st] || st;
  const terr = x.ids.length ? x.ids.map(i => esc(TBY[i].name)).join("<br>") : "No territory in this book";
  let h = `<b>${esc(name)}</b>${terr}<dl><dt>Accounts</dt><dd>${m.n}</dd>`;
  if (S.role !== "csc") h += `<dt>With XP</dt><dd>${m.xp}</dd>`;
  if (S.role !== "xp") h += `<dt>With CSC</dt><dd>${m.csc}</dd>`;
  if (S.role === "both") h += `<dt>With both</dt><dd>${m.both}</dd>`;
  h += `<dt>${S.role === "both" ? "With neither" : uncLabel()}</dt><dd>${m.unc}</dd></dl>`;
  return h;
}

/* View 3: territory cards */
function bucketInfo(g) {
  const b = BOOKS[g.meta.book] || "";
  const states = counts(g.rows, r => r.state).map(([s]) => s).join(", ");
  const t = {
    none: [`No ${b} territory`, `${states} are not listed in any ${b} territory.`],
    ambiguous: [`Ambiguous: more than one ${b} territory`, `${states} is listed in two ${b} territories, so the account is not assigned to either.`],
    substate_unassigned: [`${states} unassigned`, "NorCal or SoCal is not known. Fill data/ca_regions.csv to assign these accounts."],
    no_book: ["Segment has no book", "The account's segment is not State, Local ENT, Local SMG or Federal."],
    no_state: ["Blank state", "The account has no state."],
  }[g.meta.mstat] || ["Unassigned", ""];
  return {title: t[0], line: t[1]};
}
function chips(list, kind, max) {
  const shown = list.slice(0, max), rest = list.length - shown.length;
  return shown.map(([n, c]) => {
    const open = kind === "xp" ? OPEN_XP.has(n) : kind === "ae" ? OPEN_AE.has(n) : false;
    const sam = kind === "ae" && SAM_AE.has(n);
    return `<span class="chip${open ? " openc" : sam ? " sam" : ""}">${sam ? "SAM \u00b7 " : ""}${esc(n)}${open && !/\(open\)/i.test(n) ? " (open)" : ""} ${c}</span>`;
  }).join("") + (rest > 0 ? `<span class="chip more">+${rest} more</span>` : "");
}
function stateTable(rs) {
  const by = new Map();
  for (const r of rs) { if (!by.has(r.state)) by.set(r.state, []); by.get(r.state).push(r); }
  const head = `<th>State</th><th class="r">Accounts</th>` + (S.role !== "csc" ? `<th class="r">With XP</th>` : "") +
    (S.role !== "xp" ? `<th class="r">With CSC</th>` : "") + `<th class="r">${uncLabel()}</th>`;
  const body = [...by.entries()].map(([st, g]) => [st, metrics(g)]).sort((a, b) => b[1].n - a[1].n || a[0].localeCompare(b[0])).map(([st, m]) =>
    `<tr><td>${esc(US_DATA.names[st] || st || "No state")}</td><td class="r">${m.n}</td>` +
    (S.role !== "csc" ? `<td class="r">${m.xp}</td>` : "") + (S.role !== "xp" ? `<td class="r">${m.csc}</td>` : "") +
    `<td class="r${m.unc ? " none" : ""}">${m.unc}</td></tr>`).join("");
  return `<div class="tw"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}
function cardHtml(g, max, avg) {
  const m = g.m, t = g.meta.t, bucket = !!g.meta.bucket;
  const rs = g.rows, c = rs.filter(r => !r.alloc);
  const open = !bucket && m.n > 0 && (m.xp === 0 || m.openAe === m.n);
  const bi = bucket ? bucketInfo(g) : null;
  const sup = t && t.group ? (t.group === "SMG SD" ? "SD" : t.group === "SMG Edu" ? "Edu" : "") : "";
  const mm = t ? t.book === "local_mm" : g.meta.book === "local_mm";
  const tags = [];
  if (bucket) tags.push(`<span class="tag warn">\u26A0 Needs a territory</span>`);
  else {
    tags.push(`<span class="tag ${mm ? "mm" : "ent"}">${BOOKS[t.book]}</span>`);
    if (t.type === "named_accounts") tags.push(`<span class="tag plain">Named accounts, not geographic</span>`);
    if ((t.seats || 1) > 1) tags.push(`<span class="tag plain">${t.seats} AE seats share it</span>`);
    if (m.n === 0) tags.push(`<span class="tag warn">\u26A0 No accounts</span>`);
    if (open && m.xp === 0) tags.push(`<span class="tag openseat">Open: no XP assigned</span>`);
    if (m.openAe > 0) tags.push(`<span class="tag openseat">${plural(m.openAe, "account")} on an unconfirmed AE seat</span>`);
  }
  const states = counts(c, r => r.state).map(([s, n]) => `${s} ${n}`).join(", ");
  const covLine = [];
  if (S.role !== "csc") covLine.push(`${m.xp} with XP`);
  if (S.role !== "xp") covLine.push(`${m.csc} with CSC`);
  const ae = counts(c, r => r.person), xp = counts(c, r => xpOf(r)), cs = counts(c, r => cscOf(r));
  const mgr = counts(c, r => r.mg);
  const people =
    `<div class="prow"><span class="lab">Seat owner</span>${chips(ae, "ae", 4) || "\u2014"}</div>` +
    (S.role !== "csc" ? `<div class="prow"><span class="lab">XP</span>${chips(xp, "xp", 5) || "\u2014"}</div>` : "") +
    (S.role !== "xp" ? `<div class="prow"><span class="lab">CSC</span>${chips(cs, "csc", 5) || "None in the CS model"}${m.noRec ? `<span class="chip more">${m.noRec} not in the CS model</span>` : ""}</div>` +
      (mgr.length ? `<div class="prow"><span class="lab">CS manager</span>${chips(mgr, "mgr", 3)}</div>` : "") : "");
  const stat = (dt, n, extra) => `<div><dt>${dt}</dt><dd>${n}${extra ? ` <small>${extra}</small>` : ""}</dd></div>`;
  const gap = `<div class="gap${m.unc ? "" : " zero"}"><dt>${uncLabel()}</dt><dd>${m.unc} <small>${pct(m.unc, m.n)}%</small></dd></div>`;
  let cov;
  if (S.role === "both") cov = `<dl class="cov">${stat("With XP", m.xp, pct(m.xp, m.n) + "%")}${stat("With CSC", m.csc, pct(m.csc, m.n) + "%")}${stat("Both", m.both, pct(m.both, m.n) + "%")}${gap}</dl>`;
  else if (S.role === "xp") cov = `<dl class="cov two">${stat("With XP", m.xp, pct(m.xp, m.n) + "%")}${gap}</dl>`;
  else cov = `<dl class="cov two">${stat("With CSC", m.csc, pct(m.csc, m.n) + "%")}${gap}</dl>`;
  const barW = max ? Math.min(100, m.n / max * 100) : 0, tick = max ? Math.min(100, avg / max * 100) : 0;
  const id = bucket ? g.key.replace(/[^a-z0-9]+/gi, "-") : g.key;
  return `<article class="card${open ? " open" : ""}${bucket ? " bucket" : ""}${mm ? " mmc" : ""}${S.terr === g.key ? " target" : ""}" id="c-${id}">` +
    `<div class="top2"><span class="nm">${esc(bucket ? bi.title : t.name)}${sup ? `<sup>${sup}</sup>` : ""}</span>` +
    `<span class="ac">${plural(m.n, "acct")}</span></div>` +
    `<div class="tags">${tags.join("")}</div>` +
    (bucket ? `<p class="stline">${esc(bi.line)}</p>` : "") +
    `<div class="stline">${esc(states || "No accounts in this view")}${m.n ? " \u00b7 " + covLine.join(" \u00b7 ") : ""}${m.alloc ? ` \u00b7 +${m.alloc} allocated` : ""}</div>` +
    `<div class="bar" role="img" aria-label="${m.n} accounts; the average card has ${avg.toFixed(1)}"><i style="width:${barW.toFixed(1)}%"></i><u style="left:${tick.toFixed(1)}%"></u></div>` +
    `<div class="people">${people}</div>${cov}` +
    (m.n ? `<details class="acc"><summary>Show by state</summary>${stateTable(c)}</details>` : "") +
    `</article>`;
}
const SORTS = {
  n: (a, b) => b.m.n - a.m.n,
  xp: (a, b) => pct(a.m.xp, a.m.n) - pct(b.m.xp, b.m.n),
  csc: (a, b) => pct(a.m.csc, a.m.n) - pct(b.m.csc, b.m.n),
  unc: (a, b) => b.m.unc - a.m.unc,
  name: () => 0,
};
function renderCards() {
  $("#sort").value = S.sort;
  const nodeOk = r => !S.node || (S.node.startsWith("xp:") ? xpOf(r) === S.node.slice(3) : r.person === S.node.slice(3));
  const keyOf = r => r.mterr || `b:${r.book || "none"}:${r.mstat}`;
  const rows = ROWS.filter(inScope).filter(nodeOk);
  const groups = new Map();
  const add = (key, meta, r) => {
    if (!groups.has(key)) groups.set(key, {key, meta, rows: []});
    if (r) groups.get(key).rows.push(r);
  };
  if (!S.node) for (const t of TERRITORIES) if (SB.includes(t.book)) add(t.id, {t}, null);
  for (const r of rows) {
    if (r.mterr) add(r.mterr, {t: TBY[r.mterr]}, r);
    else add(keyOf(r), {bucket: true, book: r.book, mstat: r.mstat}, r);
  }
  let list = [...groups.values()];
  if (S.st && mapBook()) {
    const ml = mapBook(), mbk = layerBook(ml), grp = LAYER_GROUP[ml] || "";
    const keys = new Set(rows.filter(r => r.state === S.st && r.book === mbk && (!grp || (groupOf(r) || "SMG Core") === grp)).map(keyOf));
    for (const t of TERRITORIES) if (t.book === mbk && (t.group || "") === grp && (t.states.includes(S.st) || (t.substates || []).some(x => x.state === S.st))) keys.add(t.id);
    list = list.filter(g => keys.has(g.key));
  }
  if (S.terr) list = list.filter(g => g.key === S.terr);
  list.forEach(g => { g.m = metrics(g.rows); g.name = g.meta.bucket ? bucketInfo(g).title : g.meta.t.name; });
  const q = S.q.trim().toLowerCase();
  if (q) {
    const hay = g => {
      const t = g.meta.t;
      const parts = [g.name, t ? t.id + " " + t.states.join(" ") + " " + (t.substates || []).map(x => x.state + " " + x.region).join(" ") : ""];
      for (const r of g.rows) parts.push(r.state, r.person, r.cur, r.newxp, r.ct, r.cq, r.mg);
      return parts.join(" ").toLowerCase();
    };
    const words = q.split(/\s+/);
    list = list.filter(g => { const h = hay(g); return words.every(w => h.includes(w)); });
  }
  const sort = SORTS[S.sort] || SORTS.n;
  list.sort((a, b) => sort(a, b) || a.name.localeCompare(b.name));
  const max = Math.max(1, ...list.map(g => g.m.n));
  const avg = list.length ? sum(list, g => g.m.n) / list.length : 0;
  const af = [];
  if (S.node) af.push(["node", `${S.node.startsWith("xp:") ? "XP" : "AE"}: ${S.node.slice(3)}`]);
  if (S.st) af.push(["st", `Territories covering ${US_DATA.names[S.st] || S.st}`]);
  if (S.q.trim()) af.push(["q", `Search: ${S.q.trim()}`]);
  if (S.terr) af.push(["terr", `Territory: ${S.terr.startsWith("b:") ? S.terr : (TBY[S.terr] || {}).name}`]);
  $("#activef").innerHTML = af.map(([k, t]) => `<button type="button" class="afchip" data-clear="${k}" aria-label="Clear filter ${esc(t)}">${esc(t)}</button>`).join("");
  $("#cardcount").textContent = `${plural(list.length, "card")}, ${plural(sum(list, g => g.m.n), "account")}`;
  $("#cardhost").innerHTML = list.length ?
    list.map(g => cardHtml(g, max, avg)).join("") :
    `<p class="empty" style="grid-column:1/-1">No accounts match. ${S.st ? `No territory in this view covers ${esc(US_DATA.names[S.st] || S.st)}. ` : ""}Clear a filter above.</p>`;
}

/* Render */
function section(name, fn) {
  try { fn(); }
  catch (err) {
    const host = $("#" + name);
    if (host) host.innerHTML = `<p class="note">This section could not be drawn: ${esc(err.message)}</p>`;
  }
}
function render() {
  renderFilters();
  if ($("#q").value !== S.q) $("#q").value = S.q;
  section("kpis", renderKpis);
  section("flowhost", renderFlow);
  section("maphost", renderMap);
  section("cardhost", renderCards);
}

/* Events */
function wire() {
  document.addEventListener("click", e => {
    const f = e.target.closest("[data-f]");
    if (f) { set({[f.dataset.f]: f.dataset.v}); return; }
    const mbtn = e.target.closest("[data-mb]");
    if (mbtn) { set({mb: mbtn.dataset.mb}); return; }
    const sh = e.target.closest("#shadectl [data-v]");
    if (sh) { set({shade: sh.dataset.v}); return; }
    const t = e.target.closest("[data-terr]");
    if (t) { set({terr: t.dataset.terr, st: "", node: ""}, true); return; }
    const clr = e.target.closest("[data-clear]");
    if (clr) { set({[clr.dataset.clear]: ""}); return; }
    const node = e.target.closest("[data-node]");
    if (node) { const v = node.dataset.node; set({node: S.node === v ? "" : v, terr: "", st: ""}, S.node !== v); return; }
    const st = e.target.closest(".st[data-st]");
    if (st) { const v = st.dataset.st; set({st: S.st === v ? "" : v, terr: "", node: ""}, S.st !== v); }
  });
  document.addEventListener("keydown", e => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const el = e.target.closest(".st[data-st], [data-node]");
    if (el && el.tagName !== "BUTTON") { e.preventDefault(); el.dispatchEvent(new MouseEvent("click", {bubbles: true})); }
  });
  $("#sort").addEventListener("change", e => set({sort: e.target.value}));
  const qbox = $("#q");
  qbox.value = S.q;
  qbox.addEventListener("input", e => set({q: e.target.value}));
  const copy = $("#copylink");
  copy.addEventListener("click", () => {
    const done = ok => { copy.textContent = ok ? "Link copied" : "Copy the address bar"; setTimeout(() => { copy.textContent = "Copy link to this view"; }, 2200); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(location.href).then(() => done(true), () => done(false));
    else done(false);
  });
  $("#dq").addEventListener("toggle", () => { $("#dq").dataset.touched = "1"; });

  const tip = $("#tip");
  const show = (el, x, y) => {
    const st = el && el.dataset.st;
    if (!st) { tip.hidden = true; return; }
    tip.innerHTML = tipHtml(st); tip.hidden = false;
    const w = tip.offsetWidth;
    tip.style.left = Math.max(8, Math.min(x + 14, window.innerWidth - w - 8)) + "px";
    tip.style.top = Math.min(y + 14, window.innerHeight - tip.offsetHeight - 8) + "px";
  };
  const host = $("#maphost");
  host.addEventListener("pointermove", e => show(e.target.closest(".st"), e.clientX, e.clientY));
  host.addEventListener("pointerleave", () => { tip.hidden = true; });
  host.addEventListener("focusin", e => { const el = e.target.closest(".st"); if (el) { const b = el.getBoundingClientRect(); show(el, b.right, b.top); } });
  host.addEventListener("focusout", () => { tip.hidden = true; });
}

readUrl();
$("#asof").innerHTML = `Territory model as of ${esc(DASH.as_of)} | ${DASH.salesforce_as_of ? `Current XP and CSC from Salesforce, ${esc(DASH.salesforce_as_of)}` : "CS alignment doc joined by account name"} | <a href="#checks" id="dqlink"></a>`;
renderQuality();
render();
wire();
})();
