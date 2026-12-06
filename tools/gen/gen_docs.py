"""Generate the paper side of the evidence pack from spec.py.

    python tools/gen/gen_docs.py                  # everything
    python tools/gen/gen_docs.py invoices logs    # only some parts (drawings pos tickets logs invoices gate)

Writes evidence/kestrel-dc1/{drawings,pos,tickets,emails,invoices}/ plus schedule.csv and submittals.csv,
and the gate-demo tickets to assets/gate_demo/.
Deterministic (fixed seeds), free, safe to rerun.
"""
import csv, os, random, math
from email.message import EmailMessage
from email.utils import format_datetime
from datetime import datetime, timezone, timedelta

import fitz  # PyMuPDF: SVG -> PDF
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

import spec as S

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "evidence", "kestrel-dc1")
IST = timezone(timedelta(hours=5, minutes=30))
FONTS = "C:/Windows/Fonts/"


def out(*p):
    path = os.path.join(OUT, *p)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


# ---------------------------------------------------------------- drawings
PX = 20          # px per metre
OX, OY = 90, 90  # plan origin on sheet
W, H = 1587, 1123  # A3 landscape at 96 dpi


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def title_block(sheet, title, scale="1:200"):
    x, y = W - 470, H - 170
    rows = [("PROJECT", f"{S.PROJECT['name']} - {S.PROJECT['location']}"), ("CLIENT", S.PROJECT["client"]),
            ("CONTRACTOR", S.PROJECT["contractor"]), ("TITLE", title),
            ("SHEET", f"{sheet}     REV C     SCALE {scale}     DATE 2026-10-15")]
    s = [f'<rect x="{x}" y="{y}" width="440" height="140" fill="white" stroke="black" stroke-width="2"/>']
    for i, (k, v) in enumerate(rows):
        yy = y + 22 + i * 26
        s.append(f'<text x="{x+10}" y="{yy}" font-size="10" fill="#555">{k}</text>')
        s.append(f'<text x="{x+100}" y="{yy}" font-size="{15 if k in ("TITLE","SHEET") else 13}" '
                 f'font-weight="{"bold" if k in ("TITLE","SHEET") else "normal"}">{esc(v)}</text>')
    s.append(f'<text x="{x}" y="{y-10}" font-size="11" fill="#b00" font-weight="bold">FICTIONAL SAMPLE PROJECT - NOT FOR CONSTRUCTION</text>')
    return s


def plan(level, highlight=None, ox=OX, oy=OY, px=PX, show_equipment=True):
    s = []
    # structural grid
    for i, gx in enumerate(range(0, 61, 12)):
        X = ox + gx * px
        s.append(f'<line x1="{X}" y1="{oy-40}" x2="{X}" y2="{oy+36*px+20}" stroke="#999" stroke-dasharray="12 4 2 4" stroke-width="0.8"/>')
        s.append(f'<circle cx="{X}" cy="{oy-52}" r="11" fill="white" stroke="black"/><text x="{X}" y="{oy-48}" font-size="12" text-anchor="middle">{"ABCDEF"[i]}</text>')
    for j, gy in enumerate(range(0, 37, 12)):
        Y = oy + gy * px
        s.append(f'<line x1="{ox-40}" y1="{Y}" x2="{ox+60*px+20}" y2="{Y}" stroke="#999" stroke-dasharray="12 4 2 4" stroke-width="0.8"/>')
        s.append(f'<circle cx="{ox-52}" cy="{Y}" r="11" fill="white" stroke="black"/><text x="{ox-52}" y="{Y+4}" font-size="12" text-anchor="middle">{j+1}</text>')
    for lv, rid, name, (x, y, w, h) in S.ROOMS:
        if lv != level:
            continue
        hl = highlight and rid in highlight
        fill = "#fff6cc" if hl else ("#f4f4f4" if rid.startswith(("C-", "R-")) else "white")
        s.append(f'<rect id="room-{rid}" x="{ox+x*px}" y="{oy+y*px}" width="{w*px}" height="{h*px}" fill="{fill}" stroke="black" stroke-width="4"/>')
        # door: gap + swing on the south wall (north wall for top-row rooms on L4 roof skipped)
        dx = ox + (x + w * 0.25) * px
        dy = oy + (y + h) * px if y + h < 36 else oy + y * px
        sgn = -1 if y + h < 36 else 1
        s.append(f'<line x1="{dx-18}" y1="{dy}" x2="{dx+18}" y2="{dy}" stroke="white" stroke-width="6"/>')
        s.append(f'<path d="M{dx-18},{dy} L{dx-18},{dy+sgn*36} A36,36 0 0,{1 if sgn<0 else 0} {dx+18},{dy}" fill="none" stroke="black" stroke-width="1"/>')
        ly = oy + (y + h * {"Y-101": 0.93, "G-03": 0.09}.get(rid, 0.5 if rid.startswith(("DH", "C-", "R-")) else 0.74)) * px + (40 if rid.startswith("DH") else 0)
        s.append(f'<text x="{ox+(x+w/2)*px}" y="{ly}" font-size="{18 if w>15 else 14}" font-weight="bold" text-anchor="middle">{rid}</text>')
        s.append(f'<text x="{ox+(x+w/2)*px}" y="{ly+16}" font-size="{11 if px>12 else 9}" text-anchor="middle">{esc(name.upper())}</text>')
        if rid == "G-03":
            for b, (bx, by, bw, bh) in S.STORE_BAYS.items():
                s.append(f'<rect x="{ox+bx*px}" y="{oy+by*px}" width="{bw*px}" height="{bh*px}" fill="none" stroke="#666" stroke-dasharray="6 4"/>')
                s.append(f'<text x="{ox+(bx+0.6)*px}" y="{oy+(by+bh-0.7)*px}" font-size="12" fill="#444">BAY {b}</text>')
        if rid.startswith("DH"):  # rack rows for flavour
            for r in range(6):
                ry = y + 8 + r * 4.5
                s.append(f'<rect x="{ox+(x+4)*px}" y="{oy+ry*px}" width="{28*px}" height="{1.2*px}" fill="none" stroke="#888" stroke-width="1"/>')
    if show_equipment:
        rooms_on = {r[1] for r in S.ROOMS if r[0] == level}
        for e in S.EQ.values():
            if e["room"] not in rooms_on:
                continue
            (cx, cy), (w, d) = e["pos"], e["size"]
            s.append(f'<rect id="eq-{e["tag"]}" x="{ox+(cx-w/2)*px}" y="{oy+(cy-d/2)*px}" width="{w*px}" height="{d*px}" '
                     f'fill="#dde8f5" stroke="#1a3d7c" stroke-width="2"/>')
            above = w < 2 and e["tag"][-1] in "24"
            s.append(f'<text x="{ox+cx*px}" y="{oy+(cy-d/2)*px-5 if above else oy+(cy+d/2)*px+14}" font-size="11" fill="#1a3d7c" text-anchor="middle" font-weight="bold">{e["tag"]}</text>')
    s.append(f'<text x="{ox}" y="{oy+36*px+50}" font-size="12">N &#8593;   Equipment shown at design positions. All dimensions in metres. Footprint 60.0 x 36.0.</text>')
    return s


def svg_doc(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="Helvetica">\n<rect width="{W}" height="{H}" fill="white"/>\n'
            f'<rect x="20" y="20" width="{W-40}" height="{H-40}" fill="none" stroke="black" stroke-width="3"/>\n'
            + "\n".join(body) + "\n</svg>\n")


def schedule_table(rows, x, y):
    cols = [("TAG", 110), ("DESCRIPTION", 250), ("BASIS OF DESIGN", 200), ("QTY", 50), ("ROOM", 80)]
    s = [f'<text x="{x}" y="{y-12}" font-size="16" font-weight="bold">EQUIPMENT SCHEDULE</text>']
    cx = x
    for name, w in cols:
        s.append(f'<rect x="{cx}" y="{y}" width="{w}" height="26" fill="#ddd" stroke="black"/>'
                 f'<text x="{cx+6}" y="{y+18}" font-size="12" font-weight="bold">{name}</text>')
        cx += w
    for i, r in enumerate(rows):
        cx, yy = x, y + 26 * (i + 1)
        for (name, w), v in zip(cols, r):
            s.append(f'<rect x="{cx}" y="{yy}" width="{w}" height="26" fill="white" stroke="black"/>'
                     f'<text x="{cx+6}" y="{yy+18}" font-size="12">{esc(v)}</text>')
            cx += w
    return s


def drawings():
    for sheet, (title, level, rooms) in S.DRAWINGS.items():
        body = title_block(sheet, title)
        if rooms is None:  # general arrangement
            body += plan(level)
        else:
            body += plan(level, highlight=set(rooms), ox=70, oy=130, px=10, show_equipment=True)
            body.append('<text x="70" y="48" font-size="14" font-weight="bold">KEY PLAN (rooms on this sheet shaded)</text>')
            rows = []
            for e in S.EQUIPMENT:
                d = S.EQ[e[0]]
                if d["drawing"] != sheet:
                    continue
                bod = f'{d["maker"]} {d["model"]}' if d["maker"] else "2850 L/min @ 7 bar, listed"
                rows.append((d["tag"], d["item"], bod, 1, d["room"]))
            body += schedule_table(rows, 720, 110)
            body.append(f'<text x="720" y="{150+26*len(rows)+20}" font-size="12">Basis of design manufacturers are fictional. '
                        'Equals require an approved submittal.</text>')
        svg = svg_doc(body)
        with open(out("drawings", f"{sheet}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
        src = fitz.open(out("drawings", f"{sheet}.svg"))
        pdf = fitz.open("pdf", src.convert_to_pdf())
        pdf.set_metadata({"title": f"{sheet} {title}", "subject": S.FICTIONAL})
        pdf.save(out("drawings", f"{sheet}.pdf"))
    print("drawings:", len(S.DRAWINGS))


# ---------------------------------------------------------------- purchase orders
def purchase_orders():
    st = getSampleStyleSheet()
    for po, (vendor, date) in S.VENDORS.items():
        groups = {}
        for e in S.EQUIPMENT:
            d = S.EQ[e[0]]
            if d["po"] == po:
                groups.setdefault((d["item"], d["maker"], d["model"]), []).append(d["tag"])
        doc = SimpleDocTemplate(out("pos", f"{po}.pdf"), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                                title=f"{po} {vendor}", subject=S.FICTIONAL)
        el = [Paragraph(f"<font color='#b00'><b>{S.FICTIONAL.upper()}</b></font>", st["Normal"]), Spacer(1, 6),
              Paragraph(f"<b>{S.PROJECT['contractor']}</b> - Purchase Order", st["Title"]),
              Table([["PO number", po, "Date", date], ["Vendor", vendor, "Project", S.PROJECT["name"]],
                     ["Deliver to", "Kestrel DC-1 site stores, Navi Mumbai", "Terms", "Net 45, DAP site"]],
                    colWidths=[28 * mm, 62 * mm, 22 * mm, 60 * mm],
                    style=[("FONT", (0, 0), (-1, -1), "Helvetica", 9), ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9),
                           ("FONT", (2, 0), (2, -1), "Helvetica-Bold", 9), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]),
              Spacer(1, 10)]
        rows = [["Line", "Tags", "Description", "Make / model", "Qty", "Unit INR", "Amount INR"]]
        total = 0
        for i, ((item, maker, model), tags) in enumerate(groups.items(), 1):
            tagtxt = tags[0] if len(tags) == 1 else ", ".join(tags)
            amt = UNIT * len(tags) if (UNIT := S.UNIT_PRICE_INR[model]) else 0
            total += amt
            rows.append([str(i), Paragraph(tagtxt, st["BodyText"]), Paragraph(item, st["BodyText"]),
                         f"{maker} {model}", str(len(tags)), f"{UNIT:,}", f"{amt:,}"])
        rows.append(["", "", "", "", "", "Total", f"{total:,}"])
        el.append(Table(rows, colWidths=[10 * mm, 38 * mm, 40 * mm, 36 * mm, 10 * mm, 20 * mm, 22 * mm], repeatRows=1,
                        style=[("FONT", (0, 0), (-1, -1), "Helvetica", 8.5), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("GRID", (0, 0), (-1, -2), 0.4, colors.grey), ("FONT", (-2, -1), (-1, -1), "Helvetica-Bold", 9)]))
        el += [Spacer(1, 14), Paragraph("Supply strictly per approved submittals. Any substitution needs written approval "
                                        "before dispatch. Each unit to carry a nameplate with model and serial number, and "
                                        "a stencilled project tag.", st["BodyText"]),
               Spacer(1, 24), Paragraph("Authorised signatory: Procurement Lead (role ID PRC-01)", st["BodyText"])]
        doc.build(el)
    print("POs:", len(S.VENDORS))


# ---------------------------------------------------------------- delivery tickets (scanned look)
def font(name, size):
    return ImageFont.truetype(FONTS + name, size)


def ticket_image(t, rng):
    W_, H_ = 1240, 1650
    img = Image.new("RGB", (W_, H_), (250, 248, 240))
    d = ImageDraw.Draw(img)
    vendor = S.VENDORS[t["po"]][0]
    d.text((70, 60), vendor, font=font("arialbd.ttf", 40), fill=(20, 20, 60))
    d.text((70, 112), "DELIVERY NOTE / CHALLAN", font=font("arial.ttf", 30), fill=(20, 20, 20))
    d.text((70, 150), S.FICTIONAL, font=font("arial.ttf", 18), fill=(170, 0, 0))
    d.text((W_ - 420, 66), t["no"], font=font("courbd.ttf", 54), fill=(10, 10, 10))
    fields = [("Date", t["date"] + "  " + t["time"]), ("Customer PO", t["po"]), ("Project", S.PROJECT["name"]),
              ("Vehicle", t["vehicle"]), ("Deliver to", t["deliver_to"])]
    for i, (k, v) in enumerate(fields):
        y = 215 + i * 50
        d.text((70, y), k + ":", font=font("arial.ttf", 28), fill=(60, 60, 60))
        d.text((330, y), v, font=font("courbd.ttf", 30), fill=(0, 0, 0))
    y0 = 500
    cols = [(70, "Tag"), (290, "Description"), (820, "Qty"), (920, "Serial no.")]
    d.rectangle((60, y0, W_ - 60, y0 + 50), outline=(0, 0, 0), width=2, fill=(225, 225, 225))
    for x, c in cols:
        d.text((x, y0 + 10), c, font=font("arialbd.ttf", 26), fill=(0, 0, 0))
    for i, (tag, desc, qty, serial) in enumerate(t["lines"]):
        y = y0 + 50 + i * 56
        d.rectangle((60, y, W_ - 60, y + 56), outline=(0, 0, 0), width=1)
        d.text((70, y + 13), tag, font=font("cour.ttf", 28), fill=(0, 0, 0))
        d.text((290, y + 13), desc, font=font("cour.ttf", 24), fill=(0, 0, 0))
        d.text((830, y + 13), str(qty), font=font("cour.ttf", 28), fill=(0, 0, 0))
        d.text((920, y + 13), serial or "-", font=font("cour.ttf", 26), fill=(0, 0, 0))
    yb = y0 + 50 + max(4, len(t["lines"])) * 56 + 60
    d.text((70, yb), "Received the above goods in good order and condition.", font=font("arial.ttf", 26), fill=(30, 30, 30))
    d.text((70, yb + 80), "Received by (role ID):", font=font("arial.ttf", 26), fill=(30, 30, 30))
    d.text((390, yb + 62), S.PROJECT["storekeeper"], font=font("Inkfree.ttf", 52), fill=(20, 30, 120))
    d.text((70, yb + 160), "Signature:", font=font("arial.ttf", 26), fill=(30, 30, 30))
    # scribble signature
    pts, x = [], 250
    for k in range(26):
        x += rng.randint(6, 14)
        pts.append((x, yb + 175 + rng.randint(-22, 22)))
    d.line(pts, fill=(20, 30, 120), width=4)
    d.text((70, H_ - 90), "Original - customer copy. Goods once delivered are the customer's responsibility.",
           font=font("arial.ttf", 20), fill=(90, 90, 90))
    # RECEIVED stamp, rotated, red
    st = Image.new("RGBA", (580, 200), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    red = (190, 30, 40, 200)
    sd.rounded_rectangle((6, 6, 574, 194), radius=18, outline=red, width=7)
    sd.text((40, 22), "RECEIVED", font=font("arialbd.ttf", 66), fill=red)
    sd.text((44, 108), f"KESTREL DC-1 STORES  {t['date'][8:]}/{t['date'][5:7]}", font=font("arialbd.ttf", 32), fill=red)
    st = st.rotate(rng.uniform(-14, 9), expand=True, resample=Image.BICUBIC)
    img.paste(st, (W_ - 640 + rng.randint(-30, 30), yb + 30 + rng.randint(-20, 30)), st)
    # scan artefacts: tilt, shading, noise, blur, background desk
    img = img.rotate(rng.uniform(-2.4, 2.4), expand=True, fillcolor=(70, 66, 60), resample=Image.BICUBIC)
    shade = Image.linear_gradient("L").resize(img.size).rotate(rng.choice([0, 90, 180]))
    img = Image.composite(img, Image.new("RGB", img.size, (205, 200, 185)), shade.point(lambda v: 255 - v // 5))
    noise = Image.effect_noise(img.size, 14).convert("RGB")
    img = Image.blend(img, noise, 0.06).filter(ImageFilter.GaussianBlur(0.6))
    return img


def tickets():
    for t in S.TICKETS:
        rng = random.Random(t["no"])
        ticket_image(t, rng).save(out("tickets", f"{t['no']}.jpg"), quality=82)
    print("tickets:", len(S.TICKETS))


# ---------------------------------------------------------------- logs and emails
def logs():
    with open(out("submittals.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["submittal_id", "po", "item", "proposed", "status", "date", "reviewer_note"])
        w.writerows(S.SUBMITTALS)
    with open(out("schedule.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "task", "room", "equipment", "start", "finish", "status", "percent_complete"])
        w.writerows(S.SCHEDULE)
    for m in S.EMAILS:
        e = EmailMessage()
        e["From"] = m["from"]
        e["To"] = "site-team@meridian-build.example"
        e["Subject"] = m["subject"]
        e["Date"] = format_datetime(datetime.strptime(m["date"], "%Y-%m-%d %H:%M").replace(tzinfo=IST))
        e["X-Note"] = S.FICTIONAL
        e.set_content(m["body"])
        with open(out("emails", m["file"]), "wb") as f:
            f.write(bytes(e))
    print("logs + emails:", len(S.EMAILS))


# ---------------------------------------------------------------- vendor invoices
def invoices():
    st = getSampleStyleSheet()
    for inv in S.INVOICES:
        vendor = S.VENDORS[inv["po"]][0]
        doc = SimpleDocTemplate(out("invoices", f"{inv['no']}.pdf"), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                                title=f"{inv['no']} {vendor}", subject=S.FICTIONAL)
        el = [Paragraph(f"<font color='#b00'><b>{S.FICTIONAL.upper()}</b></font>", st["Normal"]), Spacer(1, 6),
              Paragraph(f"<b>{vendor}</b> - Tax Invoice", st["Title"]),
              Table([["Invoice number", inv["no"], "Date", inv["date"]], ["Customer PO", inv["po"], "Bill to", S.PROJECT["contractor"]],
                     ["Project", S.PROJECT["name"], "Terms", "Net 45 from invoice"]],
                    colWidths=[30 * mm, 56 * mm, 20 * mm, 66 * mm],
                    style=[("FONT", (0, 0), (-1, -1), "Helvetica", 9), ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9),
                           ("FONT", (2, 0), (2, -1), "Helvetica-Bold", 9), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]),
              Spacer(1, 10)]
        rows = [["Line", "Delivery ref", "Tags", "Description", "Qty", "Unit INR", "Amount INR"]]
        total = 0
        for i, (ref, tags, desc, qty, unit) in enumerate(inv["lines"], 1):
            total += qty * unit
            rows.append([str(i), Paragraph(ref, st["BodyText"]), Paragraph(", ".join(tags), st["BodyText"]),
                         Paragraph(desc, st["BodyText"]), str(qty), f"{unit:,}", f"{qty * unit:,}"])
        rows.append(["", "", "", "", "", "Total", f"{total:,}"])
        el.append(Table(rows, colWidths=[10 * mm, 26 * mm, 40 * mm, 40 * mm, 10 * mm, 20 * mm, 26 * mm], repeatRows=1,
                        style=[("FONT", (0, 0), (-1, -1), "Helvetica", 8.5), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("GRID", (0, 0), (-1, -2), 0.4, colors.grey), ("FONT", (-2, -1), (-1, -1), "Helvetica-Bold", 9)]))
        el += [Spacer(1, 14), Paragraph("Payment due within 45 days of invoice. Goods as per the delivery notes referenced above.",
                                        st["BodyText"]), Spacer(1, 24), Paragraph("For the vendor: Accounts (role ID ACC-01)", st["BodyText"])]
        doc.build(el)
    print("invoices:", len(S.INVOICES))


def gate():
    """Storyboard A demo tickets (assets/gate_demo/), uploaded from the phone; not part of the evidence pack."""
    d = os.path.join(ROOT, "assets", "gate_demo")
    os.makedirs(d, exist_ok=True)
    for t in [S.GATE_TICKET] + [g["ticket"] for g in S.GATE_MORE]:
        ticket_image(t, random.Random(t["no"])).save(os.path.join(d, f"TICKET_{t['no']}.jpg"), quality=82)
    print("gate tickets:", 1 + len(S.GATE_MORE))


if __name__ == "__main__":
    import sys
    parts = {"drawings": drawings, "pos": purchase_orders, "tickets": tickets, "logs": logs, "invoices": invoices, "gate": gate}
    for name in (sys.argv[1:] or ["drawings", "pos", "tickets", "logs", "invoices"]):
        parts[name]()
