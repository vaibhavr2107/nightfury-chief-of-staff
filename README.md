# NightFury Chief-of-Staff

A personal agent that lives on a Fly.io Sprite, built for Fly.io Hack-mas 2026.

**Live demo:** https://nightfury-chief-of-staff-canqd.sprites.app
**Code:** https://github.com/vaibhavr2107/nightfury-chief-of-staff
**Topics:** ai-agent, fly-io, sprites, pinecone, hackathon, personal-agent, python, rag, llm

It answers questions from my own notes — hackathon deadlines and approval
status, weekly priorities, plant care, health plan — with citations, refuses
to invent facts that are not in the notes, and proposes actions while asking
for human approval before anything external happens.

## Why a Sprite + connector
Long-term memory lives in Pinecone, reached through a Sprites connector, so
the Pinecone API key never enters the Sprite or this repo. Memory survives
Sprite resets; locally the same agent falls back to TF-IDF over `data/notes.md`
so it runs with zero keys and zero dependencies (Python stdlib only).

## Run locally
```bash
python3 app.py            # http://localhost:8080
python3 -m pytest tests/  # or run the asserts directly
```

## Deploy on a Sprite
1. Create a Sprite in the Fly.io dashboard / Sprites CLI and open its shell.
2. Clone this repo, run `python3 app.py` as a service on port 8080
   (`sprite-env services create` with the HTTP port), get the public URL.
3. Add the Pinecone connector (`sprite-env connectors find pinecone`) and
   grant it to this Sprite. The agent defaults to that connector's gateway
   and the `nightfury-memory` document index (integrated embedding on
   `chunk_text`, multilingual-e5-large); override with
   `PINECONE_CONNECTOR_BASE` / `PINECONE_INDEX` if needed. On startup it
   idempotently seeds `data/notes.md` into Pinecone and answers from
   Pinecone first (`source: "pinecone"`), falling back to local TF-IDF.
   No API key is stored on the machine.

## Demo questions
- "What needs me this week?"
- "Which hackathons am I pending approval on?"
- "When is the Fly.io submission due?"
- "What is my passport number?" (refuses — not in the notes)

Personal data only, sanitised seed notes, nothing from my employer.
