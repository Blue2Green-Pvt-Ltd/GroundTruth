"""Read pixels: delivery-ticket scans and site photos (Gemini vision).

The model transcribes what is printed and boxes where it is. It is told to copy text exactly and
to leave out anything it cannot read. Matching what it read to the plan is done later, in code.
Photo time and device come from EXIF, not from the model.
"""
import os

from PIL import Image

from .. import config, llm
from .docs import rel

BOX = {"type": "array", "items": {"type": "integer"}, "description": "[ymin, xmin, ymax, xmax] scaled 0-1000"}

TICKET_SCHEMA = {"type": "object", "properties": {
    "ticket_no": {"type": "string"}, "vendor": {"type": "string"}, "date": {"type": "string", "description": "YYYY-MM-DD"},
    "time": {"type": "string"}, "po": {"type": "string"}, "vehicle": {"type": "string"},
    "deliver_to": {"type": "string"}, "received_by": {"type": "string"},
    "stamp": {"type": "string", "description": "text of any rubber stamp"},
    "handwritten_notes": {"type": "string", "description": "any handwritten remarks other than the signature, else empty"},
    "lines": {"type": "array", "items": {"type": "object", "properties": {
        "tag": {"type": "string"}, "description": {"type": "string"}, "qty": {"type": "integer"},
        "serial": {"type": "string", "description": "empty if '-' or blank"}, "box_2d": BOX},
        "required": ["tag", "qty", "box_2d"]}}},
    "required": ["ticket_no", "date", "po", "lines"]}
TICKET_PROMPT = """This is a scanned delivery note from a construction site. Transcribe it exactly as printed.
Copy ticket numbers, PO numbers, tags, serials and quantities character for character. If a field is blank,
'-' or unreadable, leave it empty. Do not correct or complete anything. Give a box for each line item row."""

PHOTO_SCHEMA = {"type": "object", "properties": {
    "room_sign": {"type": "object", "properties": {"code": {"type": "string"}, "name": {"type": "string"}, "box_2d": BOX}},
    "bay_sign": {"type": "string", "description": "store bay letter if a bay sign is visible, else empty"},
    "objects": {"type": "array", "items": {"type": "object", "properties": {
        "object": {"type": "string", "enum": ["equipment", "crate", "cabinet_row", "plinth", "other"]},
        "tag_text": {"type": "string", "description": "text on the yellow tag label, or the large stencil on a crate, exactly as printed"},
        "maker": {"type": "string"}, "model": {"type": "string"}, "serial": {"type": "string"}, "rating": {"type": "string"},
        "box_2d": BOX}, "required": ["object", "box_2d"]}},
    "counts": {"type": "array", "items": {"type": "object", "properties": {
        "what": {"type": "string"}, "n": {"type": "integer"}}, "required": ["what", "n"]}},
    "summary": {"type": "string"}},
    "required": ["objects", "counts", "summary"]}
PHOTO_PROMPT = """A photo taken on a construction site. Report only what is visible and readable.
- room_sign: the room code and name printed on any room sign (leave out if none is visible).
- objects: each piece of equipment, crate, battery cabinet row or empty plinth. For each, copy the tag label or
  crate stencil text exactly, and the nameplate or stencil maker, model, serial and rating exactly as printed.
  Leave a field out if it is not visible or not readable. Never guess or complete a partly read value.
- counts: how many of each kind of object are visible (e.g. crates, equipment units).
- summary: one plain sentence describing the scene."""


def to_px(box, w, h):
    if not box or len(box) != 4:
        return None
    y0, x0, y1, x1 = box
    return [round(x0 * w / 1000), round(y0 * h / 1000), round(x1 * w / 1000), round(y1 * h / 1000)]


def exif(path):
    e = Image.open(path).getexif()
    when = e.get_ifd(0x8769).get(0x9003) or e.get(0x0132)
    when = when[:10].replace(":", "-") + " " + when[11:16] if when else None
    return when, e.get(0x0110)


def ticket(path):
    f = rel(path)
    w, h = Image.open(path).size
    r, _ = llm.extract(TICKET_PROMPT, TICKET_SCHEMA, image=open(path, "rb").read(), mime="image/jpeg", tag="ticket")
    lines = []
    for l in r.pop("lines", []):
        box = to_px(l.pop("box_2d", None), w, h)
        lines.append({**l, "box": box})
    return [{"kind": "ticket", **r, "lines": lines, "receipt": {"file": f}}]


def photo(path):
    f = rel(path)
    w, h = Image.open(path).size
    when, device = exif(path)
    r, _ = llm.extract(PHOTO_PROMPT, PHOTO_SCHEMA, image=open(path, "rb").read(), mime="image/jpeg", tag="photo")
    sign = r.get("room_sign") or {}
    out = [{"kind": "photo", "at": when, "device": device, "room_sign": sign.get("code") or None,
            "room_sign_box": to_px(sign.get("box_2d"), w, h), "bay": r.get("bay_sign") or None,
            "counts": r.get("counts", []), "summary": r.get("summary", ""), "size": [w, h], "receipt": {"file": f}}]
    for i, o in enumerate(r.get("objects", [])):
        box = to_px(o.pop("box_2d", None), w, h)
        out.append({"kind": "seen_object", "at": when, "device": device, "room_sign": sign.get("code") or None,
                    "bay": r.get("bay_sign") or None, **{k: v for k, v in o.items() if v not in ("", None)},
                    "receipt": {"file": f, "bbox": box, "index": i}})
    return out


def run():
    E = config.EVIDENCE
    out = []
    for name in sorted(os.listdir(os.path.join(E, "tickets"))):
        out += ticket(os.path.join(E, "tickets", name))
    for name in sorted(os.listdir(os.path.join(E, "photos"))):
        out += photo(os.path.join(E, "photos", name))
    if os.path.isdir(config.INBOX):
        for name in sorted(os.listdir(config.INBOX)):
            if name.lower().endswith((".jpg", ".jpeg", ".png")):
                f = os.path.join(config.INBOX, name)
                out += ticket(f) if name.upper().startswith("TICKET_") else photo(f)   # gate uploads: TICKET_*.jpg
    return out
