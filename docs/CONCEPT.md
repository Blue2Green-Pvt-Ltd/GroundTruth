# GroundTruth: "Amber, ask the site anything"

Kaya AI Grand Challenge, Edition 2 · **Track 02: Contextual Intelligence** · Professionals division · team of 2
Round 1 due **Sun 6 Dec 2026, 23:45 IST** (repo + README, demo video up to 5 min, 8-10 slide deck, team names).

## The problem we chose

On a data center site, the facts behind the hundreds of small calls made every day are scattered. POs, drawings and the schedule live in systems. What is really there lives in photos, delivery tickets, voice notes and people's heads. So people decide from memory: a chiller gets bolted into the wrong plant room, a short delivery is signed for clean, a decision made on a site walk never reaches a drawing. Nobody has time to collect more data, so the fix cannot be "take more photos".

## The product in one line

GroundTruth keeps **two versions of the site**: *as planned* (drawings, POs, schedule) and *as seen* (photos, tickets, voice notes, emails). A **general agent** answers any question or job about the gap between them, with **receipts** for every answer, and asks for the **one photo that matters** only when it would settle something expensive.

## Features (locked 5 Dec)

| # | Feature | What it does | Brief it answers |
|---|---|---|---|
| 1 | **Two sites** | Planned model vs seen model; the agent's core job is the diff | Right thing, right place; joining site with systems |
| 2 | **Missions** | When one photo would settle a costly unknown and someone is nearby, the agent asks for exactly that photo, with the stake shown | People don't have time to stop; capture only what's worth it |
| 3 | **Tomorrow's failures, tonight** | Each evening it runs tomorrow's schedule against reality and lists what will stall, with ranges | What should happen next; honest forecasts |
| 4 | **Receipts** | Every answer is a card with the evidence stapled on: photo crop with a box, highlighted PO line, drawing row, audio clip at the second | Show where every answer came from |
| 5 | **Blind-spot map** | Shows where the agent *can't* see: rooms with no recent evidence, deliveries without a ticket | Flag, don't guess; sensible confidence |
| 6 | **Conflict board** | When sources disagree (PO 12, ticket 12, photo 10), it lays out the evidence, settles it or escalates | Linking records across systems |
| 9 | **Talking rooms** | A QR sticker on each room door; scan it and the room says what should be in it, what's missing, what's next | Zero extra work on site |
| 10 | **Skill tree** | Each new kind of job it solves becomes a saved playbook (human-approved); the tree grows live | Handles jobs it was never built for (Track 1 spirit) |
| ★ | **Blueprint explorer** | A zoomable architectural blueprint of the whole building, floor by floor, built from the drawings. Every room and equipment slot is drawn; layers show planned (ghost outline), confirmed (solid), mismatch (red), **missing** (hollow red: on the drawing but never ordered/delivered), blind spots (haze), missions (pins). Click anything for its receipts. | The whole site at a glance |

## Rules → how we meet them

| Rule | How |
|---|---|
| MCP server Amber can call | `groundtruth-mcp` exposes every capability as tools (ask, check_install, check_delivery, site_state, tomorrow, missions, approve_action...) |
| Structured output | Every tool returns JSON: `answer`, `findings[]`, `receipts[]`, `confidence`, `needs_human` |
| Sources for every answer | Every finding carries receipts: file, page/row/bbox/timestamp |
| Confidence + hand-off | Confidence per finding; below a threshold it says "can't confirm" and raises a mission or asks a person |
| Never make things up | **LLM reads, code compares.** The model only extracts text/objects from inputs; the diff, counts and matching are deterministic code over the extracted records. Nothing reaches an answer without a receipt. |
| No real people tracked | All voices synthetic, crew identified by device/role IDs only, sample project fictional |
| Can't match → flag | Unmatched evidence goes to the conflict board, never forced into a match |
| Easy to run | One command: `uv run groundtruth demo` (or similar), README, sample data included |
| Models, cost, time per run | Measured and printed per run; table in README |

## Architecture (draft)

```
inbox/ (photos, tickets, voice, emails, drawings, POs, schedule)
   │  extractors (vision: nameplate, room sign, item count; ticket reader; speech → timed transcript; drawing schedule reader)
   ▼
event store (SQLite, append-only)  ← every observation, finding, action, approval; restart-safe; actions carry idempotency keys
   │
   ├─ planned model  (drawings + POs + schedule)
   ├─ seen model     (latest evidence per item/room)
   └─ checks (deterministic): wrong place · short · wrong model · never ordered · stale · duplicate · conflict
   ▼
agent (plain English → plan → tools → answer with receipts + confidence; irreversible → approval queue; new job types → playbooks)
   ▼
MCP server  ·  phone web app (missions, talking rooms, ask, approve)  ·  office dashboard (blueprint, conflict board, tomorrow, skill tree)
```

## Models

- Vision + agent: Gemini 2.5 Flash (Arya's existing key; free tier). Proposed, not yet confirmed.
- Speech to text: Whisper, run locally.
- Synthetic voices for sample data (site walk, storekeeper voice notes): ElevenLabs, approved by Arya on 5 Dec (existing credits; each generation is charged, never rerun one to "retry").
- Cost and latency per run measured by the code and printed.

## How we prove accuracy

We write the **answer key first** (`docs/WORLD.md`): the true state of a fictional data center with planted problems and planted decoys. Every document, photo and recording is generated from that truth. A test runner feeds the evidence to the agent and scores it: problems found, decoys wrongly flagged, invented items (must be 0). That score goes on a slide.

## Demo story (5 min, draft)

1. 0:00 Hook: a chiller about to be bolted into the wrong room.
2. 0:30 The blueprint: the whole building, planned vs seen, red spots.
3. 1:15 Delivery at the gate: two photos, the conflict board catches 1 pump short.
4. 2:00 A mission: "one photo of rack C-4 settles $40k of risk tomorrow".
5. 2:30 Talking room: scan the plant room door.
6. 3:00 "Ask anything": a job we never built; it plans, answers with receipts, adds a node to the skill tree.
7. 3:45 It refuses to guess: blind spot + mission.
8. 4:15 Amber (Claude Desktop) calls our MCP server directly.
9. 4:40 Accuracy score, cost per run, close.

## Build order

1. Concept (this file) ✔
2. World + answer key (`docs/WORLD.md`)
3. Generate the evidence pack from the truth (drawings, POs, tickets, photos, walk recording, emails, schedule)
4. Event store, extractors, checks
5. Agent + MCP server + playbooks
6. Phone app + dashboard (blueprint first)
7. Accuracy test run
8. Video + deck
