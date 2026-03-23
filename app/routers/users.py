from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import User, ListeningHistory, Song
from app.models.schemas import UserCreate, UserResponse, HistoryCreate, HistoryResponse

router = APIRouter()


@router.post("/", response_model=UserResponse, status_code=201)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    existing = db.query(User).filter(User.username == user.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already taken")
    db_user = User(**user.model_dump())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get a user profile by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/{user_id}/listen", response_model=HistoryResponse, status_code=201)
def log_listen(user_id: int, body: HistoryCreate, db: Session = Depends(get_db)):
    """
    Log that a user listened to a song.
    If they've heard it before, increment the play count.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    song = db.query(Song).filter(Song.id == body.song_id).first()
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")

    existing = db.query(ListeningHistory).filter(
        ListeningHistory.user_id == user_id,
        ListeningHistory.song_id == body.song_id
    ).first()

    if existing:
        existing.play_count += 1
        db.commit()
        db.refresh(existing)
        return existing

    entry = ListeningHistory(user_id=user_id, song_id=body.song_id)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/{user_id}/history", response_model=list[HistoryResponse])
def get_history(user_id: int, db: Session = Depends(get_db)):
    """Retrieve a user's full listening history."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return db.query(ListeningHistory).filter(
        ListeningHistory.user_id == user_id
    ).order_by(ListeningHistory.listened_at.desc()).all()
