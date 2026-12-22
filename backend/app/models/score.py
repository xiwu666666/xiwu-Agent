from sqlalchemy import ForeignKey, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Score(Base):
    """课程成绩（百分制），用于绩点统计。"""

    __tablename__ = "scores"
    __table_args__ = {"comment": "课程成绩"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user.id"), nullable=False, comment="学生ID"
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id"), nullable=False, comment="课程ID"
    )
    score: Mapped[float] = mapped_column(Float, nullable=False, comment="成绩（0-100）")


def score_to_gpa_point(score: float) -> float:
    """百分制成绩 → 4.0 绩点（标准换算表）。"""
    if score >= 90:
        return 4.0
    if score >= 85:
        return 3.7
    if score >= 82:
        return 3.3
    if score >= 78:
        return 3.0
    if score >= 75:
        return 2.7
    if score >= 72:
        return 2.3
    if score >= 68:
        return 2.0
    if score >= 64:
        return 1.5
    if score >= 60:
        return 1.0
    return 0.0
