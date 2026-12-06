"""python -m groundtruth ingest | check [--json]"""
import json, os, sys

from . import checks, config
from .store import Store


def main(argv):
    cmd = argv[0] if argv else "check"
    if cmd == "ingest":
        from .ingest import ingest
        ingest(fresh="--keep" not in argv)
        return
    if cmd == "reset-demo":   # clear phone uploads, approvals and playbooks so the demo can be replayed
        import shutil
        for d in (config.INBOX, os.path.join(config.ROOT, "outbox")):
            shutil.rmtree(d, ignore_errors=True)
        for f in (config.JOURNAL, config.JOURNAL + "-wal", config.JOURNAL + "-shm"):   # the journal file only, never its folder
            if os.path.exists(f):
                os.remove(f)
        from .ingest import ingest
        ingest(fresh=True)
        return
    st = Store()
    site, findings, ok = checks.run(st.observations())
    if "--json" in argv:
        print(json.dumps({"today": config.TODAY, "findings": findings, "tomorrow_ok": ok}, indent=1, ensure_ascii=False))
        return
    order = {"risk": 0, "problem": 1, "blind_spot": 2, "settled": 3}
    for f in sorted(findings, key=lambda f: (order[f["severity"]], f["kind"])):
        print(f"[{f['severity']:<10}] {f['title']}  (conf {f['confidence']})")
        for r in f["receipts"]:
            where = r.get("row") or r.get("t") or r.get("bbox") or ""
            print(f"      - {r['file']} {where}: {r['says']}")
    print(f"tomorrow ok: {', '.join(ok)}")


if __name__ == "__main__":
    main(sys.argv[1:])
