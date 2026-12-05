"""Approval queue and playbooks. Nothing irreversible happens without a person's approval.

- propose_action drafts an RFI, email or hold; it waits as 'awaiting_approval'.
- approve_action executes it exactly once: the action id is an idempotency key, so approving twice,
  or replaying after a crash or restart, never sends twice. "Sending" here writes to outbox/
  (the demo has no real mail server, and says so).
- Playbooks: when the agent solves a new kind of job, it proposes the steps as a playbook; a person
  approves it; later jobs of that kind reuse it. This is how it learns new jobs (not self-training).
"""
import hashlib, json, os, re, time

from . import config
from .store import Store

OUTBOX = os.path.join(config.ROOT, "outbox")
KINDS = ("rfi", "email", "hold", "mission")


def _id(prefix, *parts):
    return prefix + "-" + hashlib.sha1("|".join(parts).encode()).hexdigest()[:8]


def _env(answer, **extra):
    return {"answer": answer, "findings": [], "receipts": extra.pop("receipts", []), "confidence": 1.0,
            "needs_human": extra.pop("needs_human", False), **extra}


def propose_action(kind: str, subject: str, body: str, to: str = "", finding_id: str = "") -> dict:
    """Draft an irreversible action (kind: rfi, email, hold, mission). It is queued for a person's approval, never sent directly."""
    if kind not in KINDS:
        return _env(f"Unknown action kind '{kind}'; use one of {', '.join(KINDS)}.", needs_human=True)
    st = Store(config.JOURNAL)
    aid = _id("ACT", kind, subject.strip().lower(), to.strip().lower())
    new = st.append("action_proposed", {"id": aid, "kind": kind, "subject": subject, "body": body, "to": to,
                                        "finding": finding_id}, key=f"propose:{aid}")
    return _env(f"{'Drafted' if new else 'Already drafted'} {kind} {aid}: \"{subject}\". Waiting for approval; nothing has been sent.",
                action_id=aid, status=status(aid), needs_human=True)


def status(aid):
    st = Store(config.JOURNAL)
    if st.has(f"exec:{aid}"):
        return "done"
    if st.has(f"reject:{aid}"):
        return "rejected"
    return "awaiting_approval" if st.has(f"propose:{aid}") else "unknown"


def list_actions(state: str = "") -> dict:
    """The approval queue and action log: every drafted action with its status (awaiting_approval, done, rejected)."""
    st = Store(config.JOURNAL)
    acts = [{**a, "status": status(a["id"]), "proposed_at": a["at"]} for a in st.all("action_proposed")]
    acts = [{k: a.get(k) for k in ("id", "kind", "subject", "to", "body", "status", "proposed_at", "finding")} for a in acts
            if not state or a["status"] == state]
    waiting = sum(a["status"] == "awaiting_approval" for a in acts)
    return _env(f"{len(acts)} actions, {waiting} awaiting approval: " + "; ".join(f"{a['id']} {a['kind']} \"{a['subject']}\" [{a['status']}]" for a in acts),
                actions=acts, needs_human=waiting > 0)


def approve_action(action_id: str, approver: str = "PM-01", reject: bool = False) -> dict:
    """A person approves (or rejects) a drafted action. Approved actions execute exactly once, even if approved again."""
    st = Store(config.JOURNAL)
    prop = [a for a in st.all("action_proposed") if a["id"] == action_id]
    if not prop:
        return _env(f"No drafted action {action_id}.", needs_human=True)
    a = prop[0]
    if status(action_id) in ("done", "rejected"):
        return _env(f"{action_id} is already {status(action_id)}; nothing done again.", action_id=action_id, status=status(action_id))
    if reject:
        st.append("action_rejected", {"id": action_id, "by": approver}, key=f"reject:{action_id}")
        return _env(f"{action_id} rejected by {approver}.", action_id=action_id, status="rejected")
    st.append("action_approved", {"id": action_id, "by": approver}, key=f"approve:{action_id}")
    os.makedirs(OUTBOX, exist_ok=True)
    path = os.path.join(OUTBOX, f"{action_id}.md")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:   # writing the same file again is harmless: idempotent
        f.write(f"# {a['kind'].upper()} {action_id}: {a['subject']}\n\nTo: {a['to'] or '(site team)'}\nApproved by: {approver}\n"
                f"Finding: {a.get('finding') or '-'}\n\n{a['body']}\n\n_Demo outbox: GroundTruth does not send real mail._\n")
    os.replace(tmp, path)
    first = st.append("action_executed", {"id": action_id, "by": approver, "file": os.path.relpath(path, config.ROOT)}, key=f"exec:{action_id}")
    return _env(f"{action_id} approved by {approver} and {'sent' if first else 'already sent'} (outbox/{action_id}.md).",
                action_id=action_id, status="done")


# ------------------------------------------------------------------ playbooks
def propose_playbook(name: str, when: str, steps: list, example: str) -> dict:
    """Save the steps that solved a new kind of job, for a person to approve. steps: [{"tool": ..., "args": {...}, "why": ...}]."""
    st = Store(config.JOURNAL)
    pid = _id("PB", re.sub(r"\W+", "-", name.lower()))
    new = st.append("playbook_proposed", {"id": pid, "name": name, "when": when, "steps": steps, "example": example},
                    key=f"pbprop:{pid}")
    return _env(f"{'Proposed' if new else 'Already proposed'} playbook {pid} \"{name}\"; it is used only after a person approves it.",
                playbook_id=pid, needs_human=True)


def playbooks(include_pending: bool = True) -> dict:
    """The skill tree: built-in tools plus learned playbooks (approved, or awaiting approval)."""
    st = Store(config.JOURNAL)
    ok = {p["id"] for p in st.all("playbook_approved")}
    pbs = [{**{k: p[k] for k in ("id", "name", "when", "steps", "example")}, "approved": p["id"] in ok, "proposed_at": p["at"]}
           for p in st.all("playbook_proposed")]
    pbs = [p for p in pbs if include_pending or p["approved"]]
    return _env(f"{len(pbs)} playbooks: " + "; ".join(f"{p['id']} {p['name']} [{'approved' if p['approved'] else 'awaiting approval'}]" for p in pbs),
                playbooks=pbs)


def approve_playbook(playbook_id: str, approver: str = "PM-01") -> dict:
    """A person approves a proposed playbook so the agent can reuse it."""
    st = Store(config.JOURNAL)
    if not any(p["id"] == playbook_id for p in st.all("playbook_proposed")):
        return _env(f"No proposed playbook {playbook_id}.", needs_human=True)
    new = st.append("playbook_approved", {"id": playbook_id, "by": approver}, key=f"pbok:{playbook_id}")
    return _env(f"Playbook {playbook_id} {'approved' if new else 'was already approved'} by {approver}.", playbook_id=playbook_id)
