from app.models.user import User
from app.models.course import Course
from app.models.schedule import Schedule
from app.models.study_plan import StudyPlan
from app.models.kb_document import KbDocument
from app.models.conversation import Conversation, ChatRecord
from app.models.score import Score
from app.models.assignment import Assignment
from app.models.flashcard import Flashcard


__all__ = [
    "User",
    "Course",
    "Schedule",
    "StudyPlan",
    "KbDocument",
    "Conversation",
    "ChatRecord",
    "Score",
    "Assignment",
    "Flashcard",
]