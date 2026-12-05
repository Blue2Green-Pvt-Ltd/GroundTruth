"""The site tools. Each returns the standard envelope:

    {"answer": str, "findings": [...], "receipts": [...], "confidence": float, "needs_human": bool, ...}

Every receipt names a file in the evidence folder and where in it (page/bbox, row, or audio seconds).
These functions are deterministic: they read the event store and the checks, nothing else.
"""
import os, re
from datetime import timedelta

from . import checks, config
from .site import day, key
from .store import Store

_state = {}


def state(refresh=False):
    if refresh or not _state:
        st = Store()
        if not st.observations():
            from .ingest import ingest
            st = ingest(fresh=True, log=lambda *_: None)
        site, findings, ok = checks.run(st.observations())
        _state.update(store=st, site=site, findings=findings, ok=ok)
    return _state


def env(answer, findings=(), receipts=(), confidence=1.0, needs_human=False, **extra):
    rec, seen = [], set()
    for r in list(receipts) + [r for f in findings for r in f.get("receipts", [])]:
        k = (r["file"], str(r.get("bbox") or r.get("row") or r.get("t") or ""), r.get("says"))
        if k not in seen:
            seen.add(k)
            rec.append(r)
    conf = min([confidence] + [f["confidence"] for f in findings if f["severity"] != "settled"])
    return {"answer": answer, "findings": list(findings), "receipts": rec, "confidence": round(conf, 2),
            "needs_human": needs_human or any(f.get("needs_human") and f["severity"] != "settled" for f in findings), **extra}


def _touching(tag=None, room=None, severities=("problem", "risk", "blind_spot", "settled")):
    fs = state()["findings"]
    return [f for f in fs if f["severity"] in severities and
            ((tag and tag in f["tags"]) or (room and room in f["rooms"]))]


def _resolve_tag(s, text):
    return s.resolve(text) if text else None


def _resolve_room(s, text):
    if not text:
        return None
    r = s.room_of(text)
    if r:
        return r
    t = key(text)
    for rid, o in s.rooms.items():
        if key(o["name"]) == t:
            return rid
    return None


# ------------------------------------------------------------------ read tools
def site_state(tag: str = "", room: str = "") -> dict:
    """Planned vs seen for one equipment tag or one room: where it should be, where it was last seen, its paperwork and open findings."""
    s = state()["site"]
    t, r = _resolve_tag(s, tag), _resolve_room(s, room)
    if tag and not t:
        return env(f"No planned equipment matches '{tag}'. Can't match it to the drawings.", confidence=0.3, needs_human=True)
    if room and not r:
        return env(f"No room on the drawings matches '{room}'.", confidence=0.3, needs_human=True)
    if t:
        p = s.plan[t]
        loc = s.location(t)
        po = s.po_of.get(t)
        tk = s.tickets_for(t)
        sig = s.sightings_of(t)
        fs = _touching(tag=t)
        rec = [checks.plan_receipt(s, t)]
        if po:
            rec.append(checks.rc(po["receipt"], f"{po['po']} line {po['line']}: {po['maker']} {po['model']}"))
        rec += [checks.rc({**tt["receipt"], "bbox": l.get("box")}, f"{tt['ticket_no']} {tt['date']}: {l['tag']} qty {l['qty']} to {tt.get('deliver_to')}") for tt, l in tk]
        if loc:
            rec.append(checks.rc(loc["receipt"], f"last seen {loc['room']} {loc['at']} ({loc['source']})"))
        where = (f"last seen in {loc['room']} on {loc['at']} ({loc['source']})" if loc else "not seen on site in any photo, ticket or recording")
        txt = (f"{t} ({p['item']}) is planned for {p['room']} on {p['sheet']}" + (f", ordered on {po['po']} as {po['maker']} {po['model']}" if po else ", but is on no purchase order")
               + f"; {where}. " + (f"Open: {'; '.join(f['title'] for f in fs if f['severity'] != 'settled')}." if any(f['severity'] != 'settled' for f in fs) else "No open findings."))
        return env(txt, fs, rec, 0.9 if loc else 0.6, needs_human=not loc,
                   planned={"room": p["room"], "sheet": p["sheet"], "model": po["model"] if po else None, "po": po["po"] if po else None},
                   seen={"room": loc["room"], "at": loc["at"], "source": loc["source"]} if loc else None,
                   nameplates=[{k: x[k] for k in ("at", "model", "serial", "room") if x.get(k)} for x in sig if x.get("model") or x.get("serial")])
    if r:
        return room_brief(r)
    return env("Give a tag (e.g. CH-2) or a room (e.g. P-301).", confidence=0.0, needs_human=True)


def room_brief(room: str) -> dict:
    """Talking room: what should be in this room, what has been seen, what's missing or wrong, and what's scheduled next."""
    s = state()["site"]
    r = _resolve_room(s, room)
    if not r:
        return env(f"No room on the drawings matches '{room}'.", confidence=0.3, needs_human=True)
    info = s.rooms[r]
    planned = [t for t, p in s.plan.items() if p["room"] == r]
    here = [t for t in s.plan if (lambda l: l and l["room"] == r)(s.location(t))]
    items = []
    for t in planned:
        loc = s.location(t)
        items.append({"tag": t, "item": s.plan[t]["item"],
                      "status": "here" if loc and loc["room"] == r else (f"in store ({loc['at'][:10]})" if loc and loc["in_store"] else
                                                                         (f"in {loc['room']}" if loc else "not on site"))})
    strangers = [t for t in here if t not in planned]
    at, rec0 = s.last_evidence(r)
    nxt = sorted([t for t in s.tasks if r in t["rooms"] and t["status"].lower() != "complete"], key=lambda t: t["start"])[:3]
    fs = _touching(room=r) + [f for t in planned + strangers for f in _touching(tag=t) if f not in _touching(room=r)]
    fs = list({f["id"]: f for f in fs}.values())
    lines = [f"{r} {info['name'].title()} ({info['level']})."]
    lines.append("Should hold: " + (", ".join(f"{i['tag']} ({i['status']})" for i in items) or "no scheduled equipment") + ".")
    if strangers:
        lines.append("Also here, though planned elsewhere: " + ", ".join(f"{t} (planned {s.plan[t]['room']})" for t in strangers) + ".")
    lines.append(f"Last evidence from inside: {at or 'none'}.")
    if nxt:
        lines.append("Next: " + "; ".join(f"{t['task']} {t['name']} from {t['start']}" for t in nxt) + ".")
    rec = [checks.rc(info["receipt"], f"{info['sheet']} draws {r}")] + ([checks.rc(rec0, f"last evidence {at}")] if rec0 else [])
    rec += [checks.rc(t["receipt"], f"{t['task']} {t['name']} {t['start']}") for t in nxt]
    return env(" ".join(lines), fs, rec, 0.9, room=r, items=items, strangers=strangers, last_evidence=at,
               next_tasks=[t["task"] for t in nxt])


def find_issues(kind: str = "", severity: str = "", tag: str = "", room: str = "") -> dict:
    """The conflict board: findings filtered by kind (wrong_place, short_delivery, wrong_model, swapped_serials, duplicate_ticket,
    never_ordered, unconfirmed, unrecorded_decision, stale_room, tomorrow_failure, unmatched, model_equal, linked),
    severity (problem, risk, blind_spot, settled), tag or room."""
    fs = [f for f in state()["findings"] if (not kind or f["kind"] == kind) and (not severity or f["severity"] == severity)
          and (not tag or tag in f["tags"] or tag == f["subject"]) and (not room or room in f["rooms"] or room == f["subject"])]
    by = {}
    for f in fs:
        by[f["severity"]] = by.get(f["severity"], 0) + 1
    txt = (f"{len(fs)} findings ({', '.join(f'{n} {k}' for k, n in by.items())}): " + "; ".join(f["title"] for f in fs)) if fs else "No findings match."
    return env(txt, fs, confidence=1.0 if not fs else 0.9)


def tomorrow(date: str = "") -> dict:
    """Tomorrow's failures, tonight: runs the next day's scheduled tasks against what is really on site."""
    st = state()
    s = st["site"]
    d = day(date) if date else s.today + timedelta(days=1)
    if d != s.today + timedelta(days=1):
        saved = config.TODAY
        config.TODAY = str(d - timedelta(days=1))
        try:
            site, fs, ok = checks.run(st["store"].observations())
        finally:
            config.TODAY = saved
    else:
        fs, ok = st["findings"], st["ok"]
    fail = [f for f in fs if f["kind"] == "tomorrow_failure" and f.get("date") == str(d)]
    tasks = [t for t in s.tasks if day(t["start"]) == d]
    txt = (f"{d}: {len(tasks)} tasks scheduled; {len(fail)} will stall, {len(ok)} look ready ({', '.join(ok) or 'none'}). "
           + " ".join(f["answer"] for f in fail)) if tasks else f"No tasks start on {d}."
    rec = [checks.rc(t["receipt"], f"{t['task']} {t['name']}") for t in tasks if t["task"] in ok]
    return env(txt, fail, rec, 0.85, date=str(d), ready=ok, stalls=[f["subject"] for f in fail])


def deliveries(po: str = "", ticket: str = "", tag: str = "") -> dict:
    """Delivery tickets (as read from the scans) for a PO, ticket number or tag, with what was later seen on site."""
    s = state()["site"]
    t = _resolve_tag(s, tag)
    rows = [x for x in s.tickets if (not po or key(x.get("po")) == key(po)) and (not ticket or key(x.get("ticket_no")) == key(ticket))
            and (not tag or any(t in l["tags"] for l in x["lines"]))]
    if not rows:
        return env("No delivery ticket matches.", confidence=0.6)
    out, rec = [], []
    for x in sorted(rows, key=lambda x: x["at"]):
        for l in x["lines"]:
            seen = sorted({y["tag"] for y in s.sightings if y["tag"] in l["tags"]})
            out.append({"ticket": x["ticket_no"], "date": x["date"], "po": x.get("po"), "deliver_to": x.get("deliver_to"),
                        "line": l["tag"], "qty": l["qty"], "serial": l.get("serial"), "seen_since": seen})
            rec.append(checks.rc({**x["receipt"], "bbox": l.get("box")}, f"{x['ticket_no']} ({x.get('po')}, {x['date']}): {l['tag']} x{l['qty']} to {x.get('deliver_to')}"))
    fs = [f for f in state()["findings"] if f["kind"] in ("short_delivery", "duplicate_ticket", "swapped_serials", "serial_mismatch")
          and any(r["file"] in {x["receipt"]["file"] for x in rows} for r in f["receipts"])]
    txt = "; ".join(f"{o['ticket']} {o['date']} {o['line']} x{o['qty']} to {o['deliver_to']} (seen since: {', '.join(o['seen_since']) or 'none'})" for o in out)
    return env(txt, fs, rec, 0.9, lines=out)


def po_status(po: str = "") -> dict:
    """Ordered vs signed-for vs seen, per purchase-order line and tag (one PO, or all if empty).
    Use for 'what have we ordered/paid for/signed for that is not on site' questions."""
    s = state()["site"]
    lines = [l for l in s.po_lines if not po or key(l["po"]) == key(po)]
    if not lines:
        return env(f"No purchase order matches '{po}'.", confidence=0.5, needs_human=True)
    rows, rec = [], []
    for l in lines:
        rec.append(checks.rc(l["receipt"], f"{l['po']} line {l['line']}: {l['qty']} x {l['maker']} {l['model']} ({', '.join(l['tags'])})"))
        for t in l["tags"]:
            tk = [x["ticket_no"] for x, _ in s.tickets_for(t)]
            loc = s.location(t)
            seen = bool(s.sightings_of(t)) or any(t in st.get("tags", []) and st["type"] in ("present", "arrived") for st in s.statements)
            rows.append({"po": l["po"], "tag": t, "model": l["model"], "unit_inr": l["unit_inr"], "tickets": tk, "seen": seen,
                         "where": loc["room"] if loc and seen else None, "last_seen": loc["at"] if loc and seen else None})
            if loc and seen:
                rec.append(checks.rc(loc["receipt"], f"{t} seen in {loc['room']} {loc['at']}"))
    unseen = [r for r in rows if not r["seen"]]
    signed_unseen = [r for r in unseen if r["tickets"]]
    fs = [f for f in state()["findings"] if set(f["tags"]) & {r["tag"] for r in rows} and f["severity"] in ("problem", "blind_spot")
          and f["kind"] in ("short_delivery", "unconfirmed", "duplicate_ticket")]
    etas = [c for c in s.claims if c.get("type") == "eta" and set(c.get("tags", [])) & {r["tag"] for r in unseen}]
    rec += [checks.rc(c["receipt"], f"ETA {c.get('date')} for {', '.join(set(c['tags']) & {r['tag'] for r in unseen})}") for c in etas]
    txt = (f"{len(rows)} units ordered on {', '.join(sorted({l['po'] for l in lines}))}: {sum(bool(r['tickets']) for r in rows)} on a signed ticket, "
           f"{len(rows) - len(unseen)} seen on site. Not seen: "
           + (", ".join(f"{r['tag']} ({'signed for on ' + ', '.join(r['tickets']) if r['tickets'] else 'no ticket'})" for r in unseen) or "none") + ".")
    if signed_unseen:
        txt += f" Signed for but never seen: {', '.join(r['tag'] for r in signed_unseen)}."
    return env(txt, fs, rec, 0.9, needs_human=bool(signed_unseen), units=rows,
               value_unseen_inr=sum(r["unit_inr"] for r in unseen))


def schedule(date_from: str = "", date_to: str = "", room: str = "", tag: str = "") -> dict:
    """Schedule tasks filtered by date range (YYYY-MM-DD), room or tag."""
    s = state()["site"]
    rows = [t for t in s.tasks if (not date_from or t["finish"] >= date_from) and (not date_to or t["start"] <= date_to)
            and (not room or room in t["rooms"]) and (not tag or tag in t["tags"])]
    txt = "; ".join(f"{t['task']} {t['name']} [{', '.join(t['rooms'])}] {t['start']}..{t['finish']} {t['status']}" for t in rows) or "No tasks match."
    return env(txt, receipts=[checks.rc(t["receipt"], f"{t['task']} {t['name']}") for t in rows], tasks=[
        {k: t[k] for k in ("task", "name", "rooms", "tags", "start", "finish", "status", "pct")} for t in rows])


def search_evidence(query: str) -> dict:
    """Keyword search across everything read from the evidence: transcripts, voice notes, emails, photo descriptions, tickets,
    submittals. Use it for questions no other tool covers. All words must match (case-insensitive)."""
    st = state()["store"]
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 1]
    hits = []
    for o in st.observations():
        k = o["kind"]
        if k == "recording":
            for sgm in o["transcript"]:
                hits.append((sgm["text"], {**o["receipt"], "t": [sgm["start"], sgm["end"]]}, f"{o['what']} {o['at']}"))
        elif k == "statement":
            hits.append((o["english"] + " " + o["receipt"]["quote"], o["receipt"], f"{o['source']} {o['at']} (English: {o['english']})"))
        elif k == "message":
            hits.append((o["subject"] + " " + o["body"], o["receipt"], f"email from {o['from']} {o['at']}"))
        elif k == "photo":
            hits.append((o["summary"] + " " + (o.get("room_sign") or ""), o["receipt"], f"photo {o['at']} {o.get('device')}"))
        elif k == "ticket":
            hits.append((" ".join(str(v) for v in [o.get("ticket_no"), o.get("po"), o.get("deliver_to"), o.get("vendor")] +
                                  [f"{l.get('tag')} {l.get('description')} {l.get('serial')}" for l in o["lines"]]), o["receipt"], f"ticket {o.get('ticket_no')}"))
        elif k in ("submittal", "task", "po_line", "plan_item"):
            meta = {"seq", "at", "type", "key", "source", "kind"}
            body = o["receipt"].get("quote") or " ".join(str(v) for k2, v in o.items() if k2 not in meta and isinstance(v, (str, int)))
            hits.append((body, o["receipt"], k))
    res = [(t, r, w) for t, r, w in hits if all(x in t.lower() for x in words)][:12]
    if not res:
        return env(f"Nothing in the evidence mentions '{query}'.", confidence=0.7)
    return env(f"{len(res)} matches for '{query}'.", receipts=[checks.rc(r, f"{w}: {t[:220]}") for t, r, w in res], confidence=0.8,
               matches=[{"text": t[:300], "where": w, "file": r["file"]} for t, r, w in res])


def missions() -> dict:
    """Missions: the few photos that would settle the most expensive unknowns, with the stake (planned equipment value, INR)."""
    s = state()["site"]
    out = []
    for f in state()["findings"]:
        if not f.get("mission"):
            continue
        tags = [t for t in f["tags"] if t in s.po_of]
        stake = sum(s.po_of[t]["unit_inr"] for t in tags)
        out.append({**f["mission"], "finding": f["id"], "why": f["title"], "stake_inr": stake, "tags": tags})
    out.sort(key=lambda m: -m["stake_inr"])
    txt = "; ".join(f"{m['ask']} (settles {m['why']}; INR {m['stake_inr']:,} of equipment)" for m in out) or "No open unknowns need a photo."
    return env(txt, [f for f in state()["findings"] if f.get("mission")], confidence=0.9, missions=out)


READ_TOOLS = [site_state, room_brief, find_issues, tomorrow, deliveries, po_status, schedule, search_evidence, missions]
