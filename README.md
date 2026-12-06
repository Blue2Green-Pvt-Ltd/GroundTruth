# GroundTruth: "Amber, ask the site anything"

Kaya AI Grand Challenge, Edition 2 · Track 02 (Contextual Intelligence) · Professionals division.

> Team **Blue2Green**: Arya Kadam, Saroj Phalke. The sample project, Kestrel DC-1, is **fictional**: every company,
> model, serial and voice is invented. Evidence pack, extractors, checks, agent, MCP server, office dashboard and phone
> app are all in this repo (10/10 planted problems found, 0/3 decoys flagged, 0 invented).
>
> **One-command demo:** `pip install -r requirements.txt`, put `GEMINI_API_KEY=...` in `.env`, then
> `python -m groundtruth.web` → dashboard at http://localhost:8800, phone app at http://localhost:8800/m.
> MCP server for Amber / Claude Desktop: `python run_mcp.py`.

## Run it

`pip install -r requirements.txt`, put `GEMINI_API_KEY=...` in `.env`, then:

```
python -m groundtruth ingest   # read every evidence file into the event store (.cache/groundtruth.db)
python -m groundtruth check    # findings with receipts; --json for the structured output
python tools/score.py          # score against the answer key (test runner only)
```

Models: Gemini 2.5 Flash (tickets, photos, speech statements, email claims), Whisper `small` run locally (speech to text).
A cold read of the whole evidence pack makes 40 model calls (~44k input / ~13k output tokens), about 6 minutes on a laptop
on the free tier (≈ US$0.05 at Gemini 2.5 Flash list prices); reruns are cached and free.

**Accuracy (cold run, see `docs/RESULTS.md`):** 10/10 planted problems found, 0/3 decoys flagged, 0 invented identifiers;
the agent answered 13/13 plain-English test questions correctly after one fix (11/13 on the first run; both failures are documented), and 14/14 on the first run after the 6 Dec evidence additions (invoices included).
Reproduce with `python tools/eval.py all`.

## Five storyboards (what the app is for)

See `docs/STORYBOARDS.md`. **A** the gate: check a delivery against the ticket and PO before signing (phone).
**B** the walk: scan a room's QR, see what should be there (phone). **C** tonight: what will stall tomorrow, what's waiting
for approval (dashboard *Today*). **D** ask anything (search bar, phone). **E** Amber before paying a vendor
(MCP `payment_check`, dashboard *Payments*).

Demo files: `assets/gate_demo/` holds three deliveries for A, each a ticket and a load photo: DT-0462 (one crate is the
rejected AX-120 model: sign for 1 of 2), DT-0465 (the pump DT-0457 was short: sign, and it closes the shortfall) and
DT-0466 (the battery string Kavach said came on 28 Nov: sign, and the email is shown to be wrong).
`assets/mission_photos/` holds the photos for B (see below).

## Scale

Everything read is an append-only event log in SQLite; after each ingest the site is re-checked and indexed tables are
rebuilt (`items`, `item_state`, `rooms`, `findings`) plus an FTS5 full-text index over all evidence. The model never
holds the site: it calls tools that look up a few rows. `python tools/scale_test.py` builds a synthetic 10,000-item site
(71,700 records): full re-check 1.5 s, table rebuild 1.2 s, lookups under 6 ms.

## Dashboard and phone app

```
python -m groundtruth.web        # office dashboard: http://localhost:8800   phone: http://<this-pc>:8800/m
```

- **Blueprint explorer**: every floor drawn from the drawings' vector layer, planned vs seen. Red = wrong, hollow red =
  missing (never ordered), dashed = signed for / in store / not delivered, haze = blind spot, yellow pin = mission.
  Click any room or unit for its receipts (photo with the box drawn, highlighted PDF row, audio at the second).
- **Conflicts, Tomorrow, Approvals, Ask, Skills** tabs: the conflict board, tomorrow's failures tonight, the approval
  queue (people approve here, never over MCP), the general agent, and the skill tree of approved playbooks.
- **Phone** (`/m`): missions with the camera, talking rooms (`/m/room/P-301`, also behind each room's QR code, read aloud
  by the phone), ask, approve. Mission photos go to `evidence/kestrel-dc1/inbox/`, are read, and the site is re-checked.
- Demo mission photos: `assets/mission_photos/` (B-201 settles the 9-day blind spot; B-301 shows BATT-B's room empty,
  which turns "can't confirm" into "vendor claim contradicted"; P-301 shows CHWP-1 and CHWP-2 set in the plant room, so
  tomorrow's chilled-water commissioning no longer stalls on pumps). `python -m groundtruth reset-demo` clears uploads,
  approvals and playbooks.

## Connect Amber (or Claude Desktop) over MCP

Add to the MCP client's config (Claude Desktop: `claude_desktop_config.json`), with your own path:

```json
{"mcpServers": {"groundtruth": {"command": "python", "args": ["C:/path/to/kaya-ai-grand-challenge/run_mcp.py"]}}}
```

Tools: `ask` (any question or job in plain English), `site_state`, `room_brief`, `find_issues`, `tomorrow`,
`deliveries`, `po_status`, `schedule`, `search_evidence`, `missions`, `propose_action`, `list_actions`, `playbooks`.
Every tool returns `{answer, findings[], receipts[], confidence, needs_human}`; each receipt names an evidence file and
where in it (page + box, table row, photo box, or audio seconds). `python tools/mcp_smoke.py` connects like a client and calls a few.

**Approval stays with people.** Emails, RFIs and holds are only drafted (`propose_action`) into an approval queue.
Approving an action or a playbook is not exposed over MCP, so no agent can approve its own drafts. An approved action
runs exactly once (its id is an idempotency key), even if approved twice or replayed after a restart; in this demo
"sending" writes to `outbox/`.

**How the agent stays honest.** Gemini plans and calls the tools, then code checks the answer before it leaves:
every cited receipt must exist; every tag, PO, ticket, serial and date in a sentence must appear in the receipts that
sentence cites; drafted emails may only use addresses and identifiers found in the evidence. Anything that fails is
flagged, confidence drops, and `needs_human` is set. New kinds of jobs solved in several steps are proposed as
playbooks; a person approves them and the agent reuses them.

Per question (Gemini 2.5 Flash, free tier, 14-question test set, 6 Dec): median 30 s, mean 4.0 model calls, ~15k input and
~0.2k output tokens (most of the time is the free tier's request spacing); ≈ US$0.005 per question at list prices.
Repeated questions are answered from the cache and journal instantly.

## The sample site (fictional)

`evidence/kestrel-dc1/` is a complete evidence pack for **Kestrel DC-1**, a fictional 4-level data center.
Every company, product, model, serial and person in it is invented and labelled that way, and every voice is synthetic.

| Folder | What |
|---|---|
| `drawings/` | 12 sheets (level plans + equipment schedules), SVG and PDF |
| `pos/` | 7 purchase orders (PDF) |
| `tickets/` | 12 delivery tickets (scanned JPG) |
| `photos/` | 23 site photos (EXIF date and device ID) |
| `audio/` | site walk recording (2.9 min), 4 storekeeper voice notes (3 Hindi, 1 English) and 1 supervisor voice note |
| `emails/` | 6 vendor emails (.eml) |
| `invoices/` | 4 vendor invoices (PDF), what Amber is asked to pay |
| `schedule.csv`, `submittals.csv` | schedule and submittal log |

The pack is generated from a written answer key (`docs/WORLD.md`, machine form `tools/gen/spec.py`) with 10 planted problems and 3 decoys, so the agent's accuracy can be scored automatically. The agent never reads the answer key.

### Regenerating it

```
python tools/gen/gen_docs.py            # drawings, POs, tickets, CSVs, emails, invoices (free)
python tools/gen/gen_docs.py gate       # the gate-demo tickets in assets/gate_demo (free)
python tools/gen/gen_photos.py          # Blender 5.3 renders (free, ~12 min on a laptop GPU)
python tools/gen/gen_audio.py --assemble # rebuilds audio from saved takes in assets/voice_takes (free)
python tools/gen/gen_answer_key.py      # writes answer_key/answer_key.json and checks the pack
```

`gen_audio.py` without `--assemble` calls ElevenLabs for any missing take (charged); existing takes are never regenerated.
