from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.service import stats_service

router = APIRouter(prefix="/stats", tags=["学习数据"])


@router.get("/me")
def my_stats(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """当前用户的学习数据汇总"""
    return Response.success(data=stats_service.get_my_stats(db, current_user.id))
