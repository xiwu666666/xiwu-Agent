from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.flashcard import FlashcardGenerateRequest, FlashcardReviewRequest
from app.service import flashcard_service

router = APIRouter(prefix="/flashcards", tags=["复习卡片"])


@router.get("/documents")
def list_documents(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """生成卡片时可选的课程资料列表"""
    return Response.success(data=flashcard_service.list_kb_documents(db))


@router.post("/generate")
def generate(
        data: FlashcardGenerateRequest,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """基于课程资料由 LLM 生成复习卡片"""
    result = flashcard_service.generate(
        db, current_user.id, data.document_id, data.count
    )
    return Response.success(data=result)


@router.get("")
def list_flashcards(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """当前用户的复习卡片列表"""
    return Response.success(
        data=flashcard_service.list_flashcards(db, current_user.id)
    )


@router.post("/{card_id}/review")
def review(
        card_id: int,
        data: FlashcardReviewRequest,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """复习打卡"""
    result = flashcard_service.review(db, current_user.id, card_id, data.result)
    return Response.success(data=result)


@router.post("/{card_id}/undo")
def undo(
        card_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """撤销最近一次复习打卡"""
    result = flashcard_service.undo(db, current_user.id, card_id)
    return Response.success(data=result)


@router.delete("/{card_id}")
def delete(
        card_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """删除卡片"""
    flashcard_service.delete(db, current_user.id, card_id)
    return Response.success()
