"""Web faces of GroundTruth: the office dashboard (/) and the phone app (/m). Same tools as the MCP server.

    python -m groundtruth.web          # http://localhost:8800  (phone: http://<this-pc-ip>:8800/m)

People approve actions and playbooks here (never over MCP).
"""
import io, json, os, re, time
from datetime import datetime

import fitz
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw
from pydantic import BaseModel

from . import actions, agent, config, tools

WEB = os.path.join(config.ROOT, "web")
app = FastAPI(title="GroundTruth")
app.mount("/static", StaticFiles(directory=WEB), name="static")


def safe(rel):
    p = os.path.abspath(os.path.join(config.EVIDENCE, rel))
    if not p.startswith(os.path.abspath(config.EVIDENCE)) or not os.path.exists(p):
        raise HTTPException(404, "no such evidence file")
    return p


# ------------------------------------------------------------------ pages
@app.get("/", response_class=HTMLResponse)
def dashboard():
    return open(os.path.join(WEB, "index.html"), encoding="utf-8").read()


@app.get("/m", response_class=HTMLResponse)
@app.get("/m/room/{room}", response_class=HTMLResponse)
def phone(room: str = ""):
    return open(os.path.join(WEB, "m.html"), encoding="utf-8").read()


@app.get("/evidence/{rel:path}")
def evidence(rel: str):
    return FileResponse(safe(rel))


# ------------------------------------------------------------------ data
def _free_spot(room, size, taken):
    """Somewhere inside `room` (metres) for an item seen there but planned elsewhere, clear of planned items."""
    x0, y0, w, h = room
    iw, ih = size
    best = None
    for gx in range(int(w * 2)):
        for gy in range(int(h * 2)):
            x, y = x0 + 1 + gx * 0.5, y0 + 1 + gy * 0.5
            if x + iw > x0 + w - 1 or y + ih > y0 + h - 1:
                continue
            if any(not (x + iw + 0.6 < a or a + c + 0.6 < x or y + ih + 0.6 < b or b + d + 0.6 < y) for a, b, c, d in taken):
                continue
            dist = abs(x + iw / 2 - (x0 + w / 2)) + abs(y + ih / 2 - (y0 + h / 2))
            if best is None or dist < best[0]:
                best = (dist, [round(x, 2), round(y, 2), iw, ih])
    return best[1] if best else [x0 + 1, y0 + 1, iw, ih]


@app.get("/api/blueprint")
def blueprint():
    st = tools.state()
    s, fs = st["site"], st["findings"]
    raised = [f for f in fs if f["severity"] in ("problem", "risk", "blind_spot")]
    levels = {}
    for o in s.by["plan_outline"]:
        levels[o["level"]] = {"size": o["size_m"], "sheet": o["sheet"], "rooms": [], "items": [], "store": []}
    blind_rooms = {r for f in fs if f["kind"] in ("stale_room", "unconfirmed") for r in f["rooms"]}
    mission_rooms = {f["mission"]["room"]: f["mission"]["ask"] for f in fs if f.get("mission")}
    for rid, r in s.rooms.items():
        at, _ = s.last_evidence(rid)
        days = (s.today - datetime.fromisoformat(at[:10]).date()).days if at else None
        levels[r["level"]]["rooms"].append({
            "id": rid, "name": r["name"], "rect": r["rect_m"], "last_evidence": at, "days_silent": days,
            "blind": rid in blind_rooms, "mission": mission_rooms.get(rid),
            "store": rid in config.STORE_ROOMS,
            "issues": len([f for f in raised if rid in f["rooms"]])})
    level_of_room = {rid: r["level"] for rid, r in s.rooms.items()}
    taken = {}
    for t, p in s.positions.items():
        taken.setdefault(s.plan[t]["room"], []).append(p["rect_m"])
    for tag, p in s.plan.items():
        pos = s.positions.get(tag)
        if not pos:
            continue
        loc = s.location(tag)
        tf = [f for f in raised if tag in f["tags"] and f["kind"] != "tomorrow_failure"
              and (f["kind"] != "short_delivery" or tag in f.get("missing", []))]
        kinds = {f["kind"] for f in tf}
        ticketed = bool(s.tickets_for(tag))
        seen = s.seen(tag)
        if "never_ordered" in kinds:
            state = "never_ordered"
        elif "unconfirmed" in kinds:
            state = "unconfirmed"
        elif loc and loc["room"] != p["room"] and not loc["in_store"] and seen:
            state = "elsewhere"
        elif loc and loc["in_store"] and seen:
            state = "in_store"
        elif loc and loc["room"] == p["room"] and seen:
            state = "confirmed"
        elif ticketed:
            state = "ticket_only"   # signed for, never seen
        else:
            state = "not_delivered"
        bad = state in ("never_ordered", "elsewhere") or kinds & {"wrong_model", "short_delivery", "swapped_serials", "serial_mismatch", "claim_contradicted"}
        item = {"tag": tag, "item": p["item"], "room": p["room"], "rect": pos["rect_m"], "state": state,
                "problem": bool(bad), "findings": [f["id"] for f in tf], "titles": [f["title"] for f in tf],
                "seen": {"room": loc["room"], "at": loc["at"], "source": loc["source"]} if loc else None}
        if state == "elsewhere":
            sr = s.rooms[loc["room"]]
            item["seen_rect"] = _free_spot(sr["rect_m"], pos["rect_m"][2:], taken.get(loc["room"], []))
            item["seen_level"] = sr["level"]
            taken.setdefault(loc["room"], []).append(item["seen_rect"])
        if state == "in_store" and loc["room"] in level_of_room:
            levels[level_of_room[loc["room"]]]["store"].append({"tag": tag, "room": loc["room"], "at": loc["at"]})
        levels[s.rooms[p["room"]]["level"]]["items"].append(item)
    counts = {}
    for f in fs:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    return {"project": "Kestrel DC-1", "fictional": True, "today": config.TODAY, "levels": levels, "counts": counts}


@app.get("/api/findings")
def findings():
    st = tools.state()
    return {"today": config.TODAY, "findings": st["findings"], "tomorrow_ok": st["ok"]}


@app.get("/api/tomorrow")
def tomorrow():
    return tools.tomorrow()


@app.get("/api/missions")
def missions():
    return tools.missions()


@app.get("/api/room/{room}")
def room(room: str):
    return tools.room_brief(room)


@app.get("/api/item/{tag}")
def item(tag: str):
    return tools.site_state(tag=tag)


class Ask(BaseModel):
    question: str


@app.post("/api/ask")
async def ask(q: Ask):
    r = await run_in_threadpool(agent.ask, q.question)
    tools.state(refresh=True)
    return r


@app.post("/api/findings/{fid:path}/draft")
def draft_from_finding(fid: str):
    f = next((f for f in tools.state()["findings"] if f["id"] == fid), None)
    if not f or not f.get("action"):
        raise HTTPException(404, "this finding has no suggested action")
    a = f["action"]
    kind = {"draft_rfi": "rfi"}.get(a["type"], "email")
    return actions.propose_action(kind, a["subject"], a["body"], to=a.get("to", "design team"), finding_id=fid)


@app.get("/api/actions")
def list_actions():
    return actions.list_actions()


@app.post("/api/actions/{aid}/{verb}")
def act(aid: str, verb: str):
    if verb not in ("approve", "reject"):
        raise HTTPException(400)
    return actions.approve_action(aid, approver="PM-01 (dashboard)", reject=verb == "reject")


@app.get("/api/playbooks")
def playbooks():
    return actions.playbooks()


@app.post("/api/playbooks/{pid}/approve")
def approve_pb(pid: str):
    return actions.approve_playbook(pid, approver="PM-01 (dashboard)")


@app.get("/api/journal")
def journal(limit: int = 40):
    from .store import Store
    ev = Store(config.JOURNAL).all()[-limit:]
    return {"events": [{k: e.get(k) for k in ("seq", "at", "type", "job", "tool", "id", "question", "n", "args")} for e in ev]}


# ------------------------------------------------------------------ receipts as pictures
@app.get("/api/receipt.png")
def receipt_png(file: str, bbox: str = "", page: int = 1, w: int = 900):
    """A receipt rendered as an image: photo or ticket with its box drawn, or the PDF region highlighted."""
    p = safe(file)
    box = [float(v) for v in bbox.split(",")] if bbox else None
    if p.lower().endswith(".pdf"):
        pg = fitz.open(p)[page - 1]
        if box:
            r = fitz.Rect(box)
            pg.draw_rect(r, color=(1, 0.2, 0.2), width=3)
            clip = fitz.Rect(r.x0 - 120, r.y0 - 90, r.x1 + 120, r.y1 + 90) & pg.rect
        else:
            clip = pg.rect
        zoom = min(3.0, w / clip.width)
        png = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip).tobytes("png")
        return Response(png, media_type="image/png", headers={"Cache-Control": "max-age=600"})
    img = Image.open(p).convert("RGB")
    if box:
        d = ImageDraw.Draw(img)
        lw = max(4, img.width // 200)
        d.rectangle(box, outline=(255, 60, 60), width=lw)
    img.thumbnail((w, w))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return Response(buf.getvalue(), media_type="image/jpeg", headers={"Cache-Control": "max-age=600"})


@app.get("/api/qr/{room}.png")
def qr(room: str, base: str = ""):
    import segno
    url = (base or "http://localhost:8800").rstrip("/") + f"/m/room/{room}"
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="png", scale=8, border=2, dark="#0b1f3a")
    return Response(buf.getvalue(), media_type="image/png")


# ------------------------------------------------------------------ phone uploads (missions)
@app.post("/api/upload")
async def upload(photo: UploadFile = File(...), device: str = "PH-MOB"):
    """A mission photo from the phone joins the evidence, is read, and the site is re-checked."""
    from .ingest import ingest_file
    before = {f["id"]: f for f in tools.state()["findings"]}
    raw = await photo.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    clock = time.strftime("%H%M%S")
    when = f"{config.TODAY} {clock[:2]}:{clock[2:4]}"
    name = f"IMG_{config.TODAY.replace('-', '')}_{clock}.jpg"
    exif = Image.Exif()
    exif[0x0110] = device
    exif.get_ifd(0x8769)[0x9003] = when.replace("-", ":") + ":00"
    exif[0x0132] = when.replace("-", ":") + ":00"
    os.makedirs(config.INBOX, exist_ok=True)
    path = os.path.join(config.INBOX, name)
    img.save(path, quality=88, exif=exif)
    try:
        obs = await run_in_threadpool(ingest_file, path)
    except Exception as e:   # unread photos must not sit in the evidence
        os.remove(path)
        return JSONResponse({"error": f"Couldn't read the photo: {e}. Nothing was saved; try again."}, status_code=502)
    after = tools.state(refresh=True)["findings"]
    now = {f["id"]: f for f in after}
    return {"file": f"inbox/{name}", "read": [o for o in obs if o["kind"] in ("photo", "seen_object")],
            "closed": [before[i]["title"] for i in before if i not in now],
            "opened": [now[i]["title"] for i in now if i not in before]}


def _save_upload(raw, name, device="PH-MOB"):
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    clock = time.strftime("%H%M%S")
    when = f"{config.TODAY} {clock[:2]}:{clock[2:4]}"
    exif = Image.Exif()
    exif[0x0110] = device
    exif.get_ifd(0x8769)[0x9003] = when.replace("-", ":") + ":00"
    exif[0x0132] = when.replace("-", ":") + ":00"
    os.makedirs(config.INBOX, exist_ok=True)
    path = os.path.join(config.INBOX, name)
    img.save(path, quality=88, exif=exif)
    return path


@app.post("/api/delivery")
async def delivery(ticket: UploadFile = File(...), load: list[UploadFile] = File(...)):
    """Storyboard A: ticket + load photos from the gate, checked before signing."""
    from . import gate
    from .ingest import ingest_file
    stamp = f"{config.TODAY.replace('-', '')}_{time.strftime('%H%M%S')}"
    paths = [_save_upload(await ticket.read(), f"TICKET_{stamp}.jpg")]
    for k, f in enumerate(load):
        paths.append(_save_upload(await f.read(), f"IMG_{stamp}_{k + 1}.jpg"))
    try:
        for p in paths:
            await run_in_threadpool(ingest_file, p)
    except Exception as e:
        for p in paths:
            if os.path.exists(p):
                os.remove(p)
        return JSONResponse({"error": f"Couldn't read the photos: {e}. Nothing was saved; try again."}, status_code=502)
    rel = [f"inbox/{os.path.basename(p)}" for p in paths]
    return await run_in_threadpool(gate.check, rel[0], rel[1:])


@app.get("/api/delivery/last")
def delivery_last():
    """Re-open the most recent gate check (deterministic: no model calls, the photos were read on upload)."""
    from . import gate
    if not os.path.isdir(config.INBOX):
        raise HTTPException(404, "no gate checks yet")
    tickets = sorted(f for f in os.listdir(config.INBOX) if f.upper().startswith("TICKET_"))
    if not tickets:
        raise HTTPException(404, "no gate checks yet")
    stamp = tickets[-1][len("TICKET_"):-len(".jpg")]
    load = sorted(f"inbox/{f}" for f in os.listdir(config.INBOX) if f.startswith(f"IMG_{stamp}_"))
    return gate.check(f"inbox/{tickets[-1]}", load)


@app.get("/api/payments")
def payments(po: str = ""):
    return tools.payment_check(po)


@app.get("/api/items")
def items(room: str = "", level: str = "", status: str = "", po: str = ""):
    return tools.find_items(room=room, level=level, status=status, po=po)


@app.get("/api/dashboard")
def dashboard_stats():
    """Numbers for the dashboard. All computed from the event log, the checks and the indexed tables."""
    import statistics
    from collections import Counter, defaultdict
    from .store import Store
    st = tools.state()
    s, fs, db = st["site"], st["findings"], st["store"].db
    states = dict(Counter(r[0] for r in db.execute("SELECT status FROM item_state")))
    total = sum(states.values())
    buckets = [("verified", "Seen where planned", ["confirmed"]), ("onsite", "On site, not in place", ["in_store", "elsewhere"]),
               ("unseen", "Signed for or claimed, not seen", ["ticket_only", "unconfirmed"]),
               ("later", "Not delivered yet", ["not_delivered"]), ("missing", "Never ordered", ["never_ordered"])]
    items = [{"key": k, "label": l, "n": sum(states.get(x, 0) for x in xs),
              "tags": [r[0] for r in db.execute(f"SELECT tag FROM item_state WHERE status IN ({','.join('?' * len(xs))}) ORDER BY tag", xs)]}
             for k, l, xs in buckets]
    pay = tools.payment_check()
    money = {k: sum(o[k] for o in pay["pos"]) for k in ("ordered_inr", "verified_inr", "hold_inr", "not_delivered_inr")}
    tom = tools.tomorrow()
    tasks = [{"task": t["task"], "name": t["name"], "ok": t["task"] in tom["ready"]} for t in s.tasks if t["start"] == tom["date"]]
    floors = []
    for lv in sorted({r["level"] for r in s.rooms.values()}):
        rooms = [r for r, o in s.rooms.items() if o["level"] == lv]
        tags = [t for t, p in s.plan.items() if p["room"] in rooms]
        bad = {f["id"] for f in fs if f["severity"] in ("problem", "risk", "blind_spot") and (set(f["rooms"]) & set(rooms) or set(f["tags"]) & set(tags))}
        floors.append({"level": lv, "rooms": len(rooms), "items": len(tags), "issues": len(bad)})
    days = defaultdict(lambda: defaultdict(int))
    kinds = {"photo": "photos", "ticket": "tickets", "recording": "recordings", "message": "emails"}
    for o in st["store"].observations():
        k = kinds.get(o["kind"])
        if not k:
            continue
        when = o.get("date") if o["kind"] == "ticket" else o.get("at")
        if when and when[:4] == "2026":
            days[when[:10]][k] += 1
    evidence = {"by_day": [{"day": d, **v} for d, v in sorted(days.items())],
                "totals": {"drawings": len(s.sheets), "purchase orders": len({l["po"] for l in s.po_lines}), "tickets": len(s.tickets),
                           "photos": len(s.photos), "recordings": len(s.recordings), "emails": len(s.by["message"]),
                           "invoices": len(s.by.get("invoice", []))}}
    silent = [{"room": r, "name": n, "days": d, "last": a} for r, n, d, a in
              db.execute("SELECT room, name, days_silent, last_evidence FROM rooms WHERE room IN (SELECT planned_room FROM items) ORDER BY days_silent IS NULL DESC, days_silent DESC")]
    sev = dict(Counter(f["severity"] for f in fs))
    by_kind = dict(Counter(f["kind"] for f in fs if f["severity"] in ("problem", "blind_spot")))
    jobs = [e["result"] for e in Store(config.JOURNAL).all("job_finished")]
    secs = [j.get("seconds") for j in jobs if j.get("seconds")]
    acts = actions.list_actions()["actions"]
    pbs = actions.playbooks()["playbooks"]
    agent = {"questions": len(jobs), "median_seconds": round(statistics.median(secs), 1) if secs else None,
             "with_receipts": sum(1 for j in jobs if j.get("receipts")), "flagged": sum(1 for j in jobs if j.get("flags")),
             "waiting": sum(a["status"] == "awaiting_approval" for a in acts), "sent": sum(a["status"] == "done" for a in acts),
             "playbooks": len(pbs), "playbooks_approved": sum(p["approved"] for p in pbs)}
    return {"today": config.TODAY, "tomorrow": tom["date"], "items_total": total, "items": items,
            "truth_score": round(items[0]["n"] / total, 3) if total else 0, "money": money, "tasks": tasks, "floors": floors,
            "evidence": evidence, "silent": silent, "severity": sev, "by_kind": by_kind, "agent": agent,
            "missions": len(tools.missions()["missions"])}


@app.get("/api/search")
def search(q: str):
    return tools.search_evidence(q)


def main():
    import uvicorn
    tools.state()
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("GT_PORT", "8800")), log_level="warning")


if __name__ == "__main__":
    main()
