# Decisions and reasoning (5 Dec 2026)

How we got here, so the reasoning isn't lost. Newest decisions at the bottom.

## Ground rules Arya set

- **Don't build the first idea.** Whatever comes to mind first is what everyone else will build. List the obvious ideas, set them aside, then pick.
- **It must be visual and sellable.** A bare MCP server with a "see, it works" demo has nothing to show. Arya's team can make strong animations and videos, so the demo video is not a worry.
- Team: **2 people**, Professionals division. Build estimate: about **10 hours** of work; ~36 hours to the deadline.

## Track choice

1. **Obvious ideas everyone will build** (avoid):
   - Track 3: upload bid PDFs → LLM comparison table; RAG spec checker marking complies/deviates. Likely the most crowded track, and it asks for a whole suite.
   - Track 1: a LangGraph chat agent with mock email/spreadsheet tools that "chased 3 submittals". Hard to prove accuracy; demos look alike.
   - Track 2: YOLO detects a chiller; Whisper transcribes a meeting. Generic vision, generic transcription.
2. **Crowding guess:** Track 3 most crowded (PDFs + LLM is the easiest start), Track 1 medium-high, **Track 2 least** (needs physical sample data).
3. **Visual potential:** Track 2 highest (camera, overlays, site map), Track 1 medium (mission-control timeline), Track 3 low (tables).
4. **Why not build every track:** the brief says "your team picks one challenge"; breadth costs accuracy (the first judging criterion); a 5-minute video carries one story; Round 2 is where breadth belongs. (Check the full Devpost rules on whether a team may submit more than one project; as written, it's one.)
5. **Arya's worry about Track 2:** "nobody on site will actually click photos". Answer: the design rule became **never ask for anything people aren't already doing** (piggyback on delivery tickets they sign anyway, pre-install photos many sites already require, site walks with the phone in a pocket, approvals as one tap).
6. **Final: Track 2, built as a general agent.** Arya's idea: build the "AGI" from Track 1, but grounded in site context, and submit under Track 2. It takes any question or job about the site, including ones we never built for. Track 2's own closing question ("What would Amber know if it could see the site...") supports this, and it removes the dependence on any one input (photos are used when they exist, not required).

## Cautions we agreed on

- **Don't claim it "trains itself".** Honest version: when it solves a new kind of job, it saves the steps as a **playbook** (human-approved) and reuses it. That is "learns new jobs", and it's true.
- **"Anything" means it will sometimes not know.** It must say "can't confirm, here's what I'd need" instead of guessing. The rules require this; we present it as a feature.
- **LLM reads, code compares.** The model extracts text/objects from messy inputs; matching, counting and diffing are deterministic code. This is how we can honestly say "never makes things up".

## Product shape

- The **MCP server is the product** (mandatory, and what judges score). Apps are faces of it.
- **Phone app = mobile web app (PWA)**, not native: no install for judges, camera and mic work in the browser over HTTPS (Cloudflare tunnel or deploy), one codebase, fits the build time.
- **Office dashboard** for the PM: blueprint, conflict board, approvals, action log. Gives the video its "wow" shot (photo on site → room turns red on the office screen).
- **Demo proof:** connect Claude Desktop (standing in for Amber) to our MCP server and ask in plain English; it calls our tools and answers with citations.

## Features chosen (Arya, 5 Dec)

Kept: **1** two sites (planned vs seen), **2** missions, **3** tomorrow's failures tonight, **4** receipts, **5** blind-spot map, **6** conflict board, **9** talking rooms (QR on doors), **10** skill tree of playbooks, plus **★ blueprint explorer**: a zoomable architectural blueprint of the whole building, floor by floor, that flags everything wrong and everything missing (on the drawing but never ordered/delivered).

Dropped (for now): 7 detective mode, 8 time travel (the event store still makes restart-safety and history possible), 11 cost of delay on every finding (may return as a ranking signal), 12 WhatsApp/radio interface (deck mention at most). Full list in `IDEAS.md`.

Working name: **GroundTruth**, tagline "Amber, ask the site anything".

## Sample data

- Fictional project **Kestrel DC-1**, Navi Mumbai, 4 levels; invented manufacturers so no real company's model numbers are faked. Labelled fictional wherever shown.
- **Answer key first** (`WORLD.md`): 10 planted problems + 3 decoys. All evidence is generated from it, so we can score accuracy automatically and put the number on a slide.
- Photos: Blender renders with nameplate text generated in code (exact, readable).
- Voices: **ElevenLabs approved by Arya** for the site walk and voice notes. Each generation is charged; never rerun to "retry".

## Evidence pack (5 Dec, evening)

- Generated from `tools/gen/spec.py`: 12 drawing sheets, 7 POs, 12 tickets, 20 Blender photos, 1 walk + 3 voice notes, 4 emails, schedule and submittal log (73 files). Checker confirms every answer-key receipt exists and nothing in `evidence/` leaks the answers.
- ElevenLabs spend: ~2,300 characters (30 takes) of ~87k available. Voices: library voices Ritika (PM-01), Sagar (SUP-02), Adik M (STK-03).
- Walk is 2.9 min, not 5; the UPS-B1 decision sits at 02:04.

## Step 4: extractors and checks (5 Dec, night)

- **Gemini 2.5 Flash confirmed** by Arya for vision and language; Whisper `small` locally for speech. Model name is one setting (`GT_MODEL`); newer Flash models are available on the same key if we want to compare.
- **Where the model is used:** only for pixels (tickets, photos), speech statements and email claims. Drawings, POs and CSVs are read exactly from their text/vector layers. All matching, counting, dating and diffing is plain code (`groundtruth/site.py`, `checks.py`).
- **Guards against invention:** email and speech extractions are kept only if their quote is found word for word in the source; timestamps come from Whisper, never the model; tags are resolved by code, and an unresolvable label is flagged ("can't match"), never forced.
- **Lessons:** (1) given bare codes, Gemini mapped "three pumps" to FP-01 (the fire pump); fixed by giving room names and item descriptions and recording an equipment type when no unit is named. (2) In wide shots with several units, Gemini invents nameplate characters (AX-150E read as "AX-150B"); code now ignores nameplate text from photos with 2+ units, close-ups only.
- **First score:** 10/10 planted problems, 0/3 decoys flagged, 0 invented identifiers, 1 extra (an honest "can't match" on a label cut off by the frame). One full ingest: 40 model calls, ~44k in / 13k out tokens, ~91 s of model time; cached reruns take ~7 s and cost nothing.

## Step 5: agent, MCP server, playbooks (5 Dec, night)

- **Agent** (`groundtruth/agent.py`): Gemini 2.5 Flash tool loop over deterministic site tools; finishes by calling `final_answer`. Code verifies before anything leaves: cited receipts exist, identifiers and dates in each sentence appear in that sentence's receipts, drafted actions use only addresses/identifiers from the evidence.
- **Caught in testing:** a date not in the cited receipt ("expected 2026-12-05" for CRAH-302) and an invented vendor address (`orders@aeroflux.example.com`). Both now blocked by code; the agent corrected itself to the real address.
- **Approval is human-only:** `approve_action` / `approve_playbook` are not MCP tools. Actions and playbooks live in `state/journal.db`, separate from the rebuildable observation DB, and survive re-ingest.
- **Added `po_status`** (ordered vs signed-for vs seen per PO line) after the agent missed CRAH-302/304 when asked "what have we ordered but not seen".
- **Playbooks** store generalised steps (`<tag>` placeholders); reuse is detected by code from the steps taken.

## Step 6: dashboard and phone app (5 Dec, late)

- One Python process serves the dashboard (`/`), the phone app (`/m`) and the API; plain HTML/JS, no build step.
- The blueprint is drawn from the drawings' own vector geometry (rooms and equipment positions in metres), not hand-made.
- **Mission photos go to `evidence/kestrel-dc1/inbox/`**, never into the sample pack, so the scored pack stays fixed. `reset-demo` clears them.
- **New check `claim_contradicted`**: a vendor's "delivered" claim with no ticket, followed by a photo of the planned room that doesn't show the unit, is raised as a problem (not just "can't confirm"), with a drafted email asking for proof of delivery.
- Talking rooms read aloud with the phone's built-in speech (no ElevenLabs spend).
- Added `segno` (free, pure Python) for room QR codes.

## Step 8a: pitch deck (5 Dec, night)

- 10-slide deck as a Claude artifact (private until shared): https://claude.ai/artifact/BBs6S37NYkLeLKLqLABYtj . Downloads as PDF or PPTX for Devpost.
- 6 Dec: deck rebuilt in the new brand with Kaya's three Track 2 examples, the five storyboards, the dashboard, the gate check, tonight + payments, and the scale test. Screens in `assets/deck2/` (captured with `?still`).
- Video points: `docs/VIDEO.md` (beats, judging-criteria checklist, demo-state prep).
- Story: problem → two sites → blueprint → ask with receipts → tomorrow's failures → on site (missions, talking rooms) → LLM reads / code compares / people approve → results → what's next.
- Placeholders to fill before submitting: teammate name, affiliations (cover, last slide), repo URL (last slide).
- Screenshots in `assets/deck/` come from the real app (headless Chrome; dashboard deep links like `/#item=CH-2`, `/#tab=tomorrow`, `/#ask=…`).

## 6 Dec: storyboards, database layer, redesign (Arya's call)

- Arya: the UI was confusing because the workflow wasn't defined. Locked five storyboards (`docs/STORYBOARDS.md`) and rebuilt both faces around them; light, professional look.
- New: gate delivery check (A), payment check for Amber (E, also an MCP tool), Today page (C), Payments page.
- Database layer built now (Arya chose this over roadmap-only): indexed state tables + FTS5, per-tag/room indexes in the site model; measured at 10,000 items.
- Bugs found while testing: one-line crate stencils didn't match tags (matcher now tries line, word, two words); SQLite connection used across web-server threads (now allowed, writes locked).

## 6 Dec: visual redesign (Arya's sketch)

- Arya: the UI looked generic. New shell from his sketch: floating dark nav rail on the left (bottom dock on phones), Ask AI pill on top.
- New **Dashboard** home: site-truth ring (share of equipment seen where planned), equipment status bar, money split, tomorrow's tasks, the building drawn floor by floor with issues, evidence by day, days since anyone saw inside each room, needs-attention list, agent panel.
- Look: warm grey canvas, white panels, ink; accent is hi-vis yellow-green (safety-vest colour), only on ink. Geist / Geist Mono / Instrument Serif. Status colours validated for colour-blind separation (dataviz validator) and always paired with words.
- **Logo:** the surveyor's benchmark mark (a bar over a broad arrow): the reference everything on site is measured against. Wordmark "ground*truth*".
- Motion is quiet: entrance stagger, count-ups, bars growing; all off under reduced-motion.

## Open questions

- Teammate's name, affiliation and strengths; split of work (suggested: one on agent + MCP server, one on phone app + blueprint + video).
- Repo: needs to be shareable with judges (public, or check whether a private link is accepted).

## 6 Dec: more evidence for every storyboard

- Added to the pack (all backing existing problems/decoys, nothing new planted; answer key unchanged): 3 photos
  (E-101, Y-101, the empty CH-2 pad on the roof), a Hindi storekeeper note (no fire pump anywhere), a supervisor note
  (CH-2 never came up), 2 vendor emails, and **4 vendor invoices**, read by code and checked in `payment_check`.
- Demo files: gate deliveries DT-0465 (closes DT-0457's shortfall) and DT-0466 (BATT-B, settles Kavach's claim); a
  P-301 photo of the pumps set in place (tomorrow: 3 of 5 stall → 2 of 5).
- Dropped one paid Hindi take (switchboard move) from the pack: Whisper `small` loops on it. The take stays in
  `assets/voice_takes/`.
- A spoken "it's here" no longer outranks a photo with a room sign (the supervisor's "roof" was read as R-400).
- `reset-demo` now deletes the journal file, not its folder.
- Re-run: 10/10, 0/3, 0 invented; agent 14/14 first run (median 30 s). Deck slides 4, 8, 10 updated.
