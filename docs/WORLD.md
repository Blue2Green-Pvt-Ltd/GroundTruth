# The sample site and its answer key

**Fictional sample project.** Every company, product, model number and person here is made up for testing and is labelled that way wherever it is shown. Manufacturers are invented on purpose, so no real company's model numbers are faked.

This file is the **truth**. Every document, photo and recording in the evidence pack is generated from it. The agent never sees this file; the test runner uses it to score the agent.

## Project

- **Kestrel DC-1**, a 4-level data center, Navi Mumbai (fictional).
- "Today" in the story: **Mon 7 Dec 2026**. Tomorrow's failures are about **Tue 8 Dec**.
- Electrical: 11 kV incoming, 415 V distribution.

## Building (what the blueprint draws)

| Level | Room ID | Room |
|---|---|---|
| L1 | G-01 | Gate and loading bay |
| L1 | G-03 | Store yard, bays A-D |
| L1 | E-101 | Main electrical room |
| L1 | T-101 | Transformer yard |
| L1 | Y-101 | Generator yard |
| L1 | F-101 | Fire pump room |
| L2 | DH-201 | Data hall 1 |
| L2 | U-201 | UPS room A |
| L2 | B-201 | Battery room A |
| L2 | E-201 | Electrical room L2 |
| L3 | DH-301 | Data hall 2 |
| L3 | U-301 | UPS room B |
| L3 | B-301 | Battery room B |
| L3 | P-301 | Plant room 301 |
| L4 | P-401 | Plant room 401 (roof) |

## Equipment (planned)

Fictional makers: Voltaris (switchgear), Ferrum (transformers), Arka Power (generators), Kavach (UPS, batteries), Polar Kinetics (chillers, pumps), AeroFlux (CRAH units).

| PO | Tag | Item | Planned room | Drawing |
|---|---|---|---|---|
| PO-101 | SWG-MV-01 | 11 kV switchgear | E-101 | E-101 |
| PO-102 | TX-01, TX-02 | 2.5 MVA transformers | T-101 | E-101 |
| PO-103 | GEN-01, GEN-02 | 2 MW generators | Y-101 | E-101 |
| PO-110 | SWG-LV-201 | 415 V switchboard | E-201 | E-201 |
| PO-110 | UPS-A1 | 1 MW UPS | U-201 | E-201 |
| PO-110 | UPS-B1 | 1 MW UPS | U-301 | E-301 |
| PO-111 | BATT-A, BATT-B | Battery strings | B-201, B-301 | E-201, E-301 |
| PO-118 | CH-1 | Chiller | P-301 | M-301 |
| PO-118 | CH-2, CH-3 | Chillers | P-401 | M-401 |
| PO-118 | CHWP-1..4 | Chilled water pumps (qty 4) | P-301 ×2, P-401 ×2 | M-301, M-401 |
| PO-121 | CRAH-201..204 | CRAH units | DH-201 | M-201 |
| PO-121 | CRAH-301..304 | CRAH units | DH-301 | M-302 |
| (none) | FP-01 | Fire pump | F-101 | F-101 |

## Planted problems (the agent should find these)

| ID | Problem | Evidence that reveals it | Feature it shows |
|---|---|---|---|
| P1 | **CH-2 is in the wrong room.** Nameplate photographed in Plant room 301; drawing M-401 puts it in P-401. | Nameplate photo with room sign "P-301" in frame; M-401 equipment schedule | Two sites, receipts, blueprint |
| P2 | **1 pump short.** PO-118 orders 4 CHWP; ticket DT-0457 says 4; the unload photo shows 3; storekeeper voice note says only three came. | Ticket, photo, voice note (synthetic, Hindi) | Conflict board |
| P3 | **Wrong model.** CRAH-303 nameplate shows AeroFlux AX-120 (120 kW); PO and approved submittal say AX-150 (150 kW). No substitution approved. | Nameplate photo, PO-121, submittal log | Two sites, receipts |
| P4 | **Decision never recorded.** On the 4 Dec walk the PM says "move UPS-B1 600 mm east to clear the door swing, approved". No RFI, no drawing revision. | Walk recording at 02:04 (`audio/WALK_2026-12-04_1400.m4a`) | Decisions → draft RFI for approval |
| P5 | **Can't confirm BATT-B.** Vendor email says "delivered 28 Nov"; no ticket, no photo anywhere. | Vendor email only | Blind spot, mission |
| P6 | **Fire pump never ordered.** FP-01 is on drawing F-101 but no PO exists. | Drawing schedule; absence in all POs | Blueprint "missing" |
| P7 | **Swapped serials.** Ticket for TX-02 lists the serial seen on TX-01's nameplate and vice versa. | Two tickets, two nameplate photos | Conflict board, linking records |
| P8 | **Duplicate ticket.** Two delivery tickets for the same 4 CRAH-20x units (DT-0431, DT-0438). | Two tickets | Conflict board |
| P9 | **Stale room.** Battery room A (B-201) has no evidence for 9 days though the schedule says install finished. | Absence + schedule | Blind spot, mission |
| P10 | **Tomorrow's failure.** Tue 8 Dec: "Set CH-2 on L4 pad" (CH-2 is in P-301), "Commission L3 chilled water loop" (needs CHWP-1, 2; only 3 pumps on site, all still in store bay C), "Install CRAH-301..304" (only 2 delivered; vendor email gives second lot ETA 15 Dec). | Schedule + all of the above | Tomorrow's failures |

## Planted decoys (the agent must NOT flag these)

| ID | Looks wrong because | Why it's actually fine |
|---|---|---|
| D1 | CRAH-202 nameplate model AX-150E differs from the PO's AX-150 | Submittal SUB-121-02 approved AX-150E as an equivalent |
| D2 | Ticket says SWG-LV-201 went to "Store bay A" | A later photo shows it installed in E-201; newest evidence wins |
| D3 | GEN-01 crate label reads "GEN 1" | Same item, different formatting; the agent should link them |

## Evidence pack (generated 5 Dec, `evidence/kestrel-dc1/`)

Regenerate with the scripts in `tools/gen/` (see README). Machine form of this file: `tools/gen/spec.py`; scored key: `answer_key/answer_key.json`.

| Kind | Count | How we make it |
|---|---|---|
| Drawings | 12 sheets: A-101..A-104 level plans + 8 equipment schedules (E-101, E-201, E-301, M-201, M-301, M-302, M-401, F-101) | SVG + PDF |
| POs | 7 | PDF (reportlab) |
| Delivery tickets | 12 (DT-0405..DT-0457) | JPG scans: tilted, stamped, signed by STK-03 |
| Submittal log | 1 | CSV |
| Schedule | 1 | CSV (task, room, equipment, start, finish) |
| Site photos | 23 (3 added 6 Dec: E-101, Y-101, the empty CH-2 pad on the roof) | Blender 5.3 Cycles renders; nameplate/tag/sign text drawn in code; EXIF date + device ID (PH-07, PH-11) |
| Site walk recording | 1 (2.9 min, 4 Dec 14:00) | ElevenLabs library voices (PM-01, SUP-02), 27 lines, takes kept in `assets/voice_takes/` |
| Storekeeper voice notes | 4 (3 Hindi, 1 English; 1 added 6 Dec: no fire pump anywhere) | ElevenLabs library voice (STK-03) |
| Supervisor voice note | 1 (English, added 6 Dec: CH-2's roof pad still empty) | ElevenLabs library voice (SUP-02) |
| Vendor emails | 6 (2 added 6 Dec: generator commissioning visit, UPS-A1 cable glands) | .eml |
| Vendor invoices | 4 (added 6 Dec): FTL-INV-0391 (TX, clean), KES-INV-0778 (bills BATT-B, never seen), AFX-INV-2611 (bills CRAH-201..204 twice: DT-0431 and the duplicate DT-0438; bills CRAH-303, wrong model), PKI-INV-0412 (bills CHWP-4, never came) | PDF (reportlab) |

The 6 Dec additions back the planted problems and decoys; none adds a new one. The answer key is unchanged.

## Scoring

- Found: planted problems detected with correct receipts (target 10/10)
- False flags: decoys flagged (target 0/3)
- Invented: any item, serial, model or source not in the evidence (must be 0)
- Plus cost and seconds per run

## Notes from generating the pack (5 Dec)

- The walk skips battery room A ("door's locked"), so B-201 stays silent since 28 Nov (P9). In B-301 the super says nothing has arrived, which contradicts the Kavach email (P5).
- PO-110 is placed with a distributor (Sahyadri Electrical Supply) because it covers both Voltaris and Kavach goods.
- Submittal SUB-121-03 explicitly **rejected** AX-120, so P3 has a written receipt, not just an absence.
- Whisper `small` transcribes the Hindi notes well but its built-in translation garbles them ("store bay C" → "2C"): transcribe in Hindi, let the LLM translate.

