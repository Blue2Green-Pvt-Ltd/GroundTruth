# GroundTruth: "Amber, ask the site anything"

Kaya AI Grand Challenge, Edition 2 · Track 02 (Contextual Intelligence) · Professionals division.

> Work in progress. The sample evidence pack is done; the agent, MCP server and apps are next.
> Setup, models, cost and response time per run will be filled in here before submission.

## The sample site (fictional)

`evidence/kestrel-dc1/` is a complete evidence pack for **Kestrel DC-1**, a fictional 4-level data center.
Every company, product, model, serial and person in it is invented and labelled that way, and every voice is synthetic.

| Folder | What |
|---|---|
| `drawings/` | 12 sheets (level plans + equipment schedules), SVG and PDF |
| `pos/` | 7 purchase orders (PDF) |
| `tickets/` | 12 delivery tickets (scanned JPG) |
| `photos/` | 20 site photos (EXIF date and device ID) |
| `audio/` | site walk recording (2.9 min) and 3 storekeeper voice notes (Hindi and English) |
| `emails/` | 4 vendor emails (.eml) |
| `schedule.csv`, `submittals.csv` | schedule and submittal log |

The pack is generated from a written answer key (`docs/WORLD.md`, machine form `tools/gen/spec.py`) with 10 planted problems and 3 decoys, so the agent's accuracy can be scored automatically. The agent never reads the answer key.

### Regenerating it

```
python tools/gen/gen_docs.py            # drawings, POs, tickets, CSVs, emails (free)
python tools/gen/gen_photos.py          # Blender 5.3 renders (free, ~12 min on a laptop GPU)
python tools/gen/gen_audio.py --assemble # rebuilds audio from saved takes in assets/voice_takes (free)
python tools/gen/gen_answer_key.py      # writes answer_key/answer_key.json and checks the pack
```

`gen_audio.py` without `--assemble` calls ElevenLabs for any missing take (charged); existing takes are never regenerated.
