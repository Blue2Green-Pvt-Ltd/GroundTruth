"""Settings. The agent reads only EVIDENCE; never answer_key/ or tools/gen/."""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EVIDENCE = os.environ.get("GT_EVIDENCE", os.path.join(ROOT, "evidence", "kestrel-dc1"))
INBOX = os.path.join(EVIDENCE, "inbox")   # phone uploads (missions); not part of the sample pack
DB = os.environ.get("GT_DB", os.path.join(ROOT, ".cache", "groundtruth.db"))          # observations: rebuildable
JOURNAL = os.environ.get("GT_JOURNAL", os.path.join(ROOT, "state", "journal.db"))   # actions, playbooks, agent steps: never rebuilt
CACHE = os.environ.get("GT_CACHE", os.path.join(ROOT, ".cache"))   # model + speech cache; point elsewhere for a cold run
TODAY = os.environ.get("GT_TODAY", "2026-12-07")       # the story's "today"
MODEL = os.environ.get("GT_MODEL", "gemini-2.5-flash")  # vision + language
ASR_MODEL = os.environ.get("GT_ASR", "small")            # local Whisper
STALE_DAYS = 7                                            # a room with no evidence for this long is a blind spot
STORE_ROOMS = {"G-01", "G-03"}                            # gate and store yard: "on site, not installed"


def load_env():
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            k, _, v = line.strip().partition("=")
            if k and k not in os.environ:
                os.environ[k] = v.strip().strip('"')
