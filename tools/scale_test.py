"""How GroundTruth's checks and lookups behave on a big site (synthetic records, no model calls).

    python tools/scale_test.py [items]     # default 10,000 items

Builds a fake site: items across 200 rooms on 10 levels, POs of 20 lines, a delivery ticket per 10 items,
three photo readings per item and some planted mismatches, writes them to a throwaway event store, then
times the full re-check, the table rebuild, and typical lookups.
"""
import os, random, sys, tempfile, time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ["GT_DB"] = os.path.join(tempfile.mkdtemp(), "scale.db")
from groundtruth import checks, index  # noqa: E402
from groundtruth.store import Store  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
rng = random.Random(7)
R = lambda f: {"file": f}
obs = [{"kind": "plan_room", "room": f"R-{r:03d}", "name": f"ROOM {r}", "level": f"L{r // 20 + 1}", "sheet": "A-1",
        "rect": [0, 0, 1, 1], "rect_m": [0, 0, 10, 10], "receipt": R("drawings/A.pdf")} for r in range(200)]
for i in range(N):
    room = f"R-{i % 200:03d}"
    obs.append({"kind": "plan_item", "tag": f"EQ-{i:05d}", "item": "unit", "basis": "Acme M-1", "maker": "Acme", "model": "M-1",
                "qty": 1, "room": room, "sheet": "M-1", "receipt": R("drawings/M.pdf")})
for p in range(N // 20):
    tags = [f"EQ-{i:05d}" for i in range(p * 20, p * 20 + 20)]
    obs.append({"kind": "po_line", "po": f"PO-{p:04d}", "line": 1, "tags": tags, "item": "unit", "maker": "Acme", "model": "M-1",
                "qty": 20, "unit_inr": 100000, "vendor": "Acme", "date": "2026-09-01", "receipt": R(f"pos/PO-{p}.pdf")})
for t in range(N // 10):
    obs.append({"kind": "ticket", "ticket_no": f"DT-{t:05d}", "po": f"PO-{t // 2:04d}", "date": "2026-11-20", "time": "10:00",
                "deliver_to": f"R-{(t * 10) % 200:03d}", "receipt": R(f"tickets/DT-{t}.jpg"),
                "lines": [{"tag": f"EQ-{i:05d}", "qty": 1, "serial": f"S{i}", "box": None} for i in range(t * 10, t * 10 + 10)]})
for i in range(N):
    for k in range(3):
        room = f"R-{(i % 200 if rng.random() > 0.01 else rng.randrange(200)):03d}"   # 1% seen in the wrong room
        f = f"photos/IMG_{i}_{k}.jpg"
        obs.append({"kind": "photo", "at": f"2026-12-0{1 + k} 10:00", "room_sign": room, "summary": "unit", "counts": [], "receipt": R(f)})
        obs.append({"kind": "seen_object", "object": "equipment", "tag_text": f"EQ-{i:05d}", "model": "M-1" if rng.random() > 0.005 else "M-9",
                    "serial": f"S{i}", "room_sign": room, "at": f"2026-12-0{1 + k} 10:00", "receipt": {"file": f, "bbox": [0, 0, 1, 1]}})

st = Store()
t0 = time.time()
with st.db:
    st.db.executemany("INSERT INTO events(at, type, key, source, payload) VALUES (?,?,?,?,?)",
                      [("2026-12-07", "observation", None, o["receipt"]["file"], __import__("json").dumps(o)) for o in obs])
load = time.time() - t0
t0 = time.time(); site, findings, ok = checks.run(st.observations(), today="2026-12-07"); check = time.time() - t0
t0 = time.time(); index.rebuild(st, site, findings); rebuild = time.time() - t0
t0 = time.time()
for r in range(100):
    index.query_items(st, room=f"R-{r:03d}")
q_room = (time.time() - t0) / 100 * 1000
t0 = time.time()
for _ in range(100):
    index.search(st, "EQ-04242")
q_search = (time.time() - t0) / 100 * 1000
t0 = time.time()
for i in range(1000):
    site.location(f"EQ-{i:05d}")
q_loc = (time.time() - t0) / 1000 * 1000
kinds = {}
for f in findings:
    kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
print(f"{N:,} items, {len(obs):,} observations")
print(f"write to store {load:.1f} s | full re-check {check:.1f} s | rebuild tables + full-text index {rebuild:.1f} s")
print(f"items in a room: {q_room:.2f} ms | full-text search: {q_search:.2f} ms | where is a tag: {q_loc:.3f} ms")
print("findings:", kinds)
