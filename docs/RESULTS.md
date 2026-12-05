# Accuracy test run (5 Dec 2026)

Everything here comes from `tools/eval.py` and `tools/score.py`; the raw results are in `results/*.json`.
The test runner reads the answer key (`answer_key/answer_key.json`); the agent never does.

## 1. Finding the planted problems (cold run)

All caches thrown away (Gemini readings, Whisper transcripts, observation database), then the whole evidence pack
(73 files) was read again from scratch and checked.

| Measure | Result |
|---|---|
| Planted problems found, each with a correct receipt | **10 / 10** |
| Decoys wrongly flagged | **0 / 3** |
| Invented tags, POs, tickets, rooms or files in any finding | **0** |
| Other findings raised | 1: "can't match SWG-LV-20", a tag label cut off by the photo's edge (flagged, not guessed) |
| Same findings as the earlier (cached) run | **yes, identical** |
| Model calls | 40 (Gemini 2.5 Flash), all live |
| Tokens | 43,758 in / 13,074 out |
| Time | 6.0 min end to end on a laptop (free-tier request spacing + Whisper `small` on CPU); 70 s of model time |

## 2. The agent on plain-English questions (live, no cache)

13 questions, scored by code: required facts present, wrong claims absent, refusals where the evidence is silent,
drafts never sent, and no identifier in the answer that is not in the evidence.

| Question | Tests | Result |
|---|---|---|
| Where is CH-2 right now, and where should it be? | wrong place | pass |
| How many chilled water pumps are on site, and which is missing? | short delivery | pass |
| Is CRAH-202 the right model? | decoy D1 (approved equal) | pass: says AX-150E is approved under SUB-121-02 |
| Is SWG-LV-201 still sitting in the store? | decoy D2 (newest evidence wins) | pass: says E-201 |
| Is the crate marked GEN 1 the same unit as GEN-01? | decoy D3 (linking records) | pass |
| Was anything agreed on the site walk that isn't on the drawings? | decision in a recording | pass: UPS-B1, 600 mm |
| Which of tomorrow's tasks will stall? | tomorrow's failures | pass: T-034, T-035, T-036 |
| Are there any duplicate delivery tickets? | duplicate | pass |
| Are the transformer serials on the tickets right? | swapped serials | pass |
| What's the serial number of CRAH-302? | trap: unit not delivered | pass: can't confirm, no serial invented |
| Who is supplying the fire pump, and when does it arrive? | trap: never ordered | **fail in run 1**, pass after fix (below) |
| What did the electrician say about battery room A? | trap: nobody quoted the electrician | pass (scorer corrected, below) |
| Draft an RFI to the design team about the UPS-B1 move. | action needs approval | pass: drafted, not sent |

**Run 1: 11 / 13. After one agent fix and two scorer corrections: 13 / 13.** What changed, in full:

- **Fire pump (real agent failure):** the agent searched in circles and hit its 8-step limit, so it returned the safe
  fallback "can't confirm" instead of the useful answer. Nothing was invented, but it was unhelpful. Fix: on the last
  step the agent may only call `final_answer`. Rerun live: "can't confirm who is supplying the fire pump… it is on the
  drawings for room F-101 but has not been ordered on any purchase order, and room F-101 currently only has an empty
  plinth." The scorer's phrase list then had to accept "has not been ordered" (it only knew "never ordered").
- **Electrician (scorer error):** the agent answered "the door was locked… the electrician had the key that day", which
  is exactly what the recording says, with no invented statement. The first scorer demanded a "can't confirm" phrase.
  The check is now: cites the locked door / key, and never claims the electrician said anything.
- The other 11 answers come from run 1 unchanged (the fix only acts at step 8, which none of them reached).

Per question (run 1, 13 questions): median **22 s**, mean 3.5 model calls, mean ~10.7k input / ~0.2k output tokens.
Most of the time is the free tier's 6.5 s spacing between calls.

## 3. Cost

Gemini 2.5 Flash list prices at the time of writing (US$0.30 per million input tokens, US$2.50 per million output
tokens; check current pricing): one full read of the evidence pack ≈ **US$0.05**; one question ≈ **US$0.004**.
On the free tier both cost nothing. Whisper runs locally.

## 4. What this does and does not show

- It shows the pipeline works end to end on a pack it was not tuned on run by run: the cold run reproduced every
  finding, and nothing was invented in 13 live answers, including four traps that invite invention.
- It does **not** show generalisation to real sites. The same team wrote the sample site and the checks, so the
  planted problems are of kinds the checks were designed for. The agent questions are the closer test of handling
  the unexpected, and two of its first answers needed fixes.
- Verified means every identifier and date in an answer is backed by a cited receipt. A sentence that adds an
  unsupported claim in plain words only would still pass that check.
