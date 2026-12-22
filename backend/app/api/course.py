from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session

from app.models.user import User
from app.dependencies.auth import get_current_admin
from app.database import get_db
from app.service import course_service
from app.common.response import Response
from app.schemas.course import CourseCreateRequest, CourseUpdateRequest

router = APIRouter(prefix="/courses", tags=["课程相关API接口"])

@router.get("")
def list_courses(
        keywords: str | None = Query(default=None, description="按名称/编码/简介模糊查询"),
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    data = course_service.list_courses(db, keywords)
    return Response.success(data=data)

@router.post("")
def create_course(
        data: CourseCreateRequest,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    course = course_service.create_course(db, data)
    return Response.success(data=course)

@router.put("/{course_id}")
def update_course(
        course_id: int,
        data: CourseUpdateRequest,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    course = course_service.update_course(db, course_id, data)
    return Response.success(data=course)

@router.delete("/{course_id}")
def delete_course(
        course_id: int,
        _: User = Depends(get_current_admin),
        db: Session = Depends(get_db),
):
    course = course_service.delete_course(db, course_id)
    return Response.success()



