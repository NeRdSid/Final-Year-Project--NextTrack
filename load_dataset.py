"""
NextTrack Dataset Loader
────────────────────────
Imports the Spotify Tracks Dataset (dataset.csv) into the NextTrack
SQLite database. Automatically derives mood from valence + energy
using the Valence-Arousal model (Russell, 1980).

Usage:
    python load_dataset.py                  # loads all tracks
    python load_dataset.py --limit 5000     # loads first 5000 tracks
    python load_dataset.py --clear          # clears existing songs first

Run this INSTEAD of seed.py for the full dataset experience.
"""
import sys
import os
import csv
import argparse

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app.models.models import Song

Base.metadata.create_all(bind=engine)

DATASET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset.csv")


def derive_mood(valence: float, energy: float) -> str:
    """
    Derives a mood label from valence and energy using the
    Valence-Arousal model (Russell, 1980).

        High valence + High energy  →  happy
        Low  valence + High energy  →  energetic
        High valence + Low  energy  →  calm
        Low  valence + Low  energy  →  sad

    Threshold: 0.5 for both dimensions.
    """
    if valence >= 0.5 and energy >= 0.5:
        return "happy"
    elif valence < 0.5 and energy >= 0.5:
        return "energetic"
    elif valence >= 0.5 and energy < 0.5:
        return "calm"
    else:
        return "sad"


def clean_genre(raw: str) -> str:
    """Converts genre slugs like 'indie-pop' to 'Indie Pop'."""
    return raw.replace("-", " ").replace("_", " ").title()


def load_dataset(limit: int = None, clear: bool = False):
    if not os.path.exists(DATASET_PATH):
        print(f"❌ dataset.csv not found at: {DATASET_PATH}")
        print("   Please place dataset.csv in the project root folder.")
        sys.exit(1)

    db = SessionLocal()

    if clear:
        deleted = db.query(Song).delete()
        db.commit()
        print(f"🗑️  Cleared {deleted} existing songs.")

    existing_count = db.query(Song).count()
    if existing_count > 0 and not clear:
        print(f"ℹ️  Database already has {existing_count} songs.")
        print("   Use --clear to replace them, or skip loading.")
        db.close()
        return

    print(f"📂 Reading {DATASET_PATH} ...")

    inserted = 0
    skipped  = 0
    seen_ids         = set()  # track_id deduplication
    seen_title_artist = set() # title+artist deduplication

    with open(DATASET_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            if limit and inserted >= limit:
                break

            # Skip duplicate track IDs
            track_id = row.get("track_id", "").strip()
            if track_id in seen_ids:
                skipped += 1
                continue
            seen_ids.add(track_id)

            # Skip rows with missing critical fields
            try:
                energy      = float(row["energy"])
                danceability= float(row["danceability"])
                valence     = float(row["valence"])
                tempo       = float(row["tempo"])
                popularity  = int(row["popularity"])
            except (ValueError, KeyError):
                skipped += 1
                continue

            title  = row.get("track_name", "").strip()
            artist = row.get("artists",    "").strip()
            genre  = clean_genre(row.get("track_genre", "unknown"))

            if not title or not artist:
                skipped += 1
                continue

            # Skip duplicate title+artist combinations
            title_artist_key = (title.lower(), artist.lower())
            if title_artist_key in seen_title_artist:
                skipped += 1
                continue
            seen_title_artist.add(title_artist_key)

            mood = derive_mood(valence, energy)

            song = Song(
                title        = title,
                artist       = artist,
                album        = row.get("album_name", "").strip() or None,
                genre        = genre,
                mood         = mood,
                tempo        = round(tempo, 2),
                energy       = round(energy, 4),
                danceability = round(danceability, 4),
                valence      = round(valence, 4),
                popularity   = popularity,
                spotify_id   = track_id or None,
            )
            db.add(song)
            inserted += 1

            # Commit in batches to avoid memory issues with 114k rows
            if inserted % 2000 == 0:
                db.commit()
                print(f"   ✓ {inserted:,} songs loaded...", end="\r")

    db.commit()
    db.close()

    print(f"\n✅ Done! Loaded {inserted:,} songs ({skipped:,} skipped).")
    print(f"   Run: uvicorn app.main:app --reload")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load dataset.csv into NextTrack database")
    parser.add_argument("--limit", type=int, default=None,
                        help="Maximum number of songs to load (default: all)")
    parser.add_argument("--clear", action="store_true",
                        help="Clear existing songs before loading")
    args = parser.parse_args()

    load_dataset(limit=args.limit, clear=args.clear)