# 回归评测门禁 · 本地说明

> 状态：**软件契约回归基线**，不是领域效果评测。公开子集没有真实扫描页、真实标注与 LLM 调用，因此这里不输出准确率、P/R/F1。

## 目录

| 文件 | 作用 |
|---|---|
| `baseline.json` | 冻结基线，只通过显式 commit 更新；CI 永不自动改 |
| `run_eval.py` | 跑评测并产出 `last_report.json`（始终返回 0，保证失败也有报告） |
| `check_baseline.py` | 与基线比对，退化则非零退出（门禁） |
| `last_report.json` | 最近一次运行产物，已 gitignore |
| `gold/claims.jsonl` | 金标准数据位；当前**不存在**，校验项显示 `skip` |

## 本地运行

```bash
cd projects/woodblock-heritage
python -m pip install -r requirements-dev.txt
python evals/run_eval.py
python evals/check_baseline.py
```

可选：传入一份金标准文件做结构校验：

```bash
python evals/run_eval.py evals/gold/claims.jsonl
python evals/check_baseline.py
```

## 门禁规则

1. **没测完 = 没通过**：`total=0`、pytest 非零退出、用例数少于基线，一律阻断。
2. **通过率不得下降**：默认容忍 0（确定性测试）；`--max-drop 0.03` 只留给未来的概率性指标。
3. **状态退化阻断**：`pass → fail` 或 `pass → skip` 都阻断；`skip → pass` 只提示复核并更新基线。
4. **基线不可自动漂移**：更新 `baseline.json` 必须走独立 commit + review。

## CI 对应

GitHub Actions 工作流：[`.github/workflows/regression-eval.yml`](../../../.github/workflows/regression-eval.yml)

- 触发：PR 命中项目路径 / Prompt / RAG / 评测集 / 模型配置，或每周一定时巡检，或手动触发；
- 环境：`python:3.11.9-slim-bookworm` 容器 + `requirements-dev.txt` 补丁级锁版本 + `PYTHONHASHSEED=0`；
- 门禁：调用 `check_baseline.py`，失败时阻断 PR 并上传报告；
- 通知：可选配置仓库 Secret `FEISHU_WEBHOOK`，失败时推送。

## 未来扩展（接真实模型后再做，当前不做）

| 能力 | 现在的状态 | 接入条件 |
|---|---|---|
| LLM-as-Judge 版本锁定 | 无 | 确定 judge 模型版本号 + 提示词哈希，并冻结 |
| 工具调用轨迹检查 | 无 | 保存 Trace，检查工具选择、参数、失败传播，不只看 pass rate |
| 领域 P/R/F1 | 无 | 有真实金标准（含来源证据、双人标注与仲裁） |
| 分层阈值（2%–5%） | 未启用 | 有稳定的线上/离线指标分布后再定阈值 |

不要用本目录的「47 passed」证明领域效果；它只证明软件契约没有回归。
