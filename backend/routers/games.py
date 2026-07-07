from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Game
from schemas import GameOut

router = APIRouter()


@router.get("/games", response_model=list[GameOut])
def list_games(db: Session = Depends(get_db)):
    return db.query(Game).all()
