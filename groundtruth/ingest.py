"""Read every file in the evidence folder into the event store as observations."""
import hashlib, json, os, time

from . import config, llm
from .extract import audio, docs, vision
from .store import Store


def ingest(fresh=True, log=print):
    if fresh and os.path.exists(config.DB):
        os.remove(config.DB)
    st = Store()
    t0 = time.time()
    obs = docs.run()
    log(f"paperwork: {len(obs)} records")
    rooms = {o["room"]: o["name"].capitalize() for o in obs if o["kind"] == "plan_room"}
    tags = {o["tag"]: o["item"] for o in obs if o["kind"] == "plan_item"}
    v = vision.run()
    log(f"tickets and photos: {len(v)} records")
    a = audio.run(rooms, tags)
    log(f"recordings: {len(a)} records")
    new = 0
    for o in obs + v + a:
        key = "obs:" + hashlib.sha1(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        new += st.append("observation", o, key=key, source=o["receipt"]["file"])
    live = [u for u in llm.USAGE if not u["cached"]]
    st.append("ingest_run", {"seconds": round(time.time() - t0, 1), "records": new, "model": config.MODEL,
                             "llm_calls": len(llm.USAGE), "live_calls": len(live),
                             "in_tokens": sum(u["in_tokens"] for u in llm.USAGE),
                             "out_tokens": sum(u["out_tokens"] for u in llm.USAGE),
                             "llm_seconds": round(sum(u["seconds"] for u in llm.USAGE), 1)})
    log(f"stored {new} observations in {time.time() - t0:.0f}s")
    return st


def ingest_file(path):
    """Read one new evidence file (e.g. a mission photo from the phone) into the store; returns its observations."""
    st = Store()
    rel = os.path.relpath(path, config.EVIDENCE).replace("\\", "/")
    folder = rel.split("/")[0]
    is_ticket = folder == "tickets" or (folder == "inbox" and os.path.basename(path).upper().startswith("TICKET_"))
    if is_ticket:
        obs = vision.ticket(path)
    elif folder in ("photos", "inbox"):
        obs = vision.photo(path)
    else:
        raise ValueError(f"can't ingest {rel} on its own yet")
    for o in obs:
        key = "obs:" + hashlib.sha1(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        st.append("observation", o, key=key, source=o["receipt"]["file"])
    return obs
