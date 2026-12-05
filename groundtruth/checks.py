"""Deterministic checks over the two sites. Each finding carries its receipts and a confidence.

severity: problem (something is wrong), risk (will go wrong), blind_spot (can't confirm),
settled (looked wrong, evidence says it is fine; shown on the conflict board, not raised).
"""
import re
from datetime import timedelta

from . import config
from .site import Site, day, key


def rc(receipt, says):
    return {**receipt, "says": says}


def F(kind, severity, subject, title, answer, receipts, confidence, tags=(), rooms=(), needs_human=False, **extra):
    return {"id": f"{kind}:{subject}", "kind": kind, "severity": severity, "subject": subject, "title": title,
            "answer": answer, "tags": list(tags), "rooms": list(rooms), "receipts": receipts,
            "confidence": round(confidence, 2), "needs_human": needs_human, **extra}


def plan_receipt(s, tag):
    p = s.plan[tag]
    return rc(p["receipt"], f"{p['sheet']} schedules {tag} in {p['room']}")


# ------------------------------------------------------------------ 1. right thing, right place
def wrong_place(s):
    out = []
    for tag, p in s.plan.items():
        loc = s.location(tag)
        if not loc or loc["source"] != "photo" or loc["in_store"] or loc["room"] == p["room"]:
            continue
        sig = [x for x in s.sightings_of(tag) if x["receipt"] == loc["receipt"]][0]
        rec = [rc(loc["receipt"], f"{loc['at']}: tag {sig['printed']}" + (f", serial {sig['serial']}" if sig.get("serial") else "")
                  + f", room sign {loc['room']}"), plan_receipt(s, tag)]
        if tag in s.positions:
            rec.append(rc(s.positions[tag]["receipt"], f"{s.positions[tag]['sheet']} draws {tag} in {p['room']}"))
        out.append(F("wrong_place", "problem", tag, f"{tag} is in {loc['room']}, drawing says {p['room']}",
                     f"{tag} ({p['item']}) was photographed in {loc['room']} on {loc['at']}; drawing {p['sheet']} puts it in {p['room']}.",
                     rec, 0.92 if sig.get("serial") else 0.85, [tag], [loc["room"], p["room"]], needs_human=True,
                     seen_room=loc["room"], planned_room=p["room"]))
    return out


# ------------------------------------------------------------------ 2. deliveries
def duplicates(s):
    out, seen = [], {}
    for t in sorted(s.tickets, key=lambda t: t["at"]):
        sig = (t.get("po"), tuple(sorted((tg, (l.get("serial") or "")) for l in t["lines"] for tg in l["tags"])))
        if sig in seen and sig[1]:
            first = seen[sig]
            tags = sorted({tg for tg, _ in sig[1]})
            out.append(F("duplicate_ticket", "problem", f"{first['ticket_no']}/{t['ticket_no']}",
                         f"{t['ticket_no']} repeats {first['ticket_no']}",
                         f"{t['ticket_no']} ({t['date']}) lists the same {len(tags)} units and serials as {first['ticket_no']} ({first['date']}) "
                         f"on {t['po']}. Counted once; the second ticket should not be paid twice.",
                         [rc(first["receipt"], f"{first['ticket_no']}: {', '.join(tags)}"),
                          rc(t["receipt"], f"{t['ticket_no']}: same units and serials")],
                         0.95, tags, needs_human=True, duplicate=t["ticket_no"], original=first["ticket_no"]))
        else:
            seen.setdefault(sig, t)
    return out


def words(s):
    return {w for w in re.findall(r"[a-z]+", (s or "").lower()) if len(w) > 2} - {"the", "and", "unit", "units"}


def short_deliveries(s, dup_tickets):
    out = []
    for t in s.tickets:
        if t["ticket_no"] in dup_tickets:
            continue
        for l in t["lines"]:
            claimed = l["tags"]
            if len(claimed) < 2 and l["qty"] < 2:
                continue
            t0 = day(t["date"])
            window = lambda at: at and t0 <= day(at) <= t0 + timedelta(days=2)
            seen = sorted({x["tag"] for x in s.sightings if x["tag"] in claimed and window(x["at"])})
            photos = sorted({x["receipt"]["file"] for x in s.sightings if x["tag"] in claimed and window(x["at"])})
            po_line = s.po_of.get(claimed[0]) if claimed else None
            item_words = words(po_line["item"] if po_line else l.get("description")) | words(t.get("vendor"))
            said = [st for st in s.statements if st["type"] == "quantity" and st.get("quantity") is not None
                    and st["quantity"] < l["qty"] and window(st["at"])
                    and (words(st.get("equipment_type")) | words(st.get("vendor"))) & item_words]
            if len(seen) >= l["qty"] or not (said or (seen and len(seen) < l["qty"])):
                continue
            missing = [c for c in claimed if c not in seen]
            n_seen = min([len(seen)] + [st["quantity"] for st in said]) if said else len(seen)
            rec = []
            if po_line:
                rec.append(rc(po_line["receipt"], f"{po_line['po']} orders {po_line['qty']} x {po_line['model']} ({', '.join(po_line['tags'])})"))
            rec.append(rc({**t["receipt"], "bbox": l.get("box")}, f"{t['ticket_no']} says {l['qty']} delivered, signed as received"))
            for f in photos:
                n = len([x for x in s.sightings if x["receipt"]["file"] == f and x["tag"] in claimed])
                rec.append(rc({"file": f}, f"photo shows {n}: {', '.join(x['tag'] for x in s.sightings if x['receipt']['file'] == f and x['tag'] in claimed)}"))
            for st in said:
                rec.append(rc(st["receipt"], f"{st['source']}: \"{st['english']}\""))
            srcs = len(photos) + len(said)
            out.append(F("short_delivery", "problem", f"{t['ticket_no']}", f"{t['ticket_no']}: {l['qty']} signed for, {n_seen} arrived",
                         f"{t['ticket_no']} ({t['po']}) was signed for {l['qty']} x {l.get('description') or l['tag']}, but only {n_seen} "
                         f"are on site ({', '.join(seen) or 'none photographed'}). Missing: {', '.join(missing) or 'unknown'}.",
                         rec, min(0.97, 0.75 + 0.1 * srcs), claimed, needs_human=True,
                         ordered=po_line["qty"] if po_line else None, ticketed=l["qty"], seen=n_seen, missing=missing))
    return out


def serials(s):
    out, done = [], set()
    plate = {}
    for x in s.sightings:
        if x.get("serial"):
            plate[x["tag"]] = x
    tick = {}
    for t in s.tickets:
        for l in t["lines"]:
            if l.get("serial") and len(l["tags"]) == 1:
                tick[l["tags"][0]] = (t, l)
    for tag, (t, l) in tick.items():
        if tag in done or tag not in plate or key(l["serial"]) == key(plate[tag]["serial"]):
            continue
        other = next((o for o, p in plate.items() if o != tag and key(p["serial"]) == key(l["serial"])), None)
        if other and other in tick and key(tick[other][1]["serial"]) == key(plate[tag]["serial"]):
            t2, l2 = tick[other]
            done |= {tag, other}
            pair = "/".join(sorted([tag, other]))
            out.append(F("swapped_serials", "problem", pair, f"Serials swapped between {tag} and {other} paperwork",
                         f"{t['ticket_no']} gives {tag} serial {l['serial']}, but that serial is on {other}'s nameplate; "
                         f"{t2['ticket_no']} gives {other} serial {l2['serial']}, which is on {tag}'s nameplate. The units are "
                         f"where the drawing wants them; the delivery records (and warranty/asset register) are crossed.",
                         [rc({**t["receipt"], "bbox": l.get("box")}, f"{t['ticket_no']}: {tag} serial {l['serial']}"),
                          rc({**t2["receipt"], "bbox": l2.get("box")}, f"{t2['ticket_no']}: {other} serial {l2['serial']}"),
                          rc(plate[tag]["receipt"], f"{tag} nameplate: serial {plate[tag]['serial']}"),
                          rc(plate[other]["receipt"], f"{other} nameplate: serial {plate[other]['serial']}")],
                         0.95, sorted([tag, other]), needs_human=True))
        elif tag not in done:
            out.append(F("serial_mismatch", "problem", tag, f"{tag} serial differs from its ticket",
                         f"{t['ticket_no']} gives {tag} serial {l['serial']}; the nameplate reads {plate[tag]['serial']}.",
                         [rc({**t["receipt"], "bbox": l.get("box")}, f"ticket serial {l['serial']}"),
                          rc(plate[tag]["receipt"], f"nameplate serial {plate[tag]['serial']}")], 0.85, [tag], needs_human=True))
    return out


# ------------------------------------------------------------------ 3. right thing
def models(s):
    out, done = [], set()
    for x in s.sightings:
        tag = x["tag"]
        if not x.get("model") or tag in done or tag not in s.po_of:
            continue
        done.add(tag)
        line = s.po_of[tag]
        ok, approved, rejected = s.approved_models(tag)
        mk = key(x["model"])
        if mk == key(line["model"]):
            continue
        po_rec = rc(line["receipt"], f"{line['po']} orders {line['maker']} {line['model']}")
        seen_rec = rc(x["receipt"], f"{tag} nameplate reads {x['model']}")
        if mk in ok:
            sub = next(a for a in approved if key(a["model"]) == mk)
            out.append(F("model_equal", "settled", tag, f"{tag} is {x['model']}: approved equal",
                         f"{tag}'s nameplate says {x['model']}, not {line['model']}, but {sub['id']} approved {x['model']} as an equal "
                         f"on {sub['date']}. No action.", [seen_rec, po_rec, rc(sub["receipt"], f"{sub['id']} {sub['status']}: {sub['note']}")],
                         0.93, [tag]))
        else:
            rej = [r for r in rejected if key(r["model"]) == mk]
            rec = [seen_rec, po_rec] + [rc(r["receipt"], f"{r['id']} {r['status']}: {r['note']}") for r in rej]
            out.append(F("wrong_model", "problem", tag, f"{tag} is {x['model']}, ordered {line['model']}",
                         f"{tag}'s nameplate reads {x['model']}" + (f" ({x.get('rating')})" if x.get("rating") else "") +
                         f"; {line['po']} ordered {line['model']} and no approved submittal covers {x['model']}"
                         + (f" ({', '.join(r['id'] for r in rej)} rejected it)." if rej else "."),
                         rec, 0.95 if rej else 0.88, [tag], needs_human=True, ordered_model=line["model"], seen_model=x["model"]))
    return out


def never_ordered(s):
    out = []
    for tag, p in s.plan.items():
        if tag in s.po_of:
            continue
        rec = [plan_receipt(s, tag)]
        rec += [rc(ph["receipt"], f"{ph['at']}: {ph['summary']}") for ph in s.photos if s.room_of(ph.get("room_sign")) == p["room"]]
        out.append(F("never_ordered", "problem", tag, f"{tag} is on the drawings but on no PO",
                     f"{tag} ({p['item']}) is scheduled on {p['sheet']} for {p['room']}, but none of the {len({l['po'] for l in s.po_lines})} "
                     f"purchase orders includes it, and no ticket or photo shows one.",
                     rec, 0.9, [tag], [p["room"]], needs_human=True))
    return out


def unconfirmed(s):
    out = []
    for c in s.claims:
        if c.get("type") != "delivered":
            continue
        for tag in [t for t in c.get("tags", []) if t in s.plan]:
            if s.tickets_for(tag) or s.sightings_of(tag):
                continue
            room = s.plan[tag]["room"]
            against = [st for st in s.statements if day(st["at"]) >= day(c["at"]) and
                       (room in st.get("rooms", []) or tag in st.get("tags", []))]
            looked = [p for p in s.photos if s.room_of(p.get("room_sign")) == room and p["at"] and day(p["at"]) >= day(c["at"])]
            if looked:   # someone photographed the room after the claimed delivery, and the unit is not in it
                p = max(looked, key=lambda p: p["at"])
                rec = [rc(c["receipt"], f"{c['from']}: delivered {c.get('date') or ''}"),
                       rc(p["receipt"], f"{p['at']}: {room} photographed: {p['summary']}")]
                rec += [rc(st["receipt"], f"{st['at']} {st['source']}: \"{st['english']}\"") for st in against]
                out.append(F("claim_contradicted", "problem", tag, f"Vendor says {tag} was delivered; {room} is empty of it",
                             f"The vendor says {tag} was delivered on {c.get('date') or c['at'][:10]}, but there is no signed ticket, and a photo "
                             f"of {room} on {p['at']} does not show it ({p['summary']}). Treat {tag} as not delivered; ask the vendor for proof of delivery.",
                             rec, 0.85, [tag], [room], needs_human=True,
                             action={"type": "email", "to": c["from"], "subject": f"{tag}: no record of delivery on site",
                                     "body": f"Your note says {tag} was delivered on {c.get('date') or c['at'][:10]}. We have no signed delivery "
                                             f"note, and {room} was photographed on {p['at'][:10]} without it. Please send the signed delivery "
                                             f"note or confirm the dispatch date."}))
                continue
            rec = [rc(c["receipt"], f"{c['from']}: delivered {c.get('date') or ''}")]
            rec += [rc(st["receipt"], f"{st['at']} {st['source']}: \"{st['english']}\"") for st in against]
            out.append(F("unconfirmed", "blind_spot", tag, f"Can't confirm {tag} is on site",
                         f"The vendor says {tag} was delivered on {c.get('date') or c['at'][:10]}, but there is no signed ticket and no photo"
                         + (f", and on {against[0]['at'][:10]} the site walk said: \"{against[0]['english']}\"" if against else "")
                         + f". Can't confirm. One photo of {room} would settle it.",
                         rec, 0.5, [tag], [room], needs_human=True,
                         mission={"room": room, "ask": f"Photo of {room}: is {tag} there? Show the nameplate if it is."}))
    return out


# ------------------------------------------------------------------ 4. decisions
def decisions(s):
    out = []
    rfi = [o for o in s.obs if o["kind"] in ("rfi", "message") and "rfi" in (o.get("subject") or "").lower()]
    for st in s.statements:
        if st["type"] != "decision" or not st.get("approved"):
            continue
        dated = [sh for sh in s.sheets if sh.get("date")]
        newest = max(dated, key=lambda sh: sh["date"]) if dated else None
        if newest and day(newest["date"]) >= day(st["at"]):
            continue   # a drawing was revised after the decision: assume it may be recorded; not raised
        recorded = [r for r in rfi if day(r["at"]) >= day(st["at"]) and any(t in r.get("body", "") for t in st.get("tags", []))]
        if recorded:
            continue
        t0, t1 = st["receipt"]["t"]
        subj = (st.get("tags") or st.get("rooms") or ["decision"])[0]
        out.append(F("unrecorded_decision", "problem", subj, f"{subj}: decision on the {st['at'][:10]} walk never recorded",
                     f"On {st['at'][:10]} the site walk recorded an approved change: \"{st['english']}\" "
                     f"(at {int(t0 // 60):02d}:{t0 % 60:04.1f}). No RFI records it"
                     + (f", and the newest drawing is {newest['sheet']} rev {newest['rev']} dated {newest['date']}, before the decision" if newest else "")
                     + ". Drafted an RFI for approval.",
                     [rc(st["receipt"], f"{st['source']} {int(t0 // 60):02d}:{t0 % 60:04.1f}-{int(t1 // 60):02d}:{t1 % 60:04.1f}: \"{st['receipt']['quote']}\"")]
                     + ([rc(newest["receipt"], f"{newest['sheet']} rev {newest['rev']}, {newest['date']}")] if newest else []),
                     0.85, st.get("tags", []), st.get("rooms", []), needs_human=True,
                     action={"type": "draft_rfi", "subject": f"Confirm field change: {st['english']}",
                             "body": f"During the site walk on {st['at'][:10]} the PM approved: \"{st['receipt']['quote']}\". "
                                     f"Please confirm and issue a drawing revision.", "status": "awaiting_approval"}))
    return out


# ------------------------------------------------------------------ 5. blind spots
def stale_rooms(s):
    out = []
    for room in s.rooms:
        done = [t for t in s.tasks if room in t["rooms"] and t["status"].lower() in ("complete", "in progress")]
        if not done:
            continue
        at, receipt = s.last_evidence(room)
        last = day(at) if at else None
        claimed = max(day(t["finish"]) for t in done)
        if last and (s.today - last).days < config.STALE_DAYS:
            continue
        if last and claimed <= last:
            continue
        days = (s.today - last).days if last else None
        locked = [st for st in s.statements if room in st.get("rooms", []) and st["type"] == "no_access"]
        task = max(done, key=lambda t: t["finish"])
        rec = [rc(task["receipt"], f"{task['task']} {task['name']}: {task['status']} by {task['finish']}")]
        if receipt:
            rec.append(rc(receipt, f"last evidence from inside {room}: {at}"))
        rec += [rc(st["receipt"], f"{st['at']} {st['source']}: \"{st['english']}\"") for st in locked]
        out.append(F("stale_room", "blind_spot", room, f"No eyes on {room} for {days} days",
                     f"The schedule says {task['name'].lower()} finished on {task['finish']}, but nothing from inside {room} has been "
                     f"seen since {at[:10] if at else 'ever'} ({days} days)"
                     + (f"; on {locked[0]['at'][:10]} the walk could not get in ({locked[0]['english']})" if locked else "")
                     + f". Can't confirm the work. Mission: one photo of {room}.",
                     rec, 0.6, [t for t in s.plan if s.plan[t]["room"] == room], [room], needs_human=True,
                     days_silent=days, mission={"room": room, "ask": f"Photo of {room} showing the installed equipment and its tag."}))
    return out


# ------------------------------------------------------------------ 6. tomorrow
def tomorrow(s, findings):
    out, ok = [], []
    tmr = s.today + timedelta(days=1)
    open_by_tag = {}
    for f in findings:
        if f["severity"] in ("problem", "blind_spot"):
            for t in f["tags"]:
                open_by_tag.setdefault(t, []).append(f)
    for task in [t for t in s.tasks if day(t["start"]) == tmr]:
        reasons, rec = [], [rc(task["receipt"], f"{task['task']} {task['name']}, {task['start']}, in {', '.join(task['rooms'])}")]
        needs_in_room = bool(re.search(r"(?i)commission|terminate|test|energi", task["name"]))
        for tag in task["tags"]:
            loc = s.location(tag)
            if not loc:
                etas = [c for c in s.claims + s.statements if c.get("type") == "eta" and tag in c.get("tags", [])]
                reasons.append(f"{tag} is not on site" + (f" (vendor ETA {etas[0].get('date')})" if etas and etas[0].get("date") else ""))
                rec += [rc(e["receipt"], f"ETA for {tag}: {e.get('date') or e.get('english')}") for e in etas[:1]]
            elif loc["in_store"] and needs_in_room:
                reasons.append(f"{tag} is still in the store yard (last seen {loc['at']})")
                rec.append(rc(loc["receipt"], f"{tag} in store, {loc['at']}"))
            elif not loc["in_store"] and loc["room"] not in task["rooms"]:
                reasons.append(f"{tag} is in {loc['room']}, not {', '.join(task['rooms'])}")
                rec.append(rc(loc["receipt"], f"{tag} seen in {loc['room']}, {loc['at']}"))
            for f in open_by_tag.get(tag, []):
                if f["kind"] in ("wrong_model", "short_delivery", "wrong_place"):
                    reasons.append(f"open finding: {f['title']}")
        if reasons:
            reasons = list(dict.fromkeys(reasons))
            out.append(F("tomorrow_failure", "risk", task["task"], f"{task['task']} {task['name']} will stall tomorrow",
                         f"{task['name']} ({task['start']}) can't go ahead as planned: " + "; ".join(reasons) + ".",
                         rec, 0.85, task["tags"], task["rooms"], needs_human=True, date=str(tmr), reasons=reasons))
        else:
            ok.append(task["task"])
    return out, ok


def unmatched(s):
    return [F("unmatched", "blind_spot", o["tag_text"].splitlines()[0], f"Can't match \"{o['tag_text'].splitlines()[0]}\" to the plan",
              f"A photo shows a label \"{o['tag_text'].splitlines()[0]}\" that matches no planned tag. Not forced into a match.",
              [rc(o["receipt"], f"label {o['tag_text'].splitlines()[0]}")], 0.5, needs_human=True) for o in s.unmatched]


def linked(s):
    """Records whose printed label differs from the plan's tag but were linked (shown as settled)."""
    out, done = [], set()
    for x in s.sightings:
        if x["printed"].strip().upper() != x["tag"] and x["tag"] not in done:
            done.add(x["tag"])
            tick = [(t, l) for t, l in s.tickets_for(x["tag"]) if x.get("serial") and key(l.get("serial")) == key(x["serial"])]
            rec = [rc(x["receipt"], f"label reads \"{x['printed']}\"")]
            rec += [rc(t["receipt"], f"{t['ticket_no']}: {x['tag']} serial {l['serial']}") for t, l in tick]
            out.append(F("linked", "settled", x["tag"], f"\"{x['printed']}\" is {x['tag']}",
                         f"The label \"{x['printed']}\" is {x['tag']}: same identifier once formatting is ignored"
                         + (f", and the serial {x['serial']} matches {tick[0][0]['ticket_no']}" if tick else "") + ".",
                         rec, 0.9 if tick else 0.75, [x["tag"]]))
    return out


def run(observations, today=None):
    s = Site(observations, today)
    dups = duplicates(s)
    f = dups + short_deliveries(s, {d["duplicate"] for d in dups}) + wrong_place(s) + serials(s) + models(s) \
        + never_ordered(s) + unconfirmed(s) + decisions(s) + stale_rooms(s) + unmatched(s) + linked(s)
    tm, ok = tomorrow(s, f)
    return s, f + tm, ok
