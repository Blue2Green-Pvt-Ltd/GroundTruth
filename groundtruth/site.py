"""The two sites: as planned (drawings, POs, schedule, submittals) and as seen (photos, tickets,
recordings, emails), built from observations by plain code. No model calls in this file."""
import re
from collections import defaultdict
from datetime import date, datetime, timedelta

from . import config


def key(s):
    """Normalise an identifier so 'GEN 1', 'GEN-01' and 'gen1' compare equal."""
    s = re.sub(r"[^A-Z0-9]", "", (s or "").upper())
    return re.sub(r"(?<![0-9])0+(?=[0-9])", "", s)


def day(s):
    return date.fromisoformat(s[:10]) if s else None


def ts(s):
    return datetime.fromisoformat(s if len(s) > 10 else s + " 00:00") if s else None


class Site:
    def __init__(self, observations, today=None):
        self.today = day(today or config.TODAY)
        self.obs = observations
        by = defaultdict(list)
        for o in observations:
            by[o["kind"]].append(o)
        self.by = by
        # ---- as planned
        self.rooms = {o["room"]: o for o in by["plan_room"]}
        self.plan = {o["tag"]: o for o in by["plan_item"]}
        self.positions = {o["tag"]: o for o in by["plan_position"]}
        self.po_lines = by["po_line"]
        self.po_of = {t: l for l in self.po_lines for t in l["tags"]}
        self.tasks = by["task"]
        self.submittals = by["submittal"]
        self.sheets = by["sheet"]
        self._tagkey = {key(t): t for t in self.plan}
        self._roomkey = {key(r): r for r in self.rooms}
        self.store_yard = next((r for r, o in self.rooms.items() if "STORE" in o["name"].upper()), None)
        # ---- as seen
        self.tickets = [self._ticket(t) for t in by["ticket"]]
        self.photos = by["photo"]
        units = defaultdict(int)
        for o in by["seen_object"]:
            if o.get("object") == "equipment":
                units[o["receipt"]["file"]] += 1
        self._wide = {f for f, n in units.items() if n >= 2}   # several units in frame: nameplates too small to trust
        self.sightings = [s for s in (self._sighting(o) for o in by["seen_object"]) if s]
        self.unmatched = [o for o in by["seen_object"] if o.get("tag_text") and not self.resolve(o["tag_text"])]
        self.statements = by["statement"]
        self.claims = by["claim"]
        self.recordings = by["recording"]
        self._index()

    def _index(self):
        """Per-tag and per-room lookups, built once, so no question scans every record (a 10,000-item site stays fast)."""
        self._sig, self._tick, self._stmt, self._file_sig = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
        self._room_ev, self._room_photos = defaultdict(list), defaultdict(list)
        for x in self.sightings:
            self._sig[x["tag"]].append(x)
            self._file_sig[x["receipt"]["file"]].append(x)
        for v in self._sig.values():
            v.sort(key=lambda x: x["at"] or "")
        for t in self.tickets:
            for l in t["lines"]:
                for tag in l["tags"]:
                    self._tick[tag].append((t, l))
            if t["room"]:
                self._room_ev[t["room"]].append((t["at"], t["receipt"]))
        for st in self.statements:
            for tag in st.get("tags", []):
                self._stmt[tag].append(st)
            if st["type"] in ("present", "absent", "arrived"):
                for r in st.get("rooms", []):
                    self._room_ev[r].append((st["at"], st["receipt"]))
        for p in self.photos:
            r = self.room_of(p.get("room_sign"))
            if r:
                self._room_photos[r].append(p)
                self._room_ev[r].append((p["at"], p["receipt"]))

    # ---------- identity
    def resolve(self, text):
        """Map printed or written text to a planned tag, or None. Never guesses between two."""
        return self._match(text)[0]

    def _match(self, text):
        """(tag, the printed words that matched): the first line, else its first word, else its first two words."""
        if not text or not text.strip():
            return None, None
        first = text.strip().splitlines()[0].strip()
        words = first.split()
        for cand in (first, words[0], " ".join(words[:2])):
            tag = self._tagkey.get(key(cand))
            if tag:
                return tag, cand
        return None, None

    def room_of(self, text):
        if not text:
            return None
        if re.match(r"(?i)^store\s*bay", text.strip()):
            return self.store_yard
        return self._roomkey.get(key(text))

    def expand(self, tag_text):
        m = re.match(r"^([A-Z]+-)(\d+)\.\.(\d+)$", (tag_text or "").strip().upper())
        if m:
            tags = [self.resolve(f"{m.group(1)}{i}") for i in range(int(m.group(2)), int(m.group(3)) + 1)]
            return [t for t in tags if t]
        t = self.resolve(tag_text)
        return [t] if t else []

    # ---------- seen records
    def _ticket(self, t):
        lines = []
        for l in t.get("lines", []):
            tags = self.expand(l.get("tag"))
            lines.append({**l, "tags": tags, "qty": l.get("qty") or len(tags)})
        return {**t, "at": f"{t.get('date', '')} {t.get('time') or '00:00'}".strip(), "lines": lines,
                "room": self.room_of(t.get("deliver_to")), "bay": (re.findall(r"(?i)bay\s*([A-D])", t.get("deliver_to") or "") or [None])[0]}

    def _sighting(self, o):
        tag = self.resolve(o.get("tag_text"))
        if not tag:
            return None
        room = self.room_of(o.get("room_sign")) or (self.store_yard if o.get("bay") else None)
        wide = o["receipt"]["file"] in self._wide and o.get("object") == "equipment"
        plate = {} if wide else {k: o.get(k) for k in ("maker", "model", "serial", "rating")}
        return {"tag": tag, "room": room, "bay": o.get("bay"), "at": o.get("at"), "object": o.get("object"),
                "wide": wide, "maker": plate.get("maker"), "model": plate.get("model"), "serial": plate.get("serial"),
                "rating": plate.get("rating"),
                "printed": self._match(o.get("tag_text"))[1], "receipt": o["receipt"]}

    def tickets_for(self, tag):
        return list(self._tick.get(tag, []))

    def sightings_of(self, tag):
        return list(self._sig.get(tag, []))

    def sightings_in(self, file):
        return list(self._file_sig.get(file, []))

    def statements_about(self, tag):
        return list(self._stmt.get(tag, []))

    def photos_of_room(self, room):
        return list(self._room_photos.get(room, []))

    def seen(self, tag):
        """Positively seen on site: in a photo, or said to be present/arrived in a recording."""
        return bool(self._sig.get(tag)) or any(st["type"] in ("present", "arrived") for st in self._stmt.get(tag, []))

    def location(self, tag):
        """Newest evidence of where a tag is: photo, a statement naming it in a room, or a ticket's drop point.
        A spoken "it's here" never outweighs a photo with the room sign in it (a room name heard in speech is the
        weaker reading); a spoken "it arrived" / "we moved it" does, if it is newer."""
        photos = [("photo", s["at"], s["room"], s["receipt"]) for s in self.sightings_of(tag) if s["room"]]
        ev = photos + [("statement", st["at"], st["rooms"][0], st["receipt"]) for st in self._stmt.get(tag, [])
                       if st.get("rooms") and (st["type"] == "arrived" or (st["type"] == "present" and not photos))]
        ev += [("ticket", t["at"], t["room"], t["receipt"]) for t, l in self.tickets_for(tag) if t["room"]]
        if not ev:
            return None
        rank = {"photo": 2, "statement": 1, "ticket": 0}
        src, at, room, rec = max(ev, key=lambda e: (e[1] or "", rank[e[0]]))
        return {"source": src, "at": at, "room": room, "receipt": rec, "in_store": room in config.STORE_ROOMS}

    def approved_models(self, tag):
        line = self.po_of.get(tag)
        if not line:
            return set(), [], []
        ok = {key(line["model"])}
        subs = [s for s in self.submittals if s["po"] == line["po"]]
        approved = [s for s in subs if s["status"].lower().startswith("approved") and s.get("model")]
        rejected = [s for s in subs if s["status"].lower().startswith("rejected") and s.get("model")]
        return ok | {key(s["model"]) for s in approved}, approved, rejected

    def last_evidence(self, room):
        """Newest observation that shows what is in a room (a locked door shows nothing)."""
        ev = self._room_ev.get(room, [])
        return max(ev, key=lambda e: e[0] or "") if ev else (None, None)
