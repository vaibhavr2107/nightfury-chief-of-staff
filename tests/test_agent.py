import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import agent
from agent import answer

def test_pending_approval():
    r = answer("Which hackathons am I pending approval on?")
    assert r["citations"] and "pending" in r["answer"].lower()

def test_refuses_to_invent():
    r = answer("What is my passport number?")
    assert "not in my notes" in r["answer"]

def test_fly_deadline():
    r = answer("When is the Fly.io submission due?")
    assert "2 January 2027" in r["answer"]

def test_pinecone_hits_preferred(monkeypatch=None):
    orig = agent._gateway
    agent._gateway = lambda path, body: {"matches": [
        {"_id": "note-x", "_score": 0.91, "fields": {
            "chunk_text": "Hack-Nation: pending host approval.",
            "section": "Hackathons"}}]}
    try:
        r = answer("Which hackathons am I pending approval on?")
        assert r["source"] == "pinecone"
        assert "pending host approval" in r["answer"]
    finally:
        agent._gateway = orig

def test_pinecone_noise_refused():
    orig = agent._gateway
    agent._gateway = lambda path, body: {"matches": [
        {"_id": "note-y", "_score": 0.88, "fields": {
            "chunk_text": "Speed Demon II: team NightFury Racing, race number 9789.",
            "section": "Hackathons"}}]}
    try:
        r = answer("What is my passport number?")
        assert "not in my notes" in r["answer"]
    finally:
        agent._gateway = orig

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
