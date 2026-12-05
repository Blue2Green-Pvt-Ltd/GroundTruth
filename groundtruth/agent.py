"""The general agent: any question or job about the site, in plain English.

Gemini plans and calls the site tools; it may only state what the tools returned. Code then checks
the answer before it leaves: every cited receipt must exist, every identifier in the answer (tag,
PO, ticket, room, serial, model) must appear in what the tools returned. Anything that fails is
flagged, confidence drops, and the answer goes to a person. Irreversible steps are only ever
drafted into the approval queue. Every step is written to the journal, and a finished job is
returned from the journal on rerun (resume after restart).
"""
import hashlib, json, re, time

from google.genai import types

from . import actions, config, llm, tools
from .store import Store

MAX_STEPS = 8

SYSTEM = """You are GroundTruth, the site agent that Amber (Kaya's procurement agent) calls for {project}.
This is a FICTIONAL sample project. Today is {today}.
You keep two versions of the site, as planned (drawings, POs, schedule) and as seen (photos, tickets, recordings,
emails), and you answer questions and do jobs about the gap between them.
Rules:
1. Get every fact from the tools. Never answer from memory or general knowledge about the site.
2. Every factual sentence must be backed by receipts: cite their ids (R1, R2...) from the tool results.
3. If the tools do not settle a question, say "Can't confirm" and say what would settle it (a mission photo or a person).
   Never guess a tag, serial, model, vendor, date or quantity.
4. You cannot send anything. For emails, RFIs or holds, call propose_action; a person approves it later.
5. If an approved playbook below fits the job, follow its steps (fill the <placeholders>) and give its id as playbook_used.
6. Be brief and concrete: what, where, since when, so what. Finish by calling final_answer.
Approved playbooks:
{playbooks}"""


def final_answer(answer: str, receipt_ids: list[str], confidence: float, needs_human: bool, job_kind: str,
                 playbook_used: str = "") -> dict:
    """Finish the job. answer: plain English for the site team. receipt_ids: the R-ids that back it. confidence 0-1.
    needs_human: true if a person must decide or check. job_kind: 2-5 word name for this kind of job.
    playbook_used: id of the approved playbook you followed, or empty."""
    return {}


AGENT_TOOLS = tools.READ_TOOLS + [actions.propose_action, actions.list_actions, final_answer]
BY_NAME = {f.__name__: f for f in AGENT_TOOLS}
IDENT = re.compile(r"\b(?:[A-Z]{1,5}-[A-Z]?\d{1,4}[A-Z]?\d?(?:-\d{2,4})?|[A-Z]{2,4}-[A-Z]-\d{3,4}|[A-Z]{2,3}-\d{2}-\d{3,4})\b")


def _compact(result, reg):
    """Give tool output to the model with receipt ids, and remember what each id points to."""
    def rid(r):
        k = json.dumps(r, sort_keys=True, default=str)
        if k not in reg["by_key"]:
            reg["n"] += 1
            reg["by_key"][k] = f"R{reg['n']}"
            reg["by_id"][f"R{reg['n']}"] = r
        return reg["by_key"][k]
    out = {k: v for k, v in result.items() if k not in ("findings", "receipts")}
    out["receipts"] = [{"id": rid(r), "file": r["file"], "says": r.get("says")} for r in result.get("receipts", [])]
    for f in result.get("findings", []):
        reg["findings"][f["id"]] = f["receipts"]
        reg.setdefault("finding_text", {})[f["id"]] = f["title"] + " " + f["answer"]
    out["findings"] = [{"id": f["id"], "severity": f["severity"], "title": f["title"], "answer": f["answer"],
                        "confidence": f["confidence"], "receipt_ids": [rid(r) for r in f["receipts"]]} for f in result.get("findings", [])]
    return out


def ask(question: str, fresh: bool = False, log=lambda *a: None) -> dict:
    """Answer any question or do any job about the site. Returns the standard envelope plus the step log."""
    journal = Store(config.JOURNAL)
    st = tools.state()
    job = "JOB-" + hashlib.sha1(f"{config.TODAY}|{question.strip().lower()}".encode()).hexdigest()[:8]
    done = [e for e in journal.all("job_finished") if e["job"] == job]
    if done and not fresh:
        return {**done[-1]["result"], "resumed_from_journal": True}
    journal.append("job_started", {"job": job, "question": question})
    pbs = [p for p in actions.playbooks(include_pending=False)["playbooks"]]
    pb_text = "\n".join(f"- {p['id']} \"{p['name']}\": when {p['when']}. Steps: " +
                        " -> ".join(f"{s['tool']}({json.dumps(s.get('args', {}))})" for s in p["steps"]) for p in pbs) or "(none yet)"
    cfg = types.GenerateContentConfig(
        system_instruction=SYSTEM.format(project="Kestrel DC-1", today=config.TODAY, playbooks=pb_text),
        tools=AGENT_TOOLS, temperature=0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        tool_config=types.ToolConfig(function_calling_config=types.FunctionCallingConfig(mode="ANY")))
    contents = [types.Content(role="user", parts=[types.Part(text=question)])]
    reg = {"n": 0, "by_key": {}, "by_id": {}, "findings": {}}
    steps, final, seen_text, t0, calls0 = [], None, [], time.time(), len(llm.USAGE)
    last = cfg.model_copy(update={"tool_config": types.ToolConfig(function_calling_config=types.FunctionCallingConfig(
        mode="ANY", allowed_function_names=["final_answer"]))})
    for n in range(MAX_STEPS):
        if n == MAX_STEPS - 1:   # out of steps: conclude from what was found, never loop forever
            contents.append(types.Content(role="user", parts=[types.Part(text=
                "Step limit reached. Call final_answer now using only what the tools returned; say what you could not confirm.")]))
        r, meta = llm.chat(contents, last if n == MAX_STEPS - 1 else cfg)
        cand = r.candidates[0].content
        contents.append(cand)
        fcs = [p.function_call for p in cand.parts or [] if p.function_call]
        if not fcs:
            break
        parts = []
        for fc in fcs:
            args = dict(fc.args or {})
            if fc.name == "final_answer":
                final = args
                break
            fn = BY_NAME.get(fc.name)
            problem = _guard_action(args, "\n".join(seen_text), st) if fc.name == "propose_action" else None
            try:
                if problem:
                    res = {"answer": f"Not drafted: {problem} Fix it and call propose_action again.", "receipts": [], "findings": []}
                else:
                    res = fn(**args) if fn else {"answer": f"unknown tool {fc.name}"}
            except Exception as e:  # a tool error goes back to the model and the log; it never becomes an answer
                res = {"answer": f"tool error: {e}", "receipts": [], "findings": []}
            comp = _compact(res, reg)
            seen_text.append(json.dumps(comp, ensure_ascii=False))
            steps.append({"n": len(steps) + 1, "tool": fc.name, "args": args, "answer": res.get("answer", "")[:300],
                          "receipts": len(res.get("receipts", []))})
            journal.append("job_step", {"job": job, **steps[-1]})
            log(f"  step {len(steps)}: {fc.name}({json.dumps(args, ensure_ascii=False)})")
            parts.append(types.Part(function_response=types.FunctionResponse(name=fc.name, response={"result": comp})))
        if final is not None:
            break
        contents.append(types.Content(role="user", parts=parts))
    result = _check(question, final, reg, "\n".join(seen_text), steps, st)
    done_tools = [x["tool"] for x in steps if not x["answer"].startswith("Not drafted")]
    used = [p for p in pbs if [x["tool"] for x in p["steps"]] == done_tools]
    if used and not result.get("playbook_used"):
        result["playbook_used"] = used[0]["id"]   # detected by code from the steps taken
    usage = llm.USAGE[calls0:]
    result.update(job=job, steps=steps, model=config.MODEL, seconds=round(time.time() - t0, 1),
                  model_calls=len(usage), tokens={"in": sum(u["in_tokens"] for u in usage), "out": sum(u["out_tokens"] for u in usage)})
    journal.append("job_finished", {"job": job, "result": result}, key=None)
    _maybe_playbook(question, final, steps, pbs)
    return result


def _check(question, final, reg, seen, steps, st):
    if not final:
        return {"answer": "Can't confirm: the agent did not finish within its step limit.", "findings": [], "receipts": [],
                "confidence": 0.0, "needs_human": True, "flags": ["no_final_answer"]}
    ids, bad_ids = [], []
    for i in final.get("receipt_ids", []):
        if i in reg["by_id"]:
            ids.append(i)
        elif i in reg["findings"]:   # citing a finding = citing its receipts
            ids += [reg["by_key"][json.dumps(r, sort_keys=True, default=str)] for r in reg["findings"][i]]
        elif i not in seen:   # action / playbook ids are fine to mention; anything else is a bad citation
            bad_ids.append(i)
    ids = list(dict.fromkeys(ids))
    receipts = [reg["by_id"][i] for i in ids]
    answer = final.get("answer", "").strip()
    # identifiers in the answer must come from tool output; strip the R-ids before checking
    plain = re.sub(r"\bR\d+\b", "", answer)
    unverified = sorted({m for m in IDENT.findall(plain) if m not in seen})
    flags, conf, human = [], float(final.get("confidence", 0.5)), bool(final.get("needs_human"))
    if bad_ids:
        flags.append(f"cited receipts that do not exist: {', '.join(bad_ids)}")
    if unverified:
        flags.append(f"identifiers not found in any tool result: {', '.join(unverified)}")
        conf, human = min(conf, 0.3), True
    unsupported = _sentence_check(answer, reg, ids)
    if unsupported:
        flags.append("not in the receipts cited for that sentence: " + "; ".join(unsupported))
        conf, human = min(conf, 0.5), True
    if not receipts and not answer.lower().startswith("can't confirm") and steps:
        flags.append("no receipts cited")
        conf, human = min(conf, 0.3), True
    acts = [s for s in steps if s["tool"] == "propose_action"]
    if acts:
        human = True
    fids = {f["id"] for f in st["findings"]}
    findings = [f for f in st["findings"] if any(reg["by_key"].get(json.dumps(r, sort_keys=True, default=str)) in ids for r in f["receipts"])]
    return {"answer": answer, "findings": findings, "receipts": [{"id": i, **reg["by_id"][i]} for i in ids],
            "confidence": round(conf, 2), "needs_human": human, "flags": flags, "job_kind": final.get("job_kind", ""),
            "playbook_used": final.get("playbook_used") or "", "drafted_actions": [s["answer"] for s in acts]}


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _guard_action(args, seen, st):
    """A drafted action must not invent a recipient or an identifier."""
    known = {m["from"].lower() for m in st["site"].by["message"]}
    for addr in EMAIL.findall(args.get("to", "") or ""):
        if addr.lower() not in known:
            return (f"recipient {addr} does not appear in any evidence. Known addresses: {', '.join(sorted(known))}; "
                    "or name a role (e.g. 'design team') without an address.")
    text = args.get("subject", "") + " " + args.get("body", "")
    bad = sorted({m for m in IDENT.findall(text) if m not in seen} | {a for a in EMAIL.findall(text) if a.lower() not in known})
    if bad:
        return f"these identifiers are not in any tool result: {', '.join(bad)}."
    return None


DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
CITE = r"\b(?:R\d+|[a-z_]+:[A-Z0-9/-]+)"


def _sentence_check(answer, reg, cited):
    """Each sentence's identifiers and dates must appear in the receipts that sentence cites
    (or, for a sentence citing nothing, in any receipt the answer cites)."""
    def text_of(ids):
        out = []
        for i in ids:
            for r in ([reg["by_id"][i]] if i in reg["by_id"] else reg["findings"].get(i, [])):
                out.append(json.dumps(r, ensure_ascii=False))
        keys = {json.dumps(reg["by_id"][i], sort_keys=True, default=str) for i in ids if i in reg["by_id"]}
        for fid, recs in reg["findings"].items():   # a finding's own code-written explanation supports it
            if fid in ids or keys & {json.dumps(r, sort_keys=True, default=str) for r in recs}:
                out.append(reg.get("finding_text", {}).get(fid, ""))
        return " ".join(out)
    all_ids = list(dict.fromkeys(re.findall(CITE, answer) + list(cited)))
    bad = []
    for sent in re.split(r"(?<=[.!?])\s+|\n+", answer):
        ids = re.findall(CITE, sent)
        pool = text_of(ids or all_ids)
        plain = re.sub(CITE, "", sent)
        for tok in set(IDENT.findall(plain)) | set(DATE.findall(plain)):
            if tok.startswith(("ACT-", "PB-", "JOB-")):
                continue
            if tok not in pool:
                bad.append(f"{tok} in \"{sent.strip()[:80]}\"")
    return bad


def _maybe_playbook(question, final, steps, approved):
    """A new kind of job solved in 2+ tool steps becomes a proposed playbook (a person approves it)."""
    if not final or len(steps) < 2 or final.get("playbook_used"):
        return
    kind = (final.get("job_kind") or "").strip()
    if not kind or any(p["name"].lower() == kind.lower() for p in approved):
        return
    keep = {"kind", "severity"}   # enum-like arguments stay; specific tags, rooms, POs become placeholders
    gen, seen = [], set()
    for s in steps:
        args = {k: (v if k in keep else f"<{k}>") for k, v in s["args"].items() if s["tool"] != "propose_action" or k == "kind"}
        sig = json.dumps([s["tool"], args], sort_keys=True)
        if sig not in seen:
            seen.add(sig)
            gen.append({"tool": s["tool"], "args": args})
    actions.propose_playbook(kind, f"a job like: \"{question}\"", gen, question)
