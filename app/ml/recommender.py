"""
NextTrack Recommendation Engine
────────────────────────────────
Fully stateless content-based filtering using cosine similarity.
All context is provided in the request — nothing is stored server-side.
"""
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler
from sqlalchemy.orm import Session
from app.models.models import Song


def get_feature_matrix(songs: list[Song]) -> np.ndarray:
    """Convert a list of Song objects into a normalised (0-1) feature matrix."""
    features = [[s.tempo, s.energy, s.danceability, s.valence] for s in songs]
    scaler = MinMaxScaler()
    return scaler.fit_transform(features)


# ── 1. Mood / Genre Recommendations ──────────────────────────
def recommend_by_mood_genre(
    db: Session,
    mood: str,
    genre: str | None = None,
    limit: int = 5
) -> list[Song]:
    """Return top songs matching mood, optionally filtered by genre, ranked by popularity."""
    query = db.query(Song).filter(Song.mood.ilike(mood))
    if genre:
        query = query.filter(Song.genre.ilike(genre))
    matched = query.all()
    if not matched:
        return []
    return sorted(matched, key=lambda s: s.popularity, reverse=True)[:limit]


# ── 2. Similar Songs ──────────────────────────────────────────
def recommend_similar_songs(
    db: Session,
    song_id: int,
    limit: int = 5
) -> list[Song]:
    """Given a single seed song ID, return the most similar songs by cosine similarity."""
    all_songs = db.query(Song).all()
    if len(all_songs) < 2:
        return []
    song_ids = [s.id for s in all_songs]
    if song_id not in song_ids:
        return []
    seed_idx   = song_ids.index(song_id)
    matrix     = get_feature_matrix(all_songs)
    similarities = cosine_similarity([matrix[seed_idx]], matrix)[0]
    ranked = sorted(
        [(i, sim) for i, sim in enumerate(similarities) if i != seed_idx],
        key=lambda x: x[1], reverse=True
    )
    return [all_songs[i] for i, _ in ranked[:limit]]


# ── 3. Stateless Next-Track Recommendation ───────────────────
def recommend_next_track(
    db: Session,
    track_ids: list[int],
    mood: str | None = None,
    genre: str | None = None,
    limit: int = 5
) -> list[Song]:
    """
    Core stateless recommendation. Takes a sequence of track IDs provided
    by the caller in the request body (no stored history), builds a taste
    profile on the fly, and returns the best next tracks.

    Strategy:
      1. Retrieve the provided seed tracks from the catalogue
      2. Build a taste profile = mean of their audio feature vectors
      3. Optionally filter candidates by mood and/or genre
      4. Rank remaining songs by cosine similarity to the taste profile
      5. Exclude the seed tracks from results
      6. Return top-k
    """
    if not track_ids:
        # No context provided — fall back to popularity
        query = db.query(Song).order_by(Song.popularity.desc())
        if mood:
            query = query.filter(Song.mood.ilike(mood))
        if genre:
            query = query.filter(Song.genre.ilike(genre))
        return query.limit(limit).all()

    # Fetch seed songs that exist in the catalogue
    seed_songs = db.query(Song).filter(Song.id.in_(track_ids)).all()
    if not seed_songs:
        return []

    # Build taste profile from seed songs
    seed_matrix   = get_feature_matrix(seed_songs)
    taste_profile = np.mean(seed_matrix, axis=0)

    # Get candidate songs — exclude seeds, optionally filter
    seed_id_set = set(track_ids)
    query = db.query(Song).filter(~Song.id.in_(seed_id_set))
    if mood:
        query = query.filter(Song.mood.ilike(mood))
    if genre:
        query = query.filter(Song.genre.ilike(genre))
    candidates = query.all()

    if not candidates:
        return []

    # Rank by cosine similarity to taste profile
    candidate_matrix = get_feature_matrix(candidates)

    # Re-scale taste_profile to same space as candidates
    # (fit scaler on combined set so ranges are consistent)
    all_for_scaling = seed_songs + candidates
    full_matrix     = get_feature_matrix(all_for_scaling)
    seed_count      = len(seed_songs)
    scaled_profile  = np.mean(full_matrix[:seed_count], axis=0).reshape(1, -1)
    scaled_candidates = full_matrix[seed_count:]

    similarities = cosine_similarity(scaled_profile, scaled_candidates)[0]
    ranked = sorted(enumerate(similarities), key=lambda x: x[1], reverse=True)

    return [candidates[i] for i, _ in ranked[:limit]]