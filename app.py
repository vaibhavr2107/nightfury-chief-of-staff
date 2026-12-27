"""Tiny stdlib HTTP service: chat UI + /ask JSON. Port from $PORT (8080)."""
import json, os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from agent import answer, seed_pinecone

PAGE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content='width=device-width,initial-scale=1'>
<title>NightFury Chief-of-Staff</title>
<style>body{font-family:system-ui;max-width:720px;margin:40px auto;padding:0 16px;background:#0b1020;color:#e8ecf8}
h1{font-size:28px}.sub{color:#9fb0d8}input{width:75%;padding:12px;border-radius:10px;border:1px solid #334;background:#141b33;color:#fff}
button{padding:12px 18px;border-radius:10px;border:0;background:#5b8cff;color:#fff;font-weight:600}
pre{white-space:pre-wrap;background:#141b33;padding:16px;border-radius:12px;line-height:1.5}
.chip{display:inline-block;margin:4px;padding:6px 10px;border:1px solid #334;border-radius:999px;cursor:pointer;color:#cfe0ff}</style></head>
<body><h1>NightFury Chief-of-Staff</h1>
<p class=sub>Personal agent on a Fly.io Sprite. Pinecone connector memory, cited answers, approval before action.</p>
<div><span class=chip onclick="q('What needs me this week?')">What needs me this week?</span>
<span class=chip onclick="q('Which hackathons am I pending approval on?')">Pending approvals?</span>
<span class=chip onclick="q('When is the Fly.io submission due?')">Fly.io deadline?</span></div><br>
<input id=i placeholder='Ask your notes...'><button onclick="q(document.getElementById('i').value)">Ask</button>
<pre id=o>Ask me something. I cite my notes and refuse to invent dates.</pre>
<script>async function q(t){if(!t)return;document.getElementById('o').textContent='Thinking...';
const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query:t})});
const d=await r.json();document.getElementById('o').textContent=d.answer+'\\n\\nSource: '+d.source+
(d.citations.length?'\\nCitations: '+d.citations.map(c=>'['+c.section+']').join(' '):'');}</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE.encode() if self.path == "/" else b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "text/html" if self.path == "/" else "application/json")
        self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        try: query = json.loads(self.rfile.read(n) or b"{}").get("query", "")
        except Exception: query = ""
        body = json.dumps(answer(query)).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    # Idempotent Pinecone seed via the Sprites connector (no-op locally).
    threading.Thread(target=seed_pinecone, daemon=True).start()
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
