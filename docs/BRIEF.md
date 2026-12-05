# The challenge brief (from the Devpost page, as of 5 Dec 2026)

**The Dawn of Superintelligence | Kaya AI Grand Challenge**, India Hackathon Edition 2, on Devpost.

- **Round 1 deadline: Sun 6 Dec 2026, 23:45 IST.**
- Prize: $3,000 total. $1,500 to the winning team in the **Students** division and $1,500 in the **Professionals** division, plus The Chainsmokers live in Mumbai on 18 Dec 2026.
- Team of **2 to 4**, above the age of majority, specific countries only. 674 participants when we looked.
- Top 10 teams go to **Round 2**: they take their agents further, "closer to how Amber works", and demo live at the finale in Mumbai.
- We enter the **Professionals** division (division depends on who is on the team, not the challenge).
- Judges: Kaya AI team, hackathon@usekaya.ai. Mentors hold office hours during Round 1.

## Who Kaya is

Kaya AI is an AI supply chain platform for construction (named a top AI-driven AEC solution for 2026 by BuiltWorlds). Its core product is **Amber**, a procurement agent used by general contractors and data center owners across supply chain, procurement and last-mile delivery. Amber coordinates work and hands each job to the agent best suited for it. **We build one of those agents**: not a standalone app, not a feature, but a product with a clear job, a clear user and an output someone on a job site would act on tomorrow.

Why it matters: procurement teams compare dozens of bids by hand, chase suppliers for dates and check hundreds of product documents against the spec. One missed bid exclusion or one late switchboard can cost weeks and millions, especially on data center builds.

## Background: how buying works on a big project

1. **Spec**: engineers define exactly what each piece of equipment must be.
2. **Bids**: 3-5 vendors quote, each in its own format, each quietly excluding things (shipping, startup, validity).
3. **Bid leveling**: line the bids up on the same scope to compare fairly (done by hand in Excel today).
4. **Award and PO**: the winner gets a purchase order (lines, quantities, prices, dates).
5. **Submittal**: vendor sends product data/drawings for approval; someone checks them line by line against the spec.
6. **Lead time**: manufacturing; switchgear, generators, transformers can take 40-80+ weeks.
7. **Delivery**: signed for at the gate, stored, moved to where it's installed.
8. **Install**: the crew puts it where the drawings say.

People: procurement manager (buys), project engineer (chases paperwork), superintendent (runs the physical site), PM (owns the schedule).

## The three tracks

They fit together as what Amber needs to become superintelligence for construction: **breadth** (Track 1), **awareness** (Track 2), **depth** (Track 3). A team picks **one challenge**.

### Track 01: Amber General Intelligence (AGI): breadth

Build "Amber Computer", a general-purpose agent for construction ("Devin for construction"). Give it a job in plain English; it plans, pulls context from any source, uses tools, and carries the work through over many steps and days. The same agent should take jobs it was never built for. You can build your own vertical agents, use mocks, or model them on Track 3.

Directions: handling the unexpected job; finding the right context in messy sources and noticing what's missing; planning work over weeks and adapting; working with specialists (and catching when they're wrong or disagree); staying with the job across days, failures and restarts; knowing when to ask a person.

Extra rules: asks a human before anything irreversible; logs every action and every specialist call; keeps its own record of where each job stands so it can resume after a restart.

- **1.1 Amber Computer: any job, end to end.** Input: a plain-English job (e.g. "Chase every submittal more than a week late, update the log as vendors reply, and tell me which ones put the schedule at risk") plus access to mailbox, files, schedule, tools. Output: the job done (emails sent with approval where needed, records updated), a short report, a log of every step. Good: hand it a new kind of job without rebuilding it.
- **1.2 The conductor.** Input: a big goal (e.g. "Get the 480 V switchgear package for Project Alpha ordered by 2027-03-15 within budget X") plus specialist agents described by input/output. Output: the plan, which specialist did each step, how outputs were checked and combined, the final result. Good: right work to the right specialist; disagreements caught, not passed on; traceable.
- **1.3 Work that takes days, not minutes.** Input: a multi-step job plus a stream of simulated events over days (late replies, slipping dates, missing documents, failing tools, the agent stopped and restarted). Output: the updated plan and actions at each point, plus saved state. Good: recovers on its own where it can, never does the same thing twice (two emails, two orders), resumes correctly after restart, leaves a followable trail.

### Track 02: Contextual Intelligence: awareness (OUR TRACK)

Amber knows every PO, delivery, schedule and submittal, but can't see the job site. People on site see everything but rarely have time to look things up across half a dozen systems before making a call.

Kaya's example situations: a crew installs a chiller in a 3rd-floor plant room; right model, but meant for the 4th floor, noticed only once bolted in. A delivery is signed for at the gate and only later found two items short against the order. A warehouse lead can't find where material is stored.

**There is no fixed problem statement.** Find how a site really runs, find where people make calls without the context they need, and decide what to solve. "The best entries will probably be ideas we haven't thought of."

Directions:
- **Is this the right thing, in the right place?** Match what's in front of you with what was ordered, specified and drawn for that spot.
- **What was decided?** Decisions made out loud on walks, calls and meetings that never reach the system.
- **Where is it, and what is around it?** Materials, deliveries, crews, equipment, and what's planned for a spot.
- **What should happen next?** Turn what the site shows into an action someone can take right away.

Successor to Edition 1's Physical AI track: this time hardware plus software, joining what the site shows with what the systems know. A phone camera is enough; glasses or devices welcome, not required. Use a sample project you build yourselves (orders, delivery records, schedule, drawings or site plan, photos, recordings) or public datasets.

Extra rules: **no tracking or recording of real people** (synthetic voices, device IDs, driver IDs; don't collect or infer real individuals' location or identity); **show where every answer came from** (order line, drawing, record, moment in a recording); **when it can't match something, it flags it rather than guessing**.

Closing question: "What would Amber know if it could see the site the way the people on it do?"

### Track 03: Vertical Agents: depth

A suite of specialist agents procurement teams would pay for, each world-class, outputs feeding each other. Suggested specialists: bid leveling; schedule and delivery risk; spec and submittal compliance; product discovery (true equivalents); lead time prediction (honest ranges); vendor/subcontractor discovery (real companies with sources); vendor pre-qualification (pass/flag/fail scorecard); private deployment (open-weight models, fully offline, one-command deploy).

Each specialist must: be callable by another agent (MCP or API) and work standalone; take structured input and return structured output; cite sources; give confidence and hand off when unsure; never make things up; contain no built-in answers; be easy to run with README, models, cost and time per run; share data formats across the suite.

## What every entry must do (all tracks, judged in both rounds)

- Return **structured output** (e.g. JSON), not only free text.
- Be **callable by another agent: run as an MCP server** so Amber can connect directly.
- **Show sources for every answer**: document, page, row, photo, recording or website.
- **Confidence score** with each answer; hand off to a human when unsure instead of guessing.
- **Never make things up.** Invented vendors, products, model numbers or sources are heavily penalized.
- **Easy to run**: README and simple setup.
- **Name the models used**, with rough **cost and response time per run**.

## "Go deeper than an API call"

What wins is how well you drive the models: long-running plans and memory (resume after restart); real tool interfaces with every step logged; multimodal understanding (speech, photos, video from site into structured records); document understanding beyond OCR (specs, drawings, bids, schedules, data sheets); forecasting with honest ranges; linking the same item across systems that were never designed to talk. Tip: recent papers and open-source models; a technique nobody else thought to apply.

## Data

Public sources and sample data you make yourselves; cite where everything came from; no confidential client data; explain how any dataset was built.

## What to submit (end of Round 1)

1. Track and challenge (for Track 2, the problem the team chose), and division.
2. Code repository link with a README: setup and how to run the agent.
3. Demo video, **up to 5 minutes**, solving a realistic example start to finish.
4. Pitch deck, **8 to 10 slides**.
5. Names and affiliations (college or company) of all team members.

## Judging criteria

- **Accuracy**: does it get the job right on realistic examples?
- **Customer value**: would a procurement manager or superintendent use it tomorrow, as a product?
- **Trustworthiness**: sources cited, sensible confidence scores, nothing made up.
- **Build quality**: easy to run, cost and speed per run, code quality.
