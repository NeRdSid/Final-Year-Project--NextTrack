from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Song
from app.models.schemas import SongCreate, SongResponse

router = APIRouter()


@router.get("/", response_model=list[SongResponse])
def get_all_songs(
    skip:  int = Query(default=0,  ge=0,  description="Number of songs to skip"),
    limit: int = Query(default=50, ge=1, le=200, description="Number of songs to return"),
    db: Session = Depends(get_db)
):
    """Return a paginated list of songs. Use skip and limit to page through results."""
    return db.query(Song).offset(skip).limit(limit).all()


@router.get("/count")
def get_song_count(db: Session = Depends(get_db)):
    """Return total number of songs, plus breakdowns by genre and mood."""
    total  = db.query(Song).count()
    genres = db.query(Song.genre).distinct().count()
    moods  = db.query(Song.mood).distinct().count()
    return {"total": total, "genres": genres, "moods": moods}


@router.get("/search/by-genre/{genre}", response_model=list[SongResponse])
def search_by_genre(
    genre: str,
    skip:  int = Query(default=0,  ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Filter songs by genre with pagination."""
    return db.query(Song).filter(Song.genre.ilike(f"%{genre}%")).offset(skip).limit(limit).all()


@router.get("/search/by-mood/{mood}", response_model=list[SongResponse])
def search_by_mood(
    mood: str,
    skip:  int = Query(default=0,  ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Filter songs by mood with pagination."""
    return db.query(Song).filter(Song.mood.ilike(f"%{mood}%")).offset(skip).limit(limit).all()


@router.get("/search/by-title", response_model=list[SongResponse])
def search_by_title(
    q:     str = Query(..., min_length=1, description="Search query"),
    skip:  int = Query(default=0,  ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Search songs by title and/or artist name.
    Splits query into words so 'blinding lights the weeknd' matches
    songs where each word appears in either the title or artist field.
    """
    from sqlalchemy import and_, or_

    words = [w.strip() for w in q.split() if w.strip()]

    # Each word must match EITHER the title OR the artist
    # So "blinding lights the weeknd" finds songs where
    # every single word appears somewhere in title or artist
    conditions = [
        or_(
            Song.title.ilike(f"%{word}%"),
            Song.artist.ilike(f"%{word}%")
        )
        for word in words
    ]

    return (
        db.query(Song)
        .filter(and_(*conditions))
        .offset(skip).limit(limit).all()
    )


@router.get("/{song_id}", response_model=SongResponse)
def get_song(song_id: int, db: Session = Depends(get_db)):
    """Return a single song by ID."""
    song = db.query(Song).filter(Song.id == song_id).first()
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")
    return song


@router.post("/", response_model=SongResponse, status_code=201)
def add_song(song: SongCreate, db: Session = Depends(get_db)):
    """Add a new song to the catalogue."""
    db_song = Song(**song.model_dump())
    db.add(db_song)
    db.commit()
    db.refresh(db_song)
    return db_song


@router.delete("/{song_id}")
def delete_song(song_id: int, db: Session = Depends(get_db)):
    """Remove a song from the catalogue."""
    song = db.query(Song).filter(Song.id == song_id).first()
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")
    db.delete(song)
    db.commit()
    return {"message": f"Song '{song.title}' deleted"}