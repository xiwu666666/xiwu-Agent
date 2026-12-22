from sqlalchemy.orm import Session

from app.models.assignment import Assignment
from app.models.conversation import ChatRecord, Conversation
from app.models.kb_document import KbDocument
from app.models.schedule import Schedule
from app.models.study_plan import StudyPlan
from app.service.score_service import get_score_summary


def get_my_stats(db: Session, user_id: int) -> dict:
    """当前用户的学习行为与学业数据汇总。"""
    conversations = (
        db.query(Conversation).filter(Conversation.user_id == user_id).count()
    )
    conv_ids = [
        cid
        for (cid,) in db.query(Conversation.id)
        .filter(Conversation.user_id == user_id)
        .all()
    ]
    messages = (
        db.query(ChatRecord).filter(ChatRecord.conversation_id.in_(conv_ids)).count()
        if conv_ids
        else 0
    )

    pending_q = db.query(Assignment).filter(
        Assignment.user_id == user_id, Assignment.status == "pending"
    )
    pending_assignments = pending_q.count()
    next_due = pending_q.order_by(Assignment.due_at.asc()).first()

    return {
        "conversations": conversations,
        "messages": messages,
        "documents": db.query(KbDocument).count(),
        "schedules": db.query(Schedule).filter(Schedule.user_id == user_id).count(),
        "plans": db.query(StudyPlan).filter(StudyPlan.user_id == user_id).count(),
        "pending_assignments": pending_assignments,
        "next_due_at": next_due.due_at.strftime("%Y-%m-%d %H:%M") if next_due else None,
        "score_summary": get_score_summary(db, user_id),
    }
