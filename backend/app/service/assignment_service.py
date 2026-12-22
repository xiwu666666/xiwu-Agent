from datetime import datetime

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.assignment import Assignment
from app.models.course import Course
from app.models.user import User
from app.schemas.assignment import (
    AssignmentCreateRequest,
    AssignmentStatusRequest,
    AssignmentUpdateRequest,
)


def _due_text(due_at: datetime) -> str:
    return due_at.strftime("%Y-%m-%d %H:%M")


def list_my_assignments(db: Session, user_id: int) -> list[dict]:
    """当前用户的作业列表：待办在前，含剩余天数与逾期标记。"""
    rows = (
        db.query(Assignment, Course.name, Course.code)
        .outerjoin(Course, Assignment.course_id == Course.id)
        .filter(Assignment.user_id == user_id)
        .order_by(Assignment.status.desc(), Assignment.due_at.asc())
        .all()
    )
    now = datetime.now()
    result = []
    for a, cname, ccode in rows:
        days_left = round((a.due_at - now).total_seconds() / 86400, 1)
        result.append(
            {
                "id": a.id,
                "title": a.title,
                "description": a.description,
                "due_at": _due_text(a.due_at),
                "days_left": days_left,
                "overdue": a.status == "pending" and a.due_at < now,
                "status": a.status,
                "course_name": cname,
                "course_code": ccode,
            }
        )
    return result


def toggle_assignment(
        db: Session, user_id: int, assignment_id: int, data: AssignmentStatusRequest
) -> None:
    """学生完成/取消完成作业打卡。"""
    if data.status not in ("pending", "done"):
        raise BusinessException(message="状态仅支持 pending / done")
    row = db.get(Assignment, assignment_id)
    if row is None or row.user_id != user_id:
        raise BusinessException(message="作业不存在")
    row.status = data.status
    db.commit()


def list_assignments_admin(
        db: Session, username: str | None = None, status: str | None = None
) -> list[dict]:
    """管理员查看全部作业（可按账号/状态过滤）。"""
    query = (
        db.query(Assignment, User.username, User.name, Course.name, Course.code)
        .join(User, Assignment.user_id == User.id)
        .outerjoin(Course, Assignment.course_id == Course.id)
    )
    if username and username.strip():
        query = query.filter(User.username.ilike(f"%{username.strip()}%"))
    if status:
        query = query.filter(Assignment.status == status)
    rows = query.order_by(Assignment.id.desc()).all()
    return [
        {
            "id": a.id,
            "user_id": a.user_id,
            "username": uname,
            "name": ufullname,
            "course_name": cname,
            "course_code": ccode,
            "title": a.title,
            "description": a.description,
            "due_at": _due_text(a.due_at),
            "status": a.status,
        }
        for a, uname, ufullname, cname, ccode in rows
    ]


def _validate(db: Session, data: AssignmentCreateRequest) -> tuple[User, Course | None]:
    user = db.get(User, data.user_id)
    if user is None:
        raise BusinessException(message="用户不存在")
    course = None
    if data.course_id is not None:
        course = db.get(Course, data.course_id)
        if course is None:
            raise BusinessException(message="课程不存在")
    return user, course


def create_assignment(db: Session, data: AssignmentCreateRequest) -> None:
    """新增作业。"""
    if data.status not in ("pending", "done"):
        raise BusinessException(message="状态仅支持 pending / done")
    _validate(db, data)
    db.add(
        Assignment(
            user_id=data.user_id,
            course_id=data.course_id,
            title=data.title,
            description=data.description,
            due_at=data.due_at,
            status=data.status,
        )
    )
    db.commit()


def update_assignment(db: Session, assignment_id: int, data: AssignmentUpdateRequest) -> None:
    """更新作业。"""
    row = db.get(Assignment, assignment_id)
    if row is None:
        raise BusinessException(message="作业不存在")
    payload = data.model_dump(exclude_none=True)
    if "status" in payload and payload["status"] not in ("pending", "done"):
        raise BusinessException(message="状态仅支持 pending / done")
    if "user_id" in payload and db.get(User, payload["user_id"]) is None:
        raise BusinessException(message="用户不存在")
    for field, value in payload.items():
        setattr(row, field, value)
    db.commit()


def delete_assignment(db: Session, assignment_id: int) -> None:
    """删除作业。"""
    row = db.get(Assignment, assignment_id)
    if row is None:
        raise BusinessException(message="作业不存在")
    db.delete(row)
    db.commit()
