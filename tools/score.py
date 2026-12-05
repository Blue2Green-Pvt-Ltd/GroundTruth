"""Score GroundTruth's findings against the answer key. Test-runner only: the agent never imports this.

    python tools/score.py            # uses the current event store
    python tools/score.py --json

found      planted problem raised with at least one receipt the key also names (same file)
false flag decoy subject raised as problem/risk/blind_spot (settled is fine: that is the right answer)
invented   any tag, PO, ticket or file in a finding that does not exist in the evidence
extra      raised findings that match no planted problem (reported, so nothing is hidden)
"""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from groundtruth import checks, config  # noqa: E402
from groundtruth.store import Store      # noqa: E402

KEY = json.load(open(os.path.join(ROOT, "answer_key", "answer_key.json"), encoding="utf-8"))
RAISED = ("problem", "risk", "blind_spot")

MATCH = {  # planted id -> (finding kind, predicate on finding)
    "P1": ("wrong_place", lambda f: "CH-2" in f["tags"] and f.get("seen_room") == "P-301"),
    "P2": ("short_delivery", lambda f: f.get("missing") == ["CHWP-4"] and f.get("seen") == 3),
    "P3": ("wrong_model", lambda f: f["subject"] == "CRAH-303" and f.get("seen_model") == "AX-120"),
    "P4": ("unrecorded_decision", lambda f: "UPS-B1" in f["tags"]),
    "P5": ("unconfirmed", lambda f: f["subject"] == "BATT-B"),
    "P6": ("never_ordered", lambda f: f["subject"] == "FP-01"),
    "P7": ("swapped_serials", lambda f: set(f["tags"]) == {"TX-01", "TX-02"}),
    "P8": ("duplicate_ticket", lambda f: {f.get("original"), f.get("duplicate")} == {"DT-0431", "DT-0438"}),
    "P9": ("stale_room", lambda f: f["subject"] == "B-201"),
}
DECOY_TAG = {"D1": "CRAH-202", "D2": "SWG-LV-201", "D3": "GEN-01"}


def files_of(item):
    return {r["file"] for r in item["receipts"]}


def main():
    if os.path.isdir(config.INBOX) and os.listdir(config.INBOX):
        print(f"NOTE: {config.INBOX} holds phone uploads; run `python -m groundtruth reset-demo` to score the sample pack alone.")
    st = Store()
    _, findings, ok = checks.run(st.observations())
    raised = [f for f in findings if f["severity"] in RAISED]
    planted = {p["id"]: p for p in KEY["problems"]}
    result, used = {}, set()
    for pid, (kind, pred) in MATCH.items():
        hit = [f for f in raised if f["kind"] == kind and pred(f) and files_of(f) & files_of(planted[pid])]
        result[pid] = bool(hit)
        used |= {f["id"] for f in hit}
    want = {"T-034", "T-035", "T-036"}
    tm = [f for f in raised if f["kind"] == "tomorrow_failure"]
    result["P10"] = {f["subject"] for f in tm} == want and set(planted["P10"]["expected"]["ok"]) <= set(ok)
    if result["P10"]:
        used |= {f["id"] for f in tm}
    about = lambda f, t: f["subject"] == t or f["tags"] == [t]   # a finding about that unit, not one that lists it
    false_flags = {d: [f["title"] for f in raised if about(f, DECOY_TAG[d]) and f["kind"] != "tomorrow_failure"]
                   for d in DECOY_TAG}
    # invented: identifiers in findings that the evidence does not contain
    known = KEY["known"]
    vocab = set(known["tags"]) | set(known["pos"]) | set(known["tickets"]) | set(known["tasks"]) | set(known["rooms"])
    invented = []
    for f in findings:
        for t in f["tags"] + f["rooms"]:
            if t not in vocab:
                invented.append(f"{f['id']}: {t}")
        for r in f["receipts"]:
            if not os.path.exists(os.path.join(config.EVIDENCE, r["file"])):
                invented.append(f"{f['id']}: file {r['file']}")
        for tok in re.findall(r"\b(?:PO|DT|SUB|T)-\d{3,4}(?:-\d{2})?\b", f["answer"] + f["title"]):
            if tok not in vocab and tok not in {s for s in known["submittals"]}:
                invented.append(f"{f['id']}: {tok}")
    extra = [f["title"] for f in raised if f["id"] not in used]
    run = (st.all("ingest_run") or [{}])[-1]
    score = {"found": sum(result.values()), "of": len(result), "per_problem": result,
             "false_flags": sum(bool(v) for v in false_flags.values()), "false_flag_detail": {k: v for k, v in false_flags.items() if v},
             "invented": invented, "extra": extra, "run": run}
    if "--json" in sys.argv:
        print(json.dumps(score, indent=1, ensure_ascii=False))
        return
    print(f"Found {score['found']}/{score['of']} planted problems: " + " ".join(f"{k}{'✓' if v else '✗'}" for k, v in result.items()))
    print(f"False flags on decoys: {score['false_flags']}/3 {score['false_flag_detail'] or ''}")
    print(f"Invented identifiers or files: {len(invented)} {invented or ''}")
    print(f"Other raised findings: {len(extra)} {extra or ''}")
    if run:
        print(f"Ingest: {run.get('llm_calls')} model calls ({run.get('live_calls')} live), "
              f"{run.get('in_tokens')} in / {run.get('out_tokens')} out tokens, {run.get('llm_seconds')} s of model time")


if __name__ == "__main__":
    main()
