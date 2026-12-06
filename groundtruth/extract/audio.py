"""Hear speech: the site walk recording and voice notes.

Whisper (local, free) writes a timed transcript in the spoken language. Gemini then lists the
statements in it (decisions, counts, arrivals, absences), mapping spoken names to the plan's room
and tag codes. Code keeps a statement only if its quote is really in the cited transcript segments,
and the timestamps come from Whisper, never from the model.
"""
import hashlib, json, os, re, subprocess

import numpy as np

from .. import config, llm
from .docs import rel, norm

FF = os.environ.get("GT_FFMPEG", r"C:\Users\arya2\Arya Code\videoCreation\node_modules\@remotion\compositor-win32-x64-msvc\ffmpeg.exe")
_model = []


def squash(s):
    return " ".join(re.sub(r"[^\w]+", " ", s.lower()).split())

STATEMENT_SCHEMA = {"type": "object", "properties": {"statements": {"type": "array", "items": {"type": "object", "properties": {
    "type": {"type": "string", "enum": ["decision", "quantity", "arrived", "present", "absent", "no_access", "eta", "other"]},
    "english": {"type": "string", "description": "the statement in plain English"},
    "tags": {"type": "array", "items": {"type": "string"}, "description": "codes of specific units named in the speech; empty if no specific unit is named"},
    "equipment_type": {"type": "string", "description": "kind of equipment spoken about, in English, e.g. chilled water pump"},
    "vendor": {"type": "string", "description": "supplier or maker named, if any"},
    "rooms": {"type": "array", "items": {"type": "string"}, "description": "room codes from the list, only if clearly meant"},
    "quantity": {"type": "integer"}, "approved": {"type": "boolean", "description": "for decisions: was it approved"},
    "segments": {"type": "array", "items": {"type": "integer"}},
    "quote": {"type": "string", "description": "exact words from the transcript, in the original language"}},
    "required": ["type", "english", "segments", "quote"]}}}, "required": ["statements"]}
STATEMENT_PROMPT = """Above is a timed transcript of a recording made on a construction site ({what}, {when}).
List every statement about equipment or rooms: decisions (with whether approved), quantities, arrivals,
what is present or absent in a room, rooms that could not be accessed, and expected dates.
Map spoken names to these codes only when the speaker names that specific room or unit
(e.g. "UPS B one" = UPS-B1, "data hall two" = the room named Data hall 2). If only a kind of equipment is
spoken about ("three pumps"), leave tags empty and fill equipment_type instead. Never pick a code by guessing.
rooms: {rooms}
equipment: {tags}
'segments' are the [n] numbers the statement comes from; 'quote' is copied word for word from those segments.
Do not add anything that was not said."""


def load16k(path):
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "wav", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw[44:], np.int16).astype(np.float32) / 32768


def transcribe(path):
    h = hashlib.sha256(open(path, "rb").read() + config.ASR_MODEL.encode()).hexdigest()[:32]
    cache = os.path.join(config.CACHE, "asr", h + ".json")
    if os.path.exists(cache):
        return json.load(open(cache, encoding="utf-8"))
    import time, whisper
    if not _model:
        _model.append(whisper.load_model(config.ASR_MODEL))
    t0 = time.time()
    r = _model[0].transcribe(load16k(path), fp16=False, temperature=0)
    out = {"language": r["language"], "seconds": round(time.time() - t0, 1),
           "segments": [{"n": i, "start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()}
                        for i, s in enumerate(r["segments"])]}
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(out, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def recording(path, rooms, tags):
    f = rel(path)
    stem = os.path.splitext(os.path.basename(path))[0]
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})", stem)
    when = f"{m.group(1)} {m.group(2)}:{m.group(3)}" if m else None
    what = ("site walk recording" if stem.startswith("WALK") else "supervisor voice note" if stem.startswith("SUP")
            else "storekeeper voice note")
    asr = transcribe(path)
    segs = {s["n"]: s for s in asr["segments"]}
    script = "\n".join(f"[{s['n']}] {s['start']:.1f}-{s['end']:.1f}s: {s['text']}" for s in asr["segments"])
    out = [{"kind": "recording", "what": what, "at": when, "language": asr["language"],
            "transcript": [{k: s[k] for k in ("start", "end", "text")} for s in asr["segments"]],
            "receipt": {"file": f}}]
    prompt = STATEMENT_PROMPT.format(what=what, when=when, rooms="; ".join(f"{k} ({v})" for k, v in rooms.items()),
                                    tags="; ".join(f"{k} ({v})" for k, v in tags.items()))
    res, _ = llm.extract(prompt, STATEMENT_SCHEMA, text=script, tag="speech")
    for st in res["statements"]:
        cited = [segs[n] for n in st.get("segments", []) if n in segs]
        ok = bool(cited) and squash(st["quote"]) in squash(" ".join(s["text"] for s in cited))
        rec = {"kind": "statement" if ok else "rejected_extraction", "source": what, "at": when, "language": asr["language"],
               **{k: v for k, v in st.items() if k not in ("quote", "segments")},
               "tags": [t for t in st.get("tags", []) if t in tags],
               "rooms": [r for r in st.get("rooms", []) if r in rooms],
               "receipt": {"file": f, "t": [cited[0]["start"], cited[-1]["end"]] if cited else None, "quote": st["quote"]}}
        if not ok:
            rec["reason"] = "quote not found in the cited transcript segments"
        out.append(rec)
    return out


def run(rooms, tags):
    d = os.path.join(config.EVIDENCE, "audio")
    out = []
    for name in sorted(os.listdir(d)):
        out += recording(os.path.join(d, name), rooms, tags)
    return out
