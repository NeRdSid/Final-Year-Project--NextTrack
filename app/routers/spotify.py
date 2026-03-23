"""
Spotify Router
──────────────
Endpoints are only functional when SPOTIFY_CLIENT_ID and
SPOTIFY_CLIENT_SECRET are set in .env. Otherwise every endpoint
returns a clear 503 so the rest of the app is unaffected.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Song
from app.models.schemas import SpotifySearchResult, SpotifyImportRequest, SongResponse
from app.services.spotify_service import spotify_available, search_tracks, get_track

router = APIRouter()


def _require_spotify():
    if not spotify_available():
        raise HTTPException(
            status_code=503,
            detail="Spotify integration is not configured. Add SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET to your .env file."
        )


@router.get("/status")
async def spotify_status():
    """Check whether Spotify credentials are configured."""
    return {
        "enabled": spotify_available(),
        "message": "Spotify connected" if spotify_available() else "Add credentials to .env to enable Spotify"
    }


@router.get("/search", response_model=list[SpotifySearchResult])
async def spotify_search(q: str, limit: int = 8):
    """
    Search Spotify for tracks. Returns metadata + album art only.
    Use the spotify_id from results to import a track into NextTrack.
    """
    _require_spotify()
    results = await search_tracks(q, limit)
    if not results:
        raise HTTPException(status_code=404, detail="No tracks found on Spotify.")
    return results


@router.post("/import", response_model=SongResponse, status_code=201)
async def import_from_spotify(body: SpotifyImportRequest, db: Session = Depends(get_db)):
    """
    Import a Spotify track into the NextTrack catalogue.
    Spotify gives us: title, artist, album art, popularity.
    You provide: genre, mood, and audio features.
    """
    _require_spotify()

    # Check not already imported
    existing = db.query(Song).filter(Song.spotify_id == body.spotify_id).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"This track is already in the catalogue as Song #{existing.id}.")

    # Fetch track metadata from Spotify
    track = await get_track(body.spotify_id)
    if not track:
        raise HTTPException(status_code=404, detail="Could not fetch track from Spotify.")

    song = Song(
        title        = track["title"],
        artist       = track["artist"],
        album        = track.get("album"),
        album_art    = track.get("album_art"),
        spotify_id   = track["spotify_id"],
        spotify_url  = track.get("spotify_url"),
        popularity   = track.get("popularity", 50),
        genre        = body.genre,
        mood         = body.mood,
        tempo        = body.tempo,
        energy       = body.energy,
        danceability = body.danceability,
        valence      = body.valence,
    )
    db.add(song)
    db.commit()
    db.refresh(song)
    return song
