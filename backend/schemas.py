from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None


class UserOut(BaseModel):
    id: int
    username: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserOut

    model_config = ConfigDict(from_attributes=True)

    model_config = ConfigDict(from_attributes=True)


class MessageCreate(BaseModel):
    conversation_id: int
    message: Optional[str] = None
    type: str = "text"
    game_id: Optional[int] = None


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    type: str
    message: Optional[str] = None
    game_id: Optional[int] = None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    target_user_id: int


class ConversationOut(BaseModel):
    id: int
    user1_id: int
    user2_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GameOut(BaseModel):
    id: int
    name: str
    genre: str
    description: str
    image_url: str

    model_config = ConfigDict(from_attributes=True)
