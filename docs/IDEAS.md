# Idea bank

Everything we brainstormed, kept or not, so nothing is lost. ✅ = in the build, ⏸ = parked.

## The brainstorm (Track 2, "go crazy")

| # | Idea | What it solves | Status |
|---|---|---|---|
| 1 | **Two sites**: an as-planned model (drawings, POs, schedule) and an as-seen model (photos, tickets, voice); the agent's job is the difference. Planned items as faint outlines, confirmed solid, mismatches red, unconfirmed faint. | Right thing, right place; joining site with systems | ✅ |
| 2 | **Missions**: the agent tracks its own uncertainty and, when one photo would settle an expensive question and someone is nearby, asks for exactly that photo with the stake shown ("You're near Bay C. One photo of rack 4 confirms whether the L4 chiller can go up tomorrow"). | People won't take random photos; capture driven by value of the answer | ✅ |
| 3 | **Tomorrow's failures, tonight**: each evening, run tomorrow's schedule against what's really on site; list what will stall, with ranges, before the morning stand-up. | What should happen next; honest forecasting | ✅ |
| 4 | **Receipts**: answers arrive as a card with evidence stapled on (photo crop with box, highlighted PO line, highlighted drawing row, audio clip at the second). | Trust, made visible | ✅ |
| 5 | **Blind-spot map**: heat map of what the agent can't see (rooms with no photo in N days, deliveries without tickets, decisions with no follow-up). "Here's where I'd be guessing, so I won't." | Flag, don't guess | ✅ |
| 6 | **Conflict board**: when sources disagree (PO 12, ticket 12, photo 10, voice note "only 10 came"), lay out the conflict, weigh evidence, settle or escalate. | Linking records across systems | ✅ |
| 7 | **Detective mode**: reconstruct how something went wrong ("the ticket said L3 while the PO said L4; nobody compared them on 12 Nov"). | Root cause with evidence | ⏸ (could appear as a playbook in the demo) |
| 8 | **Time travel**: a slider scrubbing the site through time; Room 401 on 12 Nov and what was said there. | Memory over days | ⏸ (event store makes it cheap later) |
| 9 | **Talking rooms**: QR sticker on each room door; scan it and the room says what should be in it, what's missing, what's next. | Zero extra work | ✅ |
| 10 | **Skill tree**: each new job solved adds a playbook node; the agent's abilities visibly grow during the demo. | "Handles jobs it was never built for", honestly | ✅ |
| 11 | **Cost of delay**: rank findings by what each day unfixed costs on the critical path. | Customer value | ⏸ (maybe as ranking) |
| 12 | **No app: Amber on WhatsApp/radio**: send a photo or voice note (Hindi/English) to a number, get answers back. | Zero install | ⏸ (deck mention) |
| ★ | **Blueprint explorer** (Arya): zoomable architectural blueprint of the whole building, floor by floor; flags everything wrong and everything missing; click anything for receipts. | The whole site at a glance | ✅ |

## Earlier ideas from the track discussion

- **Read the labels, don't recognise the object**: nameplates, asset tags, room signs and packing slips are text; read them and match against PO, drawing schedule and submittal instead of guessing from appearance. (Folded into the build: this is how photos are read.)
- **The site's sensors are the WhatsApp group**: crews already post photos and voice notes; turn that stream into records. Very India-specific; Kaya's customers are mostly US data centers. (Parked; see 12.)
- **One continuous walk video** (phone in a chest pocket) that updates the whole site model at once: installs, storage, what was said. More impressive, harder to make accurate than separate photos. (Open: decide core input.)
- **Track 1.3 "unbreakable agent"**: LLM proposes, a strict layer commits with idempotency keys; chaos-test demo (kill and restart, 0 duplicate actions). (Not our track, but the approval queue + idempotent actions carry into our build.)
- **Track 3 "exclusion hunter"**: find what a bid doesn't say compared with the spec scope. (Not pursued.)

## Day-in-the-life usage (why nobody has to type)

| Moment | What the person already does | What they do with our app | Time |
|---|---|---|---|
| Delivery at the gate | Checks the truck, signs the ticket | 1 photo of the ticket, 1 of the unloaded items, 1 of the item on its rack with the bay sign | ~15 s |
| Delivery short | Same moment | Nothing extra; told "2 missing, don't sign clean" before signing | 0 s |
| Before an install | Pre-install photo (many sites require it) | 1 nameplate photo, only when the app asks (it knows today's installs from the schedule) | ~5 s |
| Site walk | PM + superintendent walk and decide out loud | Press "Start walk", pocket the phone | 0 s |
| Next actions | — | Tap Approve / Reject on drafted actions (hold install, shortage note, RFI, log update) | seconds |
