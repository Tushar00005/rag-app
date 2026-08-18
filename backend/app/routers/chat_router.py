import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.db import get_db
from app.logging.audit import log_action
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole
from app.models.user import User
from app.schemas.chat_schema import (
    ConversationCreate,
    ConversationOut,
    ConversationDetailOut,
    MessageCreate,
    MessageOut,
)
from app.services.chat_service import answer_question, serialize_sources, ChatServiceError

router = APIRouter(prefix="/conversations", tags=["Chat"])


def _message_to_out(message: Message) -> MessageOut:
    sources = json.loads(message.sources) if message.sources else []
    return MessageOut(
        id=message.id,
        role=message.role.value if hasattr(message.role, "value") else message.role,
        content=message.content,
        sources=sources,
        created_at=message.created_at,
    )


def _get_owned_conversation(db: Session, conversation_id: int, user_id: int) -> Conversation:
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    if conversation.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this conversation.")
    return conversation


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = Conversation(user_id=current_user.id, title=payload.title or "New Conversation")
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("", response_model=list[ConversationOut])
def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(conversation_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_owned_conversation(db, conversation_id, current_user.id)
    return ConversationDetailOut(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[_message_to_out(m) for m in conversation.messages],
    )


@router.post("/{conversation_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_message(conversation_id: int, payload: MessageCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_owned_conversation(db, conversation_id, current_user.id)

    user_message = Message(conversation_id=conversation.id, role=MessageRole.USER, content=payload.content)
    db.add(user_message)
    db.commit()

    try:
        answer, chunks = answer_question(db, current_user.id, payload.content)
        sources_json = serialize_sources(chunks)
    except ChatServiceError as exc:
        log_action(db, current_user.id, "chat_query", "error", str(exc))
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Could not generate an answer right now. Please try again.")

    assistant_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=answer,
        sources=sources_json,
    )
    db.add(assistant_message)

    # Auto-title new conversations from the first user question.
    if conversation.title == "New Conversation":
        conversation.title = payload.content[:60]

    db.commit()
    db.refresh(assistant_message)

    log_action(db, current_user.id, "chat_query", "success", f"conversation_id={conversation.id}")
    return _message_to_out(assistant_message)


@router.delete("/{conversation_id}", status_code=status.HTTP_200_OK)
def delete_conversation(conversation_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = _get_owned_conversation(db, conversation_id, current_user.id)
    db.delete(conversation)
    db.commit()
    log_action(db, current_user.id, "conversation_delete", "success", f"conversation_id={conversation_id}")
    return {"message": "Conversation deleted successfully."}
