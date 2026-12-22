from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column
from sqlalchemy import create_engine, DateTime
from app.config import settings
from datetime import datetime

engine = create_engine(settings.DATABASE_URL)

SessionLocal = sessionmaker(bind=engine, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="主键ID",
        sort_order=-1
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        comment="创建时间",
        sort_order=1
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
        comment="更新时间",
        sort_order=2
    )


def run_lightweight_migrations() -> None:
    """为已存在的表补充新增列（create_all 不会修改既有表结构）。"""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "courses" not in insp.get_table_names():
        return
    columns = {col["name"] for col in insp.get_columns("courses")}
    statements = []
    if "credit" not in columns:
        statements.append(
            "ALTER TABLE courses ADD COLUMN credit DOUBLE NULL COMMENT '学分'"
        )
    if "teacher" not in columns:
        statements.append(
            "ALTER TABLE courses ADD COLUMN teacher VARCHAR(50) NULL COMMENT '任课教师'"
        )
    if not statements:
        return
    with engine.connect() as conn:
        for statement in statements:
            conn.execute(text(statement))
        conn.commit()







