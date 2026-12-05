"""Gemini calls for reading pixels and speech. The model only extracts; it never decides.

Every call is cached on disk by (model, prompt, input bytes), so a rerun costs nothing and gives the
same answer. Each call's tokens and seconds are recorded for the README's cost/latency table.
"""
import hashlib, json, os, threading, time

from . import config

_lock = threading.Lock()
_last = [0.0]
MIN_GAP = float(os.environ.get("GT_MIN_GAP", "6.5"))   # free tier: stay under ~10 requests/minute
USAGE = []                                               # this process's calls (cached or live)


_CLIENT = []


def _client():
    if not _CLIENT:
        config.load_env()
        os.environ.pop("GOOGLE_API_KEY", None)   # use the Gemini key, not the Cloud one
        from google import genai
        _CLIENT.append(genai.Client(api_key=os.environ["GEMINI_API_KEY"]))
    return _CLIENT[0]


def chat(contents, cfg, tag="agent"):
    """One agent turn with tools. Cached on the exact conversation, so replaying a job is free and identical."""
    from google.genai import types
    blob = json.dumps({"m": config.MODEL, "c": [c.model_dump(mode="json", exclude_none=True) for c in contents],
                       "sys": cfg.system_instruction, "tools": [getattr(t, "__name__", str(t)) for t in (cfg.tools or [])]},
                      sort_keys=True, default=str)
    path = os.path.join(config.CACHE, "llm", "chat-" + hashlib.sha256(blob.encode()).hexdigest()[:32] + ".json")
    if os.path.exists(path):
        hit = json.load(open(path, encoding="utf-8"))
        USAGE.append({**hit["meta"], "cached": True, "tag": tag})
        return types.GenerateContentResponse.model_validate(hit["out"]), hit["meta"]
    with _lock:
        wait = MIN_GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        t0 = time.time()
        for attempt in range(4):
            try:
                r = _client().models.generate_content(model=config.MODEL, contents=contents, config=cfg)
                break
            except Exception as e:
                if any(c in str(e) for c in ("429", "503", "500", "UNAVAILABLE")) and attempt < 3:
                    time.sleep(20 * (attempt + 1))
                    continue
                raise
        _last[0] = time.time()
    u = r.usage_metadata
    meta = {"model": config.MODEL, "seconds": round(time.time() - t0, 2), "in_tokens": u.prompt_token_count or 0,
            "out_tokens": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"meta": meta, "out": r.model_dump(mode="json", exclude_none=True)}, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    USAGE.append({**meta, "cached": False, "tag": tag})
    return r, meta


def extract(prompt, schema, image=None, mime=None, text=None, tag=""):
    """Return (json_obj, meta). `schema` is a JSON-schema dict for structured output."""
    from google.genai import types
    h = hashlib.sha256()
    for part in (config.MODEL, prompt, json.dumps(schema, sort_keys=True), text or ""):
        h.update(part.encode("utf-8"))
    if image is not None:
        h.update(image)
    path = os.path.join(config.CACHE, "llm", h.hexdigest()[:32] + ".json")
    if os.path.exists(path):
        hit = json.load(open(path, encoding="utf-8"))
        USAGE.append({**hit["meta"], "cached": True, "tag": tag})
        return hit["out"], hit["meta"]
    parts = []
    if image is not None:
        parts.append(types.Part.from_bytes(data=image, mime_type=mime))
    if text:
        parts.append(text)
    parts.append(prompt)
    with _lock:
        wait = MIN_GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        t0 = time.time()
        for attempt in range(4):   # free-tier 429s: back off and try again (free, nothing is charged)
            try:
                r = _client().models.generate_content(
                    model=config.MODEL, contents=parts,
                    config=types.GenerateContentConfig(response_mime_type="application/json",
                                                       response_json_schema=schema, temperature=0))
                break
            except Exception as e:
                if any(c in str(e) for c in ("429", "503", "500", "UNAVAILABLE")) and attempt < 3:
                    time.sleep(20 * (attempt + 1))
                    continue
                raise
        _last[0] = time.time()
    u = r.usage_metadata
    meta = {"model": config.MODEL, "seconds": round(time.time() - t0, 2),
            "in_tokens": u.prompt_token_count or 0,
            "out_tokens": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)}
    out = json.loads(r.text)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"meta": meta, "out": out}, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    USAGE.append({**meta, "cached": False, "tag": tag})
    return out, meta
