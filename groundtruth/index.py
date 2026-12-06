"""Queryable state, in SQLite next to the event log.

The event log (table `events`) is the source of truth and is never edited. After every ingest the
site is re-checked and these tables are rebuilt from it, so questions are indexed lookups instead of
scans, and nothing has to be held in the model's head:

    items        what the drawings and POs say should exist (one row per tag)
    item_state   what the evidence says about each tag now: where, since when, which model, status
    rooms        each room, its level and the newest evidence from inside it
    findings     every open finding, with finding_tags / finding_rooms for lookups
    evidence     full-text index (SQLite FTS5) over everything read: transcripts, emails, photos, tickets

`evidence` is incremental: only observations newer than the last indexed one are added.
"""
import json

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (tag TEXT PRIMARY KEY, item TEXT, planned_room TEXT, level TEXT, sheet TEXT,
  po TEXT, maker TEXT, model TEXT, unit_inr INTEGER);
CREATE INDEX IF NOT EXISTS items_room ON items(planned_room);
CREATE INDEX IF NOT EXISTS items_po ON items(po);
CREATE TABLE IF NOT EXISTS item_state (tag TEXT PRIMARY KEY, status TEXT, seen INTEGER, seen_room TEXT, seen_at TEXT,
  source TEXT, in_store INTEGER, nameplate_model TEXT, nameplate_serial TEXT, tickets TEXT, open_findings INTEGER);
CREATE INDEX IF NOT EXISTS state_room ON item_state(seen_room);
CREATE INDEX IF NOT EXISTS state_status ON item_state(status);
CREATE TABLE IF NOT EXISTS rooms (room TEXT PRIMARY KEY, name TEXT, level TEXT, last_evidence TEXT, days_silent INTEGER);
CREATE TABLE IF NOT EXISTS findings (id TEXT PRIMARY KEY, kind TEXT, severity TEXT, subject TEXT, title TEXT,
  confidence REAL, needs_human INTEGER, payload TEXT);
CREATE INDEX IF NOT EXISTS findings_sev ON findings(severity);
CREATE TABLE IF NOT EXISTS finding_tags (finding TEXT, tag TEXT);
CREATE INDEX IF NOT EXISTS ft_tag ON finding_tags(tag);
CREATE TABLE IF NOT EXISTS finding_rooms (finding TEXT, room TEXT);
CREATE INDEX IF NOT EXISTS fr_room ON finding_rooms(room);
CREATE VIRTUAL TABLE IF NOT EXISTS evidence USING fts5(text, label, file UNINDEXED, locator UNINDEXED,
  tokenize = "unicode61 tokenchars '-'");
CREATE TABLE IF NOT EXISTS index_meta (k TEXT PRIMARY KEY, v TEXT);
"""


def status_of(site, tag, findings_by_tag):
    """One word for a tag's state, used by the blueprint, the tables and the payment check."""
    p = site.plan[tag]
    kinds = {f["kind"] for f in findings_by_tag.get(tag, []) if f["severity"] != "settled"}
    loc, seen = site.location(tag), site.seen(tag)
    if "never_ordered" in kinds:
        return "never_ordered"
    if "unconfirmed" in kinds or "claim_contradicted" in kinds:
        return "unconfirmed"
    if loc and seen and loc["room"] != p["room"] and not loc["in_store"]:
        return "elsewhere"
    if loc and seen and loc["in_store"]:
        return "in_store"
    if loc and seen and loc["room"] == p["room"]:
        return "confirmed"
    if site.tickets_for(tag):
        return "ticket_only"
    return "not_delivered"


def _texts(o):
    """(text, label, locator) rows for the full-text index from one observation."""
    k, r = o["kind"], o["receipt"]
    if k == "recording":
        return [(s["text"], f"{o['what']} {o['at']}", {"t": [s["start"], s["end"]]}) for s in o["transcript"]]
    if k == "statement":
        return [(o["english"] + " " + r.get("quote", ""), f"{o['source']} {o['at']}", {"t": r.get("t")})]
    if k == "message":
        return [(o["subject"] + " " + o["body"], f"email from {o['from']} {o['at']}", {})]
    if k == "photo":
        return [((o.get("summary") or "") + " " + (o.get("room_sign") or ""), f"photo {o.get('at')} {o.get('device')}", {})]
    if k == "seen_object":
        bits = [o.get(x) for x in ("tag_text", "maker", "model", "serial", "room_sign")]
        return [(" ".join(b for b in bits if b), f"seen in photo {o.get('at')}", {"bbox": r.get("bbox")})]
    if k == "ticket":
        txt = " ".join(str(v) for v in [o.get("ticket_no"), o.get("po"), o.get("deliver_to"), o.get("vendor")] if v)
        txt += " " + " ".join(f"{l.get('tag')} {l.get('description') or ''} {l.get('serial') or ''}" for l in o["lines"])
        return [(txt, f"ticket {o.get('ticket_no')}", {})]
    if k == "invoice_line":
        return [(f"{o['invoice']} {o['po']} {o['ref']} {' '.join(o['tags'])} {o['item']} qty {o['qty']} INR {o['amount_inr']}",
                 f"invoice {o['invoice']}", {"row": r.get("row")})]
    if k in ("submittal", "task", "po_line", "plan_item", "claim"):
        q = r.get("quote") or " ".join(str(v) for kk, v in o.items() if kk not in ("receipt", "kind") and isinstance(v, (str, int)))
        return [(q, k.replace("_", " "), {"row": r.get("row")})]
    return []


def rebuild(store, site, findings):
    from .store import _WRITE
    with _WRITE:
        _rebuild(store, site, findings)


def _rebuild(store, site, findings):
    db = store.db
    db.executescript(SCHEMA)
    by_tag = {}
    for f in findings:
        for t in f["tags"]:
            by_tag.setdefault(t, []).append(f)
    with db:
        for t in ("items", "item_state", "rooms", "findings", "finding_tags", "finding_rooms"):
            db.execute(f"DELETE FROM {t}")
        for tag, p in site.plan.items():
            po = site.po_of.get(tag)
            db.execute("INSERT INTO items VALUES (?,?,?,?,?,?,?,?,?)",
                       (tag, p["item"], p["room"], site.rooms.get(p["room"], {}).get("level"), p["sheet"],
                        po and po["po"], po and po["maker"], po and po["model"], po and po["unit_inr"]))
            loc, sig = site.location(tag), site.sightings_of(tag)
            plate = next((x for x in reversed(sig) if x.get("model") or x.get("serial")), {})
            db.execute("INSERT INTO item_state VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (tag, status_of(site, tag, by_tag), int(site.seen(tag)), loc["room"] if loc and site.seen(tag) else None, loc and loc["at"],
                        loc and loc["source"], int(bool(loc and loc["in_store"])), plate.get("model"), plate.get("serial"),
                        json.dumps([t["ticket_no"] for t, _ in site.tickets_for(tag)]),
                        len([f for f in by_tag.get(tag, []) if f["severity"] != "settled"])))
        for rid, r in site.rooms.items():
            at, _ = site.last_evidence(rid)
            days = (site.today - __import__("datetime").date.fromisoformat(at[:10])).days if at else None
            db.execute("INSERT INTO rooms VALUES (?,?,?,?,?)", (rid, r["name"], r["level"], at, days))
        for f in findings:
            db.execute("INSERT INTO findings VALUES (?,?,?,?,?,?,?,?)", (f["id"], f["kind"], f["severity"], f["subject"], f["title"],
                       f["confidence"], int(bool(f["needs_human"])), json.dumps(f, ensure_ascii=False)))
            db.executemany("INSERT INTO finding_tags VALUES (?,?)", [(f["id"], t) for t in f["tags"]])
            db.executemany("INSERT INTO finding_rooms VALUES (?,?)", [(f["id"], r) for r in f["rooms"]])
        last = int((db.execute("SELECT v FROM index_meta WHERE k='evidence_seq'").fetchone() or ["0"])[0])
        rows = db.execute("SELECT seq, payload FROM events WHERE type='observation' AND seq > ? ORDER BY seq", (last,)).fetchall()
        for seq, payload in rows:
            o = json.loads(payload)
            for text, label, loc in _texts(o):
                db.execute("INSERT INTO evidence(text, label, file, locator) VALUES (?,?,?,?)",
                           (text, label, o["receipt"]["file"], json.dumps(loc)))
            last = seq
        db.execute("INSERT OR REPLACE INTO index_meta VALUES ('evidence_seq', ?)", (str(last),))


def search(store, query, limit=12):
    """Full-text search: every word must match (prefix match on the last word), best matches first."""
    import re
    words = [w for w in re.findall(r"[\w-]+", query) if len(w) > 1]
    if not words:
        return []
    q = " AND ".join('"' + w.replace('"', "") + '"' for w in words[:-1])
    q = (q + " AND " if q else "") + '"' + words[-1].replace('"', "") + '"*'
    return store.db.execute("SELECT text, label, file, locator FROM evidence WHERE evidence MATCH ? ORDER BY bm25(evidence) LIMIT ?",
                            (q, limit)).fetchall()


def query_items(store, room="", level="", status="", po=""):
    sql = ("SELECT i.tag, i.item, i.planned_room, i.level, i.po, i.model, s.status, s.seen_room, s.seen_at, s.open_findings "
           "FROM items i JOIN item_state s USING(tag) WHERE 1=1")
    args = []
    for col, val in (("(i.planned_room = ? OR s.seen_room = ?)", room), ("i.level = ?", level), ("s.status = ?", status), ("i.po = ?", po)):
        if val:
            sql += " AND " + col
            args += [val, val] if col.count("?") == 2 else [val]
    cols = ["tag", "item", "planned_room", "level", "po", "model", "status", "seen_room", "seen_at", "open_findings"]
    return [dict(zip(cols, r)) for r in store.db.execute(sql + " ORDER BY i.tag", args).fetchall()]
