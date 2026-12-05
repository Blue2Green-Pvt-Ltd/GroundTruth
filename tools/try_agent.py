"""Ask the agent a list of questions and print answers, flags, receipts and cost. Usage: python tools/try_agent.py [--fresh] "q1" "q2" ..."""
import json, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from groundtruth import agent  # noqa: E402

fresh = "--fresh" in sys.argv
for q in [a for a in sys.argv[1:] if a != "--fresh"]:
    print("\nQ:", q)
    r = agent.ask(q, fresh=fresh, log=print)
    print("A:", r["answer"])
    print(f"   confidence {r['confidence']}, needs_human {r['needs_human']}, flags {r.get('flags')}, kind '{r.get('job_kind')}', "
          f"{r.get('seconds')} s, {r.get('model_calls')} calls, tokens {r.get('tokens')}")
    for x in r["receipts"][:8]:
        print("   ", x["id"], x["file"], (x.get("says") or "")[:110])
