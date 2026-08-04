from datetime import datetime

from pydantic import BaseModel


class Incoming(BaseModel):
    user_id: int
    username: str | None = None
    first_name: str | None = None
    text: str


class SendMessage(BaseModel):
    text: str


class MessageOut(BaseModel):
    id: int
    sender: str
    operator_id: int | None
    text: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatOut(BaseModel):
    id: int
    status: str
    assigned_operator_id: int | None
    user_name: str
    last_message: str | None
    updated_at: datetime


class ChatDetail(BaseModel):
    id: int
    status: str
    assigned_operator_id: int | None
    user_name: str
    messages: list[MessageOut]
