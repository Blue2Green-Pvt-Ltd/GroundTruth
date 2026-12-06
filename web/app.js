// GroundTruth office app. Plain JS, no build step; every number comes from the API.
// ?still shows every screen in its final state, without motion (screenshots, video frames)
const STILL = new URLSearchParams(location.search).has("still");
if (STILL) document.documentElement.classList.add("still");
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const api = async (p, o) => { const r = await fetch(p, o); if (!r.ok) throw new Error(await r.text()); return r.json(); };
const NS = "http://www.w3.org/2000/svg";
const inr = v => v >= 1e7 ? `₹${(v / 1e7).toFixed(2)} cr` : v >= 1e5 ? `₹${(v / 1e5).toFixed(1)} lakh` : `₹${Math.round(v).toLocaleString("en-IN")}`;
const fmtT = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${(s % 60).toFixed(1).padStart(4, "0")}`;
const day = d => new Date(d + "T00:00");
const fmtDay = (d, o = { weekday: "short", day: "numeric", month: "short" }) => day(d).toLocaleDateString("en-GB", o);

const I = {
  dashboard: '<rect x="3.5" y="3.5" width="7" height="9" rx="2"/><rect x="13.5" y="3.5" width="7" height="5" rx="2"/><rect x="13.5" y="11.5" width="7" height="9" rx="2"/><rect x="3.5" y="15.5" width="7" height="5" rx="2"/>',
  tonight: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
  blueprint: '<path d="M12 3.5l8.5 4.7-8.5 4.7-8.5-4.7z"/><path d="M3.5 12.4l8.5 4.7 8.5-4.7"/><path d="M3.5 16.4l8.5 4.7 8.5-4.7"/>',
  payments: '<path d="M6.5 4.5h11M6.5 9h11M9 4.5c4.4 0 6.3 1.8 6.3 4.5s-2.3 4.6-6.3 4.6H7.5l7.5 6.9"/>',
  approvals: '<rect x="3.5" y="4" width="17" height="16" rx="3"/><path d="M3.5 13.5h4.5l1.5 2.5h5l1.5-2.5h4.5"/><path d="M9 8.6l2 2 4-4"/>',
  skills: '<circle cx="6" cy="6.5" r="2.5"/><circle cx="18" cy="6.5" r="2.5"/><circle cx="12" cy="17.5" r="2.5"/><path d="M8.3 7.6l2.6 7.6M15.7 7.6l-2.6 7.6M8.5 6.5h7"/>',
  arrow: '<path d="M7 17L17 7M9 7h8v8"/>',
  alert: '<path d="M12 4.5l8.5 15h-17z"/><path d="M12 10.5v4M12 17.2v.3"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  eyeoff: '<path d="M3.5 3.5l17 17"/><path d="M10.4 6.2A9 9 0 0 1 21 12s-.9 1.6-2.6 3.2M6.7 6.9C4.6 8.4 3 12 3 12s3.4 6 9 6c1.4 0 2.6-.3 3.7-.9"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  x: '<path d="M7 7l10 10M17 7L7 17"/>',
  pin: '<path d="M12 21s-6.5-6.2-6.5-11A6.5 6.5 0 0 1 18.5 10c0 4.8-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
  mail: '<rect x="3.5" y="5.5" width="17" height="13" rx="2.5"/><path d="M4 7l8 6 8-6"/>',
};
const ico = (n, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${I[n]}</svg>`;
const SEVICO = { problem: "alert", risk: "clock", blind_spot: "eyeoff", settled: "check" };
const SEVTXT = { problem: "Problem", risk: "Will stall", blind_spot: "Can’t confirm", settled: "Looked wrong, is fine" };
const PAGES = [["dashboard", "Dashboard"], ["tonight", "Tonight"], ["blueprint", "Blueprint"], ["payments", "Payments"], ["approvals", "Approvals"], ["skills", "Skills"]];
let BP = null, FIND = [], LEVEL = "L3", SEL = null, DASH = null;

// ------------------------------------------------------------------ rail
function buildRail(badges = {}) {
  $$("#rail a.nav, #rail .spacer, #rail .site").forEach(x => x.remove());
  $("#rail").insertAdjacentHTML("beforeend", PAGES.map(([k, l]) => `<a class="nav" href="#${k}" data-p="${k}" aria-label="${l}">${ico(k)}${badges[k] ? `<span class="badge">${badges[k]}</span>` : ""}<span class="lbl">${l}</span></a>`).join("")
    + `<div class="spacer"></div><div class="site" title="Amber connects over MCP">MCP</div>`);
  markRail();
}
function markRail() { const p = (location.hash.slice(1).split("&")[0]) || "dashboard"; $$("#rail a.nav").forEach(a => a.classList.toggle("on", a.dataset.p === p)); }

// ------------------------------------------------------------------ receipts, sheet, lightbox
function rcUrl(r, w = 400) { const q = new URLSearchParams({ file: r.file, w }); if (r.bbox) q.set("bbox", r.bbox.join(",")); if (r.page) q.set("page", r.page); return "/api/receipt.png?" + q; }
const isImg = f => /\.(jpe?g|png|pdf)$/i.test(f || "");
const where = r => r.t ? `${fmtT(r.t[0])}–${fmtT(r.t[1])}` : r.row ? (typeof r.row === "number" ? `row ${r.row}` : r.row) : "";
const thumbs = (rs, n = 4) => `<div class="thumbs">${rs.filter(r => isImg(r.file)).slice(0, n).map(r =>
  `<div class="thumb"><img loading="lazy" src="${rcUrl(r, 260)}" data-big="${rcUrl(r, 1600)}" data-cap="${esc(r.file + " · " + (r.says || ""))}" alt="${esc(r.says)}"></div>`).join("")}</div>`;
const rlist = rs => `<div class="rl">${rs.map(r => {
  const left = isImg(r.file) ? `<img loading="lazy" src="${rcUrl(r)}" data-big="${rcUrl(r, 1600)}" data-cap="${esc(r.file + " · " + (r.says || ""))}" alt="">` : `<div class="q">${esc(r.quote || r.says)}</div>`;
  const audio = /\.m4a$/i.test(r.file) ? `<audio controls preload="none" src="/evidence/${esc(r.file)}#t=${r.t ? r.t[0] + "," + r.t[1] : 0}"></audio>` : "";
  return `<div class="r">${left}<div><div class="s">${r.id ? `<b>${esc(r.id)}</b> ` : ""}${esc(r.says || "")}</div><div class="f">${esc(r.file)} ${esc(where(r))}</div>${audio}</div></div>`; }).join("")}</div>`;
const conf = (c, h) => `<span class="conf"><span class="m"><i style="width:${Math.round(c * 100)}%"></i></span>${Math.round(c * 100)}%${h ? ' · <span class="human">needs a person</span>' : ""}</span>`;
function sheet(kind, title, html) { $("#skind").textContent = kind; $("#stitle").textContent = title; $("#sbody").innerHTML = html; $("#sbody").scrollTop = 0; $("#sheet").classList.add("open"); $("#scrim").classList.add("on"); }
function closeSheet() { $("#sheet").classList.remove("open"); $("#scrim").classList.remove("on"); if (SEL) { SEL = null; if ($("#p-blueprint").classList.contains("on")) drawBlueprint(); } }
$("#sclose").onclick = closeSheet; $("#scrim").onclick = closeSheet;
document.addEventListener("keydown", e => { if (e.key === "Escape") closeSheet(); if (e.key === "/" && document.activeElement !== $("#q")) { e.preventDefault(); $("#q").focus(); } });
document.addEventListener("click", e => {
  const img = e.target.closest("img[data-big]");
  if (img) { $("#lbimg").src = img.dataset.big; $("#lbcap").textContent = img.dataset.cap; $("#lightbox").style.display = "flex"; return; }
  if (e.target.closest("#lightbox")) $("#lightbox").style.display = "none";
});
function countUp(root) {
  $$("[data-count]", root).forEach(el => {
    const to = +el.dataset.count, fmt = el.dataset.fmt, t0 = performance.now(), dur = 700;
    const f = v => fmt === "inr" ? inr(v) : fmt === "pct" ? Math.round(v) + "%" : Math.round(v);
    if (STILL || matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = f(to); return; }
    const step = t => { const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3); el.textContent = f(to * e); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  });
}

// ------------------------------------------------------------------ detail sheets
async function openItem(tag) {
  SEL = "item:" + tag; if ($("#p-blueprint").classList.contains("on")) drawBlueprint();
  sheet("Equipment", tag, `<div class="thinking">Reading ${esc(tag)}</div>`);
  const r = await api("/api/item/" + encodeURIComponent(tag));
  const d = allItems().find(i => i.tag === tag) || {};
  sheet("Equipment", `${tag} · ${d.item || ""}`, `<div class="ans">${esc(r.answer)}</div><div style="margin-top:10px">${conf(r.confidence, r.needs_human)}</div>
    <table class="kv"><tr><td>Planned</td><td>${esc(r.planned?.room || "")} · drawing ${esc(r.planned?.sheet || "")} · ${esc(r.planned?.model || "no PO")} ${esc(r.planned?.po || "")}</td></tr>
    <tr><td>Seen</td><td>${r.seen ? `${esc(r.seen.room)} · ${esc(r.seen.at)} · ${esc(r.seen.source)}` : '<span class="muted">not seen on site</span>'}</td></tr>
    ${(r.nameplates || []).map(n => `<tr><td>Nameplate</td><td>${esc(n.model || "")} · ${esc(n.serial || "")} · ${esc(n.at || "")}</td></tr>`).join("")}</table>
    <div style="margin-top:14px"><button class="btn" data-show="${esc(tag)}">${ico("blueprint")}Show on blueprint</button></div>
    ${r.findings.filter(f => f.severity !== "settled").map(f => `<div class="sub">${SEVTXT[f.severity]}: ${esc(f.title)}</div><div class="muted" style="font-size:13px">${esc(f.answer)}</div>`).join("")}
    <div class="sub">Receipts</div>${rlist(r.receipts)}`);
}
async function openRoom(room) {
  SEL = "room:" + room; if ($("#p-blueprint").classList.contains("on")) drawBlueprint();
  const r = await api("/api/room/" + encodeURIComponent(room));
  const pill = s => s === "here" ? "ok" : s.startsWith("in store") ? "warn" : s === "not on site" ? "neutral" : "bad";
  sheet("Talking room", room, `<div class="ans">${esc(r.answer)}</div>
    <table class="kv">${r.items.map(i => `<tr><td class="mono">${esc(i.tag)}</td><td>${esc(i.item)} <span class="pill ${pill(i.status)}">${esc(i.status)}</span></td></tr>`).join("")}
    ${r.strangers.map(t => `<tr><td class="mono">${esc(t)}</td><td>planned elsewhere <span class="pill bad">here</span></td></tr>`).join("")}</table>
    <div class="qr"><img src="/api/qr/${esc(room)}.png?base=${encodeURIComponent(location.origin)}" alt="QR code for ${esc(room)}"><div style="font-size:13px;color:var(--body)">Door sticker for <b>${esc(room)}</b>. Scanning it opens this room on a phone and reads it out loud.<br><a href="/m/room/${esc(room)}" target="_blank">Open the phone view ↗</a></div></div>
    ${r.findings.filter(f => f.severity !== "settled").map(f => `<div class="sub">${SEVTXT[f.severity]}: ${esc(f.title)}</div>`).join("")}
    <div class="sub">Receipts</div>${rlist(r.receipts)}`);
}
function openFinding(id) {
  const f = FIND.find(x => x.id === id); if (!f) return;
  sheet(SEVTXT[f.severity], f.title, `<div class="ans">${esc(f.answer)}</div><div style="margin-top:10px">${conf(f.confidence, f.needs_human && f.severity !== "settled")}</div>
    <div style="margin-top:14px;display:flex;gap:8px">${f.tags[0] || f.rooms[0] ? `<button class="btn" data-show="${esc(f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">${ico("blueprint")}Show on blueprint</button>` : ""}
    ${f.action ? `<button class="btn ink" data-draft="${esc(f.id)}">${ico("mail")}Draft ${f.action.type === "draft_rfi" ? "RFI" : "email"}</button>` : ""}</div>
    <div class="sub">Receipts</div>${rlist(f.receipts)}`);
}
async function openBucket(key) {
  const b = DASH.items.find(x => x.key === key);
  sheet("Equipment", `${b.n} · ${b.label}`, `<div class="frows">${b.tags.map(t => { const it = allItems().find(i => i.tag === t) || {};
    return `<div class="frow" data-item="${esc(t)}"><span class="ic settled" style="background:var(--panel2);color:var(--body)">${ico("blueprint")}</span><div><div class="t mono">${esc(t)}</div><div class="s">${esc(it.item || "")}${it.seen ? " · seen " + esc(it.seen.room) : ""}</div></div>${ico("arrow", "").replace("<svg", '<svg width="16" height="16"')}</div>`; }).join("")}</div>`);
}

// ------------------------------------------------------------------ ask
$("#askform").onsubmit = async e => {
  e.preventDefault();
  const q = $("#q").value.trim(); if (!q) return;
  sheet("Ask the site", "Answer with receipts", `<div class="ans q">${esc(q)}</div><div class="thinking">Planning, reading the site, checking every receipt (15–50 s on the free tier)</div>`);
  try {
    const r = await api("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: q }) });
    const txt = esc(r.answer).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\b(R\d+)\b/g, '<b style="color:var(--blue)">$1</b>').replace(/\n/g, "<br>");
    sheet("Ask the site", "Answer with receipts", `<div class="ans q">${esc(q)}</div><div class="ans" style="margin-top:10px">${txt}</div>
      <div style="margin-top:10px">${conf(r.confidence, r.needs_human)}</div>
      ${(r.flags || []).length ? `<div class="flags">⚠ ${r.flags.map(esc).join("<br>⚠ ")}</div>` : ""}
      ${(r.drafted_actions || []).length ? `<div class="flags">${r.drafted_actions.map(esc).join("<br>")} It’s waiting in Approvals.</div>` : ""}
      ${r.playbook_used ? `<div class="muted" style="font-size:12.5px;margin-top:6px">Followed playbook ${esc(r.playbook_used)}</div>` : ""}
      <div class="sub">Receipts</div>${rlist(r.receipts)}
      <div class="steps">${(r.steps || []).map(s => `${s.n}. ${esc(s.tool)}(${esc(JSON.stringify(s.args)).slice(0, 80)})`).join("<br>")}<br>${esc(r.model || "")} · ${r.model_calls ?? 0} model calls · ${r.seconds ?? 0} s${r.resumed_from_journal ? " · from the journal" : ""}</div>`);
    refreshBadges();
  } catch (err) { sheet("Ask the site", "Something went wrong", `<div class="flags">${esc(err.message)}</div>`); }
};


// The building, floor by floor, stacked in 3D. Drawn L1 first so each higher floor paints over the one below.
function buildingStack(floors, current = null, small = false) {
  const gap = small ? 42 : 54, n = floors.length;
  return `<div class="stack${small ? " sm" : ""}">${floors.map((f, idx) => { const L = BP.levels[f.level], k = n - 1 - idx, cur = f.level === current;
    return `<div class="slab${cur ? " cur" : ""}" data-level="${f.level}" style="top:${k * gap - (small ? 14 : 26)}px" title="${f.level}: ${f.issues} open issues"><svg viewBox="-1 -1 62 38" width="100%" height="100%">
      <rect x="0" y="0" width="60" height="36" rx="1.5" fill="${cur ? "#FBFFE8" : "#fff"}" stroke="#0F1115" stroke-width="${cur ? 1.6 : .9}"/>
      ${L.rooms.map(r => `<rect x="${r.rect[0]}" y="${r.rect[1]}" width="${r.rect[2]}" height="${r.rect[3]}" fill="${r.blind ? "#7A5AF822" : "none"}" stroke="#B9BCB4" stroke-width=".5"/>`).join("")}
      ${L.items.map(i => `<rect x="${i.rect[0]}" y="${i.rect[1]}" width="${i.rect[2]}" height="${i.rect[3]}" fill="${i.problem ? "#E5484D" : "#0F1115"}" opacity="${i.problem ? 1 : .55}"/>`).join("")}
      ${L.items.filter(i => i.problem).map(i => `<circle cx="${i.rect[0] + i.rect[2] / 2}" cy="${i.rect[1] + i.rect[3] / 2}" r="2.6" fill="#E5484D" opacity=".25"/>`).join("")}</svg></div>
    <div class="slabl${cur ? " cur" : ""}" style="top:${k * gap + (small ? 20 : 30)}px">${f.level}<span class="n ${f.issues ? "" : "zero"}">${f.issues}</span></div>`; }).join("")}</div>`;
}
// Open issues per floor, from the findings (same rule as the dashboard API).
function floorIssues() {
  return ["L1", "L2", "L3", "L4"].filter(lv => BP.levels[lv]).map(lv => { const L = BP.levels[lv], rooms = new Set(L.rooms.map(r => r.id)), tags = new Set(L.items.map(i => i.tag));
    return { level: lv, issues: FIND.filter(f => ["problem", "risk", "blind_spot"].includes(f.severity) && (f.rooms.some(r => rooms.has(r)) || f.tags.some(t => tags.has(t)))).length }; });
}
// ------------------------------------------------------------------ dashboard
const BUCKET_CLS = { verified: "v-ok", onsite: "v-warn", unseen: "v-blind", later: "v-neutral", missing: "v-bad" };
const EVC = { photos: "#257de0", tickets: "#f47230", recordings: "#00b894", emails: "#f2a600" };
async function loadDashboard() {
  const [d, f] = await Promise.all([api("/api/dashboard"), api("/api/findings")]);
  DASH = d; FIND = f.findings;
  const stall = d.tasks.filter(t => !t.ok).length, tot = d.items_total, pct = Math.round(d.truth_score * 100);
  const m = d.money, mt = m.ordered_inr || 1;
  const blindRooms = new Set(FIND.filter(x => x.kind === "stale_room" || x.kind === "unconfirmed").flatMap(x => x.rooms));
  const sil = d.silent.slice(0, 7), maxd = Math.max(...sil.map(x => x.days || 0), 10);
  const days = d.evidence.by_day, maxe = Math.max(...days.map(x => (x.photos || 0) + (x.tickets || 0) + (x.recordings || 0) + (x.emails || 0)), 1);
  const attn = FIND.filter(x => x.severity === "problem" || x.severity === "blind_spot").slice(0, 6);
  const R = 70, C = 2 * Math.PI * R;
  $("#p-dashboard").innerHTML = `
  <div class="head"><div><div class="eyebrow">${fmtDay(d.today, { weekday: "long", day: "numeric", month: "long" })} · Kestrel DC-1 · Levels 1–4</div>
    <h1><i>Tonight,</i> <span class="hl">${stall} of tomorrow’s ${d.tasks.length}</span> tasks will stall.</h1></div>
    <a class="btn ink" href="#tonight" style="height:40px;border-radius:20px;padding:0 18px;text-decoration:none">${ico("tonight")}Tonight’s briefing</a></div>
  <div class="bento">
    <div class="panel click c4" style="--i:0" data-go="#blueprint"><div class="ptitle">Site truth <span class="go">Blueprint ${ico("arrow").replace("<svg", '<svg width="13" height="13"')}</span></div>
      <div style="display:flex;align-items:center;gap:22px">
        <div class="ring"><svg width="168" height="168" viewBox="0 0 168 168"><circle cx="84" cy="84" r="${R}" fill="none" stroke="var(--panel2)" stroke-width="16"/>
          <circle id="ringv" cx="84" cy="84" r="${R}" fill="none" stroke="var(--ink)" stroke-width="16" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}" transform="rotate(-90 84 84)"/>
          <circle cx="84" cy="14" r="5" fill="var(--lime)" stroke="var(--ink)" stroke-width="2"/></svg>
          <div class="val"><div><b data-count="${pct}" data-fmt="pct">0%</b><span>verified</span></div></div></div>
        <div><div class="big" style="font-size:38px">${d.items[0].n}<small>/ ${tot}</small></div><div class="cap">pieces of equipment seen where the drawings want them</div></div></div></div>
    <div class="panel c8" style="--i:1"><div class="ptitle">Equipment, as seen today <span class="go">${tot} planned</span></div>
      <div class="sbar">${d.items.filter(b => b.n).map((b, i) => `<div class="${BUCKET_CLS[b.key]}" style="flex:${b.n};--i:${i}" data-bucket="${b.key}" title="${esc(b.label)}: ${b.n}"></div>`).join("")}</div>
      <div class="legend">${d.items.map(b => `<div class="li" data-bucket="${b.key}"><span class="sw ${BUCKET_CLS[b.key]}"></span>${esc(b.label)}<b>${b.n}</b></div>`).join("")}</div></div>

    <div class="panel click c5" style="--i:2" data-go="#payments"><div class="ptitle">Money on order <span class="go">Payments ${ico("arrow").replace("<svg", '<svg width="13" height="13"')}</span></div>
      <div class="big" data-count="${m.ordered_inr}" data-fmt="inr">₹0</div>
      <div class="sbar" style="height:14px;margin-top:16px"><div class="v-ok" style="flex:${m.verified_inr}"></div><div class="v-bad" style="flex:${m.hold_inr};--i:1"></div><div class="v-neutral" style="flex:${m.not_delivered_inr};--i:2"></div></div>
      <div class="msplit"><div><span class="k"><span class="sw v-ok"></span>Verified</span><b>${inr(m.verified_inr)}</b></div><div><span class="k"><span class="sw v-bad"></span>Hold</span><b>${inr(m.hold_inr)}</b></div><div><span class="k"><span class="sw v-neutral"></span>Not delivered yet</span><b>${inr(m.not_delivered_inr)}</b></div></div></div>
    <div class="panel click c3" style="--i:3" data-go="#tonight"><div class="ptitle">Tomorrow · ${fmtDay(d.tomorrow, { weekday: "short", day: "numeric" })}</div>
      <div class="tasks">${d.tasks.map(t => `<div class="task" title="${esc(t.name)}"><span class="st ${t.ok ? "ok" : "no"}">${ico(t.ok ? "check" : "x")}</span><span class="id">${esc(t.task)}</span><span class="nm">${esc(t.name)}</span></div>`).join("")}</div></div>
    <div class="panel c4" style="--i:4"><div class="ptitle">Building <span class="go">open issues per floor</span></div>
      ${buildingStack(d.floors)}</div>

    <div class="panel c7" style="--i:5"><div class="ptitle">Evidence coming in, by day <span class="go">${Object.values(d.evidence.totals).reduce((a, b) => a + b, 0)} files read</span></div>
      <div class="cols">${days.map((x, i) => `<div class="col" data-tip="${esc(fmtDay(x.day))}: ${Object.keys(EVC).filter(k => x[k]).map(k => x[k] + " " + k).join(", ")}">${Object.keys(EVC).filter(k => x[k]).map(k =>
        `<i style="height:${x[k] / maxe * 100}%;background:${EVC[k]};--i:${i}"></i>`).join("")}</div>`).join("")}</div>
      <div class="xax">${days.map((x, i) => `<span>${i % 3 === 0 || i === days.length - 1 ? day(x.day).getDate() : ""}</span>`).join("")}</div>
      <div class="legend" style="grid-template-columns:repeat(4,auto);justify-content:start;margin-top:12px">${Object.entries(EVC).map(([k, c]) => `<div class="li" style="cursor:default"><span class="sw" style="background:${c}"></span>${k}</div>`).join("")}</div>
      <div class="tots">${Object.entries(d.evidence.totals).map(([k, v]) => `<div class="tot"><b>${v}</b>${k}</div>`).join("")}</div></div>
    <div class="panel c5" style="--i:6"><div class="ptitle">Days since anyone saw inside <span class="go">dashed line: 7 days</span></div>
      <div class="hbars">${sil.map((x, i) => { const flag = blindRooms.has(x.room); const w = x.days == null ? 100 : Math.min(100, x.days / maxd * 100);
        return `<div class="hb" data-room="${esc(x.room)}" title="${esc(x.name)}"><span class="r">${esc(x.room)}</span><span class="track"><span class="thresh" style="left:${7 / maxd * 100}%"></span><span class="fill ${flag ? "flag" : ""}" style="display:block;width:${w}%;--i:${i}"></span></span><span class="d ${flag ? "flag" : ""}">${x.days == null ? "never" : x.days + " d"}</span></div>`; }).join("")}</div>
      <div class="cap">Red: the schedule says work finished there, but nobody has seen it since. One photo settles it.</div></div>

    <div class="panel c7" style="--i:7"><div class="ptitle">Needs attention <a class="go" href="#tonight" style="text-decoration:none">All ${FIND.filter(x => x.severity !== "settled").length} ${ico("arrow").replace("<svg", '<svg width="13" height="13"')}</a></div>
      <div class="frows">${attn.map(x => `<div class="frow" data-finding="${esc(x.id)}"><span class="ic ${x.severity}">${ico(SEVICO[x.severity])}</span><div><div class="t">${esc(x.title)}</div><div class="s">${SEVTXT[x.severity]} · ${Math.round(x.confidence * 100)}% sure</div></div>${ico("arrow").replace("<svg", '<svg width="16" height="16" style="color:var(--muted)"')}</div>`).join("")}</div></div>
    <div class="panel dark c5" style="--i:8"><div class="ptitle">The agent <span class="go" style="color:#9AA0A8">Amber calls it over MCP</span></div>
      <div class="kpis" style="grid-template-columns:1fr 1fr">
        <div class="kpi lime"><b>${d.agent.waiting}</b><span>drafts waiting for a person</span></div>
        <div class="kpi"><b>${d.agent.questions}</b><span>questions answered</span></div>
        <div class="kpi"><b>${d.agent.median_seconds ?? "–"}${d.agent.median_seconds ? "<small style='font-size:14px;color:#9AA0A8'> s</small>" : ""}</b><span>median answer time</span></div>
        <div class="kpi"><b>${d.agent.playbooks_approved}<small style="font-size:14px;color:#9AA0A8"> / ${d.agent.playbooks}</small></b><span>playbooks approved</span></div></div>
      <div class="cap" style="color:#9AA0A8;margin-top:14px">Every answer is checked in code before it leaves: each tag, PO and date must be in its receipts.</div>
      <div class="toolchips">${Object.keys(TOOLS).map(t => `<span>${t}</span>`).join("")}</div></div>
  </div>`;
  const ringTo = () => { const r = $("#ringv"); if (r) r.style.strokeDashoffset = C * (1 - d.truth_score); };
  if (STILL) ringTo(); else requestAnimationFrame(() => setTimeout(ringTo, 60));
  countUp($("#p-dashboard"));
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-bucket]"); if (b) return openBucket(b.dataset.bucket);
  const it = e.target.closest("[data-item]"); if (it) return openItem(it.dataset.item);
  const lv = e.target.closest("[data-level]");
  if (lv) { if ($("#p-blueprint").classList.contains("on")) { LEVEL = lv.dataset.level; drawFloors(); drawBlueprint(); } else location.hash = `#blueprint&level=${lv.dataset.level}`; return; }
  const hb = e.target.closest(".hb[data-room]"); if (hb) { location.hash = `#blueprint&room=${hb.dataset.room}`; return; }
  const g = e.target.closest("[data-go]"); if (g && !e.target.closest("a")) location.hash = g.dataset.go;
});
document.addEventListener("pointermove", e => {
  const c = e.target.closest && e.target.closest("[data-tip]"), t = $("#tip");
  if (!c) { if (!e.target.closest("#bp")) t.style.display = "none"; return; }
  t.innerHTML = esc(c.dataset.tip); t.style.display = "block"; t.style.left = e.clientX + 14 + "px"; t.style.top = e.clientY + 12 + "px";
});

// ------------------------------------------------------------------ tonight + approvals
function fcard(f, i = 0) {
  const acts = [];
  if (f.action) acts.push(`<button class="btn ink" data-draft="${esc(f.id)}">${ico("mail")}Draft ${f.action.type === "draft_rfi" ? "RFI" : "email"}</button>`);
  if (f.tags[0] || f.rooms[0]) acts.push(`<button class="btn" data-show="${esc(f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">${ico("blueprint")}Show where</button>`);
  acts.push(`<button class="btn" data-finding="${esc(f.id)}">Receipts</button>`);
  return `<div class="card" style="--i:${i}"><div class="top"><span class="ic ${f.severity}">${ico(SEVICO[f.severity])}</span><div style="flex:1;min-width:0">
    <h3>${esc(f.title)}</h3><p class="why">${esc(f.answer)}</p></div></div>${thumbs(f.receipts, 3)}<div class="foot">${acts.join("")}${conf(f.confidence, f.needs_human && f.severity !== "settled")}</div></div>`;
}
function acard(a, i = 0) {
  return `<div class="card" style="--i:${i}"><div class="top"><span class="ic risk">${ico("mail")}</span><div style="flex:1;min-width:0"><h3>${esc(a.subject)}</h3>
    <p class="why">To ${esc(a.to || "site team")} · ${esc(a.kind.toUpperCase())} · <span class="mono">${esc(a.id)}</span></p></div></div><div class="mail">${esc(a.body)}</div>
    ${a.status === "awaiting_approval" ? `<div class="foot"><button class="btn lime" data-act="${a.id}" data-v="approve">${ico("check")}Approve and send</button><button class="btn ghost-bad" data-act="${a.id}" data-v="reject">Reject</button></div>`
      : `<div class="foot"><span class="pill ${a.status === "done" ? "ok" : "bad"}">${a.status === "done" ? "Sent" : "Rejected"}</span></div>`}</div>`;
}
async function loadTonight() {
  const [find, tom, acts] = await Promise.all([api("/api/findings"), api("/api/tomorrow"), api("/api/actions")]);
  FIND = find.findings;
  const waiting = acts.actions.filter(a => a.status === "awaiting_approval");
  const problems = FIND.filter(f => f.severity === "problem"), blind = FIND.filter(f => f.severity === "blind_spot"), settled = FIND.filter(f => f.severity === "settled");
  $("#p-tonight").innerHTML = `<div class="head"><div><div class="eyebrow">Briefing for ${fmtDay(tom.date, { weekday: "long", day: "numeric", month: "long" })}</div>
    <h1>What to sort out <i>tonight</i></h1></div></div>
    <div class="cols2"><div class="stagger">
      <div class="sect">Will stall tomorrow <span class="n">${tom.stalls.length}</span></div>
      ${tom.findings.map((f, i) => `<div class="card" style="--i:${i}"><div class="top"><span class="ic risk">${ico("clock")}</span><div style="flex:1;min-width:0"><h3>${esc(f.title.replace(" will stall tomorrow", ""))}</h3>
        <ul>${f.reasons.map(x => `<li>${esc(x.replace(/^open finding: /, "Also: "))}</li>`).join("")}</ul></div></div>${thumbs(f.receipts, 3)}
        <div class="foot"><button class="btn" data-show="${esc(f.tags.find(t => allItems().some(i => i.tag === t && i.state !== "confirmed")) || f.tags[0] || "")}" data-room="${esc(f.rooms[0] || "")}">${ico("blueprint")}Show where</button><button class="btn" data-finding="${esc(f.id)}">Receipts</button>${conf(f.confidence, true)}</div></div>`).join("")}
      ${tom.ready.length ? `<div class="ready">${ico("check").replace("<svg", '<svg width="18" height="18"')}<span><b>${tom.ready.join(", ")}</b> look ready: the equipment is where the task needs it.</span></div>` : ""}
      <div class="sect" style="margin-top:22px">Problems on site <span class="n">${problems.length}</span></div>${problems.map(fcard).join("")}
    </div><div class="stagger">
      <div class="sect">Waiting for you <span class="n">${waiting.length}</span></div>
      ${waiting.length ? waiting.slice().reverse().map(acard).join("") : `<div class="empty">Nothing waiting. Drafts land here when GroundTruth writes to a vendor or an RFI is drafted from a problem.</div>`}
      <div class="sect" style="margin-top:22px">Can’t confirm <span class="n">${blind.length}</span></div>${blind.map(fcard).join("")}
      <details class="more"><summary>${settled.length} looked wrong, but the evidence says they’re fine</summary>${settled.map(fcard).join("")}</details>
    </div></div>`;
}
async function loadApprovals() {
  const r = await api("/api/actions");
  const w = r.actions.filter(a => a.status === "awaiting_approval"), done = r.actions.filter(a => a.status !== "awaiting_approval");
  $("#p-approvals").innerHTML = `<div class="head"><div><div class="eyebrow">Approval queue</div><h1>Nothing leaves without <i>you</i></h1></div></div>
    <div class="cols2"><div class="stagger"><div class="sect">Waiting <span class="n">${w.length}</span></div>${w.length ? w.slice().reverse().map(acard).join("") : `<div class="empty">Nothing waiting.</div>`}</div>
    <div class="stagger"><div class="sect">Done <span class="n">${done.length}</span></div>${done.length ? done.slice().reverse().map(acard).join("") : `<div class="empty">Approved and rejected actions show here. Each runs exactly once, even after a restart.</div>`}</div></div>`;
}
async function refreshBadges() {
  const [a, t] = await Promise.all([api("/api/actions"), api("/api/tomorrow")]);
  buildRail({ approvals: a.actions.filter(x => x.status === "awaiting_approval").length, tonight: t.stalls.length });
}
document.addEventListener("click", async e => {
  const a = e.target.closest("[data-act]");
  if (a) { a.disabled = true; await api(`/api/actions/${a.dataset.act}/${a.dataset.v}`, { method: "POST" }); refreshBadges(); route(); return; }
  const d = e.target.closest("[data-draft]");
  if (d) { d.disabled = true; await api(`/api/findings/${encodeURIComponent(d.dataset.draft)}/draft`, { method: "POST" }); d.innerHTML = `${ico("check")}Drafted, see Approvals`; refreshBadges(); return; }
  const f = e.target.closest("[data-finding]"); if (f) { openFinding(f.dataset.finding); return; }
  const s = e.target.closest("[data-show]");
  if (s) { const tag = s.dataset.show, room = s.dataset.room; closeSheet();
    location.hash = tag && allItems().some(i => i.tag === tag) ? `#blueprint&item=${encodeURIComponent(tag)}` : room ? `#blueprint&room=${encodeURIComponent(room)}` : "#blueprint"; }
});

// ------------------------------------------------------------------ blueprint
const el = (tag, attrs = {}, parent) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; };
let VB = { x: -2, y: -3.5, w: 64, h: 42 };
const setVB = () => $("#bp").setAttribute("viewBox", `${VB.x} ${VB.y} ${VB.w} ${VB.h}`);
const allItems = () => BP ? Object.values(BP.levels).flatMap(l => l.items) : [];
function levelOfRoom(r) { for (const [k, L] of Object.entries(BP.levels)) if (L.rooms.some(x => x.id === r)) return k; return "L1"; }
function drawFloors() {
  $("#floors").innerHTML = ["L1", "L2", "L3", "L4"].map(lv => { const L = BP.levels[lv], bad = L.items.filter(i => i.problem).length + L.rooms.filter(r => r.blind).length;
    return `<button class="${lv === LEVEL ? "on" : ""}" data-lv="${lv}">${lv}${bad ? '<span class="d"></span>' : ""}</button>`; }).join("");
  $$("#floors button").forEach(b => b.onclick = () => { LEVEL = b.dataset.lv; drawFloors(); drawBlueprint(); });
  $("#bp-eyebrow").textContent = `Blueprint · level ${LEVEL.slice(1)} · drawing ${BP.levels[LEVEL].sheet}`;
}
function drawBlueprint() {
  const svg = $("#bp"); svg.innerHTML = ""; const L = BP.levels[LEVEL];
  el("defs", {}, svg).innerHTML = `<pattern id="haze" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="1" fill="#7A5AF812"/><line x1="0" y1="0" x2="0" y2="1" stroke="#7A5AF8" stroke-opacity=".45" stroke-width=".22"/></pattern>
    <marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#E5484D"/></marker>`;
  el("rect", { x: -.35, y: -.35, width: L.size[0] + .7, height: L.size[1] + .7, fill: "#fff", stroke: "#0F1115", "stroke-width": .4, rx: .3 }, svg);
  el("text", { x: 0, y: -1.3, fill: "#80858D", "font-size": 1, "font-family": "Geist Mono, monospace" }, svg).textContent = `${LEVEL} · ${L.size[0]} × ${L.size[1]} m · as planned vs as seen`;
  const gR = el("g", {}, svg), gB = el("g", {}, svg), gI = el("g", {}, svg), gP = el("g", {}, svg);
  for (const r of L.rooms) {
    const [x, y, w, h] = r.rect;
    const g = el("g", { class: "room" + (r.store ? " store" : "") + (SEL === "room:" + r.id ? " sel" : ""), "data-room": r.id }, gR);
    el("rect", { class: "r", x, y, width: w, height: h }, g);
    el("text", { x: x + .7, y: y + h - 1.6, fill: "#0F1115", "font-size": 1.35, "font-weight": 600 }, g).textContent = r.id;
    el("text", { x: x + .7, y: y + h - .7, fill: "#80858D", "font-size": .7 }, g).textContent = r.name.toLowerCase().replace(/^\w/, c => c.toUpperCase());
    if (r.blind) { el("rect", { class: "haze", x, y, width: w, height: h }, gB);
      el("text", { x: x + w / 2, y: y + h * .38, fill: "#5B3FD9", "font-size": .95, "text-anchor": "middle", "font-weight": 600 }, gB).textContent = r.days_silent >= 7 ? `No eyes for ${r.days_silent} days` : "Can’t confirm"; }
    if (r.mission) { const p = el("g", { transform: `translate(${x + w - 1.8},${y + 2.4})` }, gP);
      el("path", { d: "M0 0 C-1 -1 -1 -2.2 0 -2.3 C1 -2.2 1 -1 0 0Z", fill: "#0F1115" }, p); el("circle", { cx: 0, cy: -1.5, r: .38, fill: "#D4FF3A" }, p); }
    L.store.filter(i => i.room === r.id).forEach((i, k) => {
      el("rect", { x: x + .7, y: y + 1 + k * 1.5, width: 1, height: 1, fill: "#fff", stroke: "#E8A317", "stroke-width": .12, "stroke-dasharray": ".3 .2" }, g);
      el("text", { x: x + 2.1, y: y + 1.8 + k * 1.5, fill: "#8F5E00", "font-size": .8 }, g).textContent = `${i.tag} in store since ${i.at.slice(5, 10)}`; });
  }
  const drawItem = (it, rect, cls) => { const [x, y, w, h] = rect;
    const g = el("g", { class: `item ${cls}` + (SEL === "item:" + it.tag ? " sel" : ""), "data-tag": it.tag }, gI);
    el("rect", { class: "b", x, y, width: w, height: h, rx: .15 }, g);
    const fits = it.tag.length * .48 < w; if (!fits) g.classList.add("out");
    const above = !fits && w < 2 && /[02468]$/.test(it.tag);
    el("text", { class: "t", x: x + w / 2, y: fits ? y + h / 2 + .28 : above ? y - .4 : y + h + .9, "text-anchor": "middle" }, g).textContent = it.tag; };
  for (const it of L.items) { const ghost = it.state === "elsewhere"; drawItem(it, it.rect, ghost ? "ghost" : it.state); const [x, y, w, h] = it.rect;
    if (it.state === "never_ordered") el("text", { x: x + w / 2, y: y - .8, fill: "#C2272D", "font-size": .8, "font-weight": 600, "text-anchor": "middle" }, gP).textContent = "Missing: never ordered";
    if (ghost && it.seen_level !== LEVEL) el("text", { x: x + w / 2, y: y + h + 1.9, fill: "#C2272D", "font-size": .8, "font-weight": 600, "text-anchor": "middle" }, gP).textContent = `Actually in ${it.seen.room} (${it.seen_level}) ↓`; }
  for (const it of allItems().filter(i => i.state === "elsewhere" && i.seen_level === LEVEL)) { const [x, y, w, h] = it.seen_rect; drawItem(it, it.seen_rect, "elsewhere");
    el("text", { x: x + w / 2, y: y + h + 1.1, fill: "#C2272D", "font-size": .8, "font-weight": 600, "text-anchor": "middle" }, gP).textContent = L.items.includes(it) ? "Seen here" : `Belongs in ${it.room} (${levelOfRoom(it.room)}) ↑`;
    if (L.items.includes(it)) { const [px, py, pw, ph] = it.rect; el("path", { class: "arrow", d: `M${px + pw / 2} ${py + ph / 2} Q ${(px + x) / 2} ${Math.min(py, y) - 4} ${x + w / 2} ${y + h / 2}` }, gP); } }
  setVB();
  const tags = new Set(L.items.map(i => i.tag).concat(allItems().filter(i => i.seen_level === LEVEL).map(i => i.tag))), rooms = new Set(L.rooms.map(r => r.id));
  const here = FIND.filter(f => f.severity !== "settled" && (f.tags.some(t => tags.has(t)) || f.rooms.some(r => rooms.has(r))));
  $("#bpside").innerHTML = `<div class="panel"><div class="ptitle">Building <span class="go">click a floor</span></div>${buildingStack(floorIssues(), LEVEL, true)}</div>
    <div class="panel"><div class="ptitle">On this floor <span class="go">${here.length} open</span></div><div class="frows">${here.map(x => `<div class="frow" data-finding="${esc(x.id)}"><span class="ic ${x.severity}">${ico(SEVICO[x.severity])}</span><div><div class="t" style="font-size:12.5px">${esc(x.title)}</div><div class="s">${SEVTXT[x.severity]}</div></div><span></span></div>`).join("") || '<div class="muted" style="font-size:13px">Nothing open on this floor.</div>'}</div></div>
    <div class="panel"><div class="ptitle">Key</div><div class="key">
      <span><i style="background:var(--ink)"></i>Seen where planned</span><span><i style="background:var(--bad)"></i>Seen in the wrong place</span>
      <span><i style="border:1.5px dashed var(--blue)"></i>Where the drawing wants it</span><span><i style="border:2px solid var(--bad)"></i>Missing: never ordered</span>
      <span><i style="border:2px dashed var(--bad)"></i>Signed for, never seen</span><span><i style="border:2px dashed var(--warn)"></i>On site, still in store</span>
      <span><i style="border:1.5px dashed var(--neutral)"></i>Not delivered yet</span><span><i style="background:repeating-linear-gradient(45deg,#7A5AF855 0 3px,transparent 3px 6px);border:1px solid var(--blind)"></i>Can’t see it: blind spot</span></div></div>`;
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
    if (!it && !rm) { if (e.target.closest && e.target.closest("#bp")) t.style.display = "none"; return; }
    if (it) { const d = allItems().find(i => i.tag === it.dataset.tag); t.innerHTML = `<b>${esc(d.tag)}</b> ${esc(d.item)}${d.titles.length ? "<br>" + d.titles.map(esc).join("<br>") : ""}`; }
    else { const r = BP.levels[LEVEL].rooms.find(x => x.id === rm.dataset.room); t.innerHTML = `<b>${esc(r.id)}</b> ${esc(r.name.toLowerCase())}<br>Last evidence inside: ${esc(r.last_evidence || "none")}`; }
    t.style.display = "block"; t.style.left = e.clientX + 14 + "px"; t.style.top = e.clientY + 12 + "px";
  });
  window.addEventListener("pointerup", e => { if (drag && !drag.moved && svg.contains(e.target)) { const it = e.target.closest("[data-tag]"), rm = e.target.closest("[data-room]");
    if (it) openItem(it.dataset.tag); else if (rm) openRoom(rm.dataset.room); } drag = null; });
  $$(".zoom button").forEach(b => b.onclick = () => { const z = b.dataset.z; if (z === "fit") VB = { x: -2, y: -3.5, w: 64, h: 42 };
    else { const k = z === "in" ? 1 / 1.3 : 1.3, cx = VB.x + VB.w / 2, cy = VB.y + VB.h / 2; VB = { x: cx - VB.w * k / 2, y: cy - VB.h * k / 2, w: VB.w * k, h: VB.h * k }; } setVB(); });
})();

// ------------------------------------------------------------------ payments
async function loadPayments() {
  const r = await api("/api/payments");
  const t = k => r.pos.reduce((a, o) => a + o[k], 0);
  $("#p-payments").innerHTML = `<div class="head"><div><div class="eyebrow">Before Amber pays a vendor</div><h1><span class="hl">${inr(t("hold_inr"))}</span> to hold, <i>and why</i></h1></div></div>
    <div class="bento">
      <div class="panel c3" style="--i:0"><div class="ptitle">On order</div><div class="big" data-count="${t("ordered_inr")}" data-fmt="inr">₹0</div><div class="cap">${r.pos.length} purchase orders${t("invoiced_inr") ? ` · invoices ask ${inr(t("invoiced_inr"))}, ${inr(t("pay_now_inr"))} safe to pay` : ""}</div></div>
      <div class="panel c3" style="--i:1"><div class="ptitle"><span style="display:flex;align-items:center;gap:8px"><span class="sw v-ok" style="width:9px;height:9px;border-radius:3px;display:inline-block"></span>Verified on site</span></div><div class="big" data-count="${t("verified_inr")}" data-fmt="inr">₹0</div><div class="cap">safe to pay</div></div>
      <div class="panel c3" style="--i:2"><div class="ptitle"><span style="display:flex;align-items:center;gap:8px"><span class="sw v-bad" style="width:9px;height:9px;border-radius:3px;display:inline-block"></span>Hold</span></div><div class="big" style="color:var(--bad-t)" data-count="${t("hold_inr")}" data-fmt="inr">₹0</div><div class="cap">not seen, wrong model, or unconfirmed</div></div>
      <div class="panel c3" style="--i:3"><div class="ptitle"><span style="display:flex;align-items:center;gap:8px"><span class="sw v-neutral" style="width:9px;height:9px;border-radius:3px;display:inline-block"></span>Not delivered yet</span></div><div class="big" data-count="${t("not_delivered_inr")}" data-fmt="inr">₹0</div><div class="cap">not due</div></div>
      <div class="panel c12" style="--i:4;padding:18px 10px 6px"><table class="paytable"><tr><th>PO</th><th>Vendor</th><th>Split</th><th class="num">Ordered</th><th class="num">Verified</th><th class="num">Hold</th><th class="num">Invoiced</th><th class="num">Pay now</th><th>Why</th></tr>
      ${r.pos.map(o => { const twice = o.billed_twice || []; const why = [...o.units.filter(u => u.verdict === "hold").map(u => u.why), ...(o.do_not_pay_tickets.length ? [`don’t pay duplicate ${o.do_not_pay_tickets.join(", ")}`] : []),
          ...(twice.length ? [`invoice bills ${twice.map(b => b.tag).join(", ")} twice (${twice[0].ref})`] : []),
          ...(o.not_delivered_inr ? [`${o.units.filter(u => u.verdict === "not_delivered").map(u => u.tag).join(", ")} not delivered yet`] : [])];
        return `<tr class="row" data-po="${esc(o.po)}"><td class="po">${esc(o.po)}</td><td>${esc(o.vendor.replace(" (fictional)", ""))}</td>
          <td><div class="mini"><i class="v-ok" style="flex:${o.verified_inr}"></i>${o.hold_inr ? `<i class="v-bad" style="flex:${o.hold_inr}"></i>` : ""}${o.not_delivered_inr ? `<i class="v-neutral" style="flex:${o.not_delivered_inr}"></i>` : ""}</div></td>
          <td class="num">${inr(o.ordered_inr)}</td><td class="num">${inr(o.verified_inr)}</td><td class="num ${o.hold_inr ? "holdtxt" : ""}">${o.hold_inr ? inr(o.hold_inr) : "–"}</td>
          <td class="num">${o.invoiced_inr ? inr(o.invoiced_inr) : "–"}</td><td class="num">${o.invoiced_inr ? `<b>${inr(o.pay_now_inr)}</b>` : "–"}</td>
          <td>${why.length ? esc(why.join("; ")) : '<span class="pill ok">All verified</span>'}</td></tr>`; }).join("")}</table></div></div>`;
  countUp($("#p-payments"));
  $$("tr.row").forEach(tr => tr.onclick = () => openPO(tr.dataset.po));
}
async function openPO(po) {
  const p = await api("/api/payments?po=" + encodeURIComponent(po)); const o = p.pos[0];
  sheet("Payment check", `${o.po} · ${o.vendor.replace(" (fictional)", "")}`, `<div class="ans">${esc(p.answer)}</div><div style="margin-top:10px">${conf(p.confidence, p.needs_human)}</div>
    <table class="kv">${o.units.map(u => `<tr><td class="mono">${esc(u.tag)}</td><td>${inr(u.value_inr)} <span class="pill ${u.verdict === "verified" ? "ok" : u.verdict === "hold" ? "bad" : "neutral"}">${u.verdict.replace("_", " ")}</span> ${esc(u.why)}</td></tr>`).join("")}</table>
    ${o.invoices.length ? `<div class="sub">Invoice ${o.invoices.map(i => esc(i.invoice)).join(", ")}</div><table class="kv">
      <tr><td>Asks for</td><td>${inr(o.invoiced_inr)}</td></tr><tr><td>Pay now</td><td><b>${inr(o.pay_now_inr)}</b></td></tr>
      ${o.billed_twice.length ? `<tr><td>Billed twice</td><td><span class="pill bad">don’t pay</span> ${esc(o.billed_twice.map(b => b.tag).join(", "))} again on ${esc(o.billed_twice[0].ref)}, ${inr(o.billed_twice.reduce((a, b) => a + b.inr, 0))}</td></tr>` : ""}
      ${o.invoice_held.map(h => `<tr><td class="mono">${esc(h.tag)}</td><td><span class="pill bad">hold</span> ${inr(h.inr)} ${esc(h.why)}</td></tr>`).join("")}</table>` : ""}
    <div class="sub">Receipts</div>${rlist(p.receipts)}`);
}

// ------------------------------------------------------------------ skills
const TOOLS = { ask: "Any question or job, in plain English", payment_check: "Verified vs hold, before paying", site_state: "Planned vs seen for one item or room",
  room_brief: "What a room should hold, and what’s next", find_issues: "The conflict board, filtered", find_items: "Indexed lookup by room, floor, status, PO",
  tomorrow: "Tomorrow’s tasks against the real site", deliveries: "Tickets, as read from the scans", po_status: "Ordered vs signed for vs seen",
  schedule: "Tasks by date, room or item", search_evidence: "Full-text search over everything read", missions: "Photos that settle the costliest unknowns",
  propose_action: "Draft an email, RFI or hold for approval" };
async function loadSkills() {
  const r = await api("/api/playbooks");
  $("#p-skills").innerHTML = `<div class="head"><div><div class="eyebrow">Skills · MCP</div><h1>What GroundTruth <i>can do</i></h1></div></div>
    <div class="cols2"><div class="stagger"><div class="sect">Tools Amber can call <span class="n">${Object.keys(TOOLS).length}</span></div>
      <div class="toolgrid">${Object.entries(TOOLS).map(([k, v], i) => `<div class="tool" style="--i:${i}"><b>${k}</b><span>${esc(v)}</span></div>`).join("")}</div></div>
    <div class="stagger"><div class="sect">Playbooks it learned <span class="n">${r.playbooks.length}</span></div>
      ${r.playbooks.length ? r.playbooks.map((p, i) => `<div class="card" style="--i:${i}"><div class="top"><span class="ic ${p.approved ? "settled" : "risk"}">${ico(p.approved ? "check" : "clock")}</span><div style="flex:1"><h3>${esc(p.name)}</h3><p class="why">Learned from “${esc(p.example)}”</p></div></div>
        <div class="steps">${p.steps.map((s, k) => `${k + 1}. ${esc(s.tool)}(${esc(JSON.stringify(s.args))})`).join("<br>")}</div>
        <div class="foot">${p.approved ? '<span class="pill ok">Approved</span>' : `<button class="btn lime" data-pb="${p.id}">${ico("check")}Approve playbook</button>`}</div></div>`).join("")
        : `<div class="empty">None yet. Give GroundTruth a new kind of multi-step job, such as “Draft an email to the vendor about the missing pump”, and it proposes the steps here for a person to approve.</div>`}</div></div>`;
  $$("[data-pb]").forEach(b => b.onclick = async () => { await api(`/api/playbooks/${b.dataset.pb}/approve`, { method: "POST" }); loadSkills(); });
}

// ------------------------------------------------------------------ routing
async function route() {
  const h = new URLSearchParams(location.hash.slice(1).replace(/^(\w+)&?/, "p=$1&"));
  const p = PAGES.some(([k]) => k === h.get("p")) ? h.get("p") : "dashboard";
  $$(".page").forEach(x => x.classList.toggle("on", x.id === "p-" + p)); markRail(); window.scrollTo(0, 0);
  if (p === "dashboard") await loadDashboard();
  if (p === "tonight") await loadTonight();
  if (p === "approvals") await loadApprovals();
  if (p === "payments") await loadPayments();
  if (p === "skills") await loadSkills();
  if (p === "blueprint") { const it = h.get("item") && allItems().find(i => i.tag === h.get("item"));
    if (h.get("level")) LEVEL = h.get("level"); else if (it) LEVEL = it.state === "elsewhere" ? it.seen_level : levelOfRoom(it.room); else if (h.get("room")) LEVEL = levelOfRoom(h.get("room"));
    if (!FIND.length) FIND = (await api("/api/findings")).findings; drawFloors(); drawBlueprint(); }
  if (h.get("item")) openItem(h.get("item"));
  if (h.get("room")) openRoom(h.get("room"));
  if (h.get("po")) openPO(h.get("po"));
  return h;
}
window.onhashchange = route;
(async function boot() {
  buildRail();
  BP = await api("/api/blueprint");
  $("#today").textContent = fmtDay(BP.today);
  refreshBadges();
  const h = await route();
  if (h.get("ask")) { $("#q").value = h.get("ask"); $("#askform").requestSubmit(); }
})();
