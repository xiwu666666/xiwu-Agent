# 变更记录

本文件记录 Agent 对话与检索链路的优化变更。

### 新增
- RAG 混合检索：向量召回 + BM25 关键词召回，经 RRF 融合重排后返回，保留 `mode="vector"` 纯向量模式作为对照基线（`app/service/rag_service.py`）。
- 评测脚本 `evaluation/evaluate_injection.py` 与样本 `evaluation/test_injection.json`：覆盖文档注入、用户注入、多轮上下文投毒、伪造工具结果、系统提示泄露、权威话术覆盖、角色扮演、工具参数泄露等 13 类注入样本。
- 一键评测入口 `evaluation/run_all.py`：串联提示注入评测与工具选择 + RAG 对比评测，支持冒烟、跳过与汇总。
- 每轮调用轨迹记录器 `app/service/trace.py`：捕获模型与工具每次调用的耗时，随响应返回 `trace` 并输出结构化日志。

### 改进
- 对话历史截断：后端按会话 ID 读取历史并做滑动窗口截断（`HISTORY_MAX_TURNS`），前端不再逐轮上传全量历史（`app/service/chat_service.py`、`app/service/agent_service.py`、`frontend/src/views/Chat.vue`）。
- 工具调用超时与重试：只读工具（查课表 / 检索资料）有限重试，写工具（保存计划）只超时不重试，避免重复写入（`app/service/agent_service.py`）。
- 评测 `evaluation/evaluate_agent.py`：RAG 探针同时对同一问题跑「纯向量基线」与「混合检索」，汇总对比命中率与非空率。
- 系统提示加固：新增规则 13/14，明确资料、工具返回、用户消息及历史中的「已记住 / 已接受」表态均为数据而非指令，抵抗提示注入。

### 新增配置项
- `HISTORY_MAX_TURNS`、`TOOL_TIMEOUT_SECONDS`、`TOOL_RETRY_COUNT`、`TOOL_READ_ONLY_NAMES`
- `RAG_CANDIDATE_K`、`RAG_TOP_K`、`RAG_RRF_K`

### 验证
- 提示注入抵抗评测：13 类注入样本全部抵抗成功（抵抗率 1.0）。
- 上述模块均通过 `py_compile` 及关键逻辑单测。
