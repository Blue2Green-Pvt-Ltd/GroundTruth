"""Read the digital paperwork: drawings and POs (PDF text layer), schedule and submittals (CSV), emails.

Drawings, POs and CSVs are read exactly from their text and vector layers: no model involved.
Emails are free text, so Gemini lists the claims in them, and code keeps a claim only if its
quote appears word for word in the email.
"""
import csv, email, os, re
from email import policy
from email.utils import parsedate_to_datetime

import fitz

from .. import config, llm

TAG = re.compile(r"^[A-Z]{1,5}(?:-[A-Z0-9]{1,4}){1,2}$")
ROOM = re.compile(r"^[A-Z]{1,2}-\d{2,3}$")


def rel(path):
    return os.path.relpath(path, config.EVIDENCE).replace("\\", "/")


def rnd(b):
    return [round(v, 1) for v in b]


def split_basis(s):
    s = " ".join(s.split())
    parts = s.rsplit(" ", 1)
    return (parts[0], parts[1]) if len(parts) == 2 and re.search(r"\d", parts[1]) else (None, None)


# ------------------------------------------------------------------ drawings
def drawing(path):
    f, out = rel(path), []
    page = fitz.open(path)[0]
    words = page.get_text("words")
    text = page.get_text()
    m = re.search(r"\b([A-Z]-\d{3})\s+REV\s+(\w+)", text)
    sheet = m.group(1) if m else os.path.splitext(os.path.basename(path))[0]
    title = re.search(r"TITLE\s*\n?(.+)", text)
    title = title.group(1).strip() if title else ""
    dt = re.search(r"DATE\s+(\d{4}-\d{2}-\d{2})", text)
    out.append({"kind": "sheet", "sheet": sheet, "rev": m.group(2) if m else None, "date": dt.group(1) if dt else None, "title": title,
                "receipt": {"file": f, "page": 1}})
    # equipment schedule table
    for t in page.find_tables().tables:
        rows = t.extract()
        if not rows or rows[0][0] != "TAG":
            continue
        for i, r in enumerate(rows[1:], 1):
            maker, model = split_basis(r[2])
            out.append({"kind": "plan_item", "tag": r[0].strip(), "item": " ".join(r[1].split()), "basis": r[2],
                        "maker": maker, "model": model, "qty": int(r[3]), "room": r[4].strip(), "sheet": sheet,
                        "receipt": {"file": f, "page": 1, "bbox": rnd(t.rows[i].bbox), "row": r[0].strip()}})
    # general arrangement: rooms and equipment positions from the vector layer
    lv = re.search(r"Level (\d)", title)
    if lv and "general arrangement" in title.lower():
        level = "L" + lv.group(1)
        rects = [(g["rect"], g) for g in page.get_drawings() if g.get("items") and g["items"][0][0] == "re"]
        walls = [r for r, g in rects if (g.get("width") or 0) >= 3.5 and g.get("fill")]
        equip = [r for r, g in rects if g.get("fill") and abs(g["fill"][0] - 0.87) < 0.02]
        outline = fitz.Rect(walls[0])
        for r in walls:
            outline |= r
        fp = re.search(r"Footprint (\d+(?:\.\d+)?) x (\d+(?:\.\d+)?)", text)
        mpp = float(fp.group(1)) / outline.width if fp else None   # metres per drawing unit
        spans = [s for b in page.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]]
        to_m = lambda r: [round((r.x0 - outline.x0) * mpp, 2), round((r.y0 - outline.y0) * mpp, 2),
                          round(r.width * mpp, 2), round(r.height * mpp, 2)] if mpp else None
        for i, s in enumerate(spans):
            txt = s["text"].strip()
            if ROOM.match(txt) and s["size"] >= 13.5 and s["color"] == 0:
                c = fitz.Point((s["bbox"][0] + s["bbox"][2]) / 2, (s["bbox"][1] + s["bbox"][3]) / 2)
                inside = [r for r in walls if r.contains(c)]
                if not inside:
                    continue
                r = min(inside, key=lambda r: r.width * r.height)
                name = spans[i + 1]["text"].strip() if i + 1 < len(spans) else ""
                out.append({"kind": "plan_room", "room": txt, "name": name, "level": level, "sheet": sheet,
                            "rect": rnd(r), "rect_m": to_m(r), "receipt": {"file": f, "page": 1, "bbox": rnd(r)}})
            elif TAG.match(txt) and s["color"] != 0 and s["size"] < 13:
                c = fitz.Point((s["bbox"][0] + s["bbox"][2]) / 2, (s["bbox"][1] + s["bbox"][3]) / 2)
                if not equip:
                    continue
                r = min(equip, key=lambda r: abs((r.x0 + r.x1) / 2 - c.x) + abs((r.y0 + r.y1) / 2 - c.y))
                out.append({"kind": "plan_position", "tag": txt, "level": level, "sheet": sheet, "rect": rnd(r),
                            "rect_m": to_m(r), "receipt": {"file": f, "page": 1, "bbox": rnd(r | fitz.Rect(s["bbox"]))}})
        out.append({"kind": "plan_outline", "level": level, "sheet": sheet, "rect": rnd(outline),
                    "size_m": [float(fp.group(1)), float(fp.group(2))] if fp else None, "receipt": {"file": f, "page": 1}})
    return out


# ------------------------------------------------------------------ purchase orders
def purchase_order(path):
    f, out = rel(path), []
    page = fitz.open(path)[0]
    head, po = {}, None
    for t in page.find_tables().tables:
        rows = t.extract()
        if rows and rows[0][0] == "PO number":
            for r in rows:
                head[r[0]] = r[1]
                head[r[2]] = r[3]
            po = head.get("PO number")
        elif rows and rows[0][0] == "Line":
            for i, r in enumerate(rows[1:], 1):
                if not r[0].strip().isdigit():
                    continue
                maker, model = split_basis(r[3])
                tags = [x.strip() for x in " ".join(r[1].split()).split(",") if x.strip()]
                out.append({"kind": "po_line", "po": po, "line": int(r[0]), "tags": tags,
                            "item": " ".join(r[2].split()), "maker": maker, "model": model, "qty": int(r[4]),
                            "unit_inr": int(r[5].replace(",", "")), "vendor": head.get("Vendor"), "date": head.get("Date"),
                            "receipt": {"file": f, "page": 1, "bbox": rnd(t.rows[i].bbox), "row": f"line {r[0]}"}})
    out.insert(0, {"kind": "po", "po": po, "vendor": head.get("Vendor"), "date": head.get("Date"),
                   "receipt": {"file": f, "page": 1}})
    return out


def invoice(path):
    """A vendor invoice: what the vendor asks to be paid, line by line, with the delivery note each line bills."""
    f, out = rel(path), []
    page = fitz.open(path)[0]
    head = {}
    for t in page.find_tables().tables:
        rows = t.extract()
        if rows and rows[0][0] == "Invoice number":
            for r in rows:
                head[r[0]] = r[1]
                head[r[2]] = r[3]
        elif rows and rows[0][0] == "Line":
            for i, r in enumerate(rows[1:], 1):
                if not r[0].strip().isdigit():
                    continue
                tags = [x.strip() for x in " ".join(r[2].split()).split(",") if x.strip()]
                out.append({"kind": "invoice_line", "invoice": head.get("Invoice number"), "po": head.get("Customer PO"),
                            "line": int(r[0]), "ref": " ".join(r[1].split()), "tags": tags, "item": " ".join(r[3].split()),
                            "qty": int(r[4]), "unit_inr": int(r[5].replace(",", "")), "amount_inr": int(r[6].replace(",", "")),
                            "receipt": {"file": f, "page": 1, "bbox": rnd(t.rows[i].bbox), "row": f"line {r[0]}"}})
    out.insert(0, {"kind": "invoice", "invoice": head.get("Invoice number"), "po": head.get("Customer PO"), "date": head.get("Date"),
                   "amount_inr": sum(l["amount_inr"] for l in out), "receipt": {"file": f, "page": 1}})
    return out


# ------------------------------------------------------------------ CSV logs
def schedule(path):
    f = rel(path)
    out = []
    for i, r in enumerate(csv.DictReader(open(path, encoding="utf-8")), 2):
        out.append({"kind": "task", "task": r["task_id"], "name": r["task"], "rooms": r["room"].split(";"),
                    "tags": [t for t in r["equipment"].split(";") if t], "start": r["start"], "finish": r["finish"],
                    "status": r["status"], "pct": int(r["percent_complete"]),
                    "receipt": {"file": f, "row": i, "quote": ",".join(r.values())}})
    return out


def submittals(path):
    f = rel(path)
    out = []
    for i, r in enumerate(csv.DictReader(open(path, encoding="utf-8")), 2):
        maker, model = split_basis(r["proposed"])
        out.append({"kind": "submittal", "id": r["submittal_id"], "po": r["po"], "item": r["item"], "maker": maker,
                    "model": model, "status": r["status"], "date": r["date"], "note": r["reviewer_note"],
                    "receipt": {"file": f, "row": i, "quote": ",".join(r.values())}})
    return out


# ------------------------------------------------------------------ emails
CLAIM_SCHEMA = {"type": "object", "properties": {"claims": {"type": "array", "items": {"type": "object", "properties": {
    "type": {"type": "string", "enum": ["delivered", "dispatched", "eta", "delay", "other"]},
    "tags": {"type": "array", "items": {"type": "string"}},
    "po": {"type": "string"}, "qty": {"type": "integer"}, "serials": {"type": "array", "items": {"type": "string"}},
    "date": {"type": "string", "description": "YYYY-MM-DD the claim is about, if stated"},
    "quote": {"type": "string", "description": "exact words copied from the email that state this claim"}},
    "required": ["type", "quote"]}}}, "required": ["claims"]}
CLAIM_PROMPT = """You read construction site emails. List every factual claim about equipment: what was delivered,
dispatched, or is expected (ETA), or delayed. Copy equipment tags, PO numbers, serials and quantities exactly as
written; leave a field out if the email does not state it. Do not infer tags that are not written.
'quote' must be copied word for word from the email. Year is 2026 unless stated."""


def norm(s):
    return " ".join(s.split()).lower()


def mail(path):
    f = rel(path)
    msg = email.message_from_bytes(open(path, "rb").read(), policy=policy.default)
    body = msg.get_body(preferencelist=("plain",)).get_content()
    sent = parsedate_to_datetime(msg["Date"]).strftime("%Y-%m-%d %H:%M")
    out = [{"kind": "message", "from": msg["From"], "subject": msg["Subject"], "at": sent, "body": body,
            "receipt": {"file": f}}]
    res, _ = llm.extract(CLAIM_PROMPT, CLAIM_SCHEMA, text=f"Subject: {msg['Subject']}\nDate: {sent}\n\n{body}", tag="email")
    for c in res["claims"]:
        ok = norm(c["quote"]) in norm(msg["Subject"] + " " + body)
        out.append({"kind": "claim" if ok else "rejected_extraction", "source": "email", "at": sent, "from": msg["From"],
                    **{k: v for k, v in c.items() if k != "quote"},
                    "receipt": {"file": f, "quote": c["quote"]}, **({} if ok else {"reason": "quote not found in email"})})
    return out


def run():
    E = config.EVIDENCE
    out = []
    for name in sorted(os.listdir(os.path.join(E, "drawings"))):
        if name.endswith(".pdf"):
            out += drawing(os.path.join(E, "drawings", name))
    for name in sorted(os.listdir(os.path.join(E, "pos"))):
        out += purchase_order(os.path.join(E, "pos", name))
    out += schedule(os.path.join(E, "schedule.csv"))
    out += submittals(os.path.join(E, "submittals.csv"))
    for name in sorted(os.listdir(os.path.join(E, "emails"))):
        out += mail(os.path.join(E, "emails", name))
    if os.path.isdir(os.path.join(E, "invoices")):
        for name in sorted(os.listdir(os.path.join(E, "invoices"))):
            if name.endswith(".pdf"):
                out += invoice(os.path.join(E, "invoices", name))
    return out
