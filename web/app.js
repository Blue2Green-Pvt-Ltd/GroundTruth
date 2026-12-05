// GroundTruth office dashboard. Plain JS, no build step. Data comes from the same tools as the MCP server.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const NS = "http://www.w3.org/2000/svg";
const api = async (p, opt) => { const r = await fetch(p, opt); if (!r.ok) throw new Error(await r.text()); return r.json(); };

let BP = null, FIND = [], LEVEL = "L3", SEL = null;
const LAYERS = { planned: true, seen: true, problems: true, blind: true, missions: true };
const LAYER_NAMES = { planned: "Planned", seen: "Seen", problems: "Problems", blind: "Blind spots", missions: "Missions" };
const STATE_TEXT = {
  confirmed: "Seen where the drawing wants it", elsewhere: "Seen in the wrong place", never_ordered: "Missing: on the drawing, on no PO",
  ticket_only: "Signed for, never seen", in_store: "On site, still in the store yard", not_delivered: "Not delivered yet",
  unconfirmed: "Can't confirm: vendor says delivered, no ticket or photo",
};

// ------------------------------------------------------------------ receipts
function rcUrl(r, w = 600) {
  const q = new URLSearchParams({ file: r.file, w });
  if (r.bbox) q.set("bbox", r.bbox.join(","));
  if (r.page) q.set("page", r.page);
  return "/api/receipt.png?" + q;
}
function where(r) {
  if (r.t) return `${fmtT(r.t[0])}–${fmtT(r.t[1])}`;
  if (r.row) return typeof r.row === "number" ? `row ${r.row}` : r.row;
  if (r.page) return `p.${r.page}`;
  return "";
}
const fmtT = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${(s % 60).toFixed(1).padStart(4, "0")}`;
function rcCard(r) {
  const f = r.file || "", ext = f.split(".").pop().toLowerCase();
  let body;
  if (["jpg", "jpeg", "png", "pdf"].includes(ext)) body = `<img loading="lazy" src="${rcUrl(r)}" data-big="${rcUrl(r, 1600)}" data-cap="${esc(f + " " + where(r) + " · " + (r.says || ""))}">`;
  else if (ext === "m4a") body = `<div class="q">“${esc(r.quote || r.says)}”</div><audio controls preload="none" src="/evidence/${esc(f)}#t=${r.t ? r.t[0] + "," + r.t[1] : 0}"></audio>`;
  else body = `<div class="q">${esc(r.quote || r.says)}</div>`;
  return `<div class="rc">${body}<div><div class="c">${r.id ? `<b>${r.id}</b> ` : ""}${esc(r.says || "")}</div><div class="f">${esc(f)} ${esc(where(r))}</div></div></div>`;
}
const rcStrip = rs => `<div class="rcpts">${rs.map(rcCard).join("")}</div>`;
const rcList = rs => `<div class="rlist">${rs.map(rcCard).join("")}</div>`;
function confBar(c, human) {
  const k = c >= .8 ? "" : c >= .55 ? "mid" : "low";
  return `<div class="conf">confidence ${Math.round(c * 100)}% <span class="bar ${k}"><i style="width:${c * 100}%"></i></span>${human ? '<span class="human">needs a person</span>' : ""}</div>`;
}
document.addEventListener("click", e => {
  const img = e.target.closest(".rc img");
  if (img) { $("#lbimg").src = img.dataset.big; $("#lbcap").textContent = img.dataset.cap; $("#lightbox").style.display = "flex"; }
  if (e.target.closest("#lightbox")) $("#lightbox").style.display = "none";
});

// ------------------------------------------------------------------ blueprint
const el = (tag, attrs = {}, parent) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; };
let VB = { x: -3, y: -5, w: 66, h: 45 };
function setVB() { $("#bp").setAttribute("viewBox", `${VB.x} ${VB.y} ${VB.w} ${VB.h}`); }

function allItems() { return Object.values(BP.levels).flatMap(l => l.items); }

function renderBlueprint() {
  const svg = $("#bp"); svg.innerHTML = "";
  const L = BP.levels[LEVEL];
  $("#levelTitle").textContent = `${LEVEL} · sheet ${L.sheet} · ${L.size[0]} × ${L.size[1]} m`;
  const defs = el("defs", {}, svg);
  defs.innerHTML = `
    <pattern id="g1" width="1" height="1" patternUnits="userSpaceOnUse"><path d="M1 0H0V1" fill="none" stroke="#5cc8ff" stroke-opacity=".07" stroke-width=".04"/></pattern>
    <pattern id="g6" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="url(#g1)"/><path d="M6 0H0V6" fill="none" stroke="#5cc8ff" stroke-opacity=".16" stroke-width=".06"/></pattern>
    <pattern id="haze" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="1" fill="#9b8cff18"/><line x1="0" y1="0" x2="0" y2="1" stroke="#9b8cff" stroke-opacity=".55" stroke-width=".28"/></pattern>
    <marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#ff4d5e"/></marker>`;
  el("rect", { x: -30, y: -30, width: 130, height: 100, fill: "url(#g6)" }, svg);
  el("rect", { x: -.4, y: -.4, width: L.size[0] + .8, height: L.size[1] + .8, fill: "none", stroke: "#7cc4ff", "stroke-width": .5 }, svg);
  const t = el("text", { x: 0, y: -1.6, fill: "#7f9bbd", "font-size": 1.2 }, svg); t.textContent = `KESTREL DC-1 · ${LEVEL} · AS PLANNED vs AS SEEN · ${BP.today}`;
  const gRooms = el("g", {}, svg), gBlind = el("g", {}, svg), gGhost = el("g", {}, svg), gItems = el("g", {}, svg),
        gProb = el("g", {}, svg), gPins = el("g", {}, svg);
  for (const r of L.rooms) {
    const [x, y, w, h] = r.rect;
    const g = el("g", { class: "room" + (r.store ? " store" : "") + (SEL === "room:" + r.id ? " sel" : ""), "data-room": r.id }, gRooms);
    el("rect", { class: "r", x, y, width: w, height: h }, g);
    const a = el("text", { x: x + .6, y: y + h - 1.75, fill: "#9fd8ff", "font-size": 1.5, "font-weight": 700 }, g); a.textContent = r.id;
    const b = el("text", { x: x + .6, y: y + h - .7, fill: "#7f9bbd", "font-size": .8 }, g); b.textContent = r.name.toUpperCase();
    if (r.blind && LAYERS.blind) {
      el("rect", { class: "haze", x, y, width: w, height: h }, gBlind);
      const n = el("text", { x: x + w / 2, y: y + h * .38, fill: "#c6bdff", "font-size": 1.1, "text-anchor": "middle", "font-weight": 700 }, gBlind);
      n.textContent = r.days_silent != null && r.days_silent >= 7 ? `NO EYES FOR ${r.days_silent} DAYS` : "CAN'T CONFIRM";
    }
    if (r.mission && LAYERS.missions) {
      const p = el("g", { class: "pin", transform: `translate(${x + w - 2.2},${y + 2.6})` }, gPins);
      el("circle", { class: "ring", cx: 0, cy: 0, r: .9 }, p);
      el("path", { d: "M0 0 C-1.1 -1 -1.1 -2.3 0 -2.4 C1.1 -2.3 1.1 -1 0 0Z" }, p);
      el("circle", { cx: 0, cy: -1.55, r: .38, fill: "#061428" }, p);
    }
    const inStore = L.store.filter(i => i.room === r.id);
    if (inStore.length) {
      const hd = el("text", { x: x + .6, y: y + 1.6, fill: "#ffd27a", "font-size": .8, "font-weight": 700 }, g); hd.textContent = "IN STORE, NOT INSTALLED";
      inStore.forEach((i, k) => {
        el("rect", { x: x + .6, y: y + 2.3 + k * 1.5, width: 1.1, height: 1.1, fill: "none", stroke: "#ffb020", "stroke-width": .12, "stroke-dasharray": ".3 .2" }, g);
        const tt = el("text", { x: x + 2.1, y: y + 3.15 + k * 1.5, fill: "#ffd27a", "font-size": .85 }, g); tt.textContent = `${i.tag} · seen ${i.at.slice(5, 10)}`;
      });
    }
  }
  const items = L.items;
  for (const it of items) {
    const [x, y, w, h] = it.rect;
    const ghost = it.state === "elsewhere";
    const cls = ghost ? "ghost" : it.state;
    if ((ghost || it.state !== "confirmed") && !LAYERS.planned && cls === "ghost") continue;
    if (it.state === "confirmed" && !LAYERS.seen) continue;
    const g = el("g", { class: `item ${cls}` + (SEL === "item:" + it.tag ? " sel" : ""), "data-tag": it.tag }, ghost ? gGhost : gItems);
    el("rect", { class: "b", x, y, width: w, height: h, rx: .12 }, g);
    const tx = el("text", { class: "t", x: x + w / 2, y: y + h / 2 + .22, "text-anchor": "middle" }, g); tx.textContent = it.tag;
    if (it.tag.length * .5 > w) { tx.setAttribute("y", y + h + .85); tx.setAttribute("style", "fill:#e8f3ff"); }
    if (it.state === "never_ordered") {
      const m = el("text", { x: x + w / 2, y: y - .9, fill: "#ff9aa4", "font-size": .85, "text-anchor": "middle", "font-weight": 700 }, g); m.textContent = "MISSING · NEVER ORDERED";
    }
    if (ghost && it.seen_level !== LEVEL) {
      const m = el("text", { x: x + w / 2, y: y + h + 1.6, fill: "#ff9aa4", "font-size": .85, "text-anchor": "middle", "font-weight": 700 }, gProb);
      m.textContent = `SEEN IN ${it.seen.room} (${it.seen_level}) ↓`;
    }
    if (it.problem && LAYERS.problems) badge(gProb, x + w, y, it.tag);
  }
  // seen-here-but-planned-elsewhere (same or other level)
  for (const it of allItems().filter(i => i.state === "elsewhere" && i.seen_level === LEVEL)) {
    if (!LAYERS.seen) continue;
    const [x, y, w, h] = it.seen_rect;
    const g = el("g", { class: "item elsewhere" + (SEL === "item:" + it.tag ? " sel" : ""), "data-tag": it.tag }, gItems);
    el("rect", { class: "b", x, y, width: w, height: h, rx: .12 }, g);
    const tx = el("text", { class: "t", x: x + w / 2, y: y + h / 2 + .22, "text-anchor": "middle" }, g); tx.textContent = it.tag;
    const m = el("text", { x: x + w / 2, y: y + h + 1, fill: "#ff9aa4", "font-size": .85, "text-anchor": "middle", "font-weight": 700 }, gProb);
    m.textContent = it.seen_level === LEVEL && items.includes(it) ? "SEEN HERE" : `PLANNED FOR ${it.room} (${levelOfRoom(it.room)}) ↑`;
    if (LAYERS.problems) badge(gProb, x + w, y, it.tag);
    if (items.includes(it) && LAYERS.problems) {
      const [px, py, pw, ph] = it.rect;
      el("path", { class: "arrow", d: `M${px + pw / 2} ${py + ph / 2} Q ${(px + x) / 2} ${Math.min(py, y) - 4} ${x + w / 2} ${y + h / 2}` }, gProb);
    }
  }
  setVB();
}
function levelOfRoom(r) { for (const [k, L] of Object.entries(BP.levels)) if (L.rooms.some(x => x.id === r)) return k; return "?"; }
function badge(g, x, y, tag) {
  const b = el("g", { class: "badge-bang item", "data-tag": tag }, g);
  el("circle", { cx: x, cy: y, r: .55 }, b);
  const t = el("text", { x, y: y + .22, "text-anchor": "middle" }, b); t.textContent = "!";
}

// zoom + pan
(function () {
  const svg = $("#bp"); let drag = null;
  const pt = e => { const r = svg.getBoundingClientRect(); const s = Math.max(VB.w / r.width, VB.h / r.height);
    return { x: VB.x + (e.clientX - r.left - (r.width - VB.w / s) / 2) * s, y: VB.y + (e.clientY - r.top - (r.height - VB.h / s) / 2) * s, s }; };
  svg.addEventListener("wheel", e => { e.preventDefault(); const p = pt(e), k = e.deltaY > 0 ? 1.15 : 1 / 1.15;
    if (VB.w * k < 6 || VB.w * k > 140) return;
    VB = { x: p.x - (p.x - VB.x) * k, y: p.y - (p.y - VB.y) * k, w: VB.w * k, h: VB.h * k }; setVB(); }, { passive: false });
  svg.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, vb: { ...VB }, moved: false }; });
  window.addEventListener("pointermove", e => {
    if (drag) { const r = svg.getBoundingClientRect(), s = Math.max(VB.w / r.width, VB.h / r.height);
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 4) { drag.moved = true; svg.classList.add("drag"); }
      VB = { ...drag.vb, x: drag.vb.x - dx * s, y: drag.vb.y - dy * s }; setVB(); }
    tip(e);
  });
  window.addEventListener("pointerup", e => {
    svg.classList.remove("drag");
    if (drag && !drag.moved && e.target.closest && svg.contains(e.target)) {
      const it = e.target.closest("[data-tag]"), rm = e.target.closest("[data-room]");
      if (it) showItem(it.dataset.tag); else if (rm) showRoom(rm.dataset.room);
    }
    drag = null;
  });
  $$(".zoom button").forEach(b => b.onclick = () => {
    const z = b.dataset.z; if (z === "fit") VB = { x: -3, y: -5, w: 66, h: 45 };
    else { const k = z === "in" ? 1 / 1.3 : 1.3; const cx = VB.x + VB.w / 2, cy = VB.y + VB.h / 2; VB = { x: cx - VB.w * k / 2, y: cy - VB.h * k / 2, w: VB.w * k, h: VB.h * k }; }
    setVB(); });
})();
function tip(e) {
  const t = $("#tip"), it = e.target.closest && e.target.closest("#bp [data-tag]"), rm = e.target.closest && e.target.closest("#bp [data-room]");
  if (!it && !rm) { t.style.display = "none"; return; }
  let h;
  if (it) { const d = allItems().find(i => i.tag === it.dataset.tag);
    h = `<b>${esc(d.tag)}</b> ${esc(d.item)}<br>${esc(STATE_TEXT[d.state] || d.state)}${d.seen ? `<br><span class="muted">last seen ${esc(d.seen.room)} · ${esc(d.seen.at)} · ${esc(d.seen.source)}</span>` : ""}${d.titles.length ? "<br>" + d.titles.map(x => `<span style="color:#ff9aa4">• ${esc(x)}</span>`).join("<br>") : ""}`; }
  else { const r = BP.levels[LEVEL].rooms.find(x => x.id === rm.dataset.room);
    h = `<b>${esc(r.id)}</b> ${esc(r.name)}<br><span class="muted">last evidence from inside: ${esc(r.last_evidence || "none")}</span>${r.issues ? `<br><span style="color:#ff9aa4">${r.issues} open findings</span>` : ""}${r.mission ? `<br><span style="color:#ffd60a">Mission: ${esc(r.mission)}</span>` : ""}`; }
  const box = $(".canvas").getBoundingClientRect();
  t.innerHTML = h; t.style.display = "block"; t.style.left = (e.clientX - box.left + 16) + "px"; t.style.top = (e.clientY - box.top + 12) + "px";
}

// ------------------------------------------------------------------ building stack
function renderStack() {
  const s = $("#stack"); s.innerHTML = "";
  ["L4", "L3", "L2", "L1"].forEach((lv, i) => {
    const L = BP.levels[lv]; if (!L) return;
    const issues = L.items.filter(x => x.problem).length + L.rooms.filter(r => r.blind).length;
    const d = document.createElement("div"); d.className = "slab" + (lv === LEVEL ? " on" : ""); d.style.top = (i * 62 - 12) + "px";
    d.innerHTML = `<svg viewBox="-1 -1 62 38"><rect class="outline" x="0" y="0" width="60" height="36" fill="#0f2f5c88" stroke="#4b87c9" stroke-width=".8"/>${L.rooms.map(r =>
      `<rect x="${r.rect[0]}" y="${r.rect[1]}" width="${r.rect[2]}" height="${r.rect[3]}" fill="${r.blind ? "#9b8cff44" : "none"}" stroke="#4b87c9" stroke-width=".4"/>`).join("")}${L.items.filter(x => x.problem).map(x =>
      `<circle cx="${x.rect[0] + x.rect[2] / 2}" cy="${x.rect[1] + x.rect[3] / 2}" r="1.6" fill="#ff4d5e"/>`).join("")}</svg>`;
    d.onclick = () => go(lv);
    s.appendChild(d);
    const lab = document.createElement("div"); lab.className = "slab-label" + (lv === LEVEL ? " on" : ""); lab.style.top = (i * 62 + 40) + "px";
    lab.innerHTML = `${lv}${issues ? `<span class="n">● ${issues}</span>` : ""}`; lab.onclick = () => go(lv);
    s.appendChild(lab);
  });
}
function go(lv) { LEVEL = lv; renderStack(); renderBlueprint(); }

function renderLayers() {
  $("#layers").innerHTML = Object.keys(LAYERS).map(k => `<label class="${LAYERS[k] ? "on" : ""}" data-l="${k}">${LAYER_NAMES[k]}</label>`).join("");
  $$("#layers label").forEach(l => l.onclick = () => { LAYERS[l.dataset.l] = !LAYERS[l.dataset.l]; renderLayers(); renderBlueprint(); });
}

// ------------------------------------------------------------------ panel: detail
function tab(name) { $$("#tabs button").forEach(b => b.classList.toggle("on", b.dataset.tab === name)); $$(".tab").forEach(t => t.classList.toggle("on", t.id === "tab-" + name)); }
$$("#tabs button").forEach(b => b.onclick = () => { tab(b.dataset.tab); if (b.dataset.tab === "approvals") loadApprovals(); if (b.dataset.tab === "skills") loadSkills(); });

function findingCard(f, opts = {}) {
  const btns = [];
  if (f.tags.length || f.rooms.length) btns.push(`<button class="btn" data-show="${esc(f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">Show on blueprint</button>`);
  if (f.action) btns.push(`<button class="btn" data-draft="${esc(f.id)}">Draft ${f.action.type === "draft_rfi" ? "RFI" : "action"} for approval</button>`);
  return `<div class="card ${f.severity}"><div class="t"><span class="sev ${f.severity}">${f.severity.replace("_", " ")}</span>${esc(f.title)}</div>
    <div class="a">${esc(f.answer)}</div>${confBar(f.confidence, f.needs_human && f.severity !== "settled")}${rcStrip(f.receipts)}<div class="btns">${btns.join("")}</div></div>`;
}
document.addEventListener("click", async e => {
  const s = e.target.closest("[data-show]");
  if (s) { const tag = s.dataset.show, room = s.dataset.room;
    const it = tag && allItems().find(i => i.tag === tag);
    if (it) { go(it.state === "elsewhere" ? it.seen_level : levelOfRoom(it.room)); showItem(tag); }
    else if (room && room !== "undefined") { go(levelOfRoom(room)); showRoom(room); } }
  const d = e.target.closest("[data-draft]");
  if (d) { d.disabled = true; const r = await api(`/api/findings/${encodeURIComponent(d.dataset.draft)}/draft`, { method: "POST" }); d.textContent = r.answer.split(".")[0]; refreshCounts(); }
});

async function showItem(tag) {
  SEL = "item:" + tag; renderBlueprint(); tab("detail");
  $("#tab-detail").innerHTML = `<div class="thinking">Reading ${esc(tag)}</div>`;
  const r = await api("/api/item/" + encodeURIComponent(tag));
  const d = allItems().find(i => i.tag === tag) || {};
  $("#tab-detail").innerHTML = `<h2><span class="id">${esc(tag)}</span> ${esc(d.item || "")}</h2>
    <div class="ans">${esc(r.answer)}${confBar(r.confidence, r.needs_human)}</div>
    <h4>Two sites</h4><table class="items">
      <tr><td>Planned</td><td>${esc(r.planned?.room || "")} · ${esc(r.planned?.sheet || "")} · ${esc(r.planned?.model || "no PO")} · ${esc(r.planned?.po || "")}</td></tr>
      <tr><td>Seen</td><td>${r.seen ? `${esc(r.seen.room)} · ${esc(r.seen.at)} · ${esc(r.seen.source)}` : '<span class="muted">not seen</span>'}</td></tr>
      ${(r.nameplates || []).map(n => `<tr><td>Nameplate</td><td>${esc(n.model || "")} · ${esc(n.serial || "")} · ${esc(n.at || "")}</td></tr>`).join("")}
    </table>
    ${r.findings.length ? `<h4>Findings</h4>${r.findings.map(f => findingCard(f)).join("")}` : ""}
    <h4>Receipts</h4>${rcList(r.receipts)}`;
}
async function showRoom(room) {
  SEL = "room:" + room; renderBlueprint(); tab("detail");
  const r = await api("/api/room/" + encodeURIComponent(room));
  const stCls = s => s === "here" ? "here" : s.startsWith("in store") ? "store" : s === "not on site" ? "none" : "away";
  $("#tab-detail").innerHTML = `<h2><span class="id">${esc(room)}</span> talking room</h2>
    <div class="ans">${esc(r.answer)}${confBar(r.confidence, r.needs_human)}</div>
    <h4>Should hold</h4><table class="items">${r.items.map(i => `<tr><td>${esc(i.tag)}</td><td>${esc(i.item)}</td><td><span class="st ${stCls(i.status)}">${esc(i.status)}</span></td></tr>`).join("")}
    ${r.strangers.map(t => `<tr><td>${esc(t)}</td><td>planned elsewhere</td><td><span class="st away">here</span></td></tr>`).join("")}</table>
    <div class="qr"><img src="/api/qr/${esc(room)}.png?base=${encodeURIComponent(location.origin)}"><div class="muted small">Door sticker for ${esc(room)}. Scan it and the room tells you what should be here, what's missing and what's next.<br><a style="color:#5cc8ff" href="/m/room/${esc(room)}" target="_blank">Open phone view</a></div></div>
    ${r.findings.length ? `<h4>Findings</h4>${r.findings.map(f => findingCard(f)).join("")}` : ""}
    <h4>Receipts</h4>${rcList(r.receipts)}`;
}

// ------------------------------------------------------------------ panel: board, tomorrow, approvals, ask, skills
function renderBoard() {
  const order = [["problem", "Problems"], ["risk", "Tomorrow's risks"], ["blind_spot", "Blind spots: can't confirm"], ["settled", "Settled: looked wrong, evidence says fine"]];
  $("#tab-board").innerHTML = order.map(([k, t]) => {
    const fs = FIND.filter(f => f.severity === k);
    return fs.length ? `<h4>${t} · ${fs.length}</h4>${fs.map(f => findingCard(f)).join("")}` : "";
  }).join("");
}
async function renderTomorrow() {
  const r = await api("/api/tomorrow");
  const ok = r.receipts.filter(x => x.file === "schedule.csv");
  $("#tab-tomorrow").innerHTML = `<h2>Tomorrow's failures, tonight</h2><div class="muted">${esc(r.date)} · ${r.stalls.length} will stall · ${r.ready.length} look ready</div>
    ${r.findings.map(f => `<div class="task"><span class="x">✗</span><div><b>${esc(f.title)}</b><ul>${f.reasons.map(x => `<li>${esc(x)}</li>`).join("")}</ul>${rcStrip(f.receipts)}</div></div>`).join("")}
    ${ok.map(x => `<div class="task"><span class="ok">✓</span><div>${esc(x.says)}<div class="muted small">equipment is where the task needs it</div></div></div>`).join("")}`;
}
async function loadApprovals() {
  const r = await api("/api/actions");
  $("#tab-approvals").innerHTML = `<h2>Approval queue</h2><div class="muted small">Nothing irreversible happens until a person approves it here. Each action runs once.</div>` +
    (r.actions.length ? r.actions.slice().reverse().map(a => `<div class="card ${a.status === "done" ? "settled" : a.status === "rejected" ? "problem" : "risk"}">
      <div class="t"><span class="status ${a.status}">${a.status.replace("_", " ")}</span> ${esc(a.kind.toUpperCase())} · ${esc(a.subject)}</div>
      <div class="a">To: ${esc(a.to || "(site team)")} · ${esc(a.id)}${a.finding ? " · " + esc(a.finding) : ""}</div>
      <div class="mail">${esc(a.body)}</div>
      ${a.status === "awaiting_approval" ? `<div class="btns"><button class="btn ok" data-act="${a.id}" data-v="approve">Approve and send</button><button class="btn no" data-act="${a.id}" data-v="reject">Reject</button></div>` : ""}</div>`).join("")
      : `<div class="muted" style="margin-top:14px">No drafted actions yet. Ask GroundTruth to draft one, or use “Draft RFI” on a finding.</div>`);
  $$("[data-act]").forEach(b => b.onclick = async () => { b.disabled = true; await api(`/api/actions/${b.dataset.act}/${b.dataset.v}`, { method: "POST" }); loadApprovals(); refreshCounts(); });
}
async function refreshCounts() {
  const r = await api("/api/actions"); const n = r.actions.filter(a => a.status === "awaiting_approval").length;
  $("#apprN").textContent = n || "";
}
const EXAMPLES = ["Can we commission the L3 chilled water loop tomorrow?", "What did the storekeeper say about the pumps, in English?",
  "List everything we have paid for or signed for that nobody has seen on site.", "Draft an email to Polar Kinetics about the pump that did not arrive.",
  "What's the serial number of CRAH-302?"];
$("#examples").innerHTML = EXAMPLES.map(q => `<button>${esc(q)}</button>`).join("");
$$("#examples button").forEach(b => b.onclick = () => { $("#q").value = b.textContent; });
$("#send").onclick = async () => {
  const q = $("#q").value.trim(); if (!q) return;
  $("#send").disabled = true;
  $("#answer").innerHTML = `<div class="thinking">Planning, reading the site, checking every receipt</div>`;
  try {
    const r = await api("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: q }) });
    const txt = esc(r.answer).replace(/\b(R\d+)\b/g, '<b style="color:#5cc8ff">$1</b>').replace(/\n/g, "<br>");
    $("#answer").innerHTML = `<h4>Answer</h4><div class="ans">${txt}${confBar(r.confidence, r.needs_human)}
      ${r.flags && r.flags.length ? `<div class="flags">⚠ ${r.flags.map(esc).join("<br>⚠ ")}</div>` : ""}
      ${r.drafted_actions && r.drafted_actions.length ? `<div class="flags">${r.drafted_actions.map(esc).join("<br>")} → see Approvals</div>` : ""}
      ${r.playbook_used ? `<div class="muted small">Followed playbook ${esc(r.playbook_used)}</div>` : ""}</div>
      <div class="steps">${(r.steps || []).map(s => `<div>${s.n}. ${esc(s.tool)}(${esc(JSON.stringify(s.args)).slice(0, 120)})</div>`).join("")}
      <div>${esc(r.model || "")} · ${r.model_calls ?? 0} model calls · ${r.tokens ? r.tokens.in + " in / " + r.tokens.out + " out tokens" : ""} · ${r.seconds ?? 0} s${r.resumed_from_journal ? " · from journal" : ""}</div></div>
      <h4>Receipts</h4>${rcList(r.receipts)}`;
  } catch (e) { $("#answer").innerHTML = `<div class="flags">${esc(e.message)}</div>`; }
  $("#send").disabled = false; refreshCounts();
};
async function loadSkills() {
  const r = await api("/api/playbooks");
  const tools = ["site_state", "room_brief", "find_issues", "tomorrow", "deliveries", "po_status", "schedule", "search_evidence", "missions", "propose_action"];
  const pbs = r.playbooks, H = Math.max(tools.length * 34, pbs.length * 60) + 40;
  const ty = i => 30 + i * 34, py = i => 40 + i * 60;
  let svg = `<svg viewBox="0 0 430 ${H}"><g>`;
  svg += `<g class="node"><rect x="4" y="${H / 2 - 18}" width="92" height="36" rx="6"/><text x="50" y="${H / 2 + 4}" text-anchor="middle" font-weight="700">GroundTruth</text></g>`;
  tools.forEach((t, i) => { svg += `<path class="edge" d="M96 ${H / 2} C130 ${H / 2} 120 ${ty(i)} 150 ${ty(i)}"/><g class="node"><rect x="150" y="${ty(i) - 12}" width="118" height="24" rx="4"/><text x="158" y="${ty(i) + 4}">${t}</text></g>`; });
  pbs.forEach((p, i) => {
    const used = [...new Set(p.steps.map(s => s.tool))];
    used.forEach(u => { const k = tools.indexOf(u); if (k >= 0) svg += `<path class="edge" d="M268 ${ty(k)} C300 ${ty(k)} 290 ${py(i)} 314 ${py(i)}" stroke="${p.approved ? "#3ddc97" : "#ffb020"}" stroke-opacity=".6"/>`; });
    svg += `<g class="node pb ${p.approved ? "" : "pending"}"><rect x="314" y="${py(i) - 20}" width="112" height="40" rx="6"/><text x="320" y="${py(i) - 3}">${esc(p.name).slice(0, 19)}</text><text x="320" y="${py(i) + 12}" fill="${p.approved ? "#8ff0c3" : "#ffd27a"}" font-size="10">${p.approved ? "approved" : "awaiting approval"}</text></g>`;
  });
  svg += "</g></svg>";
  $("#tab-skills").innerHTML = `<h2>Skill tree</h2><div class="muted small">Built-in tools, plus playbooks it learned from jobs it solved. A playbook is used only after a person approves it.</div><div class="skills">${svg}</div>` +
    pbs.map(p => `<div class="card ${p.approved ? "settled" : "risk"}"><div class="t">${esc(p.name)} <span class="muted small">${esc(p.id)}</span></div><div class="a">Learned from: “${esc(p.example)}”</div>
      <div class="steps">${p.steps.map((s, i) => `<div>${i + 1}. ${esc(s.tool)}(${esc(JSON.stringify(s.args))})</div>`).join("")}</div>
      ${p.approved ? "" : `<div class="btns"><button class="btn ok" data-pb="${p.id}">Approve playbook</button></div>`}</div>`).join("");
  $$("[data-pb]").forEach(b => b.onclick = async () => { await api(`/api/playbooks/${b.dataset.pb}/approve`, { method: "POST" }); loadSkills(); });
}

// ------------------------------------------------------------------ boot
async function boot() {
  [BP, { findings: FIND }] = await Promise.all([api("/api/blueprint"), api("/api/findings")]);
  $("#today").textContent = "· today " + BP.today;
  const c = BP.counts;
  $("#chips").innerHTML = `<span class="chip problem"><b>${c.problem || 0}</b>problems</span><span class="chip risk"><b>${c.risk || 0}</b>stall tomorrow</span>
    <span class="chip blind"><b>${c.blind_spot || 0}</b>can't confirm</span><span class="chip settled"><b>${c.settled || 0}</b>settled</span>`;
  const m = await api("/api/missions");
  $("#missions").innerHTML = m.missions.map(x => `<div class="mission" data-room="${esc(x.room)}"><b>${esc(x.room)}</b> ${esc(x.ask)}<div class="stake">settles ${esc(x.why)} · ₹${(x.stake_inr / 1e5).toFixed(1)} lakh of equipment</div></div>`).join("") || '<div class="muted small">Nothing needs a photo.</div>';
  $$(".mission").forEach(x => x.onclick = () => { go(levelOfRoom(x.dataset.room)); showRoom(x.dataset.room); });
  renderLayers(); renderStack(); renderBlueprint(); renderBoard(); renderTomorrow(); refreshCounts();
  $("#tab-detail").innerHTML = `<h2>Two sites, one gap</h2><div class="ans">Click any room or piece of equipment on the blueprint. Red is wrong, hollow red is missing, haze is where GroundTruth can't see. Every answer carries its receipts.</div>
    <h4>Biggest problems</h4>${FIND.filter(f => f.severity === "problem").slice(0, 3).map(f => findingCard(f)).join("")}`;
}
// Deep links (for demos and screenshots): #level=L1&item=CH-2&room=P-301&tab=board&ask=question
async function deepLink() {
  const h = new URLSearchParams(location.hash.slice(1));
  if (h.get("level")) go(h.get("level"));
  if (h.get("item")) { const it = allItems().find(i => i.tag === h.get("item")); if (it && !h.get("level")) go(it.state === "elsewhere" ? it.seen_level : levelOfRoom(it.room)); await showItem(h.get("item")); }
  if (h.get("room")) { if (!h.get("level")) go(levelOfRoom(h.get("room"))); await showRoom(h.get("room")); }
  if (h.get("tab")) { tab(h.get("tab")); if (h.get("tab") === "approvals") loadApprovals(); if (h.get("tab") === "skills") loadSkills(); }
  if (h.get("ask")) { tab("ask"); $("#q").value = h.get("ask"); $("#send").click(); }
}
boot().then(deepLink);
