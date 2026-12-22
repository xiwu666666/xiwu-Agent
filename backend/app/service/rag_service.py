import logging
import math
import re
import threading
from collections import Counter
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.common.exceptions import BusinessException
from app.config import settings

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

# 混合检索需要全量片段做关键词（BM25）打分，缓存避免每次检索都拉取整个集合。
_corpus_lock = threading.Lock()
_corpus_cache: dict[str, tuple[list[str], list[dict]]] = {}

_LATIN_TOKEN = re.compile(r"[a-z0-9]+")


def _invalidate_corpus_cache() -> None:
    """向量库写入或删除后清空缓存，保证下一次检索使用最新片段。"""
    with _corpus_lock:
        _corpus_cache.pop(settings.CHROMA_COLLECTION, None)


def _tokenize(text: str) -> list[str]:
    """面向中英混排的轻量分词：英文按词、中文按单字+相邻双字。"""
    text = (text or "").lower()
    tokens = _LATIN_TOKEN.findall(text)
    cjk = "".join(ch for ch in text if "\u4e00" <= ch <= "\u9fff")
    tokens.extend(cjk)
    tokens.extend(cjk[i:i + 2] for i in range(len(cjk) - 1))
    return tokens


class _BM25:
    """极简 BM25 实现，无需额外依赖即可做关键词检索。"""

    def __init__(self, corpus: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = len(corpus)
        self.doc_len: list[int] = []
        self.doc_freqs: list[Counter] = []
        self.avgdl = 0.0
        self.idf: dict[str, float] = {}

        df: Counter = Counter()
        for doc in corpus:
            tokens = _tokenize(doc)
            self.doc_len.append(len(tokens))
            tf = Counter(tokens)
            self.doc_freqs.append(tf)
            for term in tf:
                df[term] += 1
            self.avgdl += len(tokens)
        self.avgdl = self.avgdl / max(1, self.corpus_size)
        n = self.corpus_size
        self.idf = {
            term: math.log(1 + (n - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score_all(self, query_tokens: list[str]) -> list[float]:
        scores = [0.0] * self.corpus_size
        for term in query_tokens:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for index, tf in enumerate(self.doc_freqs):
                freq = tf.get(term, 0)
                if freq == 0:
                    continue
                dl = self.doc_len[index]
                denom = freq + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                scores[index] += idf * freq * (self.k1 + 1) / denom
        return scores


def extract_document_text(path: Path) -> str:
    """从支持的资料文件中提取纯文本，空内容或解析失败时抛出业务异常。"""
    # 数据库记录可能存在，但磁盘文件已被手动移走。
    if not path.is_file():
        raise BusinessException(message="资料文件不存在", code=404)
    ext = path.suffix.lower()
    try:
        # 文本文件直接读取；utf-8-sig 同时接受带 BOM 和不带 BOM 的 UTF-8。
        if ext in {".txt", ".md"}:
            text = path.read_text(encoding="utf-8-sig")
        # PDF 按页提取文字，没有文字的页用空字符串连接。
        elif ext == ".pdf":
            with path.open("rb") as source:
                reader = PdfReader(source)
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
        # DOCX 读取正文段落与表格单元格，不保留排版。
        elif ext == ".docx":
            doc = Document(str(path))
            parts = [p.text for p in doc.paragraphs]
            parts.extend(
                "\t".join(cell.text for cell in row.cells)
                for table in doc.tables
                for row in table.rows
            )
            text = "\n".join(parts)
        # 只处理已约定的四种格式，旧版 .doc 也不在范围内。
        else:
            raise BusinessException(message="不支持的文档格式", code=400)
    except BusinessException:
        raise
    except Exception as exc:
        logger.exception("提取文档文字失败：%s", path.name)
        raise BusinessException(
            message="无法读取文档，请确认文件未损坏、未加密，且文本文件采用 UTF-8 编码",
            code=400,
        ) from exc

    text = text.strip()
    # 空白文档或没有文字层的扫描件不能提供文字预览。
    if not text:
        raise BusinessException(message="未能抽取到文本，空白文档或扫描件无法预览", code=400)
    return text

def _embeddings() -> OpenAIEmbeddings:
    """创建向量模型客户端；缺少密钥时在调用前给出明确错误。"""
    # 未配置密钥时先停止，避免将配置缺失误判为远程服务故障。
    if not settings.EMBEDDING_API_KEY:
        raise BusinessException(message="请先配置 EMBEDDING_API_KEY", code=500)
    return OpenAIEmbeddings(
        api_key=settings.EMBEDDING_API_KEY,
        base_url=settings.EMBEDDING_BASE_URL,
        model=settings.EMBEDDING_MODEL,
        # 兼容本节所用的 OpenAI 兼容服务，避免先按 OpenAI token 规则拆输入。
        check_embedding_ctx_length=False,
        # 一次最多提交 32 个片段，较长资料也分批调用 Embedding 接口。
        chunk_size=32,
    )

def get_vectorstore() -> Chroma:
    """连接共享的 Chroma 服务并打开课程资料集合。"""
    return Chroma(
        collection_name=settings.CHROMA_COLLECTION,
        embedding_function=_embeddings(),
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
    )

def delete_by_doc_id(doc_id: int) -> None:
    """按文档 ID 删除片段；删除操作不需要调用 Embedding 服务。"""
    store = Chroma(
        collection_name=settings.CHROMA_COLLECTION,
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
    )
    store.delete(where={"doc_id": str(doc_id)})
    _invalidate_corpus_cache()

def ingest_kb_file(path: Path, source: str, doc_id: int) -> int:
    """提取文本并写入向量库，返回实际保存的片段数。"""
    text = extract_document_text(path)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],  # 中文句读优先
    )
    chunks = splitter.split_text(text)
    # 没有片段时不能把资料标为“已入库”。
    if not chunks:
        raise BusinessException(message="资料分块后没有可入库的文字", code=400)

    metadata = {"source": source, "scope": "kb", "doc_id": str(doc_id)}
    metadatas = [metadata.copy() for _ in chunks]
    ids = [f"doc-{doc_id}-chunk-{index}" for index in range(len(chunks))]
    try:
        store = get_vectorstore()
        # 长资料分批写入，避免一次把所有片段交给模型或 Chroma。
        for offset in range(0, len(chunks), 32):
            store.add_texts(
                texts=chunks[offset:offset + 32],
                metadatas=metadatas[offset:offset + 32],
                ids=ids[offset:offset + 32],
            )
    except Exception as exc:
        logger.exception("文档向量入库失败，doc_id=%s", doc_id)
        raise BusinessException(
            message="向量入库失败，请检查 Embedding 配置及后端日志", code=500
        ) from exc
    _invalidate_corpus_cache()
    return len(chunks)


def _get_corpus(store) -> tuple[list[str], list[dict]]:
    """拉取集合全部片段与元数据，带缓存；写入/删除后会自动失效。"""
    cache_key = settings.CHROMA_COLLECTION
    with _corpus_lock:
        cached = _corpus_cache.get(cache_key)
        if cached is not None:
            return cached
    data = store.get(include=["documents", "metadatas"])
    documents = [doc or "" for doc in (data.get("documents") or [])]
    metadatas = data.get("metadatas") or [{} for _ in documents]
    with _corpus_lock:
        _corpus_cache[cache_key] = (documents, metadatas)
    return documents, metadatas


def _rrf_fuse(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """倒数排名融合：把多个排序列表合并重排，越靠前权重越高。"""
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, key in enumerate(ranked):
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)


def _items_from_keys(
        ranked: list[tuple[str, float]],
        content_to_meta: dict[str, dict],
        top_k: int,
) -> list[dict]:
    """按重排后的片段去重、清洗，输出与旧版一致的 {content, source} 结构。"""
    items: list[dict] = []
    seen: set[str] = set()
    for key, _score in ranked:
        content = key.strip()
        if not content or content in seen:
            continue
        seen.add(content)
        meta = content_to_meta.get(key) or {}
        items.append({"content": content, "source": meta.get("source", "未知来源")})
        if len(items) >= top_k:
            break
    return items


def _vector_ranked(store, question: str, k: int) -> list[str]:
    """向量检索候选，只保留排序键（正文）。"""
    ranked: list[str] = []
    for document, _score in store.similarity_search_with_score(question, k=k):
        key = document.page_content.strip()
        if key:
            ranked.append(key)
    return ranked


def _bm25_ranked(documents: list[str], question: str, k: int) -> list[str]:
    """关键词检索候选，零分（无词命中）片段不进融合。"""
    scores = _BM25(documents).score_all(_tokenize(question))
    order = sorted(range(len(documents)), key=lambda i: scores[i], reverse=True)
    ranked: list[str] = []
    for index in order:
        if scores[index] <= 0:
            break
        key = documents[index].strip()
        if key:
            ranked.append(key)
        if len(ranked) >= k:
            break
    return ranked


def _hybrid_items(store, question: str, top_k: int) -> list[dict]:
    """向量 + BM25 混合检索，RRF 融合重排后取前 top_k。"""
    documents, metadatas = _get_corpus(store)
    if not documents:
        return []
    content_to_meta: dict[str, dict] = {}
    for text, meta in zip(documents, metadatas):
        content_to_meta.setdefault(text.strip(), meta or {})

    candidate_k = max(settings.RAG_CANDIDATE_K, top_k)
    try:
        vector_ranked = _vector_ranked(store, question, candidate_k)
    except Exception:
        logger.exception("混合检索中的向量召回失败，仅使用关键词召回")
        vector_ranked = []
    bm25_ranked = _bm25_ranked(documents, question, candidate_k)

    fused = _rrf_fuse([vector_ranked, bm25_ranked], k=settings.RAG_RRF_K)
    return _items_from_keys(fused, content_to_meta, top_k)


def _vector_items(store, question: str, top_k: int) -> list[dict]:
    """纯向量 Top-K 检索，保留作为混合检索的对照基线。"""
    items: list[dict] = []
    for document in store.similarity_search(question, k=top_k):
        content = document.page_content.strip()
        if not content:
            continue
        items.append({
            "content": content,
            "source": (document.metadata or {}).get("source", "未知来源"),
        })
    return items


def search_docs(query: str, k: int | None = None, mode: str = "hybrid") -> dict:
    """检索资料片段；mode 可选 hybrid（默认）或 vector（旧版对照）。"""
    question = (query or "").strip()
    # 空白问题没有可检索的含义，直接返回输入错误，不调用向量模型。
    if not question:
        return {"ok": False, "error": "检索问题不能为空", "items": []}

    top_k = max(1, int(k or settings.RAG_TOP_K))
    try:
        store = get_vectorstore()
        if mode == "vector":
            items = _vector_items(store, question, top_k)
        else:
            items = _hybrid_items(store, question, top_k)
    except BusinessException as exc:
        return {"ok": False, "error": exc.message, "items": []}
    except Exception:
        logger.exception("检索课程资料失败")
        return {"ok": False, "error": "资料检索服务异常，请查看后端日志", "items": []}

    # 请求成功但无可用正文，区别于前面捕获的配置或服务故障。
    if not items:
        return {"ok": True, "items": [], "message": "没有检索到资料片段"}
    return {"ok": True, "items": items}



