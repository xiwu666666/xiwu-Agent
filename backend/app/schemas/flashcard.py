from pydantic import BaseModel, Field


class FlashcardGenerateRequest(BaseModel):
    """生成复习卡片请求。"""

    document_id: int | None = Field(default=None, description="不传则使用全部资料")
    count: int = Field(default=5, ge=1, le=15, description="生成卡片数量")


class FlashcardReviewRequest(BaseModel):
    """复习打卡请求。"""

    result: str  # known / fuzzy / unknown
