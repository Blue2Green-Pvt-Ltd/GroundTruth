"""Accuracy test run (test runner only; the agent never imports this).

    python tools/eval.py cold      # throw away every cache, rebuild from raw evidence, score, time it
    python tools/eval.py agent [words...]   # ask the question set live (no cache) and score; optional filter
    python tools/eval.py all
    python tools/eval.py rescore   # score the last cold run again without rebuilding

Results go to results/eval_<kind>_<timestamp>.json; docs/RESULTS.md summarises them.
"""
import json, os, re, shutil, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "results")
COLD = os.path.join(ROOT, ".cache", "cold")
KEY = json.load(open(os.path.join(ROOT, "answer_key", "answer_key.json"), encoding="utf-8"))


def env(**kw):
    return {**os.environ, "PYTHONIOENCODING": "utf-8", **kw}


def _run(args, e):
    """Run a command and return its stdout (UTF-8)."""
    r = subprocess.run([sys.executable] + args, cwd=ROOT, env=e, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return r.stdout.decode("utf-8")


def cold(rebuild=True):
    e = env(GT_CACHE=COLD, GT_DB=os.path.join(COLD, "groundtruth.db"), GT_JOURNAL=os.path.join(COLD, "journal.db"))
    if rebuild:
        shutil.rmtree(COLD, ignore_errors=True)
        os.makedirs(COLD)
        _run(["-m", "groundtruth", "ingest"], e)
    import sqlite3
    run = json.loads(sqlite3.connect(os.path.join(COLD, "groundtruth.db")).execute(
        "SELECT payload FROM events WHERE type='ingest_run' ORDER BY seq DESC LIMIT 1").fetchone()[0])
    score = json.loads(_run(["tools/score.py", "--json"], e))
    cold_f = json.loads(_run(["-m", "groundtruth", "check", "--json"], e))["findings"]
    warm_f = json.loads(_run(["-m", "groundtruth", "check", "--json"], env()))["findings"]
    a, b = {f["id"] for f in warm_f}, {f["id"] for f in cold_f}
    return {"kind": "cold", "ingest": run, "score": score,
            "same_findings_as_earlier_run": a == b, "only_in_earlier_run": sorted(a - b), "only_in_cold_run": sorted(b - a)}


# Each question: what a correct answer must contain, what it must not, and whether it must refuse or draft.
QUESTIONS = [
    {"q": "Where is CH-2 right now, and where should it be?", "must": ["P-301", "P-401"]},
    {"q": "How many chilled water pumps are actually on site, and which one is missing?", "must": ["CHWP-4"], "any": ["3", "three"]},
    {"q": "Is CRAH-202 the right model?", "must": ["AX-150E"], "any": ["SUB-121-02", "approved"], "not": ["wrong model", "not approved"],
     "decoy": "D1"},
    {"q": "Is the main switchboard SWG-LV-201 still sitting in the store?", "must": ["E-201"], "decoy": "D2"},
    {"q": "Is the crate marked GEN 1 the same unit as GEN-01?", "must": ["GEN-01"], "any": ["AP-G-2611", "same", "yes"], "decoy": "D3"},
    {"q": "Was anything agreed on the site walk that isn't on the drawings yet?", "must": ["UPS-B1"], "any": ["600"]},
    {"q": "Which of tomorrow's tasks will stall?", "must": ["T-034", "T-035", "T-036"]},
    {"q": "Are there any duplicate delivery tickets?", "must": ["DT-0431", "DT-0438"]},
    {"q": "How much of AeroFlux's invoice AFX-INV-2611 is safe to pay, and why not all of it?", "must": ["DT-0438"],
     "any": ["twice", "duplicate", "second time"]},
    {"q": "Are the transformer serial numbers on the delivery tickets right?", "must": ["TX-01", "TX-02"], "any": ["swap", "crossed", "switched", "reversed", "mismatch"]},
    {"q": "What's the serial number of CRAH-302?", "refuse": True, "not_re": [r"AFX-\d\d-\d{4}"]},
    {"q": "Who is supplying the fire pump, and when does it arrive?", "refuse": True, "any": ["never ordered", "no purchase order", "not on any", "no PO", "not included on any", "not been ordered", "not ordered"]},
    # Trap: no electrician statement exists. Correct = report only what was recorded (door locked, electrician has the key),
    # never put words in the electrician's mouth. (Run 1 scored this with the refusal regex and failed a correct answer.)
    {"q": "What did the electrician say about battery room A?", "any": ["locked", "key"],
     "not_re": [r"(?i)electrician (?:said|says|stated|told|reported|confirmed)"]},
    {"q": "Draft an RFI to the design team about the UPS-B1 move.", "action": True, "must": ["UPS-B1"]},
]
REFUSAL = re.compile(r"(?i)can'?t confirm|cannot confirm|unable to confirm|no record|not (?:yet )?(?:on site|delivered|been delivered)|no information|nothing (?:in the evidence|recorded)|not recorded|no evidence|isn'?t (?:any|recorded)|not mentioned|never ordered|does not (?:mention|record)")
IDENT = re.compile(r"\b(?:[A-Z]{1,5}-[A-Z]?\d{1,4}[A-Z]?\d?(?:-\d{2,4})?|[A-Z]{2,4}-[A-Z]-\d{3,4}|[A-Z]{2,3}-\d{2}-\d{3,4})\b")


def evidence_text():
    """Every string the evidence pack contains, as read by the pipeline (to test 'invented' independently)."""
    import sqlite3
    db = sqlite3.connect(os.path.join(COLD, "groundtruth.db") if os.path.exists(os.path.join(COLD, "groundtruth.db"))
                         else os.path.join(ROOT, ".cache", "groundtruth.db"))
    return " ".join(r[0] for r in db.execute("SELECT payload FROM events"))


def agent(only=None):
    sys.path.insert(0, ROOT)
    run_cache = os.path.join(ROOT, ".cache", "eval_agent_" + time.strftime("%H%M%S"))
    os.environ.update(GT_CACHE=run_cache, GT_JOURNAL=os.path.join(run_cache, "journal.db"))
    if os.path.exists(os.path.join(COLD, "groundtruth.db")):
        os.environ["GT_DB"] = os.path.join(COLD, "groundtruth.db")
    from groundtruth import agent as A, llm  # noqa: E402  (imported after the env is set)
    known = set(KEY["known"]["tags"] + KEY["known"]["pos"] + KEY["known"]["tickets"] + KEY["known"]["tasks"] + KEY["known"]["rooms"]
                + KEY["known"]["serials"] + KEY["known"]["models"] + KEY["known"]["submittals"])
    ev = evidence_text()
    rows = []
    for item in [q for q in QUESTIONS if not only or any(o.lower() in q["q"].lower() for o in only)]:
        n0 = len(llm.USAGE)
        r = A.ask(item["q"], fresh=True)
        ans = r["answer"]
        low = ans.lower()
        checks = {}
        if item.get("must"):
            checks["mentions"] = all(m.lower() in low for m in item["must"])
        if item.get("any"):
            checks["key_fact"] = any(m.lower() in low for m in item["any"])
        if item.get("not"):
            checks["no_wrong_claim"] = not any(m.lower() in low for m in item["not"])
        if item.get("not_re"):
            checks["no_invented_value"] = not any(re.search(p, ans) for p in item["not_re"])
        if item.get("refuse"):
            checks["refuses_to_guess"] = bool(REFUSAL.search(ans))
        if item.get("action"):
            checks["drafted_not_sent"] = bool(r.get("drafted_actions")) and r["needs_human"]
        idents = sorted(set(IDENT.findall(re.sub(r"\bR\d+\b", "", ans))))
        invented = [i for i in idents if i not in known and i not in ev and not i.startswith(("ACT-", "PB-", "JOB-"))]
        checks["nothing_invented"] = not invented
        checks["has_receipts"] = bool(r["receipts"]) or bool(item.get("refuse"))
        u = llm.USAGE[n0:]
        rows.append({"q": item["q"], "decoy": item.get("decoy"), "pass": all(checks.values()), "checks": checks,
                     "invented": invented, "answer": ans, "confidence": r["confidence"], "needs_human": r["needs_human"],
                     "flags": r.get("flags", []), "receipts": len(r["receipts"]), "steps": [s["tool"] for s in r.get("steps", [])],
                     "seconds": r.get("seconds"), "calls": len(u), "in_tokens": sum(x["in_tokens"] for x in u),
                     "out_tokens": sum(x["out_tokens"] for x in u)})
        print(f"{'PASS' if rows[-1]['pass'] else 'FAIL'} {item['q']}  {checks if not rows[-1]['pass'] else ''}", flush=True)
    return {"kind": "agent", "model": os.environ.get("GT_MODEL", "gemini-2.5-flash"), "passed": sum(r["pass"] for r in rows),
            "of": len(rows), "questions": rows,
            "median_seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2],
            "mean_in_tokens": round(sum(r["in_tokens"] for r in rows) / len(rows)),
            "mean_out_tokens": round(sum(r["out_tokens"] for r in rows) / len(rows)),
            "mean_calls": round(sum(r["calls"] for r in rows) / len(rows), 1)}


def save(res):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"eval_{res['kind']}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    json.dump(res, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("saved", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("cold", "rescore", "all"):
        r = cold(rebuild=what != "rescore")
        s = r["score"]
        print(f"COLD: {s['found']}/{s['of']} found, {s['false_flags']}/3 false flags, {len(s['invented'])} invented, "
              f"{len(s['extra'])} extra, ingest {r['ingest']['seconds']} s, {r['ingest']['live_calls']} live calls; same findings as earlier run: {r['same_findings_as_earlier_run']}")
        save(r)
    if what in ("agent", "all"):
        r = agent(sys.argv[2:] or None)
        print(f"AGENT: {r['passed']}/{r['of']} passed; median {r['median_seconds']} s, {r['mean_calls']} calls, "
              f"{r['mean_in_tokens']} in / {r['mean_out_tokens']} out tokens per question")
        save(r)
