from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text, Float
from app.database import Base

class Course(Base):
    __tablename__ = 'courses'
    __table_args__ = {"comment": "课程信息"}

    name: Mapped[str] = mapped_column(String(100), comment="课程名称", nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, comment="课程代码",nullable=True)
    teacher: Mapped[str | None] = mapped_column(String(50), comment="任课教师", nullable=True)
    credit: Mapped[float | None] = mapped_column(Float, comment="学分", nullable=True)
    description : Mapped[str | None] = mapped_column(Text, comment="课程简介",nullable=True)
    status : Mapped[int] = mapped_column(default=1, comment="状态：0-停用，1-正常")
