from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.course import Course
from app.models.score import Score, score_to_gpa_point
from app.models.user import User
from app.schemas.score import ScoreCreateRequest, ScoreUpdateRequest


def _credit_or_default(credit) -> float:
    """没有配置学分时按等权（1.0）参与加权。"""
    return float(credit) if credit is not None else 1.0


def get_score_summary(db: Session, user_id: int) -> dict:
    """当前用户的成绩明细与绩点汇总（加权 GPA / 平均分 / 最弱科目）。"""
    rows = (
        db.query(Score, Course.name, Course.code, Course.credit)
        .join(Course, Score.course_id == Course.id)
        .filter(Score.user_id == user_id)
        .order_by(Score.id.desc())
        .all()
    )
    courses = [
        {
            "id": s.id,
            "course_name": name,
            "course_code": code,
            "credit": float(credit) if credit is not None else None,
            "score": s.score,
            "gpa_point": score_to_gpa_point(s.score),
        }
        for s, name, code, credit in rows
    ]
    if not courses:
        return {"gpa": None, "average": None, "weakest": None, "courses": []}

    credits = [_credit_or_default(item["credit"]) for item in courses]
    total_credit = sum(credits)
    gpa = round(
        sum(item["gpa_point"] * c for item, c in zip(courses, credits)) / total_credit, 2
    )
    average = round(
        sum(item["score"] * c for item, c in zip(courses, credits)) / total_credit, 1
    )
    weakest = min(courses, key=lambda item: item["score"])
    return {
        "gpa": gpa,
        "average": average,
        "weakest": {"course_name": weakest["course_name"], "score": weakest["score"]},
        "courses": courses,
    }


def list_scores_admin(db: Session, username: str | None = None) -> list[dict]:
    """管理员查看全部成绩（可按账号模糊过滤）。"""
    query = (
        db.query(Score, User.username, User.name, Course.name, Course.code)
        .join(User, Score.user_id == User.id)
        .join(Course, Score.course_id == Course.id)
    )
    if username and username.strip():
        query = query.filter(User.username.ilike(f"%{username.strip()}%"))
    rows = query.order_by(Score.id.desc()).all()
    return [
        {
            "id": s.id,
            "user_id": s.user_id,
            "username": uname,
            "name": ufullname,
            "course_name": cname,
            "course_code": ccode,
            "score": s.score,
            "gpa_point": score_to_gpa_point(s.score),
        }
        for s, uname, ufullname, cname, ccode in rows
    ]


def create_score(db: Session, data: ScoreCreateRequest) -> None:
    """新增成绩；同一用户同一课程已存在时覆盖。"""
    if db.get(User, data.user_id) is None:
        raise BusinessException(message="用户不存在")
    if db.get(Course, data.course_id) is None:
        raise BusinessException(message="课程不存在")
    existing = (
        db.query(Score)
        .filter(Score.user_id == data.user_id, Score.course_id == data.course_id)
        .first()
    )
    if existing:
        existing.score = data.score
    else:
        db.add(
            Score(user_id=data.user_id, course_id=data.course_id, score=data.score)
        )
    db.commit()


def update_score(db: Session, score_id: int, data: ScoreUpdateRequest) -> None:
    """修改成绩。"""
    row = db.get(Score, score_id)
    if row is None:
        raise BusinessException(message="成绩不存在")
    row.score = data.score
    db.commit()


def delete_score(db: Session, score_id: int) -> None:
    """删除成绩。"""
    row = db.get(Score, score_id)
    if row is None:
        raise BusinessException(message="成绩不存在")
    db.delete(row)
    db.commit()
