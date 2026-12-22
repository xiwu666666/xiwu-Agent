from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Assignment(Base):
    """作业/截止日期（DDL）。"""

    __tablename__ = "assignments"
    __table_args__ = {"comment": "作业/截止日期"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user.id"), nullable=False, comment="学生ID"
    )
    course_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("courses.id"), nullable=True, comment="课程ID"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="标题")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="描述")
    due_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="截止时间")
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", comment="状态：pending/done"
    )
