from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Flashcard(Base):
    """AI 复习卡片：基于课程资料由 LLM 生成的问答卡，带间隔重复（SRS）记忆进度。"""

    __tablename__ = "flashcards"
    __table_args__ = {"comment": "AI 复习卡片"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user.id"), nullable=False, comment="学生ID"
    )
    document_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("kb_documents.id"), nullable=True, comment="来源文档ID"
    )
    question: Mapped[str] = mapped_column(Text, nullable=False, comment="问题")
    answer: Mapped[str] = mapped_column(Text, nullable=False, comment="答案")
    # 记忆周期（Leitner 盒）1-6：认识则升盒、遗忘则回盒1；升到 6 视为已掌握
    box: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="记忆周期")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="下次复习日期")
    review_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="复习次数"
    )
    last_result: Mapped[str | None] = mapped_column(
        String(10), nullable=True, comment="最近结果 known/fuzzy/unknown"
    )
    # 上次复习前的快照（用于撤销打卡）
    prev_box: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prev_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    prev_reviews: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prev_result: Mapped[str | None] = mapped_column(String(10), nullable=True)
