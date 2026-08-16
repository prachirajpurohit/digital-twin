"""
Tiny token server.

The frontend can't hold your LiveKit API secret (it's public-facing), so it
asks this server for a short-lived access token instead. This server is the
only thing that needs your LIVEKIT_API_KEY / LIVEKIT_API_SECRET.

Run: uvicorn token_server:app --reload --port 8000
"""

import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from livekit import api

load_dotenv()

app = FastAPI()

# Loosen for local dev; tighten to your actual frontend origin before deploying.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/token")
def get_token(identity: str | None = None):
    identity = identity or f"user-{uuid.uuid4().hex[:8]}"
    room_name = f"twin-{uuid.uuid4().hex[:8]}"  # new room per session

    token = (
        api.AccessToken(
            os.environ["LIVEKIT_API_KEY"],
            os.environ["LIVEKIT_API_SECRET"],
        )
        .with_identity(identity)
        .with_name(identity)
        .with_grants(api.VideoGrants(room_join=True, room=room_name))
    )

    return {
        "token": token.to_jwt(),
        "url": os.environ["LIVEKIT_URL"],
        "room": room_name,
    }
