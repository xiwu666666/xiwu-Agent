from pydantic import BaseModel, Field


class ScoreCreateRequest(BaseModel):
    """新增/覆盖成绩。"""

    user_id: int
    course_id: int
    score: float = Field(ge=0, le=100, description="成绩（0-100）")


class ScoreUpdateRequest(BaseModel):
    """修改成绩。"""

    score: float = Field(ge=0, le=100, description="成绩（0-100）")
