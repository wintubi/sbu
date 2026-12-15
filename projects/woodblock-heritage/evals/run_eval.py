#!/usr/bin/env python3
"""生成机器可读的回归评测报告。

当前仓库是脱敏公开子集，只有**确定性本地检查**：
1. pytest 契约/门禁测试（软件行为，不等于领域准确率）；
2. 金标准 JSONL 结构校验（若 evals/gold/claims.jsonl 存在）。

没有 LLM-as-Judge、没有真实扫描页、没有真实金标准，所以不输出领域 P/R/F1。
脚本始终以 0 退出（即使评测失败），由 check_baseline.py 做发版门禁判定，
这样失败时也能拿到完整报告。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "evals" / "last_report.json"
DEFAULT_GOLD = ROOT / "evals" / "gold" / "claims.jsonl"


def _count(pattern: str, text: str) -> int:
    match = re.search(pattern, text)
    return int(match.group(1)) if match else 0


def run_pytest() -> dict:
    env = os.environ.copy()
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--disable-warnings"],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
    )
    output = proc.stdout + "\n" + proc.stderr
    passed = _count(r"(\d+) passed", output)
    failed = _count(r"(\d+) failed", output)
    errors = _count(r"(\d+) error", output)
    total = passed + failed + errors
    return {
        "status": "pass" if proc.returncode == 0 and total > 0 else "fail",
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "total": total,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "exit_code": proc.returncode,
    }


def run_gold_schema(path: Path) -> dict:
    if not path.exists():
        return {
            "status": "skip",
            "reason": "no evals/gold/claims.jsonl (public subset has no real gold data)",
        }
    proc = subprocess.run(
        [sys.executable, "scripts/validate_gold.py", str(path)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    return {
        "status": "pass" if proc.returncode == 0 else "fail",
        "file": str(path.relative_to(ROOT)),
        "exit_code": proc.returncode,
    }


def main() -> int:
    gold_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_GOLD
    report = {
        "schema_version": "eval-report-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "checks": {
            "pytest": run_pytest(),
            "gold_schema": run_gold_schema(gold_path),
        },
        "boundary": "deterministic local checks only; no domain accuracy, no LLM-as-Judge",
    }
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nreport -> {REPORT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
