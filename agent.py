"""NightFury Chief-of-Staff: personal agent with cited retrieval.

Python 3.11+ stdlib only. On a Fly.io Sprite, long-term memory is Pinecone
reached through a Sprites connector gateway: the Pinecone API key is held by
Fly.io off the Sprite, this process only knows a gateway URL. The index
`nightfury-memory` is a Pinecone document index whose `chunk_text` field has
integrated embedding (multilingual-e5-large), so we upsert and search plain
text via the Documents API. Locally (gateway unreachable) it falls back to
TF-IDF over the seed notes, so the demo never depends on a key.
"""
import hashlib, json, math, os, re, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
NOTES = ROOT / "data" / "notes.md"
STOP = set("the a an and or of to in on for is are am i my me what when which who how do does did".split())

DEFAULT_CONNECTOR_BASE = ("http://sprite.internal/v1/gateway/pinecone/"
                          "KoU7Dv9TmNtdcMkrkZrvRA")
PINECONE_INDEX = os.environ.get("PINECONE_INDEX", "nightfury-memory")
PINECONE_NAMESPACE = os.environ.get("PINECONE_NAMESPACE", "__default__")

def connector_base():
    return os.environ.get("PINECONE_CONNECTOR_BASE", DEFAULT_CONNECTOR_BASE).rstrip("/")

def chunks():
    text = NOTES.read_text()
    out, section = [], "Notes"
    for block in re.split(r"\n(?=## )", text):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines: continue
        if lines[0].startswith("## "): section = lines[0][3:]
        for line in lines[1:] if lines[0].startswith("#") else lines:
            if line.startswith("- "):
                out.append({"section": section, "text": line[2:]})
    return out

def tokens(s): return [t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP]

class LocalIndex:
    def __init__(self, docs):
        self.docs = docs
        self.tf = [Counter(tokens(d["section"] + " " + d["text"])) for d in docs]
        df = Counter()
        for c in self.tf: df.update(c.keys())
        n = max(len(docs), 1)
        self.idf = {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}
    def search(self, query, k=3):
        q = Counter(tokens(query)); scored = []
        for i, c in enumerate(self.tf):
            overlap = sum(1 for t in q if c.get(t, 0) > 0)
            score = sum(q[t] * c.get(t, 0) * self.idf.get(t, 1) ** 2 for t in q)
            if score > 0 and overlap >= min(2, len(q)): scored.append((score, self.docs[i]))
        return [d for _, d in sorted(scored, key=lambda x: -x[0])[:k]]

def _gateway(path, body):
    req = urllib.request.Request(
        f"{connector_base()}/indexes/{PINECONE_INDEX}"
        f"/namespaces/{PINECONE_NAMESPACE}/documents/{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "X-Pinecone-Api-Version": "2026-10"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r)

def seed_pinecone():
    """Idempotently upsert the sanitised seed notes into Pinecone.

    Document IDs are a hash of section+text, so re-seeding on every start
    replaces the same documents instead of duplicating them. Returns the
    upserted count, or 0 when the gateway is unreachable (local dev).
    """
    docs = [{"_id": "note-" + hashlib.sha1(
                 (d["section"] + "\n" + d["text"]).encode()).hexdigest()[:16],
             "chunk_text": d["text"], "section": d["section"],
             "title": d["section"]} for d in chunks()]
    try:
        return _gateway("upsert", {"documents": docs}).get("upserted_count", len(docs))
    except Exception:
        return 0

def pinecone_search(query, k=3):
    """Semantic search over Pinecone memory via the Sprites connector.

    Returns [] when the gateway is unreachable or no hit is genuinely about
    the query, so callers fall back to the local index / refusal. The
    lexical-overlap gate keeps nearest-neighbour noise (e.g. a passport
    question against hackathon notes) from being presented as an answer.
    """
    try:
        result = _gateway("search", {
            "top_k": max(k, 6),
            "score_by": [{"type": "embed", "fields": ["chunk_text"],
                          "query": query}],
            "include_fields": ["chunk_text", "section", "title"]})
    except Exception:
        return []
    q = set(tokens(query)); hits = []
    for m in result.get("matches", []):
        fields = m.get("fields") or m
        text = fields.get("chunk_text") or fields.get("text") or ""
        if not text: continue
        overlap = len(q & set(tokens(text)))
        score = m.get("_score", m.get("score"))
        if overlap < min(2, len(q)): continue
        if score is not None and score < 0.70: continue
        hits.append({"section": fields.get("section") or fields.get("title", "Pinecone"),
                     "text": text, "score": score})
    return hits[:k]

INDEX = LocalIndex(chunks())

def answer(query):
    hits = pinecone_search(query)
    source = "pinecone"
    if not hits:
        hits, source = INDEX.search(query), "local notes"
    if not hits:
        return {"answer": "That is not in my notes, so I will not invent it. "
                          "Add it to data/notes.md and I will cite it next time.",
                "citations": [], "source": source, "needs_approval": False}
    lines = [f"- {h['text']}" for h in hits]
    return {"answer": "From your notes:\n" + "\n".join(lines) +
            "\n\nProposed next action: I can draft the follow-up, but I will "
            "ask for your approval before sending or submitting anything.",
            "citations": [{"section": h["section"], "text": h["text"]} for h in hits],
            "source": source, "needs_approval": True}

if __name__ == "__main__":
    print(f"seeded {seed_pinecone()} documents into {PINECONE_INDEX}")
