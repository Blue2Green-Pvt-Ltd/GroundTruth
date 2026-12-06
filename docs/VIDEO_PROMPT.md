# Prompt for the video session (paste into a Claude Code session in `videoCreation`)

---

Make the demo video for our hackathon entry, **GroundTruth** (Kaya AI Grand Challenge, Track 2). Max **5:00**, 1920×1080, 30 fps.
The project lives at `C:\Users\arya2\Arya Code\Hackathons\kaya-ai-grand-challenge` (call it `GT`). Keep the video project
in this repo as usual; read from `GT`, and only write to `GT\recordings\`.

## Read first
- `GT\docs\VIDEO.md`: the beats, timings, exact numbers, the judging checklist and "things not to say". It is the source of truth.
- `GT\CLAUDE.md`: the project's hard rules (no real people, never invent, spend nothing without asking).
- `GT\docs\RESULTS.md`: the measured results, if you need a number that's not in VIDEO.md.

## Footage: record the real app with the script (no hand recording)
`GT\tools\record\record.py` drives the real app in Chrome (Playwright) and writes one MP4 per beat to `GT\recordings\`.
It starts its own copy of the app on port 8810 with a fresh copy of the evidence pack, so Arya's own app and data aren't touched.

    cd "C:\Users\arya2\Arya Code\Hackathons\kaya-ai-grand-challenge"
    $env:PYTHONIOENCODING="utf-8"; python tools/record/record.py            # all clips, ~10 min
    python tools/record/record.py D05 D06                                    # some clips only

- Clips: `D01_dashboard`, `D02_blueprint_ch2`, `D03_tonight_rfi`, `D04_payments_invoice`, `D05..D08` four questions in the
  top bar (commissioning, CRAH-302 serial trap, fire pump, AeroFlux invoice), `D09_skills`, `D10_dashboard_after`
  (3 → 2 of 5 stall), `P01_room_p301`, `P02/P03` missions (B-301, P-301), `P04..P06` gate checks (DT-0462 refuse,
  DT-0465 and DT-0466 accept with context). Desk = 1920×1080; phone = 430×932 at 2× (860×1864): put it in a phone frame.
- **Run the whole list in one go.** The app's state builds up in that order (the P-301 photo changes the dashboard, the gate
  checks must come after the missions). Story order in the edit can differ from the recording order.
- Answers to questions are **live** (Gemini free tier, 15–50 s). The wait is in the clip: cut it, and show a small
  "sped up · real answer took N s" label. The real time is printed on the answer sheet.
- A failed beat writes `recordings/<name>_FAILED.png`; fix its selector in the beat function and re-run only that beat
  (but if it's a beat that changes state, re-run from the start).
- Known limits to handle:
  - Chrome's screencast gives ~12–30 fps and only sends frames when the page changes. Smooth cursor moves can look steppy.
    If they do, hide the in-page cursor (`CURSOR_JS` in record.py), log the cursor targets and clicks with timestamps
    from `Shot.to()` / `Shot.click()`, and draw the cursor and click ripple in Remotion instead.
  - Text at 1920×1080 is small. Use slow zoom-ins in Remotion on the verdict, receipts and numbers. If they look soft, set
    the desk context's `device_scale_factor=2` (frames become 3840×2160; check the frame rate still holds).
  - Check the clips before editing: pull frames at a few times with ffmpeg and look at them.
- Not covered by the script: **Amber calling us over MCP** (beat E). Make it from a real call: start
  `python GT\run_mcp.py` with a small MCP client script (Python `mcp` package, stdio), call `payment_check` and `ask`
  with the questions in VIDEO.md, save the real JSON, and animate it as a terminal / Claude-style panel. Don't type the
  JSON by hand.
- Evidence to cut in directly: photos, ticket scans, drawings and invoice PDFs in `GT\evidence\kestrel-dc1\`, deck
  screens in `GT\assets\deck2\`, logo `GT\web\logo.svg`. Audio clips for the hook and beat A: `audio/VN_2026-12-05_1140.m4a`
  (Hindi, "only three pumps came", 00:04–00:06) and `audio/WALK_2026-12-04_1400.m4a` (UPS-B1 decision at 02:04).

## Voice-over
- **Realistic Indian male voice, natural, not polished:** like an engineer explaining it to a friend. Short sentences,
  small pauses, the odd "so", "right", "see". Not an ad read. Start with **Raj** (`FwuKjlVpi0N3exead7ji`), `eleven_v4`.
- About 600–650 words for 4:50. Numbers in words, spelled the way they're said ("twenty-two point five nine crore",
  "C-H-two", "P-three-oh-one"). Write it per beat so one beat can be fixed without redoing the rest.
- **Before any generation:** show Arya the full script and `python tools/audio/tts.py credits`, with the estimated cost,
  and wait for a yes. Each take is charged; never re-run one to retry.
- Captions on screen, burned in (judges often watch muted).

## Look
GroundTruth's own style: canvas `#F1F1ED`, ink `#0F1115`, hi-vis lime `#D4FF3A`; Geist, Geist Mono, Instrument Serif
italic for one accent word per title. Light, calm, no stock footage, no generic AI imagery. Real UI is the hero:
80% screen footage, 20% titles, zooms and diagrams.

## Rules for what the video says
- Every number must come from VIDEO.md / RESULTS.md or be visible in the footage. Don't round differently or invent any.
- Say or show **"fictional sample site"** at least once. No real companies or people.
- Not "it trains itself", not "100% accurate", not "real-time". Say what was measured, on a site we wrote.
- The honest line that makes it believable: *"LLM reads, code compares, people approve."* The model only reads photos,
  speech and emails; plain code does the matching, counting and money; nothing is sent without a person.
- End on the brief's question: "What would Amber know if it could see the site?"

## Deliver
`out/groundtruth_demo.mp4` (H.264, under 5:00), plus the script as text. Tell Arya the final length, what was cut,
and anything you couldn't make work.
