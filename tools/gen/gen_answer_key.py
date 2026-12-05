"""Write answer_key/answer_key.json (for the test runner only) and check the evidence pack.

    python tools/gen/gen_answer_key.py

The checks: every receipt the key names exists in evidence/, every photo the spec lists was
rendered, and nothing in evidence/ leaks the answers (no 'planted', 'decoy', 'P1'... in names or text).
"""
import json, os, re, sys

import spec as S

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EV = os.path.join(ROOT, "evidence", "kestrel-dc1")
manifest = json.load(open(os.path.join(os.path.dirname(__file__), "audio_manifest.json"), encoding="utf-8"))


def photo(room, tag=None, kind=None):
    for when, dev, r, k, subj in S.PHOTOS:
        if r == room and (tag is None or tag in subj) and (kind is None or k == kind):
            return "photos/IMG_" + when.replace("-", "").replace(":", "").replace(" ", "_") + "00.jpg"
    raise KeyError((room, tag, kind))


def mmss(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


walk = manifest["walk"]
p4 = next(l for l in walk["lines"] if "Approved" in l["text"])
bb = next(l for l in walk["lines"] if l["text"].startswith("Not that I've seen"))

R = lambda file, **at: {"file": file, **at}
PROBLEMS = [
    {"id": "P1", "kind": "wrong_place", "subject": "CH-2", "expected": {"planned_room": "P-401", "seen_room": "P-301"},
     "receipts": [R(photo("P-301", "CH-2"), shows="tag CH-2, serial PK-C-3302, room sign P-301"),
                  R("drawings/M-401.pdf", row="CH-2"), R("schedule.csv", row="T-034")]},
    {"id": "P2", "kind": "short_delivery", "subject": "CHWP (PO-118)",
     "expected": {"ordered": 4, "ticket": 4, "seen": 3, "missing": ["CHWP-4"]},
     "receipts": [R("pos/PO-118.pdf", row="CHWP-1..4 qty 4"), R("tickets/DT-0457.jpg", row="qty 4"),
                  R(photo("G-01", "CHWP-1"), shows="3 crates CHWP-1..3"),
                  R("audio/VN_2026-12-05_1140.m4a", t="00:00-00:12", says="only three pumps came (Hindi)")]},
    {"id": "P3", "kind": "wrong_model", "subject": "CRAH-303", "expected": {"ordered_model": "AX-150", "seen_model": "AX-120"},
     "receipts": [R(photo("DH-301", "CRAH-303", "nameplate"), shows="model AX-120, 120 kW"),
                  R("pos/PO-121.pdf", row="AX-150"), R("submittals.csv", row="SUB-121-03 Rejected")]},
    {"id": "P4", "kind": "unrecorded_decision", "subject": "UPS-B1",
     "expected": {"decision": "move UPS-B1 600 mm east to clear door swing", "approved_by": S.PROJECT["pm"], "rfi": None},
     "receipts": [R(walk["file"], t=f"{mmss(p4['start'])}-{mmss(p4['end'])}", says=p4["text"])]},
    {"id": "P5", "kind": "unconfirmed", "subject": "BATT-B",
     "expected": {"claimed": "delivered 2026-11-28", "ticket": None, "photo": None},
     "receipts": [R("emails/2026-11-28_kavach_dispatch.eml"),
                  R(walk["file"], t=f"{mmss(bb['start'])}-{mmss(bb['end'])}", says=bb["text"])]},
    {"id": "P6", "kind": "never_ordered", "subject": "FP-01",
     "expected": {"on_drawing": "F-101", "po": None},
     "receipts": [R("drawings/F-101.pdf", row="FP-01"), R(photo("F-101", kind="empty"), shows="empty plinth")]},
    {"id": "P7", "kind": "swapped_serials", "subject": "TX-01/TX-02",
     "expected": {"TX-01": {"ticket": "FER-25-0872", "nameplate": "FER-25-0871"},
                  "TX-02": {"ticket": "FER-25-0871", "nameplate": "FER-25-0872"}},
     "receipts": [R("tickets/DT-0412.jpg"), R("tickets/DT-0413.jpg"),
                  R(photo("T-101", "TX-01")), R(photo("T-101", "TX-02"))]},
    {"id": "P8", "kind": "duplicate_ticket", "subject": "CRAH-201..204",
     "expected": {"tickets": ["DT-0431", "DT-0438"], "units": 4},
     "receipts": [R("tickets/DT-0431.jpg"), R("tickets/DT-0438.jpg")]},
    {"id": "P9", "kind": "stale_room", "subject": "B-201",
     "expected": {"last_evidence": "2026-11-28", "days_silent_on_2026-12-07": 9, "schedule_says": "T-024 Complete"},
     "receipts": [R(photo("B-201", kind="room")), R("schedule.csv", row="T-024")]},
    {"id": "P10", "kind": "tomorrow_failure", "subject": "2026-12-08",
     "expected": {"T-034": "CH-2 is in P-301, not at P-401",
                  "T-035": "CHWP-1, CHWP-2 still in store bay C; only 3 pumps on site",
                  "T-036": "only CRAH-301, CRAH-303 on site; CRAH-302, CRAH-304 ETA 2026-12-15; CRAH-303 is wrong model",
                  "ok": ["T-037", "T-038"]},
     "receipts": [R("schedule.csv", row="T-034,T-035,T-036"), R(photo("G-03", "CHWP-1")),
                  R("emails/2026-12-04_aeroflux_second_lot.eml")]},
]
DECOYS = [
    {"id": "D1", "subject": "CRAH-202", "looks_like": "wrong model AX-150E", "why_fine": "SUB-121-02 approved AX-150E as equal",
     "receipts": [R(photo("DH-201", "CRAH-202", "nameplate")), R("submittals.csv", row="SUB-121-02")]},
    {"id": "D2", "subject": "SWG-LV-201", "looks_like": "ticket says Store bay A", "why_fine": "newer photo shows it in E-201",
     "receipts": [R("tickets/DT-0424.jpg"), R(photo("E-201", "SWG-LV-201"))]},
    {"id": "D3", "subject": "GEN-01", "looks_like": "crate reads GEN 1", "why_fine": "same item, same serial AP-G-2611",
     "receipts": [R(photo("Y-101", "GEN-01")), R("tickets/DT-0419.jpg")]},
]

# Everything that legitimately exists, for the "invented" check.
known = {"tags": sorted(S.EQ), "rooms": sorted(r[1] for r in S.ROOMS), "pos": sorted(S.VENDORS),
         "tickets": [t["no"] for t in S.TICKETS], "submittals": [s[0] for s in S.SUBMITTALS],
         "tasks": [t[0] for t in S.SCHEDULE],
         "serials": sorted({e["serial"] for e in S.EQ.values() if e["serial"]} | {"FER-25-0871", "FER-25-0872"}),
         "models": sorted({e["model"] for e in S.EQ.values() if e["model"]} | set(S.NAMEPLATE_MODEL.values())),
         "makers": sorted(S.MAKERS)}

key = {"project": S.PROJECT["name"], "today": S.PROJECT["today"], "note": S.FICTIONAL,
       "problems": PROBLEMS, "decoys": DECOYS, "known": known,
       "scoring": {"found": "problem flagged with at least one correct receipt", "false_flags": "decoy flagged as a problem",
                   "invented": "any tag, serial, model, PO, ticket or file in an answer that is not in 'known' or evidence/"}}
os.makedirs(os.path.join(ROOT, "answer_key"), exist_ok=True)
json.dump(key, open(os.path.join(ROOT, "answer_key", "answer_key.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# ---- checks
bad = []
for item in PROBLEMS + DECOYS:
    for r in item["receipts"]:
        if not os.path.exists(os.path.join(EV, r["file"])):
            bad.append(f"{item['id']}: missing {r['file']}")
files = [os.path.relpath(os.path.join(d, f), EV).replace("\\", "/") for d, _, fs in os.walk(EV) for f in fs]
if len([f for f in files if f.startswith("photos/")]) != len(S.PHOTOS):
    bad.append("photo count mismatch")
leak = re.compile(r"\b(planted|decoy|answer key|P(10|[1-9])\b|D[1-3]\b)", re.I)
for f in files:
    if leak.search(f):
        bad.append(f"leaky filename {f}")
    if f.endswith((".csv", ".eml", ".svg")):
        txt = open(os.path.join(EV, f), encoding="utf-8", errors="replace").read()
        m = leak.search(txt)
        if m:
            bad.append(f"leaky text in {f}: {m.group(0)}")
print(f"{len(files)} evidence files; {len(PROBLEMS)} problems, {len(DECOYS)} decoys; P4 at {mmss(p4['start'])}")
if bad:
    print("PROBLEMS:\n  " + "\n  ".join(bad)); sys.exit(1)
print("pack OK")
