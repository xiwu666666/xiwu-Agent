from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.assignment import (
    AssignmentCreateRequest,
    AssignmentStatusRequest,
    AssignmentUpdateRequest,
)
from app.service import assignment_service

router = APIRouter(prefix="/assignments", tags=["作业相关API接口"])


@router.get("")
def my_assignments(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """当前用户的作业列表"""
    return Response.success(
        data=assignment_service.list_my_assignments(db, current_user.id)
    )


@router.put("/{assignment_id}/status")
def toggle_assignment(
        assignment_id: int,
        data: AssignmentStatusRequest,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    """学生完成/取消完成作业"""
    assignment_service.toggle_assignment(db, current_user.id, assignment_id, data)
    return Response.success()


@router.get("/all")
def list_assignments(
        username: str | None = Query(default=None, description="按账号模糊查询"),
        status: str | None = Query(default=None, description="pending / done"),
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """管理员查看全部作业"""
    return Response.success(
        data=assignment_service.list_assignments_admin(db, username, status)
    )


@router.post("")
def create_assignment(
        data: AssignmentCreateRequest,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """新增作业"""
    assignment_service.create_assignment(db, data)
    return Response.success()


@router.put("/{assignment_id}")
def update_assignment(
        assignment_id: int,
        data: AssignmentUpdateRequest,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """更新作业"""
    assignment_service.update_assignment(db, assignment_id, data)
    return Response.success()


@router.delete("/{assignment_id}")
def delete_assignment(
        assignment_id: int,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    """删除作业"""
    assignment_service.delete_assignment(db, assignment_id)
    return Response.success()
