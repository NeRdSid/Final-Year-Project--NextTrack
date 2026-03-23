import random
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler
from app.database import get_db
from app.models.models import Song
from app.models.schemas import SongResponse, MoodRecommendRequest, NextTrackRequest
from app.ml.recommender import (
    recommend_by_mood_genre, recommend_similar_songs,
    recommend_next_track, get_feature_matrix
)

router = APIRouter()


@router.post("/mood", response_model=list[SongResponse])
def mood_recommendations(request: MoodRecommendRequest, db: Session = Depends(get_db)):
    """Recommend songs by mood and optional genre. Stateless."""
    results = recommend_by_mood_genre(db, request.mood, request.genre, request.limit)
    if not results:
        raise HTTPException(status_code=404, detail=f"No songs found for mood: {request.mood}")
    return results


@router.get("/similar/{song_id}", response_model=list[SongResponse])
def similar_songs(song_id: int, limit: int = 5, db: Session = Depends(get_db)):
    """Find the most acoustically similar songs to a seed track. Stateless."""
    results = recommend_similar_songs(db, song_id, limit)
    if not results:
        raise HTTPException(status_code=404, detail="Song not found or catalogue too small")
    return results


@router.post("/next", response_model=list[SongResponse])
def next_track(request: NextTrackRequest, db: Session = Depends(get_db)):
    """
    Core stateless next-track recommendation.
    Caller provides a sequence of recently played track IDs.
    Server builds a taste profile on the fly and returns best matches.
    Nothing is stored server-side.
    """
    if not request.track_ids:
        raise HTTPException(status_code=400, detail="Provide at least one track_id")
    results = recommend_next_track(
        db,
        track_ids=request.track_ids,
        mood=request.mood,
        genre=request.genre,
        limit=request.limit
    )
    if not results:
        raise HTTPException(status_code=404, detail="No matching tracks found")
    return results


@router.get("/evaluate")
def evaluate(
    sample_size: int = Query(default=100, ge=10, le=500,
        description="Number of test cases to run"),
    seeds_per_test: int = Query(default=3, ge=1, le=5,
        description="Number of seed tracks per test case"),
    recommendations_per_test: int = Query(default=5, ge=1, le=10,
        description="Number of recommendations to evaluate per test case"),
    db: Session = Depends(get_db)
):
    """
    Automated evaluation endpoint.

    Compares the NextTrack recommendation algorithm against random selection
    using average cosine similarity as the objective metric.

    Method:
      For each test case:
        1. Randomly pick 'seeds_per_test' songs as the seed sequence
        2. Get NextTrack recommendations for those seeds
        3. Get the same number of random songs (the baseline)
        4. Compute average cosine similarity between seeds and each result set
      
      Average across all test cases and compare.

    Higher cosine similarity = recommendations are more acoustically
    consistent with the seed sequence than random selection.
    """
    all_songs = db.query(Song).all()
    if len(all_songs) < (seeds_per_test + recommendations_per_test + 10):
        raise HTTPException(status_code=400, detail="Not enough songs in catalogue to evaluate")

    recommender_scores = []
    random_scores      = []

    for _ in range(sample_size):
        # Pick random seeds for this test case
        seeds      = random.sample(all_songs, seeds_per_test)
        seed_ids   = [s.id for s in seeds]
        seed_id_set = set(seed_ids)

        # Get NextTrack recommendations
        recs = recommend_next_track(
            db,
            track_ids=seed_ids,
            mood=None,
            genre=None,
            limit=recommendations_per_test
        )
        if not recs:
            continue

        # Get random songs (excluding seeds) as baseline
        candidates  = [s for s in all_songs if s.id not in seed_id_set]
        random_recs = random.sample(candidates, min(recommendations_per_test, len(candidates)))

        # Build feature vectors for comparison
        # Use combined scaling so seeds, recs, and random are in the same space
        all_for_scaling  = seeds + recs + random_recs
        full_matrix      = get_feature_matrix(all_for_scaling)

        n_seeds          = len(seeds)
        n_recs           = len(recs)

        seed_matrix      = full_matrix[:n_seeds]
        rec_matrix       = full_matrix[n_seeds:n_seeds + n_recs]
        random_matrix    = full_matrix[n_seeds + n_recs:]

        # Taste profile = mean of seed vectors
        profile = np.mean(seed_matrix, axis=0).reshape(1, -1)

        # Cosine similarity of recommendations to profile
        rec_sim    = float(np.mean(cosine_similarity(profile, rec_matrix)[0]))
        random_sim = float(np.mean(cosine_similarity(profile, random_matrix)[0]))

        recommender_scores.append(rec_sim)
        random_scores.append(random_sim)

    if not recommender_scores:
        raise HTTPException(status_code=500, detail="Evaluation failed — no valid test cases")

    avg_rec    = round(float(np.mean(recommender_scores)), 4)
    avg_random = round(float(np.mean(random_scores)), 4)
    improvement = round(((avg_rec - avg_random) / avg_random) * 100, 1) if avg_random > 0 else 0

    return {
        "summary": {
            "recommender_avg_similarity": avg_rec,
            "random_baseline_avg_similarity": avg_random,
            "improvement_over_random_pct": improvement,
            "conclusion": (
                f"NextTrack recommendations are {improvement}% more acoustically "
                f"consistent with seed sequences than random selection "
                f"({avg_rec:.4f} vs {avg_random:.4f} average cosine similarity)"
            )
        },
        "methodology": {
            "metric": "Average cosine similarity to seed taste profile",
            "test_cases_run": len(recommender_scores),
            "seeds_per_test": seeds_per_test,
            "recommendations_per_test": recommendations_per_test,
            "feature_dimensions": ["tempo", "energy", "danceability", "valence"],
            "normalisation": "MinMaxScaler fitted on combined seed + candidate set",
            "baseline": "Random selection from catalogue excluding seed tracks"
        },
        "per_strategy": {
            "recommender_scores_sample": [round(s, 4) for s in recommender_scores[:10]],
            "random_scores_sample": [round(s, 4) for s in random_scores[:10]]
        }
    }