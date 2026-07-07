import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Game
from routers import auth, conversations, games, messages, users

Base.metadata.create_all(bind=engine)

app = FastAPI(title="1:1 Chat App")
allowed_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://127.0.0.1:5173,http://127.0.0.1:5174,http://localhost:5173,http://localhost:5174",
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Support both the root routes and the /api-prefixed routes used by the frontend.
app.include_router(auth.router)
app.include_router(auth.router, prefix="/api")
app.include_router(users.router)
app.include_router(users.router, prefix="/api")
app.include_router(conversations.router)
app.include_router(conversations.router, prefix="/api")
app.include_router(messages.router)
app.include_router(messages.router, prefix="/api")
app.include_router(games.router)
app.include_router(games.router, prefix="/api")


def seed_games(db: Session):
    if db.query(Game).first():
        return
    games = [
        Game(name="Minecraft", genre="Sandbox", description="Build and explore blocky worlds.", image_url="https://images.unsplash.com/photo-1511512578047-dfb367046420?auto=format&fit=crop&w=900&q=80"),
        Game(name="PUBG", genre="Battle Royale", description="Survive in a shrinking battlefield.", image_url="https://images.unsplash.com/photo-1542751371-adc38448a05e?auto=format&fit=crop&w=900&q=80"),
        Game(name="GTA V", genre="Action", description="Live a criminal life in Los Santos.", image_url="https://images.unsplash.com/photo-1511882150382-421056c89033?auto=format&fit=crop&w=900&q=80"),
        Game(name="Valorant", genre="FPS", description="Tactical team-based shooter.", image_url="https://images.unsplash.com/photo-1526379095098-d400fd0bf935?auto=format&fit=crop&w=900&q=80"),
        Game(name="Among Us", genre="Social Deduction", description="Find the imposter in a crew.", image_url="https://images.unsplash.com/photo-1511512578047-dfb367046420?auto=format&fit=crop&w=900&q=80"),
        Game(name="Elden Ring", genre="Action RPG", description="Explore a vast fantasy world.", image_url="https://images.unsplash.com/photo-1511512578047-dfb367046420?auto=format&fit=crop&w=900&q=80"),
    ]
    db.add_all(games)
    db.commit()


@app.on_event("startup")
def startup_event():
    db = next(get_db())
    seed_games(db)
    db.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/health")
def api_health():
    return health()
