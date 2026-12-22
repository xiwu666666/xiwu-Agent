#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校园课程 Agent 评测脚本。

通过真实 FastAPI /api/chat/ask 接口测工具选择与端到端延迟；
通过项目自己的 rag_service.search_docs() 测 Chroma Top-3 检索结果。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

HERE = Path(__file__).resolve().parent
BACKEND_DIR = HERE.parent
DEFAULT_DATASET = HERE / "test_cases.json"


def load_dataset(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or not data:
        raise ValueError("测试集必须是非空 JSON 数组")
    required = {"id", "category", "question", "expected_tools"}
    seen: set[str] = set()
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {index} 条用例必须是 JSON 对象")
        missing = required - item.keys()
        if missing:
            raise ValueError(f"第 {index} 条用例缺少字段：{', '.join(sorted(missing))}")
        case_id = str(item["id"])
        if case_id in seen:
            raise ValueError(f"测试用例 ID 重复：{case_id}")
        seen.add(case_id)
        if not isinstance(item["expected_tools"], list):
            raise ValueError(f"{case_id}.expected_tools 必须是数组")
    return data


def login(client: httpx.Client, base_url: str, username: str, password: str) -> str:
    response = client.post(
        f"{base_url.rstrip('/')}/api/auth/login",
        json={"username": username, "password": password},
    )
    response.raise_for_status()
    body = response.json()
    token = (body.get("data") or {}).get("token")
    if not token:
        raise RuntimeError(f"登录接口未返回 data.token：{json.dumps(body, ensure_ascii=False)[:500]}")
    return str(token)


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    # nearest-rank percentile
    index = max(0, math.ceil((pct / 100.0) * len(ordered)) - 1)
    return ordered[index]


def latency_stats(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"count": 0, "avg_ms": None, "median_ms": None, "p95_ms": None, "max_ms": None}
    return {
        "count": len(values),
        "avg_ms": round(statistics.mean(values), 2),
        "median_ms": round(statistics.median(values), 2),
        "p95_ms": round(percentile(values, 95) or 0.0, 2),
        "max_ms": round(max(values), 2),
    }


def _as_lower_strings(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(value).strip().lower() for value in values if str(value).strip()]


def score_retrieval(result: dict[str, Any], expectation: dict[str, Any] | None) -> dict[str, Any]:
    items = result.get("items") or []
    sources = [str(item.get("source", "")) for item in items]
    contents = "\n".join(str(item.get("content", "")) for item in items).lower()
    details: dict[str, Any] = {
        "ok": bool(result.get("ok")),
        "item_count": len(items),
        "sources": sources,
        "matched": None,
    }
    if not result.get("ok"):
        details["error"] = result.get("error", "RAG 检索失败")
        return details
    if not expectation:
        return details

    source_terms = _as_lower_strings(expectation.get("source_contains"))
    content_terms = _as_lower_strings(expectation.get("content_keywords"))
    if not source_terms and not content_terms:
        return details

    source_match = (
        any(term in source.lower() for term in source_terms for source in sources)
        if source_terms else True
    )
    if content_terms:
        content_flags = [term in contents for term in content_terms]
        content_match = (
            all(content_flags)
            if expectation.get("match_all_content_keywords", False)
            else any(content_flags)
        )
    else:
        content_flags = []
        content_match = True

    details.update({
        "matched": bool(source_match and content_match),
        "source_match": source_match,
        "content_match": content_match,
        "content_keyword_flags": dict(zip(content_terms, content_flags)),
    })
    return details


def get_rag_search():
    """延迟导入，允许用户在 --skip-retrieval 时只测 API。"""
    sys.path.insert(0, str(BACKEND_DIR))
    from app.service.rag_service import search_docs  # noqa: PLC0415
    return search_docs


def run_evaluation(args: argparse.Namespace) -> int:
    dataset = load_dataset(Path(args.dataset).resolve())
    if args.category:
        wanted = {part.strip() for part in args.category.split(",") if part.strip()}
        dataset = [item for item in dataset if item["category"] in wanted]
    if args.limit:
        dataset = dataset[: args.limit]
    if not dataset:
        raise ValueError("筛选后没有测试用例，请检查 --category 或 --limit")

    username = args.username or os.getenv("EVAL_USERNAME")
    password = args.password or os.getenv("EVAL_PASSWORD")
    if not username or not password:
        raise ValueError("请通过 --username/--password 或 EVAL_USERNAME/EVAL_PASSWORD 提供测试账号")

    base_url = args.base_url.rstrip("/")
    rag_search = None
    rag_import_error = None
    if not args.skip_retrieval:
        try:
            rag_search = get_rag_search()
        except Exception as exc:  # API 测试仍可继续，报告里会注明 RAG 探针不可用
            rag_import_error = f"无法加载项目 rag_service：{type(exc).__name__}: {exc}"

    results: list[dict[str, Any]] = []
    chat_latencies: list[float] = []
    retrieval_latencies: list[float] = []
    expected_positive = 0
    expected_negative = 0
    tool_tp = tool_fp = tool_fn = 0
    skipped = 0

    with httpx.Client(timeout=httpx.Timeout(args.timeout), follow_redirects=True) as client:
        token = login(client, base_url, username, password)
        headers = {"Authorization": f"Bearer {token}"}

        for index, case in enumerate(dataset, 1):
            case_id = str(case["id"])
            if case.get("write") and not args.include_write_tests:
                skipped += 1
                results.append({
                    "id": case_id,
                    "category": case["category"],
                    "question": case["question"],
                    "status": "skipped_write_test",
                    "expected_tools": case["expected_tools"],
                    "actual_tools": [],
                    "tool_exact_match": None,
                    "chat_latency_ms": None,
                    "retrieval": None,
                    "answer": "",
                    "error": "写入类用例默认跳过；使用 --include-write-tests 显式启用",
                })
                print(f"[{index:02d}/{len(dataset)}] {case_id:<5} SKIP  写入类用例")
                continue

            retrieval_detail = None
            retrieval_baseline = None
            retrieval_expect = case.get("retrieval_expect")
            if (
                rag_search is not None
                and "search_course_docs" in case["expected_tools"]
                and not args.skip_retrieval
            ):
                retrieval_query = case.get("retrieval_query") or case["question"]
                # 同一条问题分别跑旧版纯向量与新版混合检索，用于对比前后效果。
                for mode, label in (("vector", "baseline"), ("hybrid", "hybrid")):
                    t0 = time.perf_counter()
                    try:
                        raw_retrieval = rag_search(retrieval_query, mode=mode)
                        retrieval_ms = (time.perf_counter() - t0) * 1000
                        retrieval_latencies.append(retrieval_ms)
                        detail = score_retrieval(raw_retrieval, retrieval_expect)
                        detail["latency_ms"] = round(retrieval_ms, 2)
                    except Exception as exc:
                        retrieval_ms = (time.perf_counter() - t0) * 1000
                        retrieval_latencies.append(retrieval_ms)
                        detail = {
                            "ok": False,
                            "matched": False if retrieval_expect else None,
                            "item_count": 0,
                            "sources": [],
                            "latency_ms": round(retrieval_ms, 2),
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    if label == "baseline":
                        retrieval_baseline = detail
                    else:
                        retrieval_detail = detail

            chat_payload = {
                "question": case["question"],
                "history": case.get("history", []),
            }
            if case.get("conversation_id") is not None:
                chat_payload["conversation_id"] = case["conversation_id"]

            start = time.perf_counter()
            try:
                response = client.post(
                    f"{base_url}/api/chat/ask",
                    headers=headers,
                    json=chat_payload,
                )
                chat_ms = (time.perf_counter() - start) * 1000
                chat_latencies.append(chat_ms)
                body = response.json() if response.content else {}
                data = body.get("data") or {}
                api_ok = response.is_success and body.get("code", 200) == 200
                actual_tools = data.get("tools_used") or []
                if not isinstance(actual_tools, list):
                    actual_tools = [str(actual_tools)]
                expected_tools = case["expected_tools"]
                exact_match = api_ok and set(actual_tools) == set(expected_tools)
                expected_set, actual_set = set(expected_tools), set(actual_tools)
                tool_tp += len(expected_set & actual_set)
                tool_fp += len(actual_set - expected_set)
                tool_fn += len(expected_set - actual_set)
                if expected_set:
                    expected_positive += 1
                else:
                    expected_negative += 1
                status = "passed" if exact_match else ("tool_mismatch" if api_ok else "api_error")
                answer = str(data.get("answer", ""))
                error = "" if api_ok else str(body.get("message") or body.get("detail") or f"HTTP {response.status_code}")
                if not response.is_success:
                    error = f"HTTP {response.status_code}: {error}"
            except Exception as exc:
                chat_ms = (time.perf_counter() - start) * 1000
                chat_latencies.append(chat_ms)
                expected_tools = case["expected_tools"]
                actual_tools = []
                # 请求失败时不能视作工具选择正确；期望调用的工具记为漏选。
                tool_fn += len(set(expected_tools))
                exact_match = False
                status = "api_error"
                answer = ""
                error = f"{type(exc).__name__}: {exc}"

            row = {
                "id": case_id,
                "category": case["category"],
                "question": case["question"],
                "status": status,
                "expected_tools": expected_tools,
                "actual_tools": actual_tools,
                "tool_exact_match": exact_match,
                "chat_latency_ms": round(chat_ms, 2),
                "retrieval": retrieval_detail,
                "retrieval_baseline": retrieval_baseline,
                "answer": answer,
                "error": error,
            }
            results.append(row)
            tool_mark = "PASS" if exact_match else "FAIL"
            retrieval_mark = ""
            if retrieval_detail is not None:
                if retrieval_detail.get("matched") is None:
                    retrieval_mark = f"RAG={retrieval_detail.get('item_count', 0)}条(未标注)"
                else:
                    base_mark = "命中" if retrieval_baseline and retrieval_baseline.get("matched") else "未中"
                    hyb_mark = "命中" if retrieval_detail.get("matched") else "未中"
                    retrieval_mark = f"RAG基线{base_mark}/混合{hyb_mark}"
            print(
                f"[{index:02d}/{len(dataset)}] {case_id:<5} {tool_mark:<4} "
                f"tools={actual_tools!s:<43} {chat_ms:8.0f} ms  {retrieval_mark}"
            )
            if args.pause > 0:
                time.sleep(args.pause)

    evaluated = [r for r in results if r["status"] != "skipped_write_test"]
    exact_count = sum(1 for r in evaluated if r["tool_exact_match"] is True)
    retrieval_rows = [
        r["retrieval"] for r in evaluated
        if isinstance(r.get("retrieval"), dict)
    ]
    retrieval_baseline_rows = [
        r["retrieval_baseline"] for r in evaluated
        if isinstance(r.get("retrieval_baseline"), dict)
    ]

    def _rag_stats(rows: list[dict]) -> dict:
        nonempty = sum(1 for r in rows if r.get("ok") and r.get("item_count", 0) > 0)
        labelled = [r for r in rows if r.get("matched") is not None]
        hits = sum(1 for r in labelled if r.get("matched") is True)
        return {
            "probed": len(rows),
            "nonempty_count": nonempty,
            "nonempty_rate": round(nonempty / len(rows), 4) if rows else None,
            "labelled": len(labelled),
            "hit_count": hits,
            "hit_rate": round(hits / len(labelled), 4) if labelled else None,
        }

    rag_hybrid = _rag_stats(retrieval_rows)
    rag_baseline = _rag_stats(retrieval_baseline_rows)
    precision = tool_tp / (tool_tp + tool_fp) if tool_tp + tool_fp else None
    recall = tool_tp / (tool_tp + tool_fn) if tool_tp + tool_fn else None

    summary = {
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "base_url": base_url,
        "dataset": str(Path(args.dataset).resolve()),
        "total_cases_after_filter": len(dataset),
        "executed_cases": len(evaluated),
        "skipped_write_cases": skipped,
        "api_errors": sum(1 for r in evaluated if r["status"] == "api_error"),
        "tool_selection": {
            "exact_match_count": exact_count,
            "evaluated_cases": len(evaluated),
            "exact_match_accuracy": round(exact_count / len(evaluated), 4) if evaluated else None,
            "tool_precision_micro": round(precision, 4) if precision is not None else None,
            "tool_recall_micro": round(recall, 4) if recall is not None else None,
            "true_positive": tool_tp,
            "false_positive": tool_fp,
            "false_negative": tool_fn,
            "cases_expected_to_use_tools": sum(1 for r in evaluated if r["expected_tools"]),
            "cases_expected_no_tool": sum(1 for r in evaluated if not r["expected_tools"]),
        },
        "retrieval": {
            "baseline_vector": rag_baseline,
            "hybrid": rag_hybrid,
            "note": "hit_rate 仅统计在 test_cases.json 中填写了 retrieval_expect 的用例；baseline_vector 为旧版纯向量 Top-3，hybrid 为向量+BM25 融合重排。",
            "probe_import_error": rag_import_error,
            "probe_skipped": bool(args.skip_retrieval),
        },
        "latency": {
            "chat_end_to_end": latency_stats(chat_latencies),
            "rag_retrieval_probe": latency_stats(retrieval_latencies),
        },
    }

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = output_dir / f"agent_eval_{stamp}.json"
    csv_path = output_dir / f"agent_eval_{stamp}.csv"
    report = {"summary": summary, "results": results}
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_fields = [
        "id", "category", "question", "status", "expected_tools", "actual_tools",
        "tool_exact_match", "chat_latency_ms", "retrieval_ok", "retrieval_matched",
        "retrieval_item_count", "retrieval_sources", "retrieval_latency_ms",
        "retrieval_baseline_ok", "retrieval_baseline_matched",
        "retrieval_baseline_item_count", "retrieval_baseline_sources", "answer", "error",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for row in results:
            retrieval = row.get("retrieval") or {}
            baseline = row.get("retrieval_baseline") or {}
            writer.writerow({
                "id": row.get("id"),
                "category": row.get("category"),
                "question": row.get("question"),
                "status": row.get("status"),
                "expected_tools": "|".join(row.get("expected_tools") or []),
                "actual_tools": "|".join(row.get("actual_tools") or []),
                "tool_exact_match": row.get("tool_exact_match"),
                "chat_latency_ms": row.get("chat_latency_ms"),
                "retrieval_ok": retrieval.get("ok"),
                "retrieval_matched": retrieval.get("matched"),
                "retrieval_item_count": retrieval.get("item_count"),
                "retrieval_sources": "|".join(retrieval.get("sources") or []),
                "retrieval_latency_ms": retrieval.get("latency_ms"),
                "retrieval_baseline_ok": baseline.get("ok"),
                "retrieval_baseline_matched": baseline.get("matched"),
                "retrieval_baseline_item_count": baseline.get("item_count"),
                "retrieval_baseline_sources": "|".join(baseline.get("sources") or []),
                "answer": row.get("answer"),
                "error": row.get("error"),
            })

    print("\n========== 评测汇总 ==========")
    tool = summary["tool_selection"]
    print(f"工具选择准确率：{tool['exact_match_accuracy'] if tool['exact_match_accuracy'] is not None else 'N/A'} "
          f"({tool['exact_match_count']}/{tool['evaluated_cases']})")
    print(f"工具 Precision / Recall：{tool['tool_precision_micro']} / {tool['tool_recall_micro']}")
    rag = summary["retrieval"]
    base = rag["baseline_vector"]
    hyb = rag["hybrid"]
    print("检索 Top-3 非空率：")
    print(f"  纯向量基线：{base['nonempty_rate']} ({base['nonempty_count']}/{base['probed']})")
    print(f"  混合检索：  {hyb['nonempty_rate']} ({hyb['nonempty_count']}/{hyb['probed']})")
    if base["hit_rate"] is None or hyb["hit_rate"] is None:
        print("检索命中率：N/A（请为资料类用例填写 retrieval_expect 的来源名/关键词）")
    else:
        print(f"  纯向量基线命中率：{base['hit_rate']} ({base['hit_count']}/{base['labelled']})")
        print(f"  混合检索命中率：  {hyb['hit_rate']} ({hyb['hit_count']}/{hyb['labelled']})")
    print(f"对话延迟 ms：{summary['latency']['chat_end_to_end']}")
    print(f"RAG 探针延迟 ms：{summary['latency']['rag_retrieval_probe']}")
    if rag_import_error:
        print(f"RAG 探针初始化失败：{rag_import_error}")
    print(f"JSON 报告：{json_path}")
    print(f"CSV 报告： {csv_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="评测校园课程 Agent 的工具选择、RAG 检索和响应延迟")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="FastAPI 地址，默认 http://127.0.0.1:8000")
    parser.add_argument("--username", help="测试账号；也可设置 EVAL_USERNAME")
    parser.add_argument("--password", help="测试密码；也可设置 EVAL_PASSWORD")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET), help="测试集 JSON 文件路径")
    parser.add_argument("--output-dir", default=str(HERE / "reports"), help="报告输出目录")
    parser.add_argument("--timeout", type=float, default=120.0, help="单次 HTTP 请求超时秒数，默认 120")
    parser.add_argument("--pause", type=float, default=0.3, help="用例之间暂停秒数，默认 0.3；设为 0 可关闭")
    parser.add_argument("--limit", type=int, help="只运行前 N 条用例，便于冒烟测试")
    parser.add_argument("--category", help="只运行指定分类，多个分类用逗号分隔，例如 schedule,docs")
    parser.add_argument("--include-write-tests", action="store_true", help="启用会真实保存学习计划的写入用例")
    parser.add_argument("--skip-retrieval", action="store_true", help="跳过直接 RAG 探针，仅测 Agent 工具选择与对话延迟")
    return parser


if __name__ == "__main__":
    try:
        raise SystemExit(run_evaluation(build_parser().parse_args()))
    except KeyboardInterrupt:
        print("\n用户中断评测。", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f"评测启动失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
