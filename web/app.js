// GroundTruth office dashboard (storyboards C, D, E). Plain JS, no build step.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const api = async (p, o) => { const r = await fetch(p, o); if (!r.ok) throw new Error(await r.text()); return r.json(); };
const NS = "http://www.w3.org/2000/svg";
let BP = null, FIND = [], LEVEL = "L3", SEL = null;
const STATE_TEXT = { confirmed: "Seen where planned", elsewhere: "Seen in the wrong place", never_ordered: "On the drawings, never ordered",
  ticket_only: "Signed for, never seen", in_store: "On site, still in the store yard", not_delivered: "Not delivered yet",
  unconfirmed: "Can’t confirm it’s on site" };
const SEV = { problem: "Problem", risk: "Will stall", blind_spot: "Can’t confirm", settled: "Looked wrong, is fine" };
const inr = v => v >= 1e7 ? `₹${(v / 1e7).toFixed(2)} cr` : v >= 1e5 ? `₹${(v / 1e5).toFixed(1)} lakh` : `₹${v.toLocaleString("en-IN")}`;
const fmtT = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${(s % 60).toFixed(1).padStart(4, "0")}`;

// ------------------------------------------------------------------ receipts
function rcUrl(r, w = 400) {
  const q = new URLSearchParams({ file: r.file, w });
  if (r.bbox) q.set("bbox", r.bbox.join(","));
  if (r.page) q.set("page", r.page);
  return "/api/receipt.png?" + q;
}
const isImg = f => /\.(jpe?g|png|pdf)$/i.test(f || "");
const where = r => r.t ? `${fmtT(r.t[0])}–${fmtT(r.t[1])}` : r.row ? (typeof r.row === "number" ? `row ${r.row}` : r.row) : "";
function thumbs(rs, n = 4) {
  return `<div class="thumbs">${rs.slice(0, n).map(r => isImg(r.file)
    ? `<div class="thumb"><img loading="lazy" src="${rcUrl(r, 300)}" data-big="${rcUrl(r, 1600)}" data-cap="${esc(r.file + " · " + (r.says || ""))}" alt="${esc(r.says)}"><div class="c">${esc(r.says)}</div></div>`
    : `<div class="thumb text"><div class="q">${esc(r.quote || r.says)}</div><div class="c">${esc(r.file)} ${esc(where(r))}</div></div>`).join("")}</div>`;
}
function rlist(rs) {
  return `<div class="rlist">${rs.map(r => {
    const ext = (r.file || "").split(".").pop().toLowerCase();
    const left = isImg(r.file) ? `<img loading="lazy" src="${rcUrl(r, 400)}" data-big="${rcUrl(r, 1600)}" data-cap="${esc(r.file + " · " + (r.says || ""))}" alt="">`
      : `<div class="q">${esc(r.quote || r.says)}</div>`;
    const audio = ext === "m4a" ? `<audio controls preload="none" src="/evidence/${esc(r.file)}#t=${r.t ? r.t[0] + "," + r.t[1] : 0}"></audio>` : "";
    return `<div class="r">${left}<div><div class="s">${r.id ? `<b>${esc(r.id)}</b> ` : ""}${esc(r.says || "")}</div><div class="f">${esc(r.file)} ${esc(where(r))}</div>${audio}</div></div>`;
  }).join("")}</div>`;
}
const conf = (c, h) => `<span class="conf">confidence <b>${Math.round(c * 100)}%</b>${h ? ' · <span class="human">needs a person</span>' : ""}</span>`;
document.addEventListener("click", e => {
  const img = e.target.closest("img[data-big]");
  if (img) { $("#lbimg").src = img.dataset.big; $("#lbcap").textContent = img.dataset.cap; $("#lightbox").style.display = "flex"; return; }
  if (e.target.closest("#lightbox")) $("#lightbox").style.display = "none";
});

// ------------------------------------------------------------------ drawer
function drawer(title, html) { $("#dtitle").textContent = title; $("#dbody").innerHTML = html; $("#drawer").classList.add("open"); $("#dbody").scrollTop = 0; }
$("#dclose").onclick = () => { $("#drawer").classList.remove("open"); SEL = null; if (BP) drawBlueprint(); };

async function openItem(tag) {
  SEL = "item:" + tag; if (location.hash.startsWith("#blueprint")) drawBlueprint();
  drawer(tag, `<div class="thinking">Reading ${esc(tag)}…</div>`);
  const r = await api("/api/item/" + encodeURIComponent(tag));
  const d = allItems().find(i => i.tag === tag) || {};
  drawer(`${tag} · ${d.item || ""}`, `<div class="ans">${esc(r.answer)}</div><div style="margin-top:8px">${conf(r.confidence, r.needs_human)}</div>
    <table class="kv"><tr><td>Planned</td><td>${esc(r.planned?.room || "")} · drawing ${esc(r.planned?.sheet || "")} · ${esc(r.planned?.model || "no PO")} ${esc(r.planned?.po || "")}</td></tr>
    <tr><td>Seen</td><td>${r.seen ? `${esc(r.seen.room)} · ${esc(r.seen.at)} · ${esc(r.seen.source)}` : '<span class="muted">not seen on site</span>'}</td></tr>
    ${(r.nameplates || []).map(n => `<tr><td>Nameplate</td><td>${esc(n.model || "")} · ${esc(n.serial || "")} · ${esc(n.at || "")}</td></tr>`).join("")}</table>
    <p style="margin:14px 0 6px"><button class="btn" data-show="${esc(tag)}">Show on blueprint</button></p>
    ${r.findings.filter(f => f.severity !== "settled").map(f => `<h2 style="margin:18px 0 6px;font-size:15px"><span class="pill ${f.severity}">${SEV[f.severity]}</span>${esc(f.title)}</h2><div class="muted" style="font-size:14px">${esc(f.answer)}</div>`).join("")}
    <h2 style="font-size:15px">Receipts</h2>${rlist(r.receipts)}`);
}
async function openRoom(room) {
  SEL = "room:" + room; if (location.hash.startsWith("#blueprint")) drawBlueprint();
  const r = await api("/api/room/" + encodeURIComponent(room));
  const cls = s => s === "here" ? "here" : s.startsWith("in store") ? "store" : s === "not on site" ? "none" : "away";
  drawer(`${room} · talking room`, `<div class="ans">${esc(r.answer)}</div>
    <table class="kv">${r.items.map(i => `<tr><td class="mono">${esc(i.tag)}</td><td>${esc(i.item)} <span class="st ${cls(i.status)}">${esc(i.status)}</span></td></tr>`).join("")}
    ${r.strangers.map(t => `<tr><td class="mono">${esc(t)}</td><td>planned elsewhere <span class="st away">here</span></td></tr>`).join("")}</table>
    <div class="qr"><img src="/api/qr/${esc(room)}.png?base=${encodeURIComponent(location.origin)}" alt="QR code for ${esc(room)}"><div class="muted" style="font-size:13px">Door sticker for ${esc(room)}. Scanning it opens this room on the phone. <a href="/m/room/${esc(room)}" target="_blank">Open phone view</a></div></div>
    ${r.findings.filter(f => f.severity !== "settled").map(f => `<h2 style="margin:18px 0 6px;font-size:15px"><span class="pill ${f.severity}">${SEV[f.severity]}</span>${esc(f.title)}</h2>`).join("")}
    <h2 style="font-size:15px">Receipts</h2>${rlist(r.receipts)}`);
}
function openFinding(id) {
  const f = FIND.find(x => x.id === id); if (!f) return;
  drawer(f.title, `<span class="pill ${f.severity}">${SEV[f.severity]}</span><div class="ans" style="margin-top:10px">${esc(f.answer)}</div><div style="margin-top:8px">${conf(f.confidence, f.needs_human && f.severity !== "settled")}</div>
    <p style="margin:14px 0 6px;display:flex;gap:8px">${f.tags[0] || f.rooms[0] ? `<button class="btn" data-show="${esc(f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">Show on blueprint</button>` : ""}
    ${f.action ? `<button class="btn primary" data-draft="${esc(f.id)}">Draft ${f.action.type === "draft_rfi" ? "RFI" : "email"} for approval</button>` : ""}</p>
    <h2 style="font-size:15px">Receipts</h2>${rlist(f.receipts)}`);
}

// ------------------------------------------------------------------ ask (storyboard D)
$("#askform").onsubmit = async e => {
  e.preventDefault();
  const q = $("#q").value.trim(); if (!q) return;
  drawer("Ask the site", `<div class="ans"><b>${esc(q)}</b></div><div class="thinking">Reading the site and checking every receipt… (15–50 s on the free tier)</div>`);
  try {
    const r = await api("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: q }) });
    const txt = esc(r.answer).replace(/\b(R\d+)\b/g, '<b style="color:#2563EB">$1</b>').replace(/\n/g, "<br>");
    drawer("Ask the site", `<div class="muted" style="font-size:13px;margin-bottom:6px">${esc(q)}</div><div class="ans">${txt}</div>
      <div style="margin-top:8px">${conf(r.confidence, r.needs_human)}</div>
      ${(r.flags || []).length ? `<div class="flags">⚠ ${r.flags.map(esc).join("<br>⚠ ")}</div>` : ""}
      ${(r.drafted_actions || []).length ? `<div class="flags">${r.drafted_actions.map(esc).join("<br>")} It is waiting on the Today page.</div>` : ""}
      ${r.playbook_used ? `<div class="muted" style="font-size:13px;margin-top:6px">Followed playbook ${esc(r.playbook_used)}</div>` : ""}
      <h2 style="font-size:15px">Receipts</h2>${rlist(r.receipts)}
      <div class="steps">${(r.steps || []).map(s => `${s.n}. ${esc(s.tool)}(${esc(JSON.stringify(s.args)).slice(0, 90)})`).join("<br>")}<br>${esc(r.model || "")} · ${r.model_calls ?? 0} model calls · ${r.seconds ?? 0} s${r.resumed_from_journal ? " · answered from the journal" : ""}</div>`);
    loadToday();
  } catch (err) { drawer("Ask the site", `<div class="flags">${esc(err.message)}</div>`); }
};

// ------------------------------------------------------------------ Today (storyboard C)
function findingCard(f) {
  const acts = [];
  if (f.action) acts.push(`<button class="btn primary" data-draft="${esc(f.id)}">Draft ${f.action.type === "draft_rfi" ? "RFI" : "email"}</button>`);
  if (f.tags[0] || f.rooms[0]) acts.push(`<button class="btn" data-show="${esc(f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">Show where</button>`);
  acts.push(`<button class="btn" data-finding="${esc(f.id)}">Receipts</button>`);
  return `<div class="card"><div class="t"><span class="pill ${f.severity}">${SEV[f.severity]}</span>${esc(f.title)}</div>
    <div class="a">${esc(f.answer)}</div><div class="side">${acts.join("")}${conf(f.confidence, f.needs_human && f.severity !== "settled")}</div>${thumbs(f.receipts)}</div>`;
}
async function loadToday() {
  const [find, tom, acts, mis] = await Promise.all([api("/api/findings"), api("/api/tomorrow"), api("/api/actions"), api("/api/missions")]);
  FIND = find.findings;
  const waiting = acts.actions.filter(a => a.status === "awaiting_approval");
  const problems = FIND.filter(f => f.severity === "problem"), blind = FIND.filter(f => f.severity === "blind_spot"), settled = FIND.filter(f => f.severity === "settled");
  const nav = $('#nav a[data-p="today"]'); nav.innerHTML = `Today${waiting.length + tom.stalls.length ? `<span class="n">${waiting.length + tom.stalls.length}</span>` : ""}`;
  const d = new Date(tom.date + "T00:00");
  $("#today").innerHTML = `<h1>Tonight, before ${d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "short" })}</h1>
    <p class="sub">${tom.stalls.length} of tomorrow’s ${tom.stalls.length + tom.ready.length} tasks will stall. ${waiting.length} ${waiting.length === 1 ? "decision is" : "decisions are"} waiting for you.</p>
    <div class="stats"><div class="stat amber"><b>${tom.stalls.length}</b><span>tasks will stall tomorrow</span></div>
      <div class="stat blue"><b>${waiting.length}</b><span>waiting for your approval</span></div>
      <div class="stat red"><b>${problems.length}</b><span>problems on site</span></div>
      <div class="stat violet"><b>${blind.length}</b><span>things we can’t confirm</span></div></div>
    <h2>Will stall tomorrow <span class="count">${tom.stalls.length}</span></h2>
    ${tom.findings.map(f => `<div class="card"><div class="t"><span class="pill risk">Will stall</span>${esc(f.title.replace(" will stall tomorrow", ""))}</div>
      <ul>${f.reasons.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
      <div class="side"><button class="btn" data-show="${esc(f.tags.find(t => allItems().some(i => i.tag === t && i.state !== "confirmed")) || f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">Show where</button><button class="btn" data-finding="${esc(f.id)}">Receipts</button></div>${thumbs(f.receipts)}</div>`).join("")}
    ${tom.ready.length ? `<div class="ready">Ready tomorrow: ${tom.ready.map(esc).join(", ")}. The equipment is where the task needs it.</div>` : ""}
    <h2>Waiting for your approval <span class="count">${waiting.length}</span><span class="hint">Nothing is sent until you approve it. Each action runs once.</span></h2>
    ${waiting.length ? waiting.slice().reverse().map(a => `<div class="card"><div class="t"><span class="pill waiting">${esc(a.kind)}</span>${esc(a.subject)}</div>
      <div class="a">To ${esc(a.to || "site team")} · ${esc(a.id)}</div><div class="mail">${esc(a.body)}</div>
      <div class="side"><button class="btn ok" data-act="${a.id}" data-v="approve">Approve and send</button><button class="btn no" data-act="${a.id}" data-v="reject">Reject</button></div></div>`).join("")
      : `<div class="empty">Nothing waiting. Drafts appear here when you ask GroundTruth to write to a vendor, or click “Draft RFI” on a problem.</div>`}
    <h2>Problems on site <span class="count">${problems.length}</span></h2>${problems.map(findingCard).join("")}
    <h2>Can’t confirm <span class="count">${blind.length}</span><span class="hint">Missions on the site team’s phones: ${mis.missions.length}</span></h2>${blind.map(findingCard).join("")}
    <details class="settled"><summary>${settled.length} things looked wrong but the evidence says they’re fine</summary>${settled.map(findingCard).join("")}</details>`;
}
document.addEventListener("click", async e => {
  const a = e.target.closest("[data-act]");
  if (a) { a.disabled = true; await api(`/api/actions/${a.dataset.act}/${a.dataset.v}`, { method: "POST" }); loadToday(); return; }
  const d = e.target.closest("[data-draft]");
  if (d) { d.disabled = true; const r = await api(`/api/findings/${encodeURIComponent(d.dataset.draft)}/draft`, { method: "POST" }); d.textContent = "Drafted, see approvals"; loadToday(); return; }
  const f = e.target.closest("[data-finding]");
  if (f) { openFinding(f.dataset.finding); return; }
  const s = e.target.closest("[data-show]");
  if (s) {
    const tag = s.dataset.show, room = s.dataset.room, it = tag && allItems().find(i => i.tag === tag);
    location.hash = it ? `#blueprint&item=${encodeURIComponent(tag)}` : room ? `#blueprint&room=${encodeURIComponent(room)}` : "#blueprint";
  }
});

// ------------------------------------------------------------------ Blueprint
const el = (tag, attrs = {}, parent) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; };
let VB = { x: -2, y: -3, w: 64, h: 42 };
const setVB = () => $("#bp").setAttribute("viewBox", `${VB.x} ${VB.y} ${VB.w} ${VB.h}`);
const allItems = () => BP ? Object.values(BP.levels).flatMap(l => l.items) : [];
function levelOfRoom(r) { for (const [k, L] of Object.entries(BP.levels)) if (L.rooms.some(x => x.id === r)) return k; return "L1"; }
function drawFloors() {
  $("#floors").innerHTML = ["L1", "L2", "L3", "L4"].map(lv => {
    const L = BP.levels[lv]; const bad = L.items.filter(i => i.problem).length + L.rooms.filter(r => r.blind).length;
    return `<button class="${lv === LEVEL ? "on" : ""}" data-lv="${lv}">${lv}${bad ? '<span class="d"></span>' : ""}</button>`;
  }).join("");
  $$("#floors button").forEach(b => b.onclick = () => { LEVEL = b.dataset.lv; drawFloors(); drawBlueprint(); });
}
function drawBlueprint() {
  const svg = $("#bp"); svg.innerHTML = "";
  const L = BP.levels[LEVEL];
  el("defs", {}, svg).innerHTML = `<pattern id="haze" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="1" fill="#6941C612"/><line x1="0" y1="0" x2="0" y2="1" stroke="#6941C6" stroke-opacity=".45" stroke-width=".22"/></pattern>
    <marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#D92D20"/></marker>`;
  el("rect", { x: -.3, y: -.3, width: L.size[0] + .6, height: L.size[1] + .6, fill: "#fff", stroke: "#344054", "stroke-width": .35 }, svg);
  const cap = el("text", { x: 0, y: -1.2, fill: "#667085", "font-size": 1.05 }, svg); cap.textContent = `${LEVEL} · drawing ${L.sheet} · ${L.size[0]} × ${L.size[1]} m`;
  const gR = el("g", {}, svg), gB = el("g", {}, svg), gI = el("g", {}, svg), gP = el("g", {}, svg);
  for (const r of L.rooms) {
    const [x, y, w, h] = r.rect;
    const g = el("g", { class: "room" + (r.store ? " store" : "") + (SEL === "room:" + r.id ? " sel" : ""), "data-room": r.id }, gR);
    el("rect", { class: "r", x, y, width: w, height: h }, g);
    el("text", { x: x + .6, y: y + h - 1.6, fill: "#101828", "font-size": 1.3, "font-weight": 700 }, g).textContent = r.id;
    el("text", { x: x + .6, y: y + h - .7, fill: "#667085", "font-size": .72 }, g).textContent = r.name.toLowerCase().replace(/^\w/, c => c.toUpperCase());
    if (r.blind) {
      el("rect", { class: "haze", x, y, width: w, height: h }, gB);
      el("text", { x: x + w / 2, y: y + h * .38, fill: "#6941C6", "font-size": .95, "text-anchor": "middle", "font-weight": 700 }, gB)
        .textContent = r.days_silent >= 7 ? `No eyes for ${r.days_silent} days` : "Can’t confirm";
    }
    if (r.mission) {
      const p = el("g", { transform: `translate(${x + w - 1.8},${y + 2.4})` }, gP);
      el("path", { d: "M0 0 C-1 -1 -1 -2.2 0 -2.3 C1 -2.2 1 -1 0 0Z", fill: "#F79009" }, p);
      el("circle", { cx: 0, cy: -1.5, r: .35, fill: "#fff" }, p);
    }
    const inStore = L.store.filter(i => i.room === r.id);
    inStore.forEach((i, k) => {
      el("rect", { x: x + .6, y: y + 1 + k * 1.5, width: 1, height: 1, fill: "#fff", stroke: "#F79009", "stroke-width": .12, "stroke-dasharray": ".3 .2" }, g);
      el("text", { x: x + 2, y: y + 1.8 + k * 1.5, fill: "#B54708", "font-size": .8 }, g).textContent = `${i.tag} in store since ${i.at.slice(5, 10)}`;
    });
  }
  const drawItem = (it, rect, cls) => {
    const [x, y, w, h] = rect;
    const g = el("g", { class: `item ${cls}` + (SEL === "item:" + it.tag ? " sel" : ""), "data-tag": it.tag }, gI);
    el("rect", { class: "b", x, y, width: w, height: h, rx: .12 }, g);
    const fits = it.tag.length * .48 < w;
    if (!fits) g.classList.add("out");
    const above = !fits && w < 2 && /[02468]$/.test(it.tag);
    el("text", { class: "t", x: x + w / 2, y: fits ? y + h / 2 + .28 : above ? y - .4 : y + h + .9, "text-anchor": "middle" }, g).textContent = it.tag;
    return g;
  };
  for (const it of L.items) {
    const ghost = it.state === "elsewhere";
    drawItem(it, it.rect, ghost ? "ghost" : it.state);
    const [x, y, w, h] = it.rect;
    if (it.state === "never_ordered") el("text", { x: x + w / 2, y: y - .8, fill: "#D92D20", "font-size": .8, "font-weight": 700, "text-anchor": "middle" }, gP).textContent = "Missing: never ordered";
    if (ghost && it.seen_level !== LEVEL) el("text", { x: x + w / 2, y: y + h + 1.9, fill: "#D92D20", "font-size": .8, "font-weight": 700, "text-anchor": "middle" }, gP).textContent = `Actually in ${it.seen.room} (${it.seen_level}) ↓`;
  }
  for (const it of allItems().filter(i => i.state === "elsewhere" && i.seen_level === LEVEL)) {
    const [x, y, w, h] = it.seen_rect;
    drawItem(it, it.seen_rect, "elsewhere");
    el("text", { x: x + w / 2, y: y + h + 1.1, fill: "#D92D20", "font-size": .8, "font-weight": 700, "text-anchor": "middle" }, gP)
      .textContent = L.items.includes(it) ? "Seen here" : `Belongs in ${it.room} (${levelOfRoom(it.room)}) ↑`;
    if (L.items.includes(it)) { const [px, py, pw, ph] = it.rect; el("path", { class: "arrow", d: `M${px + pw / 2} ${py + ph / 2} Q ${(px + x) / 2} ${Math.min(py, y) - 4} ${x + w / 2} ${y + h / 2}` }, gP); }
  }
  setVB();
}
(function () {
  const svg = $("#bp"); let drag = null;
  svg.addEventListener("wheel", e => { e.preventDefault(); const r = svg.getBoundingClientRect(), k = e.deltaY > 0 ? 1.15 : 1 / 1.15;
    const s = Math.max(VB.w / r.width, VB.h / r.height), px = VB.x + (e.clientX - r.left - (r.width - VB.w / s) / 2) * s, py = VB.y + (e.clientY - r.top - (r.height - VB.h / s) / 2) * s;
    if (VB.w * k < 6 || VB.w * k > 130) return; VB = { x: px - (px - VB.x) * k, y: py - (py - VB.y) * k, w: VB.w * k, h: VB.h * k }; setVB(); }, { passive: false });
  svg.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, vb: { ...VB }, moved: false }; });
  window.addEventListener("pointermove", e => {
    if (drag) { const r = svg.getBoundingClientRect(), s = Math.max(VB.w / r.width, VB.h / r.height), dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true; VB = { ...drag.vb, x: drag.vb.x - dx * s, y: drag.vb.y - dy * s }; setVB(); }
    const t = $("#tip"), it = e.target.closest && e.target.closest("#bp [data-tag]"), rm = e.target.closest && e.target.closest("#bp [data-room]");
    if (!it && !rm) { t.style.display = "none"; return; }
    if (it) { const d = allItems().find(i => i.tag === it.dataset.tag); t.innerHTML = `<b>${esc(d.tag)}</b> ${esc(d.item)}<br>${esc(STATE_TEXT[d.state])}${d.titles.length ? "<br>" + d.titles.map(esc).join("<br>") : ""}`; }
    else { const r = BP.levels[LEVEL].rooms.find(x => x.id === rm.dataset.room); t.innerHTML = `<b>${esc(r.id)}</b> ${esc(r.name)}<br>Last evidence from inside: ${esc(r.last_evidence || "none")}`; }
    t.style.display = "block"; t.style.left = e.clientX + 14 + "px"; t.style.top = e.clientY + 12 + "px";
  });
  window.addEventListener("pointerup", e => {
    if (drag && !drag.moved && svg.contains(e.target)) { const it = e.target.closest("[data-tag]"), rm = e.target.closest("[data-room]");
      if (it) openItem(it.dataset.tag); else if (rm) openRoom(rm.dataset.room); }
    drag = null;
  });
})();

// ------------------------------------------------------------------ Payments (storyboard E)
async function loadPayments() {
  const r = await api("/api/payments");
  const t = k => r.pos.reduce((a, o) => a + o[k], 0);
  $("#payments").innerHTML = `<h1>Payments</h1><p class="sub">What Amber is told before releasing a payment: value verified on site, value to hold and why. Amber asks the same over MCP with <span class="mono">payment_check</span>.</p>
    <div class="stats"><div class="stat"><b>${inr(t("ordered_inr"))}</b><span>ordered</span></div><div class="stat blue"><b>${inr(t("verified_inr"))}</b><span>verified on site</span></div>
      <div class="stat red"><b>${inr(t("hold_inr"))}</b><span>to hold</span></div><div class="stat"><b>${inr(t("not_delivered_inr"))}</b><span>not delivered yet</span></div></div>
    <table class="pay"><tr><th>PO</th><th>Vendor</th><th class="num">Ordered</th><th class="num">Verified</th><th class="num">Hold</th><th>Why</th></tr>
    ${r.pos.map(o => `<tr class="row" data-po="${esc(o.po)}"><td class="mono">${esc(o.po)}</td><td>${esc(o.vendor.replace(" (fictional)", ""))}</td><td class="num">${inr(o.ordered_inr)}</td>
      <td class="num">${inr(o.verified_inr)}</td><td class="num ${o.hold_inr ? "hold" : ""}">${o.hold_inr ? inr(o.hold_inr) : "–"}</td>
      <td>${esc([...o.units.filter(u => u.verdict === "hold").map(u => u.why), ...(o.do_not_pay_tickets.length ? [`don’t pay duplicate ${o.do_not_pay_tickets.join(", ")}`] : []),
        ...(o.not_delivered_inr ? [`${o.units.filter(u => u.verdict === "not_delivered").map(u => u.tag).join(", ")} not delivered yet`] : [])].join("; ") || "All verified")}</td></tr>`).join("")}</table>`;
  $$("tr.row").forEach(tr => tr.onclick = async () => {
    const p = await api("/api/payments?po=" + encodeURIComponent(tr.dataset.po));
    const o = p.pos[0];
    drawer(`${o.po} · payment check`, `<div class="ans">${esc(p.answer)}</div><div style="margin-top:8px">${conf(p.confidence, p.needs_human)}</div>
      <table class="kv">${o.units.map(u => `<tr><td class="mono">${esc(u.tag)}</td><td>${inr(u.value_inr)} · <span class="st ${u.verdict === "verified" ? "here" : u.verdict === "hold" ? "away" : "none"}">${u.verdict.replace("_", " ")}</span> ${esc(u.why)}</td></tr>`).join("")}</table>
      <h2 style="font-size:15px">Receipts</h2>${rlist(p.receipts)}`);
  });
}

// ------------------------------------------------------------------ Skills
async function loadSkills() {
  const r = await api("/api/playbooks");
  const tools = ["ask", "site_state", "room_brief", "find_issues", "find_items", "tomorrow", "deliveries", "po_status", "payment_check", "schedule", "search_evidence", "missions", "propose_action"];
  $("#skills").innerHTML = `<h1>Skills</h1><p class="sub">The tools Amber can call over MCP, and the playbooks GroundTruth learned from jobs it solved. A playbook is used only after a person approves it.</p>
    <h2>Playbooks <span class="count">${r.playbooks.length}</span></h2>
    ${r.playbooks.length ? r.playbooks.map(p => `<div class="card"><div class="t"><span class="pill ${p.approved ? "settled" : "waiting"}">${p.approved ? "Approved" : "Waiting"}</span>${esc(p.name)}</div>
      <div class="a">Learned from: “${esc(p.example)}”</div><div class="steps" style="grid-column:1">${p.steps.map((s, i) => `${i + 1}. ${esc(s.tool)}(${esc(JSON.stringify(s.args))})`).join("<br>")}</div>
      <div class="side">${p.approved ? "" : `<button class="btn ok" data-pb="${p.id}">Approve playbook</button>`}</div></div>`).join("")
      : `<div class="empty">No playbooks yet. Ask GroundTruth a new kind of multi-step job (e.g. “Draft an email to the vendor about the missing pump”) and it proposes one here.</div>`}
    <h2>Tools Amber can call <span class="count">${tools.length}</span></h2><div class="skills">${tools.map(t => `<div class="tool">${t}</div>`).join("")}</div>`;
  $$("[data-pb]").forEach(b => b.onclick = async () => { await api(`/api/playbooks/${b.dataset.pb}/approve`, { method: "POST" }); loadSkills(); });
}

// ------------------------------------------------------------------ routing
async function route() {
  const h = new URLSearchParams(location.hash.slice(1).replace(/^(\w+)&?/, "p=$1&"));
  const p = h.get("p") || "today";
  $$(".page").forEach(x => x.classList.toggle("on", x.id === "p-" + p));
  $$("#nav a").forEach(a => a.classList.toggle("on", a.dataset.p === p));
  if (p === "blueprint") {
    const it = h.get("item") && allItems().find(i => i.tag === h.get("item"));
    if (h.get("level")) LEVEL = h.get("level"); else if (it) LEVEL = it.state === "elsewhere" ? it.seen_level : levelOfRoom(it.room);
    else if (h.get("room")) LEVEL = levelOfRoom(h.get("room"));
    drawFloors(); drawBlueprint();
  }
  if (p === "payments") await loadPayments();
  if (p === "skills") loadSkills();
  // deep links (demos, screenshots): #blueprint&item=CH-2, #blueprint&room=P-301, #payments&po=PO-121
  if (h.get("item")) openItem(h.get("item"));
  if (h.get("room")) openRoom(h.get("room"));
  if (h.get("po")) { const tr = document.querySelector(`tr.row[data-po="${h.get("po")}"]`); if (tr) tr.click(); }
  return h;
}
window.onhashchange = route;
(async function boot() {
  BP = await api("/api/blueprint");
  await loadToday();
  const h = await route();
  if (h.get("ask")) { $("#q").value = h.get("ask"); $("#askform").requestSubmit(); }
})();
