from fastapi import APIRouter, Header, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config, models
from ..db import get_session
from ..schemas import Incoming

router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/incoming")
def incoming(
    body: Incoming,
    x_internal_token: str = Header(...),
    db: Session = Depends(get_session),
):
    if x_internal_token != config.INTERNAL_TOKEN:
        raise HTTPException(403, "bad internal token")

    user = db.get(models.User, body.user_id)
    if user is None:
        user = models.User(
            id=body.user_id, username=body.username, first_name=body.first_name
        )
        db.add(user)

    chat = db.scalar(
        select(models.Chat)
        .where(models.Chat.user_id == body.user_id)
        .where(models.Chat.status != models.CLOSED)
        .order_by(models.Chat.id.desc())
    )
    if chat is None:
        chat = models.Chat(user_id=body.user_id)
        db.add(chat)
        db.flush()

    chat.updated_at = models.now()
    db.add(models.Message(chat_id=chat.id, sender="user", text=body.text))
    db.commit()
    return {"chat_id": chat.id}
