"""Storyboard A: a delivery at the gate, checked before anyone signs.

The storekeeper photographs the ticket and the load. Gemini reads both (as everywhere else); this file
compares in code: each ticket line against the PO, the approved and rejected submittals, what is
already on site, and what the load photos actually show. Verdict per line: accept, refuse or missing,
and how many to sign for. A note to the vendor is drafted for a person to approve, never sent.
"""
from . import actions, checks, tools
from .site import key


def _vendor_address(site, po):
    """A vendor address only if the evidence shows one for this PO; never guessed."""
    for m in site.by["message"]:
        if po and po.upper() in (m["subject"] + " " + m["body"]).upper():
            return m["from"]
    return ""


def check(ticket_file, load_files):
    st = tools.state(refresh=True)
    s = st["site"]
    t = next((x for x in s.tickets if x["receipt"]["file"] == ticket_file), None)
    if not t:
        return tools.env("Couldn't read that ticket. Take the photo again, flat and in focus.", confidence=0.0, needs_human=True)
    load = [x for f in load_files for x in s.sightings_in(f)]
    counted = sum(max([c["n"] for c in p.get("counts", []) if "crate" in c["what"].lower()] or [0])
                  for p in s.photos if p["receipt"]["file"] in load_files)
    lines, rec, refuse, missing, accept = [], [], [], [], []
    rec.append(checks.rc(t["receipt"], f"{t.get('ticket_no')} ({t.get('po')}, {t.get('date')}): "
                         + ", ".join(f"{l.get('tag')} x{l['qty']}" for l in t["lines"])))
    claimed = []
    for l in t["lines"]:
        if not l["tags"]:
            lines.append({"line": l.get("tag"), "verdict": "refuse", "why": f"“{l.get('tag')}” is not on the drawings or any PO"})
            refuse.append(l.get("tag"))
            continue
        claimed += l["tags"]
    for tag in claimed:
        po = s.po_of.get(tag)
        seen_here = [x for x in load if x["tag"] == tag]
        before = [(tt, ll) for tt, ll in s.tickets_for(tag) if tt["receipt"]["file"] != ticket_file]
        row = {"line": tag, "verdict": "accept", "why": ""}
        if po and t.get("po") and key(po["po"]) != key(t["po"]):
            row.update(verdict="refuse", why=f"{tag} is on {po['po']}, not {t['po']}")
        elif not seen_here:
            row.update(verdict="missing", why=f"{tag} is on the ticket but not in the load photos")
        else:
            x = seen_here[0]
            ok, approved, rejected = s.approved_models(tag)
            rej = [r for r in rejected if x.get("model") and key(r["model"]) == key(x["model"])]
            rec.append(checks.rc(x["receipt"], f"load photo: {x['printed']}" + (f", model {x['model']}" if x.get("model") else "")
                                 + (f", S/N {x['serial']}" if x.get("serial") else "")))
            if x.get("model") and key(x["model"]) not in ok:
                why = f"crate says {x['model']}; {po['po']} ordered {po['model']}"
                if rej:
                    why += f", and {rej[0]['id']} rejected {x['model']}"
                    rec.append(checks.rc(rej[0]["receipt"], f"{rej[0]['id']} {rej[0]['status']}: {rej[0]['note']}"))
                row.update(verdict="refuse", why=why)
            elif before and s.seen(tag) and any(y["receipt"]["file"] not in load_files for y in s.sightings_of(tag)):
                row.update(verdict="refuse", why=f"{tag} is already on site ({before[0][0].get('ticket_no')}): possible duplicate")
            elif x.get("model") and key(x["model"]) != key(po["model"]):
                eq = next(a for a in approved if key(a["model"]) == key(x["model"]))
                row["why"] = f"{x['model']} is an approved equal ({eq['id']})"
            seen_before = any(y["receipt"]["file"] not in load_files for y in s.sightings_of(tag))
            said = [c for c in s.claims if c.get("type") == "delivered" and tag in c.get("tags", [])]
            if row["verdict"] == "accept" and before and not seen_before:
                tk, _ = before[0]
                row["why"] = f"this is the one {tk.get('ticket_no')} signed for on {tk.get('date')} but never came; it closes that shortfall"
                rec.append(checks.rc(tk["receipt"], f"{tk.get('ticket_no')} ({tk.get('date')}): {tag} signed for, never seen on site"))
            elif row["verdict"] == "accept" and said and not before and not seen_before:
                c = said[0]
                row["why"] = (f"the vendor's email of {c['at'][:10]} said it was already delivered; it wasn't. "
                              f"Today is its first arrival, so pay against this delivery, not that email")
                rec.append(checks.rc(c["receipt"], f"{c['from']}, {c['at'][:10]}: says {tag} delivered"))
        if po:
            rec.append(checks.rc(po["receipt"], f"{po['po']} line {po['line']}: {po['maker']} {po['model']}"))
        {"accept": accept, "refuse": refuse, "missing": missing}[row["verdict"]].append(tag)
        lines.append(row)
    extra = sorted({x["tag"] for x in load} - set(claimed))
    for tag in extra:
        lines.append({"line": tag, "verdict": "refuse", "why": f"{tag} is in the load but not on the ticket"})
    n = len(claimed)
    head = f"Sign for {len(accept)} of {n}." if refuse or missing else f"All {n} check out. Sign for {n}."
    parts = [head]
    for r in lines:
        if r["verdict"] != "accept":
            parts.append(f"{'Refuse' if r['verdict'] == 'refuse' else 'Missing'} {r['line']}: {r['why']}.")
    for r in lines:
        if r["verdict"] == "accept" and r["why"]:
            parts.append(f"{r['line']}: {r['why'][0].upper() + r['why'][1:]}.")
    if counted and counted != n:
        parts.append(f"The photos show {counted} crates; the ticket lists {n}.")
    answer = " ".join(parts)
    drafted = None
    if refuse or missing:
        to = _vendor_address(s, t.get("po"))
        body = (f"Delivery {t.get('ticket_no')} against {t.get('po')} arrived on {t.get('date')}. "
                f"We are signing for {len(accept)} of {n}: " + "; ".join(f"{r['line']}: {r['why']}" for r in lines if r["verdict"] != "accept")
                + ". Please arrange collection or replacement, and a corrected delivery note.")
        drafted = actions.propose_action("email", f"{t.get('ticket_no')}: signing for {len(accept)} of {n}", body, to=to,
                                         finding_id=f"gate:{t.get('ticket_no')}")
    tools.state(refresh=True)
    return tools.env(answer, receipts=rec, confidence=0.9 if load else 0.4, needs_human=bool(refuse or missing),
                     ticket=t.get("ticket_no"), po=t.get("po"), sign_for=len(accept), of=n, lines=lines,
                     crates_counted=counted, drafted=drafted and drafted["answer"], action_id=drafted and drafted.get("action_id"))
