from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import models, telegram
from ..auth import operator
from ..db import get_session
from ..schemas import ChatDetail, ChatOut, MessageOut, SendMessage

router = APIRouter(prefix="/chats", tags=["operator"])


def _name(user: models.User) -> str:
    return user.first_name or (f"@{user.username}" if user.username else str(user.id))


@router.get("", response_model=list[ChatOut])
def list_chats(
    status: str | None = Query(None),
    op: int = Depends(operator),
    db: Session = Depends(get_session),
):
    q = select(models.Chat).order_by(models.Chat.updated_at.desc())
    if status:
        q = q.where(models.Chat.status == status)

    out = []
    for chat in db.scalars(q):
        last = chat.messages[-1].text if chat.messages else None
        out.append(
            ChatOut(
                id=chat.id,
                status=chat.status,
                assigned_operator_id=chat.assigned_operator_id,
                user_name=_name(chat.user),
                last_message=last,
                updated_at=chat.updated_at,
            )
        )
    return out


@router.get("/{chat_id}", response_model=ChatDetail)
def get_chat(
    chat_id: int,
    after: int = 0,
    op: int = Depends(operator),
    db: Session = Depends(get_session),
):
    chat = db.get(models.Chat, chat_id)
    if chat is None:
        raise HTTPException(404, "no such chat")
    msgs = [m for m in chat.messages if m.id > after]
    return ChatDetail(
        id=chat.id,
        status=chat.status,
        assigned_operator_id=chat.assigned_operator_id,
        user_name=_name(chat.user),
        messages=[MessageOut.model_validate(m) for m in msgs],
    )


@router.post("/{chat_id}/claim")
def claim(chat_id: int, op: int = Depends(operator), db: Session = Depends(get_session)):
    res = db.execute(
        update(models.Chat)
        .where(models.Chat.id == chat_id)
        .where(models.Chat.assigned_operator_id.is_(None))
        .values(assigned_operator_id=op, status=models.IN_PROGRESS)
    )
    db.commit()
    if res.rowcount == 0:
        chat = db.get(models.Chat, chat_id)
        if chat is None:
            raise HTTPException(404, "no such chat")
        if chat.assigned_operator_id == op:
            return {"ok": True}
        raise HTTPException(409, "already taken by another operator")
    return {"ok": True}


@router.post("/{chat_id}/release")
def release(chat_id: int, op: int = Depends(operator), db: Session = Depends(get_session)):
    chat = _owned(db, chat_id, op)
    chat.assigned_operator_id = None
    if chat.status == models.IN_PROGRESS:
        chat.status = models.OPEN
    db.commit()
    return {"ok": True}


@router.post("/{chat_id}/messages", response_model=MessageOut)
async def send(
    chat_id: int,
    body: SendMessage,
    op: int = Depends(operator),
    db: Session = Depends(get_session),
):
    chat = _owned(db, chat_id, op)
    if chat.status == models.CLOSED:
        raise HTTPException(409, "chat is closed")

    msg = models.Message(chat_id=chat.id, sender="operator", operator_id=op, text=body.text)
    db.add(msg)
    chat.updated_at = models.now()
    db.commit()

    await telegram.send_to_user(chat.user_id, body.text)
    return MessageOut.model_validate(msg)


@router.post("/{chat_id}/close")
def close(chat_id: int, op: int = Depends(operator), db: Session = Depends(get_session)):
    chat = _owned(db, chat_id, op)
    chat.status = models.CLOSED
    db.commit()
    return {"ok": True}


def _owned(db: Session, chat_id: int, op: int) -> models.Chat:
    chat = db.get(models.Chat, chat_id)
    if chat is None:
        raise HTTPException(404, "no such chat")
    if chat.assigned_operator_id != op:
        raise HTTPException(403, "claim the chat first")
    return chat
