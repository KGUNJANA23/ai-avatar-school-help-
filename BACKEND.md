# Aether — Backend Implementation Guide

> A step-by-step recipe to turn the **Aether frontend prototype** into a production-grade telephony-native voice AI backend.
>
> Stack: **FastAPI · MongoDB · Twilio · WebSockets · Whisper/Deepgram · Groq (Llama 3) · ElevenLabs · pgvector (optional)**.

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Project Skeleton](#2-project-skeleton)
3. [Environment & Secrets](#3-environment--secrets)
4. [MongoDB Schemas](#4-mongodb-schemas)
5. [Phase 1 — Auth & Personas](#5-phase-1--auth--personas)
6. [Phase 2 — Telephony Gateway (Twilio)](#6-phase-2--telephony-gateway-twilio)
7. [Phase 3 — Real-Time Voice Pipeline (WebSocket)](#7-phase-3--real-time-voice-pipeline-websocket)
8. [Phase 4 — Speech-to-Text (Whisper / Deepgram)](#8-phase-4--speech-to-text-whisper--deepgram)
9. [Phase 5 — LLM Reasoning (Groq + Llama 3)](#9-phase-5--llm-reasoning-groq--llama-3)
10. [Phase 6 — Text-to-Speech (ElevenLabs / Azure)](#10-phase-6--text-to-speech-elevenlabs--azure)
11. [Phase 7 — RAG / Knowledge Sources](#11-phase-7--rag--knowledge-sources)
12. [Phase 8 — Analytics & Sentiment](#12-phase-8--analytics--sentiment)
13. [Phase 9 — WebRTC Browser Bridge (in-app demo)](#13-phase-9--webrtc-browser-bridge)
14. [Phase 10 — Observability, Logging, Rate Limits](#14-phase-10--observability-logging-rate-limits)
15. [Phase 11 — Deployment](#15-phase-11--deployment)
16. [API Reference](#16-api-reference)

---

## 1. Architecture Overview

```
┌──────────┐     PSTN/SIP    ┌─────────────┐   WSS    ┌──────────────────┐
│ Caller   ├────────────────▶│   Twilio    ├─────────▶│ FastAPI Gateway  │
└──────────┘                 │  Media Stream│         │  /ws/voice       │
                             └─────────────┘         └──────┬───────────┘
                                                            │
                  ┌─────────────────────────────────────────┼──────────────────────┐
                  │                                         │                      │
            ┌─────▼─────┐    text     ┌─────────────┐  text │ stream     ┌────────▼────────┐
            │  STT      │────────────▶│  LLM Orch.  ├──────▶│ TTS        │  audio frames   │
            │ Whisper / │             │  Groq+Llama │       │ ElevenLabs │  → back to call │
            │ Deepgram  │             │  + RAG      │       │            │                 │
            └───────────┘             └──────┬──────┘       └────────────┘                 │
                                             │                                             │
                                       ┌─────▼──────┐                                      │
                                       │  MongoDB   │ sessions · transcripts · personas    │
                                       └────────────┘                                      │
                                                                                           │
                                       ┌────────────┐    audio + lipsync amp               │
                Browser ──── WebRTC ───▶│ FastAPI WS │◀─────────────────────────────────────┘
                (Avatar3D)             └────────────┘
```

Two distinct entry points share the same orchestrator:

1. **Telephony path** — Twilio inbound call → Media Streams → FastAPI WebSocket.
2. **Browser path** — User clicks "Try Demo" → WebRTC `getUserMedia` → FastAPI WebSocket.

The orchestrator is provider-agnostic. STT/LLM/TTS are pluggable.

---

## 2. Project Skeleton

```
backend/
├── server.py                       # FastAPI entrypoint, mounts /api router
├── requirements.txt
├── .env                            # never committed
├── core/
│   ├── config.py                   # pydantic-settings, reads env
│   ├── security.py                 # JWT, password hashing
│   ├── db.py                       # Motor (async Mongo) client
│   └── logger.py                   # structlog setup
├── models/
│   ├── user.py
│   ├── persona.py
│   ├── session.py
│   ├── transcript.py
│   └── analytics.py
├── routers/
│   ├── auth.py                     # /api/auth/{signup,login,me}
│   ├── personas.py                 # CRUD per-avatar personas
│   ├── sessions.py                 # session lifecycle
│   ├── analytics.py                # aggregations for dashboards
│   ├── telephony.py                # Twilio webhooks + DID provisioning
│   └── ws.py                       # /api/ws/voice — the real-time pipe
├── services/
│   ├── stt/
│   │   ├── base.py
│   │   ├── whisper.py              # OpenAI Whisper streaming
│   │   └── deepgram.py             # Deepgram WebSocket
│   ├── llm/
│   │   ├── base.py
│   │   ├── groq.py                 # Llama 3 via Groq
│   │   └── openai.py
│   ├── tts/
│   │   ├── base.py
│   │   ├── elevenlabs.py
│   │   └── azure.py
│   ├── rag/
│   │   ├── store.py                # pgvector or Chroma adapter
│   │   └── ingest.py               # PDF/DOCX/CSV → chunks → embeddings
│   ├── orchestrator.py             # ★ ties STT → LLM → TTS
│   └── twilio_bridge.py            # Twilio audio framing helpers
└── tests/
    ├── test_orchestrator.py
    └── test_personas.py
```

---

## 3. Environment & Secrets

`backend/.env`:

```bash
# —— database ——
MONGO_URL=mongodb://localhost:27017
DB_NAME=aether_dev

# —— auth ——
JWT_SECRET=change_me_32_chars_min
JWT_TTL_HOURS=24

# —— providers ——
GROQ_API_KEY=gsk_xxx
GROQ_MODEL=llama-3.1-70b-versatile

OPENAI_API_KEY=sk-xxx
ELEVENLABS_API_KEY=el_xxx
ELEVENLABS_DEFAULT_VOICE=21m00Tcm4TlvDq8ikWAM

DEEPGRAM_API_KEY=dg_xxx

# —— twilio ——
TWILIO_ACCOUNT_SID=ACxxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_FROM_NUMBER=+15550101
TWILIO_WEBHOOK_BASE=https://<your-public-host>

# —— optional pgvector for RAG ——
PGVECTOR_DSN=postgresql://aether:pass@localhost:5432/aether
```

Pydantic settings — `core/config.py`:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    mongo_url: str
    db_name: str = "aether_dev"
    jwt_secret: str
    jwt_ttl_hours: int = 24

    groq_api_key: str | None = None
    groq_model: str = "llama-3.1-70b-versatile"

    openai_api_key: str | None = None
    elevenlabs_api_key: str | None = None
    elevenlabs_default_voice: str = "21m00Tcm4TlvDq8ikWAM"
    deepgram_api_key: str | None = None

    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_from_number: str | None = None
    twilio_webhook_base: str | None = None

    pgvector_dsn: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
```

---

## 4. MongoDB Schemas

> Mongo collections use the schemas described below. UUIDs (not ObjectIds) are recommended for cross-system portability.

### `users`

```json
{
  "_id": "u_d83…",
  "email": "ada@university.edu",
  "name": "Ada Lovelace",
  "password_hash": "$argon2id$…",
  "role": "staff",
  "campus_id": "campus_baystate",
  "created_at": "2026-06-24T14:00:00Z"
}
```

### `personas`  (the Prompt Studio model)

```json
{
  "_id": "p_aria_2026",
  "campus_id": "campus_baystate",
  "key": "aria",
  "name": "Aria",
  "role": "Admissions Liaison",
  "language": "en-US",
  "voice_id": "eleven_aria_warm_v2",
  "model": "llama-3.1-70b-versatile",
  "temperature": 0.4,
  "max_tokens": 280,
  "tone": { "formality": 65, "warmth": 78, "brevity": 60, "playful": 35, "proactive": 70 },
  "system_prompt": "You are Aria…",
  "examples": [{ "user": "…", "assistant": "…" }],
  "guardrails": ["Never provide legal advice…"],
  "knowledge_ids": ["doc_admissions_2026", "doc_aid_2026"],
  "enable_handoff": true,
  "enable_summary": true,
  "enable_email": true,
  "updated_by": "u_d83…",
  "updated_at": "2026-06-24T14:00:00Z"
}
```

### `sessions`

```json
{
  "_id": "sx_2026_ARI_8821",
  "campus_id": "campus_baystate",
  "persona_key": "aria",
  "language": "en-US",
  "channel": "pstn",            // or "browser"
  "twilio_call_sid": "CAxxx",
  "caller": "+14152221111",
  "started_at": "…",
  "ended_at": "…",
  "duration_secs": 312,
  "outcome": "resolved",        // resolved | escalated | abandoned
  "sentiment_avg": 0.72,
  "intents": ["admissions.timeline","admissions.documents"]
}
```

### `transcripts`

```json
{
  "_id": "tr_…",
  "session_id": "sx_…",
  "ts": "2026-06-24T14:01:02.123Z",
  "who": "user",                // user | avatar
  "text": "What is the deadline for fall 2026?",
  "lang_detected": "en-US",
  "sentiment": 0.4,
  "intent": "admissions.timeline"
}
```

### `knowledge_documents`

```json
{ "_id": "doc_admissions_2026", "campus_id": "…", "name": "admissions_handbook_2026.pdf",
  "size_bytes": 1245000, "chunks": 184, "vector_store": "pgvector",
  "namespace": "aria", "status": "ready" }
```

### Indexes

```js
db.sessions.createIndex({ campus_id: 1, started_at: -1 })
db.transcripts.createIndex({ session_id: 1, ts: 1 })
db.personas.createIndex({ campus_id: 1, key: 1 }, { unique: true })
db.users.createIndex({ email: 1 }, { unique: true })
```

---

## 5. Phase 1 — Auth & Personas

### 5.1 Install

```bash
pip install fastapi[standard] uvicorn motor pydantic-settings python-jose[cryptography] passlib[argon2]
```

### 5.2 Auth router (`routers/auth.py`)

```python
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timedelta
from jose import jwt
from passlib.hash import argon2
from core.config import settings
from core.db import db
import uuid

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/signup")
async def signup(payload: SignupIn):
    if await db.users.find_one({"email": payload.email}):
        raise HTTPException(409, "Email already registered")
    user = {
        "_id": f"u_{uuid.uuid4().hex[:12]}",
        "email": payload.email,
        "name": payload.name,
        "password_hash": argon2.hash(payload.password),
        "role": "staff",
        "campus_id": payload.campus_id,
        "created_at": datetime.utcnow()
    }
    await db.users.insert_one(user)
    return _issue_token(user)

@router.post("/login")
async def login(payload: LoginIn):
    u = await db.users.find_one({"email": payload.email})
    if not u or not argon2.verify(payload.password, u["password_hash"]):
        raise HTTPException(401, "Bad credentials")
    return _issue_token(u)

def _issue_token(u):
    exp = datetime.utcnow() + timedelta(hours=settings.jwt_ttl_hours)
    token = jwt.encode({"sub": u["_id"], "exp": exp}, settings.jwt_secret, algorithm="HS256")
    return {"token": token, "user": {"id": u["_id"], "email": u["email"], "name": u["name"]}}
```

### 5.3 Personas router (`routers/personas.py`)

```python
@router.get("/personas/{key}")
async def get_persona(key: str, user=Depends(current_user)):
    p = await db.personas.find_one({"campus_id": user["campus_id"], "key": key})
    if not p: raise HTTPException(404)
    return p

@router.put("/personas/{key}")
async def upsert_persona(key: str, payload: PersonaIn, user=Depends(current_user)):
    payload_dict = payload.model_dump()
    payload_dict.update({"updated_by": user["_id"], "updated_at": datetime.utcnow()})
    await db.personas.update_one(
        {"campus_id": user["campus_id"], "key": key},
        {"$set": payload_dict, "$setOnInsert": {"_id": f"p_{key}_{uuid.uuid4().hex[:6]}"}},
        upsert=True,
    )
    return {"ok": True}
```

> **Frontend integration:** the `PromptStudio.jsx` page already persists to `localStorage`. Replace its `save()` with a `PUT /api/personas/{key}` call.

---

## 6. Phase 2 — Telephony Gateway (Twilio)

### 6.1 Provision a DID & SIP Trunk

1. Buy a number in the Twilio console (or via the API).
2. Configure the **Voice Webhook** to: `POST https://<your-host>/api/telephony/incoming`.
3. (Optional) Create a SIP trunk for outbound DIDs from a campus PBX.

### 6.2 Inbound webhook → TwiML start media stream

`routers/telephony.py`:

```python
from fastapi import APIRouter, Request, Response
from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
from core.config import settings

router = APIRouter(prefix="/telephony", tags=["telephony"])

@router.post("/incoming")
async def incoming(request: Request):
    form = await request.form()
    call_sid = form["CallSid"]
    caller = form.get("From")
    # Pre-create the session row so the WS handler can attach
    await db.sessions.insert_one({
        "_id": f"sx_{call_sid}",
        "twilio_call_sid": call_sid,
        "caller": caller,
        "channel": "pstn",
        "persona_key": "aria",           # routing rule could pick this
        "started_at": datetime.utcnow()
    })
    vr = VoiceResponse()
    vr.say("Connecting you to the campus assistant…", voice="Polly.Joanna")
    connect = Connect()
    connect.stream(url=f"wss://{settings.twilio_webhook_base.replace('https://','')}/api/ws/voice?call_sid={call_sid}")
    vr.append(connect)
    return Response(content=str(vr), media_type="application/xml")
```

### 6.3 Outbound dial

```python
@router.post("/dial")
async def dial(payload: DialIn):
    from twilio.rest import Client
    tw = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    call = tw.calls.create(
        to=payload.to,
        from_=settings.twilio_from_number,
        url=f"{settings.twilio_webhook_base}/api/telephony/incoming"
    )
    return {"call_sid": call.sid}
```

---

## 7. Phase 3 — Real-Time Voice Pipeline (WebSocket)

Twilio Media Streams sends and receives audio over a JSON WebSocket. Each inbound message contains a base64 μ-law payload.

`routers/ws.py`:

```python
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio, base64, json
from services.orchestrator import Orchestrator

router = APIRouter()

@router.websocket("/ws/voice")
async def ws_voice(ws: WebSocket, call_sid: str | None = None):
    await ws.accept()
    orchestrator = Orchestrator(session_id=f"sx_{call_sid}" if call_sid else None)
    await orchestrator.start()

    async def from_twilio():
        async for raw in ws.iter_text():
            msg = json.loads(raw)
            ev = msg.get("event")
            if ev == "media":
                payload = base64.b64decode(msg["media"]["payload"])  # μ-law 8 kHz, 20ms frames
                await orchestrator.feed_audio(payload)
            elif ev == "stop":
                break

    async def to_twilio():
        async for outbound_frame in orchestrator.audio_out():
            await ws.send_text(json.dumps({
                "event": "media",
                "streamSid": orchestrator.stream_sid,
                "media": {"payload": base64.b64encode(outbound_frame).decode()}
            }))

    try:
        await asyncio.gather(from_twilio(), to_twilio())
    except WebSocketDisconnect:
        pass
    finally:
        await orchestrator.stop()
```

The **Orchestrator** is the heart of the system. It runs three concurrent queues:

```python
class Orchestrator:
    def __init__(self, session_id):
        self.session_id = session_id
        self.audio_in_q: asyncio.Queue[bytes] = asyncio.Queue()
        self.audio_out_q: asyncio.Queue[bytes] = asyncio.Queue()
        self.text_q: asyncio.Queue[str] = asyncio.Queue()
        self.stt = WhisperStreamingSTT()
        self.llm = GroqLLM()
        self.tts = ElevenLabsTTS()

    async def start(self):
        self._tasks = [
            asyncio.create_task(self._stt_loop()),
            asyncio.create_task(self._llm_loop()),
            asyncio.create_task(self._tts_loop()),
        ]

    async def _stt_loop(self):
        async for partial in self.stt.transcribe(self.audio_in_q):
            if partial.is_final:
                await self.text_q.put(partial.text)
                await self._persist_transcript(who="user", text=partial.text)

    async def _llm_loop(self):
        while True:
            user_text = await self.text_q.get()
            persona = await load_persona(self.session_id)
            context = await load_recent_turns(self.session_id, n=10)
            rag_hits = await rag_search(persona["key"], user_text, k=4)
            messages = build_messages(persona, context, rag_hits, user_text)
            response_stream = self.llm.stream(messages, persona)
            await self.tts.speak(response_stream)
            await self._persist_transcript(who="avatar", text=await response_stream.collected_text)

    async def _tts_loop(self):
        async for frame in self.tts.audio_out():
            await self.audio_out_q.put(frame)

    async def feed_audio(self, mulaw_20ms): await self.audio_in_q.put(mulaw_20ms)
    def audio_out(self):                 return self.audio_out_q
```

### Critical audio formats

| Hop | Format |
|---|---|
| Twilio → server | μ-law 8 kHz, 20 ms frames, base64 |
| Server → STT | resample to 16 kHz PCM 16-bit |
| TTS → server | PCM 16 kHz 16-bit (varies by provider) |
| Server → Twilio | re-encode to μ-law 8 kHz, 20 ms |

Use `audioop` (stdlib) or `pyav` / `pydub` for conversions.

---

## 8. Phase 4 — Speech-to-Text (Whisper / Deepgram)

### Deepgram (recommended for streaming)

```python
# services/stt/deepgram.py
import websockets, json

class DeepgramSTT:
    URL = "wss://api.deepgram.com/v1/listen?model=nova-2&punctuate=true&interim_results=true&encoding=mulaw&sample_rate=8000&language=multi"
    def __init__(self, api_key): self.api_key = api_key

    async def transcribe(self, audio_q):
        headers = {"Authorization": f"Token {self.api_key}"}
        async with websockets.connect(self.URL, extra_headers=headers) as ws:
            async def pump():
                while True:
                    chunk = await audio_q.get()
                    await ws.send(chunk)
            asyncio.create_task(pump())
            async for msg in ws:
                data = json.loads(msg)
                alt = data["channel"]["alternatives"][0]
                yield Transcript(text=alt["transcript"], is_final=data.get("is_final", False), lang=alt.get("language"))
```

### Whisper (batch fallback when latency is not critical)

```python
import openai
class WhisperSTT:
    async def transcribe_file(self, wav_path):
        return openai.audio.transcriptions.create(model="whisper-1", file=open(wav_path, "rb"))
```

### Voice Activity Detection (VAD)

Wrap audio in `webrtcvad` to detect silence / end-of-utterance:

```python
import webrtcvad
vad = webrtcvad.Vad(2)   # 0-3 aggressiveness
is_speech = vad.is_speech(frame_pcm16, 16000)
```

---

## 9. Phase 5 — LLM Reasoning (Groq + Llama 3)

```python
# services/llm/groq.py
from groq import Groq
class GroqLLM:
    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key)

    async def stream(self, messages, persona):
        return self.client.chat.completions.create(
            model=persona["model"],
            messages=messages,
            temperature=persona["temperature"],
            max_tokens=persona["max_tokens"],
            stream=True,
        )
```

### Building the message payload from a persona

```python
def build_messages(persona, context, rag_hits, user_text):
    system = compile_system_prompt(persona, rag_hits)
    msgs = [{"role": "system", "content": system}]
    for ex in persona.get("examples", []):
        msgs += [{"role": "user", "content": ex["user"]},
                 {"role": "assistant", "content": ex["assistant"]}]
    for turn in context:
        msgs.append({"role": turn["who"], "content": turn["text"]})
    msgs.append({"role": "user", "content": user_text})
    return msgs


def compile_system_prompt(p, rag_hits):
    rag_block = "\n\n# CONTEXT (from knowledge base)\n" + "\n---\n".join(h.text for h in rag_hits) if rag_hits else ""
    tone = describe_tone(p["tone"])
    guardrails = "\n".join(f"- {g}" for g in p["guardrails"])
    return f"""{p['system_prompt']}

# PERSONA
- name: {p['name']}
- role: {p['role']}
- language: {p['language']}

# TONE
{tone}

# GUARDRAILS
{guardrails}
{rag_block}"""
```

> The compiled prompt mirrors **exactly** the structure rendered in the Prompt Studio's "Compiled prompt" panel — so what you see in the UI is byte-identical to what the model sees.

### Function-calling for handoff / email

```python
tools = [
    {"type": "function", "function": {
        "name": "handoff_to_human",
        "description": "Escalate to a human staff member with the conversation context.",
        "parameters": {"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"]}
    }},
    {"type": "function", "function": {
        "name": "send_followup_email",
        "description": "Email a checklist or documents to the caller.",
        "parameters": {"type": "object", "properties": {"to": {"type":"string"}, "template": {"type":"string"}}}
    }}
]
```

---

## 10. Phase 6 — Text-to-Speech (ElevenLabs / Azure)

```python
# services/tts/elevenlabs.py
import httpx
class ElevenLabsTTS:
    URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}/stream"
    def __init__(self): self.audio_q = asyncio.Queue()

    async def speak(self, llm_stream, voice_id):
        text_buf = ""
        async for chunk in llm_stream:
            delta = chunk.choices[0].delta.content or ""
            text_buf += delta
            # naive sentence-boundary chunking
            if any(p in delta for p in ".!?"):
                await self._synthesize(text_buf, voice_id)
                text_buf = ""
        if text_buf:
            await self._synthesize(text_buf, voice_id)

    async def _synthesize(self, text, voice_id):
        async with httpx.AsyncClient(timeout=30) as client:
            async with client.stream("POST", self.URL.format(voice=voice_id),
                                     headers={"xi-api-key": settings.elevenlabs_api_key},
                                     json={"text": text, "model_id": "eleven_turbo_v2_5",
                                           "voice_settings": {"stability": 0.4, "similarity_boost": 0.75},
                                           "output_format": "ulaw_8000"}) as r:
                async for chunk in r.aiter_bytes(640):  # 20ms μ-law frame = 160 bytes; 4 frames per chunk
                    await self.audio_q.put(chunk)

    async def audio_out(self):
        while True: yield await self.audio_q.get()
```

> ElevenLabs supports `output_format: "ulaw_8000"` — perfect for direct Twilio playback with **zero resampling**.

---

## 11. Phase 7 — RAG / Knowledge Sources

### 11.1 Ingestion (`services/rag/ingest.py`)

```python
from pypdf import PdfReader
import tiktoken

def chunk_text(text, target_tokens=320, overlap=40):
    enc = tiktoken.get_encoding("cl100k_base")
    ids = enc.encode(text)
    out = []
    i = 0
    while i < len(ids):
        out.append(enc.decode(ids[i:i + target_tokens]))
        i += target_tokens - overlap
    return out

async def ingest_pdf(persona_key, path):
    text = "\n".join(p.extract_text() for p in PdfReader(path).pages)
    chunks = chunk_text(text)
    embeddings = await embed(chunks)       # OpenAI/Voyage/Cohere
    await store.upsert(persona_key, chunks, embeddings)
```

### 11.2 Vector store — pgvector (recommended)

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE rag_chunks (
  id          BIGSERIAL PRIMARY KEY,
  persona_key TEXT NOT NULL,
  doc_id      TEXT NOT NULL,
  chunk_idx   INT  NOT NULL,
  text        TEXT NOT NULL,
  embedding   VECTOR(1536) NOT NULL,
  created_at  TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX ON rag_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 200);
CREATE INDEX ON rag_chunks (persona_key);
```

Query:

```python
async def rag_search(persona_key, query, k=4):
    q_emb = await embed([query])
    rows = await pg.fetch("""
        SELECT text, 1 - (embedding <=> $1) AS score
        FROM rag_chunks
        WHERE persona_key = $2
        ORDER BY embedding <=> $1
        LIMIT $3
    """, q_emb[0], persona_key, k)
    return [RagHit(text=r["text"], score=r["score"]) for r in rows]
```

### 11.3 Hybrid retrieval

For best quality, blend dense embeddings with BM25 (use Postgres `tsvector` or OpenSearch).

---

## 12. Phase 8 — Analytics & Sentiment

### 12.1 Per-turn sentiment

Run a light model alongside the LLM call:

```python
from transformers import pipeline
sent = pipeline("sentiment-analysis", model="cardiffnlp/twitter-xlm-roberta-base-sentiment")
# OR call an inference API — keep it off the critical voice path
```

Persist a normalized score in each `transcripts` document.

### 12.2 Aggregations

```python
@router.get("/analytics/overview")
async def overview(user=Depends(current_user)):
    pipeline = [
        {"$match": {"campus_id": user["campus_id"]}},
        {"$group": {"_id": None,
                    "calls": {"$sum": 1},
                    "avg_sentiment": {"$avg": "$sentiment_avg"},
                    "avg_duration": {"$avg": "$duration_secs"}}}
    ]
    [doc] = await db.sessions.aggregate(pipeline).to_list(1)
    return doc
```

Expose endpoints to power the existing `pages/Analytics.jsx` charts (calls/resolved, language donut, sentiment line, intent bars).

---

## 13. Phase 9 — WebRTC Browser Bridge

For the in-browser "Try Demo" experience (the `Conversation.jsx` page), bypass Twilio entirely. The browser opens a WebSocket directly to FastAPI:

### Browser side (`Conversation.jsx`)

```js
const ws = new WebSocket(`${process.env.REACT_APP_BACKEND_URL.replace("http","ws")}/api/ws/voice?persona=aria`);
const ctx = new AudioContext({ sampleRate: 16000 });
const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
const src = ctx.createMediaStreamSource(stream);
const processor = ctx.createScriptProcessor(1024, 1, 1);
src.connect(processor); processor.connect(ctx.destination);
processor.onaudioprocess = (e) => {
  const pcm = floatTo16BitPCM(e.inputBuffer.getChannelData(0));
  ws.send(pcm);
};

ws.onmessage = async (ev) => {
  if (typeof ev.data === "string") {
    const msg = JSON.parse(ev.data);
    if (msg.type === "transcript") appendCaption(msg);
    if (msg.type === "amplitude")  setAvatarAmplitude(msg.value);
  } else {
    playPcmFrame(ev.data);  // schedule via AudioContext buffer source
  }
};
```

### Server side adapts the same orchestrator

```python
@router.websocket("/ws/voice")
async def ws_voice_browser(ws: WebSocket, persona: str = "aria"):
    await ws.accept()
    orchestrator = Orchestrator(persona_key=persona, channel="browser")
    ...
    # alongside audio frames, emit transcripts + amplitude:
    await ws.send_text(json.dumps({"type": "transcript", "who": "avatar", "text": delta}))
    await ws.send_text(json.dumps({"type": "amplitude", "value": current_amp}))
```

The avatar's mouth animation reads `amplitude` over the WS, replacing `useMockAmplitude()` 1:1.

---

## 14. Phase 10 — Observability, Logging, Rate Limits

### 14.1 Structured logging

```python
import structlog
log = structlog.get_logger()
log.info("session.start", session=session_id, persona="aria", channel="pstn")
```

### 14.2 Tracing

Wire OpenTelemetry exporters:

```bash
pip install opentelemetry-sdk opentelemetry-instrumentation-fastapi opentelemetry-instrumentation-pymongo
```

Spans of interest: `stt.transcribe`, `llm.stream`, `tts.speak`, `rag.search` — drives the "avg latency 340 ms" pill in the UI.

### 14.3 Rate limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
app.state.limiter = limiter
```

### 14.4 Cost guardrails

- Cap `max_tokens` per turn.
- Drop the call if cumulative LLM tokens > `MAX_TOKENS_PER_CALL` (env).
- Stream — never await full LLM completion before TTS.

---

## 15. Phase 11 — Deployment

### 15.1 Container

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "2"]
```

### 15.2 Reverse proxy

Twilio Media Streams require **TLS WebSockets** (`wss://`). Terminate TLS at NGINX / Cloudflare:

```nginx
location /api/ws/ {
    proxy_pass http://aether_backend:8001;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "Upgrade";
    proxy_read_timeout 3600s;
}
```

### 15.3 Auto-scaling notes

- The orchestrator holds per-call state in memory. Use **sticky sessions** by `call_sid` or move state to Redis.
- For >50 concurrent calls per pod, prefer `uvicorn --workers 1` and scale horizontally — async event loops perform better undivided.

### 15.4 Smoke test

```bash
# 1) Inbound call
curl -X POST $TWILIO_WEBHOOK_BASE/api/telephony/incoming \
     -d "CallSid=CA_test" -d "From=+15550000"

# 2) Verify WS upgrade
wscat -c "wss://$HOST/api/ws/voice?call_sid=CA_test"
```

---

## 16. API Reference

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/signup` | Create staff account |
| `POST` | `/api/auth/login`  | JWT exchange |
| `GET`  | `/api/auth/me`     | Current user |
| `GET`  | `/api/personas`    | List personas for the campus |
| `GET`  | `/api/personas/{key}` | Read one persona |
| `PUT`  | `/api/personas/{key}` | Upsert (Prompt Studio target) |
| `POST` | `/api/sessions`    | Create a session manually (browser) |
| `GET`  | `/api/sessions/{id}` | Read session + transcripts |
| `POST` | `/api/telephony/incoming` | Twilio inbound webhook |
| `POST` | `/api/telephony/dial`     | Outbound dial |
| `GET`  | `/api/analytics/overview` | KPI summary |
| `GET`  | `/api/analytics/series`   | Time-series for charts |
| `WS`   | `/api/ws/voice`    | The real-time voice pipe |

---

## What's NOT Included (deliberate)

- **Live agent UI** for human handoff (you'll likely route into your existing ACD/CCaaS).
- **Real lip-sync visemes** — the current avatar uses scalar amplitude. To upgrade, swap to a Ready Player Me / VRoid GLB and drive 15 viseme morph targets from Oculus LipSync wasm.
- **Multi-tenant secret isolation** — production deployments should move provider keys to per-campus KMS-backed secrets.

---

## Implementation Order — Recommended Sprint Plan

| Sprint | Deliverable | Days |
|---|---|---|
| 1 | Auth + Personas CRUD + Mongo schemas | 3 |
| 2 | Twilio webhook + WS upgrade + audio pump (echo back) | 4 |
| 3 | STT (Deepgram) integration end-to-end | 3 |
| 4 | LLM (Groq) streaming + persona compilation | 4 |
| 5 | TTS (ElevenLabs μ-law) round-trip | 3 |
| 6 | RAG ingestion + retrieval | 4 |
| 7 | Browser WS bridge + transcript/amplitude messages | 3 |
| 8 | Analytics aggregations + sentiment | 3 |
| 9 | Observability, rate limits, hardening | 3 |
| 10 | Deployment, smoke, soak test | 3 |

≈ **6 weeks** from green-field to a production-grade campus voice line.

---

*The campus is on the line. May your latency be small and your prompts be kind.*
