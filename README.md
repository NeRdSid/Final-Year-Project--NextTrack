# 🎵 NextTrack — A Stateless Music Recommendation API

A privacy-respecting RESTful music recommendation API built with **FastAPI**, **SQLite**, and **scikit-learn**. The system is fully stateless — no user accounts, no listening history, no tracking. The caller provides a sequence of recently played track IDs in each request, and the server returns the best next track without storing anything.

> **CM3070 Final Year Project — Project Idea 7.2 — University of London**

---

## Features

- ⏭️ **Stateless Next-Track** — provide up to 5 recent tracks, get back the best next one. Nothing stored server-side
- 🎭 **Mood & Genre Recommendations** — filter by mood (happy, sad, energetic, calm) and optional genre
- 🔗 **Similar Songs** — find acoustically similar tracks to any seed song using cosine similarity
- 🔍 **Smart Search** — search by song name, artist, or both combined (e.g. "blinding lights weeknd")
- 🎵 **Spotify Previews** — 30-second embedded previews on every song card (no credentials required)
- 🟢 **Spotify Import (Optional)** — import real tracks when Spotify credentials are available; gracefully disabled otherwise
- 🔒 **Privacy-by-Design** — no user accounts, no email collection, no persistent tracking of any kind

---

## Project Structure

```
nexttrack/
├── dataset.csv              # Spotify Tracks Dataset (~114k rows, ~57k unique after dedup)
├── load_dataset.py          # Import script with dual deduplication (track ID + title/artist)
├── requirements.txt
├── .env                     # Spotify credentials (optional, never committed)
├── app/
│   ├── main.py              # FastAPI app, CORS, routing, frontend serving
│   ├── database.py          # SQLAlchemy engine and session
│   ├── models/
│   │   ├── models.py        # Song model with unique constraint on title+artist
│   │   └── schemas.py       # Pydantic schemas including NextTrackRequest
│   ├── routers/
│   │   ├── songs.py         # Song CRUD, paginated search, word-split title/artist search
│   │   ├── recommendations.py  # /next, /mood, /similar
│   │   └── spotify.py       # Optional Spotify integration (503 if unconfigured)
│   ├── services/
│   │   └── spotify_service.py  # Spotify OAuth2 client with graceful degradation
│   └── ml/
│       └── recommender.py   # Cosine similarity engine, stateless next-track algorithm
└── frontend/
    └── index.html           # Single-page web application
```

---

## Setup & Run

### 1. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Place the dataset
If needed Place dataset.csv in the project root before running load_dataset.py. The dataset is available at: https://www.kaggle.com/datasets/maharshipandya/-spotify-tracks-dataset
Put `dataset.csv` in the project root if not already (same folder as `requirements.txt`).

### 4. Load the dataset
```bash
python load_dataset.py
```

Loads ~57,000 unique tracks after two-pass deduplication:
- Pass 1: removes duplicate Spotify track IDs
- Pass 2: removes same song appearing on multiple albums (deduplicates by title + artist)

Optional flags:
```bash
python load_dataset.py --limit 10000   # load only 10,000 songs (faster for testing)
python load_dataset.py --clear         # wipe existing songs and reload
```

> **Note:** If you have a previous `nexttrack.db`, delete it first:
> ```bash
> del nexttrack.db        # Windows
> rm nexttrack.db         # Mac/Linux
> ```

### 5. Start the server
```bash
uvicorn app.main:app --reload
```

### 6. Open in your browser
Visit: **http://127.0.0.1:8000**

The NextTrack UI loads automatically. Interactive API docs: **http://127.0.0.1:8000/docs**

---

## API Endpoints

### Songs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/songs/` | List songs (paginated, default 50 per page) |
| GET | `/songs/count` | Total songs, genre count, mood count |
| GET | `/songs/{id}` | Get single song by ID |
| POST | `/songs/` | Add a new song manually |
| DELETE | `/songs/{id}` | Remove a song |
| GET | `/songs/search/by-mood/{mood}` | Filter by mood (paginated) |
| GET | `/songs/search/by-genre/{genre}` | Filter by genre (paginated) |
| GET | `/songs/search/by-title?q=` | Search by title and/or artist (word-split matching) |

### Recommendations
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/recommend/next` | **Primary endpoint** — stateless next-track recommendation |
| POST | `/recommend/mood` | Mood and optional genre recommendations |
| GET | `/recommend/similar/{id}` | Songs similar to a given track |

### Spotify (optional — requires Premium + credentials in .env)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/spotify/status` | Check if Spotify is configured |
| GET | `/spotify/search?q=` | Search Spotify catalogue |
| POST | `/spotify/import` | Import a Spotify track into the local catalogue |

---

## Primary Endpoint — How It Works

```
POST /recommend/next
{
  "track_ids": [1532, 8741, 22103],   ← recently played songs (up to 5)
  "mood": "energetic",                 ← optional mood filter
  "genre": "rock",                     ← optional genre filter
  "limit": 5                           ← number of results (default 5)
}
```

The server:
1. Retrieves the provided seed songs from the catalogue
2. Builds a taste profile = mean of their normalised audio feature vectors (tempo, energy, danceability, valence)
3. Optionally filters candidates by mood and/or genre
4. Ranks remaining songs by cosine similarity to the taste profile
5. Returns the top results — excluding the seed tracks

**Nothing is stored.** Each request is fully independent.

---

## How Mood Works

Mood is automatically derived from audio features using the **Valence-Arousal model** (Russell, 1980):

| Valence | Energy | Mood |
|---------|--------|------|
| ≥ 0.5 | ≥ 0.5 | happy |
| < 0.5 | ≥ 0.5 | energetic |
| ≥ 0.5 | < 0.5 | calm |
| < 0.5 | < 0.5 | sad |

---

## Privacy Design

NextTrack is built around the principle that the best way to protect user data is to never collect it:

- **No user accounts** — no usernames, emails, or IDs stored
- **No listening history** — plays are never logged server-side
- **No session state** — each API request is completely independent
- **No tracking** — the server has no way to identify or profile callers

The caller provides their own context (recent track IDs) in every request. The server uses this to compute a recommendation and immediately discards it.

---

## Spotify Integration

Spotify functionality is disabled by default. When disabled, all `/spotify/` endpoints return `503` with a clear message, and the Spotify panel is hidden from the UI. The rest of the application is unaffected.

The **30-second preview embeds** on song cards are entirely separate from the Web API and work without any credentials via Spotify's public embed service.

> **Note:** As of February 6, 2026, Spotify restricted Web API access to Premium subscribers for new developer applications. The integration is retained as it demonstrates graceful degradation architecture and was functional prior to this restriction.

### To enable Spotify (requires Premium)
Add to `.env` in the project root:
```
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
```
Restart the server — the Spotify panel appears automatically.

---

## Dataset

The song catalogue is populated from the **Spotify Tracks Dataset** (publicly available on Kaggle), containing approximately 114,000 track entries across 114 genres. After two-pass deduplication (by track ID, then by title+artist), approximately 57,000 unique songs are loaded. Audio features (energy, danceability, valence, tempo, popularity) were originally derived from Spotify's audio analysis platform.