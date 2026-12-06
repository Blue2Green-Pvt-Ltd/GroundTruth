# Storyboards (locked 6 Dec)

Every screen exists to serve one of these moments. If a feature doesn't serve one, it is not on a main screen.
People are named by role only. The site is the fictional Kestrel DC-1; "today" is Mon 7 Dec 2026.

| | Who | Where, when | Job | Screen |
|---|---|---|---|---|
| A | Storekeeper (STK-03) | Gate, 11:25, a truck arrives | Check the load against the ticket and PO **before signing** | Phone → *Delivery arrived* |
| B | Site engineer | Walking level 3 | Know what should be in this room, what's wrong, what's next | Phone → *Scan a room* (QR on the door) |
| C | Project manager | Office, 18:00 | See what will stall tomorrow and decide what to do tonight | Dashboard → *Today* |
| D | Anyone (PM, engineer) | Anywhere | Ask any question; get an answer with receipts | Search bar on every screen, phone *Ask* |
| E | Amber (Kaya's procurement agent) | Before releasing a payment | Is this PO really delivered, right model, right place? What to hold | MCP `payment_check`, dashboard *Payments* |

## A. The gate (new)

1. AeroFlux's second CRAH lot arrives early (it was due 15 Dec). Ticket DT-0462 lists CRAH-302 and CRAH-304.
2. Storekeeper taps **Delivery arrived**, photographs the ticket, then the load.
3. GroundTruth reads both and compares with PO-121 and the submittal log: CRAH-302 is an AX-150, fine. **CRAH-304's crate says AX-120, which SUB-121-03 rejected.**
4. Result screen: **"Sign for 1 of 2. Refuse CRAH-304: wrong model."** with the crate photo boxed and the submittal row.
5. A note to AeroFlux is drafted; the PM approves it from the dashboard or phone.

## B. The walk

1. Engineer scans the QR on P-301's door.
2. The room answers (on screen and out loud): CH-1 here; **CH-2 is here but belongs on the roof (P-401)**; CHWP-1, CHWP-2 still in store; tomorrow's commissioning will stall.
3. If the room is a blind spot, the one photo that would settle it is asked for right there.

## C. Tonight

1. PM opens the dashboard. Home is **Today**: "3 of tomorrow's 5 tasks will stall" first, then "waiting for you" (approvals), then open problems, then what we can't confirm.
2. Each card is one sentence, its evidence, and one action (show where, draft RFI, approve, send a mission).
3. **Blueprint** is where "show me where" lands: one floor, the item highlighted.

## D. Ask anything

1. "Can we commission the L3 chilled water loop tomorrow?" typed in the top bar.
2. Answer with receipts (ticket box, crate photo, Hindi voice note at the second), confidence, needs-a-person.
3. A new kind of job solved in several steps becomes a playbook a person approves.

## E. Amber pays the vendor

1. Amber asks over MCP: `payment_check(po="PO-118")`.
2. GroundTruth, computed from the PO lines (PO-118 is 3 chillers × ₹1.68 crore + 4 pumps × ₹11.5 lakh = ₹5.5 crore): the value **verified on site**, and the value to **hold**, with reasons.
   Hold rules: never delivered, wrong model, delivery claimed but unconfirmed, or a duplicate ticket (don't pay twice). A unit in the wrong room is a site problem, not a payment one: flagged, not held.
3. Dashboard *Payments* shows the same for every PO, so the PM sees what Amber will be told.
