"""
NextTrack Spotify Service
─────────────────────────
Uses ONLY stable, non-deprecated Spotify Web API endpoints:
  ✅  GET /v1/search           — search tracks by query
  ✅  GET /v1/tracks/{id}      — full track metadata + album art
  ✅  POST /api/token          — client credentials auth

Deliberately NOT using:
  ❌  GET /v1/audio-features   — deprecated Nov 2024 for new apps
  ❌  GET /v1/recommendations  — restricted for new apps
  ❌  preview_url              — being removed platform-wide

If credentials are missing/invalid, every function returns None/[]
and the app continues working without Spotify.
"""

import os
import base64
import httpx
from pathlib import Path
from dotenv import load_dotenv

# Explicitly load .env from the project root (two levels up from this file)
# This file is at app/services/spotify_service.py
# So the root is ../../ relative to here
_root = Path(__file__).resolve().parent.parent.parent
_env_path = _root / ".env"
load_dotenv(dotenv_path=_env_path)

CLIENT_ID     = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "").strip()

SPOTIFY_ENABLED = bool(CLIENT_ID and CLIENT_SECRET)

_token_cache: dict = {"token": None, "expires_at": 0}


def spotify_available() -> bool:
    """Returns True if Spotify credentials are configured."""
    return SPOTIFY_ENABLED


async def _get_token() -> str | None:
    """Fetch a Client Credentials token, reusing it until expiry."""
    import time
    if not SPOTIFY_ENABLED:
        return None

    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    try:
        creds = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(
                "https://accounts.spotify.com/api/token",
                headers={"Authorization": f"Basic {creds}"},
                data={"grant_type": "client_credentials"},
            )
            r.raise_for_status()
            data = r.json()
            _token_cache["token"] = data["access_token"]
            _token_cache["expires_at"] = time.time() + data["expires_in"]
            return _token_cache["token"]
    except Exception as e:
        print(f"[Spotify] Auth failed: {e}")
        return None


async def search_tracks(query: str, limit: int = 8) -> list[dict]:
    """
    Search Spotify for tracks matching a query string.
    Returns a list of simplified track dicts with safe fields only.
    """
    token = await _get_token()
    if not token:
        return []

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://api.spotify.com/v1/search",
                headers={"Authorization": f"Bearer {token}"},
                params={"q": query, "type": "track", "limit": limit},
            )
            r.raise_for_status()
            items = r.json().get("tracks", {}).get("items", [])
            return [_simplify_track(t) for t in items if t]
    except Exception as e:
        print(f"[Spotify] Search failed: {e}")
        return []


async def get_track(spotify_id: str) -> dict | None:
    """
    Fetch a single track by Spotify ID.
    Returns simplified track dict or None on failure.
    """
    token = await _get_token()
    if not token:
        return None

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                f"https://api.spotify.com/v1/tracks/{spotify_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            r.raise_for_status()
            return _simplify_track(r.json())
    except Exception as e:
        print(f"[Spotify] Track fetch failed: {e}")
        return None


def _simplify_track(track: dict) -> dict:
    """
    Extract only the fields we actually use — no deprecated fields.
    album_art picks the medium-size image (index 1) with a fallback.
    """
    images = track.get("album", {}).get("images", [])
    album_art = images[1]["url"] if len(images) > 1 else (images[0]["url"] if images else None)

    artists = track.get("artists", [])
    artist_names = ", ".join(a["name"] for a in artists)

    return {
        "spotify_id":   track.get("id"),
        "title":        track.get("name", "Unknown"),
        "artist":       artist_names,
        "album":        track.get("album", {}).get("name"),
        "album_art":    album_art,
        "popularity":   track.get("popularity", 50),
        "duration_ms":  track.get("duration_ms"),
        "spotify_url":  track.get("external_urls", {}).get("spotify"),
        "release_year": (track.get("album", {}).get("release_date") or "")[:4],
    }
