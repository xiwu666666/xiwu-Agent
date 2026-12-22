from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = {"comment": "课程助手对话会话"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user.id"), nullable=False, comment="用户ID"
    )
    title: Mapped[str] = mapped_column(
        String(100), nullable=False, default="新对话", comment="会话标题"
    )


class ChatRecord(Base):
    __tablename__ = "chat_records"
    __table_args__ = {"comment": "课程助手对话消息"}

    conversation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("conversations.id"),
        nullable=False,
        index=True,
        comment="会话ID",
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="角色：user-用户，assistant-助手"
    )
    content: Mapped[str] = mapped_column(
        Text, nullable=False, comment="消息内容"
    )
