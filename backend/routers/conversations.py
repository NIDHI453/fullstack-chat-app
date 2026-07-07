from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth_utils import get_current_user
from database import get_db
from models import Conversation, Message, User
from schemas import ConversationCreate, ConversationOut

router = APIRouter()


@router.get("/conversations", response_model=list[dict])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversations = db.query(Conversation).filter((Conversation.user1_id == current_user.id) | (Conversation.user2_id == current_user.id)).all()
    result = []
    for conversation in conversations:
        other_user_id = conversation.user2_id if conversation.user1_id == current_user.id else conversation.user1_id
        other_user = db.query(User).filter(User.id == other_user_id).first()
        result.append(
            {
                "id": conversation.id,
                "user1_id": conversation.user1_id,
                "user2_id": conversation.user2_id,
                "created_at": conversation.created_at,
                "other_user_id": other_user_id,
                "other_username": other_user.username if other_user else None,
            }
        )
    return result


@router.post("/conversations", response_model=ConversationOut)
def create_or_get_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.target_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot chat with yourself")

    a, b = sorted([current_user.id, payload.target_user_id])
    conversation = (
        db.query(Conversation)
        .filter(Conversation.user1_id == a, Conversation.user2_id == b)
        .first()
    )
    if conversation:
        return conversation

    new_conversation = Conversation(user1_id=a, user2_id=b)
    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)
    return new_conversation


@router.get("/conversations/{conversation_id}", response_model=dict)
def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation or (conversation.user1_id != current_user.id and conversation.user2_id != current_user.id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.timestamp.asc()).all()
    return {"conversation": conversation, "messages": messages}
