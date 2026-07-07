from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from auth_utils import get_current_user
from database import get_db
from models import User
from schemas import UserOut

router = APIRouter()


@router.get("/users", response_model=list[UserOut])
def list_users(
    current_user: User = Depends(get_current_user),
    username: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if username:
        query = query.filter(User.username.contains(username))
    users = query.filter(User.id != current_user.id).all()
    return users


@router.get("/users/search", response_model=list[UserOut])
def search_users(
    username: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    users = db.query(User).filter(User.username.contains(username), User.id != current_user.id).all()
    return users
