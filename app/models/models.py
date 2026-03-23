from sqlalchemy import Column, Integer, String, Float, UniqueConstraint
from app.database import Base


class Song(Base):
    __tablename__ = "songs"
    __table_args__ = (
        UniqueConstraint('title', 'artist', name='uq_title_artist'),
    )

    id           = Column(Integer, primary_key=True, index=True)
    title        = Column(String,  nullable=False)
    artist       = Column(String,  nullable=False)
    genre        = Column(String,  nullable=False)
    mood         = Column(String,  nullable=False)
    tempo        = Column(Float,   nullable=False)
    energy       = Column(Float,   nullable=False)
    danceability = Column(Float,   nullable=False)
    valence      = Column(Float,   nullable=False)
    popularity   = Column(Integer, default=50)

    # Spotify fields (optional)
    spotify_id  = Column(String, nullable=True, unique=True)
    album_art   = Column(String, nullable=True)
    album       = Column(String, nullable=True)
    spotify_url = Column(String, nullable=True)