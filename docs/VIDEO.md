# Demo video: everything it must cover

Up to **5 minutes**, "solving a realistic example start to finish" (brief, *What to submit*). The script is written in the
video studio (`videoCreation`); this file is the **checklist of points** so nothing is missed. Every number below is measured
(source in brackets). Keep the fictional-site label visible or said at least once.

**The thread for the whole video:** one day at Kestrel DC-1 (fictional), **Monday 7 Dec 2026**. Morning: a truck at the gate (A).
Midday: an engineer walks level 3 (B). Evening: the PM's briefing (C) and questions (D). Amber checks before paying a vendor (E).
Then: how it's built, how it scored.

---

## Beats (suggested timing, total ≈ 4:50)

### 0:00–0:25 · Hook: Kaya's own example
- Open on the CH-2 nameplate photo (`evidence/kestrel-dc1/photos/IMG_20261205_084700.jpg`): tag CH-2 under a **P-301** room sign.
- Say: Track 2's first example is a chiller bolted into the 3rd-floor plant room when it was meant for the 4th. This is that chiller.
- Cut to the blueprint: CH-2 red in P-301, ghost in P-401 on L4. (`/?still#blueprint&item=CH-2`)
- **Point:** Amber knows every PO and drawing but can't see the site; the site sees everything but has no time to look things up.

### 0:25–0:50 · The idea: two sites, the gap
- Deck slide 3 (two versions of the site) or an animation of it.
- **Points:** *as planned* = drawings, POs, schedule, submittals. *As seen* = photos, delivery tickets, site-walk recording, voice notes (Hindi too), vendor emails. The product is the **gap**, with a **receipt** for every answer.
- **Point:** we set aside the obvious build (a chatbot over documents). An **MCP server is the product**; dashboard and phone are its faces.
- **Point:** nobody is asked to do more work: tickets they already sign, a phone in the pocket on the walk, one tap to approve.

### 0:50–1:40 · A. The gate (Kaya's example 2: delivery signed for, later found short)
- Phone `/m` → **A delivery arrived** → photograph ticket (`assets/gate_demo/TICKET_DT-0462.jpg`) → photograph the load (`assets/gate_demo/IMG_20261207_113100.jpg`) → **Check this delivery** (≈15–30 s on the free tier; cut the wait).
- Result: **"Sign for 1 of 2. Refuse CRAH-304: crate says AX-120; PO-121 ordered AX-150, and SUB-121-03 rejected AX-120."**
- Show the receipts on that screen: the ticket, both crates in the load photo, the PO line, the submittal row.
- **Points:** the verdict comes *before* the signature. Gemini **reads** the photos; **code compares** with the PO, approved and rejected submittals and what's already on site. A note to AeroFlux is **drafted, not sent**.
- Also mention the planted short delivery: DT-0457 was signed for 4 pumps, the photo shows 3, and the storekeeper's **Hindi** voice note says "only three pumps came".
- Replay without re-uploading: `/m?still#delivery/last`.
- **Optional, 10 s: the gate also says yes, with context.** Same flow with `TICKET_DT-0465.jpg` + `IMG_20261207_144600.jpg` → *"All 1 check out. Sign for 1. CHWP-4: this is the one DT-0457 signed for on 2026-12-05 but never came; it closes that shortfall."* Or `TICKET_DT-0466.jpg` + `IMG_20261207_161200.jpg` → BATT-B: *"the vendor's email of 2026-11-28 said it was already delivered; it wasn't… pay against this delivery, not that email."* Run these **after** the B-301 mission if you show both, or they change its result.

### 1:40–2:15 · B. The walk (Kaya's example 3: where is material stored)
- Phone `/m/room/P-301` (what a QR on the door opens). Tap **Hear this room** (the phone reads it aloud).
- On screen: CH-1 here · CHWP-1, CHWP-2 *in store since 6 Dec* · CH-2 *here, belongs elsewhere* · tomorrow's commissioning will stall.
- **Mission:** phone → Missions → B-301 → upload `assets/mission_photos/IMG_20261207_092500.jpg` (empty room). "Can't confirm BATT-B" closes; **"Vendor says BATT-B was delivered; B-301 is empty of it"** opens. (Optional: B-201 photo closes the 9-day blind spot.)
- **The loop closes:** upload `assets/mission_photos/IMG_20261207_153000.jpg` (CHWP-1 and CHWP-2 now set in P-301). "T-035 will stall" closes; the dashboard headline goes **3 of 5 → 2 of 5**. Shows the site truth is live: one photo, re-checked in seconds.
- **Points:** missions only ask for the one photo that settles something expensive (₹69 lakh shown). Blind spots are a feature: it **says when it can't see**.

### 2:15–3:05 · C. Tonight (the PM) + the dashboard
- Dashboard `/` : site truth **65%** (17 of 26 seen where planned), status bar, **₹22.59 cr** on order, **3 of 5** tasks stall tomorrow, the building floor by floor (L4 on top), evidence by day, "days since anyone saw inside" (**B-201: 9 days**, red because the schedule says the batteries were installed).
- **Tonight** page: T-034 (CH-2 on the wrong floor), T-035 (pumps in store + one never arrived), T-036 (CRAH-302/304 not here, ETA 15 Dec; CRAH-303 wrong model). T-037, T-038 ready.
- **Waiting for you:** RFI drafted for the site-walk decision "move UPS-B1 600 mm east… Approved" (recorded at **02:04** in the walk, never in an RFI or drawing). **Approve** → it runs **once**; approving again does nothing.
- Blueprint: click floors in the side stack; click any item → its receipts (photo with box, highlighted drawing row, audio at the second).
- **Points:** tomorrow's failures tonight; decisions made out loud get captured; conflicts settled or escalated; decoys handled: two show as *settled* (CRAH-202's AX-150E is an approved equal; "GEN 1" is GEN-01, same serial as its ticket), and SWG-LV-201's ticket saying "store bay A" raises no alarm because a newer photo shows it installed in E-201 (newest evidence wins).

### 3:05–3:35 · D. Ask anything
- Top bar: *"Can we commission the L3 chilled water loop tomorrow? If not, what's blocking it?"*
- Answer + receipts: ticket DT-0457 (line boxed), crate photo (3), Hindi voice note at **00:04–00:06**, schedule row, PO line. Confidence + "needs a person".
- More good questions (new evidence, 6 Dec): *"Has anyone checked the roof for CH-2?"* (the supervisor's voice note: "Chiller two never came up to the roof", plus the photo of the empty pad) · *"Is there a fire pump anywhere on site?"* (no PO, empty plinth, the storekeeper's Hindi note "no fire pump crate in the store either") · *"When is the generator commissioning visit?"* (Arka Power's email: 10 Dec).
- **Trap question** (honesty): *"What's the serial number of CRAH-302?"* → "Can't confirm… not on site yet (vendor ETA 15 Dec)". No invented serial.
- Optional: show the verifier flag ("not in the receipts cited for that sentence…") as proof that code checks every answer.
- **Points:** answers only from tools; every tag, PO and date in a sentence must be in the receipts it cites; new multi-step jobs become **playbooks a person approves** (Skills page). Don't say "it trains itself".

### 3:35–4:00 · E. Amber before paying (MCP)
- Claude Desktop standing in for Amber, connected to `run_mcp.py`: ask *"Use groundtruth: is PO-118 fully delivered, and what should we hold before paying Polar Kinetics?"* → **hold ₹11.5 lakh for CHWP-4**; CH-2 in the wrong room is a site issue, not a payment hold.
- Dashboard **Payments**: ₹21.00 cr verified, **₹1.06 cr to hold**, per-PO reasons, duplicate ticket DT-0438 "don't pay twice".
- **Invoices (the strongest Amber moment):** four vendor invoices are in the pack, and each line is checked against the site. Click **PO-121**: AeroFlux's **AFX-INV-2611 asks for ₹2.60 cr; pay ₹1.30 cr now**. It bills CRAH-201..204 a **second time** on the duplicate ticket DT-0438 (₹1.04 cr) and bills CRAH-303, the wrong model. Across all invoices: **₹11.44 cr asked, ₹9.34 cr safe to pay**. Ask Amber's question: *"How much of AeroFlux's invoice AFX-INV-2611 is safe to pay?"*
- **Points:** 15 MCP tools; every tool returns JSON with answer, findings, receipts, confidence, needs_human. Approval is **not** exposed over MCP, so no agent can approve its own drafts.

### 4:00–4:35 · How it's built, and that it scales
- Deck slide 9 or a diagram: evidence → Gemini reads → append-only event log → code compares → agent + verifier → MCP / dashboard / phone.
- **Points:** LLM reads, code compares, people approve. Drawings and POs read from their text/vector layer (no OCR needed); Whisper runs locally for speech (Hindi and English).
- **Scale:** SQLite event log + indexed state tables + full-text search; synthetic **10,000-item** site (71,700 records): full re-check **1.5 s**, lookups **under 6 ms** (`tools/scale_test.py`).
- **Restart-safe:** every action has an idempotency key; nothing is sent twice even after a restart.

### 4:35–4:50 · Results and close
- **10/10** planted problems found, **0/3** decoys flagged, **0** invented, from a cold run; agent **14/14** test questions on the first run with the larger pack (13/13 earlier after one documented fix) (`docs/RESULTS.md`).
- Cost: whole site read ≈ **US$0.05** (40 Gemini 2.5 Flash calls); a question ≈ **US$0.005**, median **30 s** on the free tier.
- Close on the brief's question: **"What would Amber know if it could see the site?"** Where every item really is, what will stall tomorrow, and which one photo settles the rest.

---

## Checklist: judging criteria and mandatory rules

| Must show | Where in the video | Proof on screen |
|---|---|---|
| **Accuracy** on realistic examples | A, B, C, results | Gate verdict; 10/10, 0/3, 0 invented; 14/14 |
| **Customer value** (procurement manager / superintendent would use it tomorrow) | A, C, E | "Sign for 1 of 2"; tonight's stalls; ₹1.06 cr to hold; invoice billed twice, ₹1.30 cr of ₹2.60 cr safe to pay |
| **Trustworthiness**: sources, sensible confidence, nothing made up | every beat, D | Receipts with boxes/rows/seconds; confidence bars; "can't confirm"; verifier flag |
| **Build quality**: easy to run, cost + speed, code quality | built, results | One install + one command; ₹/US$ per run; seconds; scale test |
| Structured output (JSON) | E | MCP tool result JSON |
| Callable by another agent (MCP) | E | Claude Desktop calling `payment_check` / `ask` |
| Sources for every answer | D, C | Receipt list: file + page/box, row, or audio second |
| Confidence + hand off when unsure | B, D | Confidence %, "needs a person", missions |
| Never make things up | D | CRAH-302 serial trap; invented-address catch |
| Easy to run, README | built | `pip install -r requirements.txt` → `python -m groundtruth.web` |
| Models, cost, time per run | results | Gemini 2.5 Flash + local Whisper; US$0.05 / US$0.005; 30 s |
| Track 2: no tracking of real people | intro or close | Fictional site; synthetic voices; roles and device IDs only |
| Track 2: show where every answer came from | D | Order line, drawing, record, moment in a recording |
| Track 2: can't match → flag, never guess | B or C | "Can't match SWG-LV-20" (label cut off by the frame) on the conflict board; "can't confirm" |
| Track 2 directions: right thing right place / what was decided / where is it / what next | hook, C, B, C | CH-2; UPS-B1 decision at 02:04; store bay C; tomorrow + drafts |
| "Go deeper than an API call": multimodal, memory/restart, every step logged, linking records | A, C, E, built | Photos + Hindi speech + tickets + invoices → records; journal; idempotent actions; "GEN 1" = GEN-01, swapped serials TX-01/TX-02; DT-0465 linked back to DT-0457's shortfall; invoice line linked to the duplicate ticket |
| Kaya's three Track 2 examples | hook, A, B | Chiller wrong floor; short delivery at the gate; where material is stored |

## Features to make sure appear (locked list)

Two sites · missions · tomorrow's failures tonight · receipts · blind-spot map · conflict board · talking rooms (QR) ·
skill tree of playbooks · blueprint explorer · plus the new: dashboard, gate check, payments for Amber, invoice check.

## Things not to say

- Not "it trains itself" (it saves playbooks a person approves).
- Not "never wrong" or "100% accurate": say what was measured, on a fictional site we wrote, and that two first-run failures were fixed.
- Not real-time or live site data: it's a sample project. No real companies or people.
- No forecasting ranges claims (we give confidence, not ranges).

## Preparing the demo state (before recording)

1. Stop the dashboard server, then reset: `python -m groundtruth reset-demo` (clears uploads, approvals, playbooks; re-reads from cache, ~15 s).
2. Start: `python -m groundtruth.web` → dashboard `http://localhost:8800`, phone `http://localhost:8800/m`.
3. Pre-ask the questions once so they answer instantly on camera (answers come back from the journal): the commissioning question, the PO-118 question, the CRAH-302 trap.
4. Draft the RFI before the Tonight beat if you won't click it live: Tonight → the UPS-B1 card → *Draft RFI*.
5. Clean frames without motion: add `?still` (e.g. `http://localhost:8800/?still#dashboard`, `/m?still#delivery/last`). Deep links: `#blueprint&item=CH-2`, `#blueprint&room=P-301`, `#payments&po=PO-121`, `#tonight`, `#approvals`, `#skills`.
6. Phone recording: a real phone on the same Wi-Fi (`http://<pc-ip>:8800/m`, camera upload works; voice input needs HTTPS), or a browser window ~400–500 px wide.
7. Files to upload on camera: `assets/gate_demo/` (DT-0462 + `IMG_20261207_113100` is the main one; DT-0465 + `IMG_20261207_144600` and DT-0466 + `IMG_20261207_161200` are the "sign, with context" ones), `assets/mission_photos/` (B-301 empty, B-201 batteries, P-301 pumps set → 2 of 5 stall). Order if showing several: B-301 mission → P-301 pumps → gate DT-0462 → (DT-0465 / DT-0466). `reset-demo` puts everything back.
8. Claude Desktop: add `{"mcpServers": {"groundtruth": {"command": "python", "args": ["<repo>/run_mcp.py"]}}}` and restart it.
9. Accuracy on camera (optional): `python tools/score.py` after `reset-demo`.

## Ready-made visuals

- Screens: `assets/deck2/` (dashboard, blueprint with CH-2, tonight, payments, ask; phone home, gate verdict, room P-301).
- Evidence: `evidence/kestrel-dc1/` photos (Blender renders), tickets (scans), drawings (PDF), invoices (PDF), `audio/WALK_2026-12-04_1400.m4a` (the UPS-B1 decision at 02:04), `audio/VN_2026-12-05_1140.m4a` (Hindi, "only three pumps"), `audio/VN_2026-12-06_1010.m4a` (Hindi, no fire pump anywhere), `audio/SUP_2026-12-06_1120.m4a` (supervisor, "chiller two never came up to the roof"), `photos/IMG_20261206_110500.jpg` (CH-2's empty pad on the roof).
- Logo: `web/logo.svg` (surveyor's benchmark mark). Brand: ink `#0F1115`, canvas `#F1F1ED`, hi-vis lime `#D4FF3A`; Geist, Geist Mono, Instrument Serif.
- Deck: https://claude.ai/artifact/BBs6S37NYkLeLKLqLABYtj (10 slides; speaker notes on each).

## Still to fill in before submitting

Teammate name and affiliations (deck cover + last slide, Devpost form); repo URL (last slide, Devpost); make the repo shareable.
