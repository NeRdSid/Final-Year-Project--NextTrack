from pydantic import BaseModel
from typing import Optional


# ── Song Schemas ──────────────────────────────────────────────
class SongBase(BaseModel):
    title:        str
    artist:       str
    genre:        str
    mood:         str
    tempo:        float
    energy:       float
    danceability: float
    valence:      float
    popularity:   Optional[int] = 50

class SongCreate(SongBase):
    pass

class SongResponse(SongBase):
    id:          int
    spotify_id:  Optional[str] = None
    album_art:   Optional[str] = None
    album:       Optional[str] = None
    spotify_url: Optional[str] = None
    class Config:
        from_attributes = True


# ── Spotify Import Schemas ────────────────────────────────────
class SpotifySearchResult(BaseModel):
    spotify_id:   str
    title:        str
    artist:       str
    album:        Optional[str] = None
    album_art:    Optional[str] = None
    popularity:   int = 50
    spotify_url:  Optional[str] = None
    release_year: Optional[str] = None

class SpotifyImportRequest(BaseModel):
    spotify_id:   str
    genre:        str
    mood:         str
    tempo:        float
    energy:       float
    danceability: float
    valence:      float


# ── Recommendation Schemas ────────────────────────────────────
class MoodRecommendRequest(BaseModel):
    mood:   str
    genre:  Optional[str] = None
    limit:  Optional[int] = 5

class NextTrackRequest(BaseModel):
    """
    Stateless next-track request.
    The caller provides a sequence of recently played track IDs
    and optional preference parameters. Nothing is stored server-side.
    """
    track_ids: list[int]           # sequence of recently played song IDs
    mood:      Optional[str] = None  # optional mood filter
    genre:     Optional[str] = None  # optional genre filter
    limit:     Optional[int] = 5