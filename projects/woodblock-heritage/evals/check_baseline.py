#!/usr/bin/env python3
"""回归门禁：把 run_eval.py 的报告与冻结基线比较，退化则非零退出。

用法：
  python evals/check_baseline.py                     # 默认 0 容忍（确定性测试）
  python evals/check_baseline.py --max-drop 0.03     # 仅用于概率性指标，当前项目不建议

判定原则：
1. 没测完（total=0 或少于基线）与没通过同等严重，都阻断；
2. 任一 check 从 pass 变成 fail/skip 视为退化；
3. 概率性指标允许 --max-drop 的小幅波动，默认 0。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "evals" / "baseline.json"
REPORT = ROOT / "evals" / "last_report.json"


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--max-drop", type=float, default=0.0)
    args = parser.parse_args()

    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    report = json.loads(args.report.read_text(encoding="utf-8"))
    base_checks = baseline["checks"]
    cur_checks = report["checks"]

    failures: list[str] = []
    notes: list[str] = []

    base_pytest = base_checks["pytest"]
    cur_pytest = cur_checks["pytest"]

    if cur_pytest["total"] == 0:
        failures.append("pytest 没有产生任何结果（没测完=没通过）")
    elif cur_pytest["total"] < base_pytest["total"]:
        failures.append(
            f"pytest 用例数减少：{base_pytest['total']} -> {cur_pytest['total']}（疑似删测跳过门禁）"
        )

    if cur_pytest["status"] != "pass":
        failures.append(
            f"pytest 失败：passed={cur_pytest['passed']}, failed={cur_pytest['failed']}, "
            f"errors={cur_pytest['errors']}, exit={cur_pytest['exit_code']}"
        )

    drop = base_pytest["pass_rate"] - cur_pytest["pass_rate"]
    if drop > args.max_drop + 1e-9:
        failures.append(
            f"通过率退化：{base_pytest['pass_rate']:.4f} -> {cur_pytest['pass_rate']:.4f} "
            f"(下降 {drop:.4f} > 容忍 {args.max_drop:.4f})"
        )

    base_gold = base_checks["gold_schema"]["status"]
    cur_gold = cur_checks["gold_schema"]["status"]
    if cur_gold == "fail":
        failures.append("金标准结构校验失败")
    elif base_gold == "pass" and cur_gold != "pass":
        failures.append(f"金标准校验状态退化：{base_gold} -> {cur_gold}")
    elif base_gold == "skip" and cur_gold == "pass":
        notes.append("金标准校验从 skip 变为 pass：请复核后更新基线，不要直接当作既有能力")

    print("=== Regression gate ===")
    print(f"baseline: {display_path(args.baseline)}")
    print(f"report:   {display_path(args.report)}")
    print(
        f"pytest:   {base_pytest['passed']}/{base_pytest['total']} -> "
        f"{cur_pytest['passed']}/{cur_pytest['total']}  (max_drop={args.max_drop})"
    )
    print(f"gold:     {base_gold} -> {cur_gold}")
    for note in notes:
        print(f"NOTE: {note}")
    if failures:
        print("\nBLOCKED:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("\nPASS: 未发现回归")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
