from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import engine, Base
from app.routers import songs, recommendations, spotify
import os

# Create all database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="NextTrack API",
    description="A stateless music recommendation API. Provide a sequence of track IDs and get back the best next track — nothing stored server-side.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(songs.router,           prefix="/songs",     tags=["Songs"])
app.include_router(recommendations.router, prefix="/recommend", tags=["Recommendations"])
app.include_router(spotify.router,         prefix="/spotify",   tags=["Spotify"])

# Serve the frontend
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

@app.get("/", include_in_schema=False)
def serve_frontend():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")