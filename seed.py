"""
Run this script once to seed the database with sample songs.
Usage: python seed.py
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app.models.models import Song

Base.metadata.create_all(bind=engine)

SAMPLE_SONGS = [
    # Happy / Pop
    {"title": "Good as Hell", "artist": "Lizzo", "genre": "Pop", "mood": "happy", "tempo": 95.0, "energy": 0.8, "danceability": 0.9, "valence": 0.96, "popularity": 88},
    {"title": "Happy", "artist": "Pharrell Williams", "genre": "Pop", "mood": "happy", "tempo": 160.0, "energy": 0.7, "danceability": 0.88, "valence": 0.96, "popularity": 92},
    {"title": "Can't Stop the Feeling", "artist": "Justin Timberlake", "genre": "Pop", "mood": "happy", "tempo": 113.0, "energy": 0.75, "danceability": 0.85, "valence": 0.93, "popularity": 87},

    # Energetic / Hip-Hop
    {"title": "HUMBLE.", "artist": "Kendrick Lamar", "genre": "Hip-Hop", "mood": "energetic", "tempo": 150.0, "energy": 0.95, "danceability": 0.79, "valence": 0.42, "popularity": 93},
    {"title": "Power", "artist": "Kanye West", "genre": "Hip-Hop", "mood": "energetic", "tempo": 89.0, "energy": 0.88, "danceability": 0.65, "valence": 0.38, "popularity": 85},
    {"title": "Blinding Lights", "artist": "The Weeknd", "genre": "Synthpop", "mood": "energetic", "tempo": 171.0, "energy": 0.73, "danceability": 0.51, "valence": 0.33, "popularity": 98},

    # Calm / Chill
    {"title": "Sunset Lover", "artist": "Petit Biscuit", "genre": "Chill", "mood": "calm", "tempo": 82.0, "energy": 0.35, "danceability": 0.6, "valence": 0.65, "popularity": 74},
    {"title": "Breathe", "artist": "Télépopmusik", "genre": "Chill", "mood": "calm", "tempo": 75.0, "energy": 0.3, "danceability": 0.55, "valence": 0.55, "popularity": 70},
    {"title": "Holocene", "artist": "Bon Iver", "genre": "Indie Folk", "mood": "calm", "tempo": 100.0, "energy": 0.25, "danceability": 0.4, "valence": 0.35, "popularity": 80},

    # Sad / Indie
    {"title": "The Night Will Always Win", "artist": "Manchester Orchestra", "genre": "Indie Rock", "mood": "sad", "tempo": 78.0, "energy": 0.45, "danceability": 0.3, "valence": 0.1, "popularity": 62},
    {"title": "Someone Like You", "artist": "Adele", "genre": "Soul", "mood": "sad", "tempo": 67.5, "energy": 0.3, "danceability": 0.22, "valence": 0.08, "popularity": 96},
    {"title": "Motion Picture Soundtrack", "artist": "Radiohead", "genre": "Alternative", "mood": "sad", "tempo": 63.0, "energy": 0.2, "danceability": 0.2, "valence": 0.06, "popularity": 75},

    # Energetic / Rock
    {"title": "Bohemian Rhapsody", "artist": "Queen", "genre": "Rock", "mood": "energetic", "tempo": 74.0, "energy": 0.78, "danceability": 0.35, "valence": 0.5, "popularity": 95},
    {"title": "Mr. Brightside", "artist": "The Killers", "genre": "Indie Rock", "mood": "energetic", "tempo": 148.0, "energy": 0.87, "danceability": 0.53, "valence": 0.52, "popularity": 91},

    # Happy / R&B
    {"title": "Kiss Me More", "artist": "Doja Cat", "genre": "R&B", "mood": "happy", "tempo": 95.0, "energy": 0.6, "danceability": 0.82, "valence": 0.72, "popularity": 86},
    {"title": "Leave the Door Open", "artist": "Silk Sonic", "genre": "R&B", "mood": "happy", "tempo": 94.0, "energy": 0.48, "danceability": 0.78, "valence": 0.78, "popularity": 90},
]

def seed():
    db = SessionLocal()
    existing = db.query(Song).count()
    if existing > 0:
        print(f"Database already has {existing} songs. Skipping seed.")
        db.close()
        return

    for data in SAMPLE_SONGS:
        db.add(Song(**data))
    db.commit()
    print(f"✅ Seeded {len(SAMPLE_SONGS)} songs into the database.")
    db.close()

if __name__ == "__main__":
    seed()
