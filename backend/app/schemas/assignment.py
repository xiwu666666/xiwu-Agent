from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssignmentCreateRequest(BaseModel):
    """新增作业。"""

    user_id: int
    course_id: int | None = None
    title: str = Field(min_length=1, description="标题")
    description: str | None = None
    due_at: datetime
    status: str = "pending"

    model_config = ConfigDict(str_strip_whitespace=True)


class AssignmentUpdateRequest(BaseModel):
    """更新作业。"""

    user_id: int | None = None
    course_id: int | None = None
    title: str | None = None
    description: str | None = None
    due_at: datetime | None = None
    status: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class AssignmentStatusRequest(BaseModel):
    """更新作业状态（打卡）。"""

    status: str
