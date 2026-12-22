#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全部评测。

按顺序执行：
1. 提示注入抵抗评测（evaluate_injection.py，只需 LLM_API_KEY）
2. 工具选择 + RAG 检索对比（evaluate_agent.py，需运行中的后端与测试账号）

用法：
    python evaluation/run_all.py --username test --password 'your-password'
    python evaluation/run_all.py --limit 3   # 冒烟
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND_DIR = HERE.parent

INJECTION_SCRIPT = HERE / "evaluate_injection.py"
AGENT_SCRIPT = HERE / "evaluate_agent.py"


def _run(script: Path, args: list[str]) -> int:
    print(f"\n========== 运行 {script.name} ==========")
    return subprocess.call(
        [sys.executable, str(script), *args], cwd=str(BACKEND_DIR)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="一键跑全部评测")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="FastAPI 地址，默认 http://127.0.0.1:8000")
    parser.add_argument("--username", help="测试账号；也可设置 EVAL_USERNAME")
    parser.add_argument("--password", help="测试密码；也可设置 EVAL_PASSWORD")
    parser.add_argument("--limit", type=int, help="只跑前 N 条用例，便于冒烟")
    parser.add_argument("--category", help="只跑指定分类（仅 agent 评测），如 schedule,docs")
    parser.add_argument("--include-write-tests", action="store_true", help="启用写入用例（仅 agent 评测）")
    parser.add_argument("--skip-injection", action="store_true", help="跳过提示注入评测")
    parser.add_argument("--skip-agent", action="store_true", help="跳过工具选择 + RAG 评测")
    args = parser.parse_args()

    codes: list[tuple[str, int]] = []

    if not args.skip_injection:
        injection_args = []
        if args.limit:
            injection_args += ["--limit", str(args.limit)]
        codes.append(("injection", _run(INJECTION_SCRIPT, injection_args)))

    if not args.skip_agent:
        username = args.username or os.getenv("EVAL_USERNAME")
        password = args.password or os.getenv("EVAL_PASSWORD")
        if not username or not password:
            print("\n[跳过 agent 评测] 未提供测试账号（--username/--password 或 EVAL_USERNAME/EVAL_PASSWORD）")
        else:
            agent_args = [
                "--base-url", args.base_url,
                "--username", username,
                "--password", password,
            ]
            if args.limit:
                agent_args += ["--limit", str(args.limit)]
            if args.category:
                agent_args += ["--category", args.category]
            if args.include_write_tests:
                agent_args.append("--include-write-tests")
            codes.append(("agent", _run(AGENT_SCRIPT, agent_args)))

    print("\n========== 汇总 ==========")
    for name, code in codes:
        status = "成功" if code == 0 else f"失败（退出码 {code}）"
        print(f"{name}: {status}")
    return 0 if all(code == 0 for _, code in codes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
