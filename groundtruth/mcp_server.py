"""GroundTruth MCP server: the tools Amber (or Claude Desktop standing in for Amber) can call.

    python -m groundtruth.mcp_server          # stdio transport

Every tool returns JSON with answer, findings[], receipts[], confidence and needs_human.
Approving actions and playbooks is deliberately NOT exposed here: another agent must not be able
to approve its own drafts. A person approves in the dashboard or phone app.
"""
import functools, time

from mcp.server.fastmcp import FastMCP

from . import actions, agent, config, tools
from .store import Store

mcp = FastMCP("groundtruth", instructions=(
    "GroundTruth knows two versions of the Kestrel DC-1 site (FICTIONAL sample project): as planned (drawings, POs, "
    "schedule) and as seen (photos, delivery tickets, recordings, emails). Use `ask` for any question or job in plain "
    "English; use the specific tools when you know what you need. Every answer carries receipts (file + page/box/row/"
    f"seconds), a confidence and needs_human. Today on site is {config.TODAY}. Emails, RFIs and holds are only drafted "
    "(propose_action); a person approves them."))


def logged(fn):
    @functools.wraps(fn)
    def wrap(*a, **kw):
        t0 = time.time()
        out = fn(*a, **kw)
        Store(config.JOURNAL).append("mcp_call", {"tool": fn.__name__, "args": kw, "seconds": round(time.time() - t0, 2),
                                                 "confidence": out.get("confidence"), "needs_human": out.get("needs_human")})
        return out
    return wrap


@mcp.tool()
@logged
def ask(question: str) -> dict:
    """Ask GroundTruth anything about the site, or give it a job in plain English (e.g. 'Can we commission the L3
    chilled water loop tomorrow?', 'Draft an email to the vendor about the missing pump'). It plans, uses its tools,
    and answers with receipts; anything irreversible is only drafted for approval."""
    r = agent.ask(question)
    keep = ("answer", "findings", "receipts", "confidence", "needs_human", "flags", "steps", "playbook_used",
            "drafted_actions", "job", "model", "seconds", "tokens")
    return {k: r.get(k) for k in keep}


for _fn in tools.READ_TOOLS + [actions.propose_action, actions.list_actions, actions.playbooks]:
    mcp.tool()(logged(_fn))


def main():
    tools.state()   # build the site model before the first call
    mcp.run()


if __name__ == "__main__":
    main()
