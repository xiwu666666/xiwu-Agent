from typing import Annotated

from fastapi import APIRouter, Request, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.chat import ChatRequest
from app.service import agent_service, chat_service

router = APIRouter(prefix="/chat", tags=["AI对话"])

@router.post("/ask")
async def ask(
        body: ChatRequest,
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Session = Depends(get_db),
):
    """接收问题和历史消息，返回完整的助手回答"""
    authorization = request.headers.get("Authorization") or ""
    data = await agent_service.ask(
        body.question,
        body.history,
        authorization,
        db=db,
        user_id=current_user.id,
        conversation_id=body.conversation_id,
    )
    return Response.success(data=data)

@router.post("/stream")
async def stream(
        body: ChatRequest,
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Session = Depends(get_db),
):
    authorization = request.headers.get("Authorization") or ""
    return StreamingResponse(
        # 传入异步生成器，由 StreamingResponse 逐项读取，这里不写 await。
        agent_service.stream_ask(
            body.question,
            body.history,
            authorization,
            db=db,
            user_id=current_user.id,
            conversation_id=body.conversation_id,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

@router.get("/conversations")
def list_conversations(
        current_user: Annotated[User, Depends(get_current_user)],
        db: Session = Depends(get_db),
):
    """当前用户的会话列表，最近活跃的排在前面"""
    return Response.success(data=chat_service.list_conversations(db, current_user.id))

@router.get("/conversations/{conversation_id}/messages")
def list_messages(
        conversation_id: int,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Session = Depends(get_db),
):
    """查询某个会话的历史消息"""
    return Response.success(
        data=chat_service.list_messages(db, current_user.id, conversation_id)
    )

@router.delete("/conversations/{conversation_id}")
def delete_conversation(
        conversation_id: int,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Session = Depends(get_db),
):
    """删除本人某个会话"""
    chat_service.delete_conversation(db, current_user.id, conversation_id)
    return Response.success()
