# Digital Twin Voice Bot

Voice bot that answers questions about you, grounded in your resume/bio text,
with citations shown in a side panel. Built on LiveKit Agents.

Simplified scope (see project notes): no vector DB — your resume/bio is small
enough to paste directly into the system prompt, no chunking/embedding needed.

## 1. Add your real content

Replace `data/bio.md` with your actual resume/projects/background. You can
add more `.md` files to `data/` too (e.g. `data/projects.md`) — the agent
loads every `.md` file in that folder automatically.

## 2. Get your keys (all have free tiers, no card needed for dev)

| Service | What it's for | Get it at |
|---|---|---|
| LiveKit Cloud | room/call infrastructure | cloud.livekit.io — free "Build" tier |
| Deepgram | speech-to-text | deepgram.com — free trial credits |
| Cartesia | text-to-speech | cartesia.ai — free trial credits |
| One LLM: OpenAI / Anthropic / Google | the "brain" | platform.openai.com / platform.claude.com / ai.google.dev (Gemini has a real free tier) |

Copy each `.env.example` to `.env` in `agent/`, `server/`, and `frontend/`,
and fill in the values.

If you pick Anthropic or Google instead of OpenAI, change this one line in
`agent/main.py`:
```python
llm=openai.LLM(model="gpt-4o-mini"),
```
to
```python
llm=anthropic.LLM(model="claude-sonnet-4-5"),
# or
llm=google.LLM(model="gemini-2.0-flash"),
```

## 3. Install dependencies

```bash
# Agent
cd agent && pip install -r requirements.txt

# Token server
cd ../server && pip install -r requirements.txt

# Frontend
cd ../frontend && npm install
```

## 4. Run everything (3 terminals)

```bash
# Terminal 1 — the voice agent worker
cd agent && python main.py dev

# Terminal 2 — the token server
cd server && uvicorn token_server:app --reload --port 8000

# Terminal 3 — the frontend
cd frontend && npm run dev
```

Open the frontend URL (Vite will print something like `http://localhost:5173`),
click "Start Conversation", allow mic access, and talk.

## 5. Speed optimization: memoized answers (optional, do this once you know
your real content)

Open `agent/prompts.py` and fill in `COMMON_QUESTIONS` with 3-5 canned
answers to your most likely demo questions (e.g. "tell me about your
experience"). This skips the LLM call entirely for those, cutting response
latency for your best demo moments. Leave any you don't fill in as `None` —
those fall through to the normal LLM path.

## 6. Deploy (once it works locally)

- **Agent**: deploy the `agent/` folder to Render or Fly.io as a background
  worker (it doesn't need a public URL — it connects out to LiveKit Cloud).
- **Token server**: deploy `server/` the same way, but it DOES need to be
  publicly reachable (the frontend calls it). Update
  `frontend/.env` → `VITE_TOKEN_SERVER_URL` to point at it, and lock down
  CORS in `token_server.py` to your real frontend domain before shipping.
- **Frontend**: `npm run build` in `frontend/`, deploy the `dist/` folder to
  Vercel/Netlify.

## Project structure

```
digital-twin-bot/
├── agent/            # LiveKit voice agent (Python) — STT/LLM/TTS pipeline
│   ├── main.py
│   ├── prompts.py    # system prompt + memoized answer cache
│   └── requirements.txt
├── data/              # your resume/bio/projects as .md files
├── server/            # token server — issues LiveKit access tokens
│   └── token_server.py
└── frontend/          # React call UI + citation panel
    └── src/
```
