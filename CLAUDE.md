# Kaya AI Grand Challenge: GroundTruth

Arya Kadam's team entry (2 people, **Professionals division**) for "The Dawn of Superintelligence | Kaya AI Grand Challenge", India Edition 2, on Devpost.

**Round 1 deadline: Sun 6 Dec 2026, 23:45 IST.** Submit: track + chosen problem + division; repo link with README (setup + how to run); demo video up to 5 min; pitch deck of 8-10 slides; names and affiliations of both team members.

## What we're building

**GroundTruth: "Amber, ask the site anything."** A **Track 02 (Contextual Intelligence)** entry built as a general agent (Track 1 spirit). It keeps two versions of a construction site, *as planned* (drawings, POs, schedule) and *as seen* (photos, delivery tickets, voice notes, emails), and answers any question or job about the gap, with receipts for every answer. Amber is Kaya's procurement agent; our product is an agent Amber can call, so the **MCP server is the product** and the phone web app + office dashboard are its faces.

## Read these first

- `docs/BRIEF.md`: the full challenge brief, all tracks, mandatory rules, judging criteria, what to submit.
- `docs/DECISIONS.md`: how and why we chose Track 2 + general agent, product shape, cautions, open questions.
- `docs/CONCEPT.md`: the locked product: features, rules → how we meet them, architecture, models, demo story, build order.
- `docs/WORLD.md`: the **answer key**: fictional data center Kestrel DC-1, 10 planted problems, 3 decoys, the evidence pack to generate. The agent must never read this file; only the test runner does.
- `docs/IDEAS.md`: every idea brainstormed (kept and parked) and the day-in-the-life usage table.

## Hard rules (from the brief and from Arya)

1. **Every tool returns JSON** with `answer`, `findings[]`, `receipts[]` (file + page/row/bbox/timestamp), `confidence`, `needs_human`.
2. **Never invent** items, serials, model numbers, vendors or sources. **LLM reads, code compares**: the model only extracts from inputs; matching, counting and diffing are deterministic code. Nothing reaches an answer without a receipt.
3. **Can't match → flag**, never guess. Low confidence → "can't confirm" + a mission or a human hand-off.
4. **Ask before anything irreversible** (emails, RFIs, holds): drafted actions wait in an approval queue; every action is logged with an idempotency key so nothing is sent twice, even after a restart.
5. **No real people**: synthetic voices only (ElevenLabs approved by Arya), crew identified by role/device IDs, sample project fictional and labelled so, invented manufacturers only.
6. **Don't claim the agent "trains itself"**: it saves human-approved **playbooks** for new kinds of jobs.
7. **Don't build the first idea that comes to mind**: list the obvious version, set it aside, find the angle nobody else will take. It must be visual and sellable.
8. **Spend nothing new without asking Arya.** ElevenLabs credits: approved; each generation is charged, so never rerun one to "retry". Gemini key: existing, free tier.
9. README must state models used, rough cost and response time per run, and one-command setup.

## Features (locked 5 Dec)

1 two sites · 2 missions · 3 tomorrow's failures tonight · 4 receipts · 5 blind-spot map · 6 conflict board · 9 talking rooms (QR) · 10 skill tree of playbooks · ★ blueprint explorer (zoomable building blueprint, floor by floor, flags what's wrong and what's missing). Details in `docs/CONCEPT.md`.

## Build order

1. Concept ✔ 2. Answer key ✔ 3. Evidence pack ✔ (`evidence/kestrel-dc1/`, 5 Dec) 4. Event store, extractors, checks ✔ (`groundtruth/`, scored by `tools/score.py`) 5. Agent + MCP server + playbooks ✔ (`groundtruth/agent.py`, `mcp_server.py`, `run_mcp.py`) 6. Phone web app + dashboard ✔ (`groundtruth/web.py`, `web/`) 7. Accuracy test run ✔ (`docs/RESULTS.md`, `tools/eval.py`) 8. Video + deck

## Repo layout

- `evidence/kestrel-dc1/`: the only thing the agent may read (drawings, POs, tickets, photos, audio, emails, CSVs).
- `tools/gen/`: generators (`spec.py` is the full truth) and `answer_key/answer_key.json`: **never read by the agent**, only by the test runner.
- `assets/voice_takes/`: paid ElevenLabs takes. Never delete; `gen_audio.py` reuses them and never regenerates an existing take.

## Environment (Arya's Windows machine)

- Windows 11, Git Bash + PowerShell. Python with Whisper, numpy, scipy, Pillow installed. Node available. Blender available (with an MCP add-on).
- No ffmpeg on PATH. A stripped build ships with Remotion at `C:\Users\arya2\Arya Code\videoCreation\node_modules\@remotion\compositor-win32-x64-msvc\ffmpeg.exe`.
- API keys are in this folder's `.env` (git-ignored via `.gitignore`): `ELEVENLABS_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, copied from `videoCreation/.env` on 5 Dec. Never print or commit them. `videoCreation/tools/audio/tts.py` shows how ElevenLabs is called.
- The demo video and animations can be made with Arya's Remotion studio in `videoCreation` (Blue2Green); keep hackathon code and data in this folder.
