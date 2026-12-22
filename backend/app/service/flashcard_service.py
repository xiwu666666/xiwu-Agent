import json
import logging
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.flashcard import Flashcard
from app.models.kb_document import KbDocument
from app.service.agent_service import _build_model
from app.service.document_service import document_path
from app.service.rag_service import extract_document_text

logger = logging.getLogger(__name__)

# 各记忆周期的复习间隔（天）：认识一次升一盒，遗忘回到盒 1
INTERVALS = {1: 1, 2: 2, 3: 4, 4: 7, 5: 15, 6: 30}
MASTER_BOX = 6
MAX_CONTEXT_CHARS = 8000

GEN_PROMPT = """你是课程复习助手。请严格基于下面的课程资料片段，生成 {count} 张复习卡片。

要求：
- 只使用资料中出现过的知识点，不要编造
- 问题应简短明确，答案精炼（2-3 句话以内）
- 使用简体中文

课程资料片段：
{context}

严格按以下 JSON 数组格式输出，不要输出任何其他内容：
[{{"question": "问题", "answer": "答案"}}]"""


def list_kb_documents(db: Session) -> list[dict]:
    """列出知识库中的资料，供生成卡片时选择。"""
    rows = db.query(KbDocument).order_by(KbDocument.id.desc()).all()
    return [{"id": row.id, "original_name": row.original_name} for row in rows]


def _extract_json(text: str) -> list[dict]:
    """从模型输出中提取 JSON 数组（容忍代码围栏与前后缀文本）。"""
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("模型输出中未找到 JSON 数组")
    cards = json.loads(text[start : end + 1])
    result = []
    for item in cards:
        if not isinstance(item, dict):
            continue
        question = str(item.get("question", "")).strip()
        answer = str(item.get("answer", "")).strip()
        if question and answer:
            result.append({"question": question, "answer": answer})
    return result


def _card_dict(f: Flashcard, document_name: str | None) -> dict:
    today = date.today()
    return {
        "id": f.id,
        "question": f.question,
        "answer": f.answer,
        "document_name": document_name,
        "box": f.box,
        "mastered": f.box >= MASTER_BOX,
        "review_count": f.review_count,
        "last_result": f.last_result,
        "due_date": str(f.due_date) if f.due_date else None,
        "is_due": bool(f.due_date and f.due_date <= today),
        "can_undo": f.prev_box is not None,
    }


def generate(db: Session, user_id: int, document_id: int | None, count: int) -> list[dict]:
    """基于课程资料由 LLM 生成复习卡片并保存。"""
    query = db.query(KbDocument).order_by(KbDocument.id.desc())
    docs = query.all()
    if document_id is not None:
        docs = [d for d in docs if d.id == document_id]
    if not docs:
        raise BusinessException(message="没有可用的课程资料，请先让管理员上传资料", code=400)

    # 逐份抽取文字并拼接，超长时截断，避免超出模型上下文。
    parts: list[str] = []
    total = 0
    used_doc_name = None
    for doc in docs:
        try:
            text = extract_document_text(document_path(doc.rel_path))
        except BusinessException:
            continue
        if not text:
            continue
        if total == 0:
            used_doc_name = doc.original_name
        segment = f"【{doc.original_name}】\n{text}"
        if total + len(segment) > MAX_CONTEXT_CHARS:
            remain = MAX_CONTEXT_CHARS - total
            if remain > 200:
                parts.append(segment[:remain])
            break
        parts.append(segment)
        total += len(segment)
    if not parts:
        raise BusinessException(message="无法读取课程资料文字，请检查资料文件", code=400)

    context = "\n\n".join(parts)
    try:
        llm = _build_model()
        output = llm.invoke(GEN_PROMPT.format(count=count, context=context)).content
    except Exception as exc:
        logger.exception("生成复习卡片调用模型失败")
        raise BusinessException(message="模型调用失败，请检查后端日志", code=500) from exc

    try:
        cards = _extract_json(output if isinstance(output, str) else str(output))
    except ValueError as exc:
        raise BusinessException(message=f"生成失败：{exc}", code=502) from exc
    if not cards:
        raise BusinessException(message="生成失败：模型未返回有效卡片", code=502)

    saved: list[Flashcard] = []
    for card in cards:
        row = Flashcard(
            user_id=user_id,
            document_id=document_id,
            question=card["question"],
            answer=card["answer"],
            box=1,
            due_date=date.today(),
        )
        db.add(row)
        saved.append(row)
    db.commit()
    return [_card_dict(row, used_doc_name) for row in saved]


def list_flashcards(db: Session, user_id: int) -> list[dict]:
    """当前用户的卡片列表。"""
    rows = (
        db.query(Flashcard, KbDocument.original_name)
        .outerjoin(KbDocument, Flashcard.document_id == KbDocument.id)
        .filter(Flashcard.user_id == user_id)
        .order_by(Flashcard.id.desc())
        .all()
    )
    return [_card_dict(f, name) for f, name in rows]


def _get_owned(db: Session, user_id: int, card_id: int) -> Flashcard:
    row = db.get(Flashcard, card_id)
    if row is None or row.user_id != user_id:
        raise BusinessException(message="卡片不存在", code=404)
    return row


def review(db: Session, user_id: int, card_id: int, result: str) -> dict:
    """复习打卡：known 升盒拉长间隔，fuzzy 保持明天再见，unknown 回盒 1 当天再见。"""
    if result not in ("known", "fuzzy", "unknown"):
        raise BusinessException(message="result 仅支持 known / fuzzy / unknown", code=400)
    f = _get_owned(db, user_id, card_id)
    today = date.today()
    f.prev_box = f.box
    f.prev_due = f.due_date
    f.prev_reviews = f.review_count
    f.prev_result = f.last_result
    if result == "known":
        f.box = min(f.box + 1, MASTER_BOX)
        f.due_date = today + timedelta(days=INTERVALS[f.box])
    elif result == "fuzzy":
        f.due_date = today + timedelta(days=1)
    else:
        f.box = 1
        f.due_date = today
    f.review_count += 1
    f.last_result = result
    db.commit()
    return _card_dict(f, None)


def undo(db: Session, user_id: int, card_id: int) -> dict:
    """撤销最近一次复习打卡。"""
    f = _get_owned(db, user_id, card_id)
    if f.prev_box is None:
        raise BusinessException(message="该卡片没有可撤销的复习记录", code=400)
    f.box = f.prev_box
    f.due_date = f.prev_due
    f.review_count = f.prev_reviews or 0
    f.last_result = f.prev_result
    f.prev_box = f.prev_due = f.prev_reviews = f.prev_result = None
    db.commit()
    return _card_dict(f, None)


def delete(db: Session, user_id: int, card_id: int) -> None:
    """删除卡片。"""
    f = _get_owned(db, user_id, card_id)
    db.delete(f)
    db.commit()
