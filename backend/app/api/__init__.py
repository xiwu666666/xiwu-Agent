from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.user import router as user_router
from app.api.files import router as files_router
from app.api.course import router as course_router
from app.api.schedule import router as schedule_router
from app.api.study_plan import router as study_plan_router
from app.api.mcp import router as mcp_router
from app.api.chat import router as chat_router
from app.api.document import router as document_router
from app.api.score import router as score_router
from app.api.assignment import router as assignment_router
from app.api.flashcard import router as flashcard_router
from app.api.stats import router as stats_router



api = APIRouter(prefix="/api")

api.include_router(auth_router)
api.include_router(user_router)
api.include_router(files_router)
api.include_router(course_router)
api.include_router(schedule_router)
api.include_router(study_plan_router)
api.include_router(chat_router)
api.include_router(document_router)
api.include_router(score_router)
api.include_router(assignment_router)
api.include_router(flashcard_router)
api.include_router(stats_router)


