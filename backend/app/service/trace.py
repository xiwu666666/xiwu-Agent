"""Agent 每轮调用的轨迹与耗时记录。

TurnTracer 作为 LangChain 回调，捕获一轮对话中的每一次模型调用与工具调用，
记录耗时并输出结构化日志，最终可随响应返回给前端展示。
"""
from __future__ import annotations

import logging
import time
from typing import Any

from langchain_core.callbacks import AsyncCallbackHandler

logger = logging.getLogger(__name__)


def _model_name(serialized: dict[str, Any]) -> str:
    """从模型序列化信息中提取可读的模型名。"""
    kwargs = serialized.get("kwargs") or {}
    model = kwargs.get("model")
    if model:
        return str(model)
    name = serialized.get("name")
    if name:
        return str(name)
    ids = serialized.get("id")
    if isinstance(ids, list) and ids:
        return str(ids[-1])
    return "llm"


class TurnTracer(AsyncCallbackHandler):
    """记录一轮对话中模型与工具调用的耗时轨迹。"""

    def __init__(self, turn_id: str):
        self.turn_id = turn_id
        self._started = time.perf_counter()
        self._pending_llm: dict[str, tuple[str, float]] = {}
        self._pending_tool: dict[str, tuple[str, float]] = {}
        self.steps: list[dict[str, Any]] = []

    async def on_llm_start(self, serialized, prompts, *, run_id, **kwargs):
        self._pending_llm[str(run_id)] = (_model_name(serialized), time.perf_counter())

    async def on_llm_end(self, response, *, run_id, **kwargs):
        pending = self._pending_llm.pop(str(run_id), None)
        if pending is None:
            return
        name, start = pending
        self._append("llm", name, start)

    async def on_tool_start(self, serialized, input_str, *, run_id, **kwargs):
        name = serialized.get("name") or "unknown_tool"
        self._pending_tool[str(run_id)] = (name, time.perf_counter())

    async def on_tool_end(self, output, *, run_id, **kwargs):
        pending = self._pending_tool.pop(str(run_id), None)
        if pending is None:
            return
        name, start = pending
        self._append("tool", name, start)

    def _append(self, kind: str, name: str, start: float) -> None:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        self.steps.append({"type": kind, "name": name, "duration_ms": duration_ms})
        logger.info(
            "trace step turn=%s type=%s name=%s duration_ms=%s",
            self.turn_id, kind, name, duration_ms,
        )

    def to_dict(self) -> dict[str, Any]:
        """输出整轮轨迹汇总，供接口返回或日志落盘。"""
        return {
            "turn_id": self.turn_id,
            "duration_ms": round((time.perf_counter() - self._started) * 1000, 2),
            "steps": self.steps,
        }
