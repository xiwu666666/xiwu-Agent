from datetime import datetime

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.conversation import ChatRecord, Conversation
from app.schemas.chat import ChatRecordResponse, ConversationResponse


def _make_title(question: str) -> str:
    """用问题首句生成会话标题，长度限制 30 字。"""
    title = question.strip().replace("\n", " ").replace("\r", " ")
    if not title:
        return "新对话"
    return title if len(title) <= 30 else title[:30]


def _get_owned_conversation(db: Session, user_id: int, conversation_id: int) -> Conversation:
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .first()
    )
    if conv is None:
        raise BusinessException(message="会话不存在或无权访问")
    return conv


def list_conversations(db: Session, user_id: int) -> list[ConversationResponse]:
    """查询当前用户的会话列表，最近活跃的排在前面。"""
    rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.update_time.desc())
        .all()
    )
    return [ConversationResponse.model_validate(row) for row in rows]


def list_messages(db: Session, user_id: int, conversation_id: int) -> list[ChatRecordResponse]:
    """查询某个会话的消息，按时间正序返回。"""
    _get_owned_conversation(db, user_id, conversation_id)
    rows = (
        db.query(ChatRecord)
        .filter(ChatRecord.conversation_id == conversation_id)
        .order_by(ChatRecord.id.asc())
        .all()
    )
    return [ChatRecordResponse.model_validate(row) for row in rows]


def load_history_for_agent(
        db: Session,
        user_id: int,
        conversation_id: int,
        max_turns: int,
) -> list[dict]:
    """按会话 ID 读取历史供模型使用，滑动窗口只保留最近 max_turns 轮。

    记录按「用户、助手」成对写入，最新一条是助手回复，因此从末尾截取
    max_turns * 2 条即可得到完整的最近若干轮，避免历史无限增长撑爆上下文。
    """
    _get_owned_conversation(db, user_id, conversation_id)
    rows = (
        db.query(ChatRecord)
        .filter(ChatRecord.conversation_id == conversation_id)
        .order_by(ChatRecord.id.asc())
        .all()
    )
    if max_turns and max_turns > 0 and len(rows) > max_turns * 2:
        rows = rows[-(max_turns * 2):]
    return [{"role": row.role, "content": row.content} for row in rows]


def delete_conversation(db: Session, user_id: int, conversation_id: int) -> None:
    """删除本人某个会话及其全部消息。"""
    conv = _get_owned_conversation(db, user_id, conversation_id)
    db.query(ChatRecord).filter(ChatRecord.conversation_id == conversation_id).delete()
    db.delete(conv)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise


def save_turn(
        db: Session,
        user_id: int,
        conversation_id: int | None,
        question: str,
        answer: str,
) -> int:
    """保存一轮问答到会话并返回会话ID；新会话用问题首句作标题。"""
    if conversation_id is None:
        conv = Conversation(user_id=user_id, title=_make_title(question))
        db.add(conv)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(conv)
    else:
        conv = _get_owned_conversation(db, user_id, conversation_id)

    # 追加消息时顺带刷新会话活跃时间，保证列表按最近使用排序
    conv.update_time = datetime.now()
    db.add(ChatRecord(conversation_id=conv.id, role="user", content=question))
    db.add(ChatRecord(conversation_id=conv.id, role="assistant", content=answer))
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return conv.id
