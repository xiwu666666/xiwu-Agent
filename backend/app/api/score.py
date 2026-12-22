from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.score import ScoreCreateRequest, ScoreUpdateRequest
from app.service import score_service

router = APIRouter(prefix="/scores", tags=["成绩相关API接口"])


@router.get("/me")
def my_scores(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """当前用户的成绩明细与绩点汇总"""
    return Response.success(data=score_service.get_score_summary(db, current_user.id))


@router.get("")
def list_scores(
        username: str | None = Query(default=None, description="按账号模糊查询"),
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """管理员查看全部成绩"""
    return Response.success(data=score_service.list_scores_admin(db, username))


@router.post("")
def create_score(
        data: ScoreCreateRequest,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """新增成绩（同一课程已存在则覆盖）"""
    score_service.create_score(db, data)
    return Response.success()


@router.put("/{score_id}")
def update_score(
        score_id: int,
        data: ScoreUpdateRequest,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """修改成绩"""
    score_service.update_score(db, score_id, data)
    return Response.success()


@router.delete("/{score_id}")
def delete_score(
        score_id: int,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """删除成绩"""
    score_service.delete_score(db, score_id)
    return Response.success()
