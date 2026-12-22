from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatMessage(BaseModel):
    """历史消息：用户消息或者助手消息"""

    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    """一次提问的请求"""

    question: str = Field(min_length=1, description="用户问题")
    history: list[ChatMessage] = Field(default_factory=list)
    conversation_id: int | None = Field(default=None, description="会话ID，新会话不传")


class ConversationResponse(BaseModel):
    """对话会话"""

    id: int
    title: str
    create_time: datetime | None = None
    update_time: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ChatRecordResponse(BaseModel):
    """对话消息"""

    id: int
    role: str
    content: str
    create_time: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
