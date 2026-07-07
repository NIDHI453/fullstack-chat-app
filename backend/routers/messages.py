from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from auth_utils import get_current_user, verify_access_token
from database import SessionLocal, get_db
from models import Conversation, Message, User
from schemas import MessageCreate, MessageOut

router = APIRouter()
manager = None


def get_manager():
    global manager
    if manager is None:
        manager = ConnectionManager()
    return manager


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[int, list[WebSocket]] = {}

    async def connect(self, conversation_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(conversation_id, []).append(websocket)

    def disconnect(self, conversation_id: int, websocket: WebSocket):
        if conversation_id in self.active_connections:
            self.active_connections[conversation_id].remove(websocket)
            if not self.active_connections[conversation_id]:
                del self.active_connections[conversation_id]

    async def broadcast(self, conversation_id: int, message: dict):
        for connection in list(self.active_connections.get(conversation_id, [])):
            try:
                await connection.send_json(message)
            except RuntimeError:
                self.disconnect(conversation_id, connection)


def get_user_from_token(token: str, db: Session) -> User:
    token_data = verify_access_token(token)
    user = db.query(User).filter(User.username == token_data.username).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user


def validate_message_payload(payload: MessageCreate):
    if payload.type == "game" and not payload.game_id:
        raise HTTPException(status_code=400, detail="game_id is required for game messages")
    if payload.type == "text" and not payload.message:
        raise HTTPException(status_code=400, detail="message is required for text messages")


@router.post("/messages", response_model=MessageOut)
def send_message(
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validate_message_payload(payload)
    message = Message(
        conversation_id=payload.conversation_id,
        sender_id=current_user.id,
        type=payload.type,
        message=payload.message,
        game_id=payload.game_id,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


@router.get("/messages/conversations/{conversation_id}", response_model=list[MessageOut])
def get_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation or (conversation.user1_id != current_user.id and conversation.user2_id != current_user.id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.timestamp.asc()).all()
    return messages


@router.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: int):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    db = SessionLocal()
    try:
        user = get_user_from_token(token, db)
        conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conversation or (conversation.user1_id != user.id and conversation.user2_id != user.id):
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        manager = get_manager()
        await manager.connect(conversation_id, websocket)

        try:
            while True:
                data = await websocket.receive_json()
                payload = MessageCreate(**data)
                validate_message_payload(payload)
                message = Message(
                    conversation_id=conversation_id,
                    sender_id=user.id,
                    type=payload.type,
                    message=payload.message,
                    game_id=payload.game_id,
                )
                db.add(message)
                db.commit()
                db.refresh(message)
                await manager.broadcast(conversation_id, {
                    "id": message.id,
                    "conversation_id": message.conversation_id,
                    "sender_id": message.sender_id,
                    "type": message.type,
                    "message": message.message,
                    "game_id": message.game_id,
                    "timestamp": message.timestamp.isoformat(),
                })
        except WebSocketDisconnect:
            manager.disconnect(conversation_id, websocket)
    finally:
        db.close()
