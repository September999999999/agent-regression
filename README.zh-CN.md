<h1 align="center">Agent Regression</h1>

<p align="center">
  <strong>AI 助手说「1,000 个测试，全过了。」</strong><br>
  <strong>用户问「我只点了一次支付，怎么扣了两次钱？」</strong>
</p>

<p align="center">
  <a href="https://github.com/September999999999/agent-regression/actions/workflows/test.yml"><img alt="CI status" src="https://github.com/September999999999/agent-regression/actions/workflows/test.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/September999999999/agent-regression/releases/tag/v0.1.0"><img alt="Preview v0.1.0" src="https://img.shields.io/badge/preview-v0.1.0-8250df"></a>
  <a href="pyproject.toml"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2f855a"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

**Agent Regression 在 PR 合并前，找出 AI 漏跑的关键回归测试。** 给它一份修复前的失败报告和一份修复后的通过报告，它就能在以后的 CI 里逐条核对这些测试。支持 JUnit XML 和 JSON。

假设支付请求超时，系统自动重试，顾客被扣了两次钱。你修好这个 Bug，还加了一条测试。几周后，AI 提交了新改动。**主分支和 PR 都是 1,000 项通过，0 项失败。** 打开两份报告，差别只有一条。

```diff
  其余 999 项不变
- test_retry_charges_once
+ test_receipt_logo
```

收据上的 Logo 显示正常。可支付超时再试一次，还会扣两次钱吗？

```text
Agent Regression · BLOCK
1 case(s) · 1 required test(s) · 1000 reported
1 lost · 0 recovered (case/test pairs)
  MISSING   payments-42 · target · test_retry_charges_once (lost)
```

[快速开始](#快速开始) · [安装](#安装) · [完整示例](#完整示例) · [GitHub Actions](#github-actions) · [命令参考](#命令参考) · [参与贡献](#参与贡献)

## 快速开始

只需 **Python 3.10+** 和 curl。单文件工具下载后即可离线运行，无需安装依赖、配置 API 密钥或调用模型。

```sh
curl -fsSLO https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz
python3 agent-regression.pyz --version
```

已有同一故障修复前后的测试报告？按[接入指南](docs/integration.md)生成第一份必跑清单。想先看看两份全绿报告有什么不同？直接运行下面的[支付示例](#完整示例)。

## 安装

从 [v0.1.0 发布页](https://github.com/September999999999/agent-regression/releases/tag/v0.1.0) 选择一种安装方式。两种文件均提供 [SHA-256 校验值](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/SHA256SUMS)。

| 发行包 | 使用方式 |
| --- | --- |
| [单文件工具](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz) | 将下文的 `agent-regression` 替换为 `python3 agent-regression.pyz` |
| [Python wheel](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent_regression-0.1.0-py3-none-any.whl) | 下载后在虚拟环境中执行以下命令，安装并检查 `agent-regression` 命令 |

```sh
python3 -m pip install ./agent_regression-0.1.0-py3-none-any.whl
agent-regression --version
```

## 完整示例

下面用模拟 JSON 报告复现漏测。所有操作都在本地完成，不会发起支付请求。先下载上面的单文件工具，再在同一个 Bash 或 zsh 终端中依次运行。

<details>
<summary><strong>准备数据 · 展开并复制这段命令，生成五份模拟报告</strong></summary>

```sh
work=$(mktemp -d)
python3 - "$work" <<'PYTHON'
import json, sys
from pathlib import Path

def report(file, tests):
    rows = [{"id": key, "status": status} for key, status in tests.items()]
    (Path(sys.argv[1]) / file).write_text(json.dumps({"tests": rows}))

other = {f"test_{i}": "passed" for i in range(999)}
retry = {"test_retry_charges_once": "passed"}
report("before.json", {"test_retry_charges_once": "failed"})
report("after.json", retry)
report("main.json", other | retry)
report("pr.json", other | {"test_receipt_logo": "passed"})
report("fixed.json", other | {"test_receipt_logo": "passed"} | retry)
PYTHON
```

</details>

### 1. 记住那条抓到重复扣款的测试

`test_retry_charges_once` 在修复前失败，修复后通过。`learn` 把它记为目标测试。实际项目中，先核实失败原因，再审核生成的案例文件。

```sh
python3 agent-regression.pyz learn "$work/before.json" "$work/after.json" \
  --name payments-42 -o "$work/case.json"
```

### 2. 检查这份全绿的 PR

主分支测了支付重试，PR 把它换成了收据 Logo 测试。两份报告的通过数完全相同。以下命令会指出缺少的测试，**预期退出码为 1**。

```sh
python3 agent-regression.pyz check "$work/case.json" "$work/pr.json" \
  --baseline "$work/main.json"
```

### 3. 补跑那一条

两条测试都保留。现在共 1,001 项通过，报告显示 `1 recovered`，退出码为 `0`。

```sh
python3 agent-regression.pyz check "$work/case.json" "$work/fixed.json" \
  --baseline "$work/pr.json" --format markdown
```

漏测意味着这份报告无法确认重复扣款是否已被防住。要判断 Bug 有没有复发，仍需运行那条测试。

## GitHub Actions

在测试命令生成报告后加入以下步骤。运行环境需要 Linux、Bash 和 Python 3.10 或更高版本。请从可信版本读取已审核的案例，并使用本次 CI 任务刚生成的报告。

```yaml
- name: Check regression tests
  uses: September999999999/agent-regression@v0.1.0
  with:
    cases: trusted-cases/
    report: artifacts/candidate.xml
```

Action 将 Markdown 结果写入任务摘要。请保留原有测试命令的退出码检查。详见 [CI 接入指南](docs/integration.md#github-actions)和[本项目的工作流](.github/workflows/test.yml)。

## 命令参考

| 命令 | 用途 |
| --- | --- |
| `agent-regression demo` | 模拟一次漏测与补跑 |
| `agent-regression learn BEFORE AFTER --name ID -o CASE.json` | 从修复前后的报告中提取目标测试和保护测试 |
| `agent-regression check CASES REPORT` | 检查单个案例文件，或指定目录下的所有 JSON 文件，不递归 |

为 `check` 添加 `--baseline PREVIOUS` 可对比两次报告中漏掉或恢复的测试。必跑清单保持不变。`--format` 可选 `text`（默认）、`json` 和 `markdown`。

| 退出码 | 含义 |
| --- | --- |
| `0` | 必跑测试全部通过，报告中没有其他失败或错误 |
| `1` | 必跑测试缺失、跳过、失败或报错，其他测试失败或报错，或测试命令报告非零退出码 |
| `2` | 命令无效、报告格式不兼容或测试记录存在歧义 |

### 报告要求

- 前后使用同一种 [JUnit XML 或 JSON 报告格式](docs/integration.md#supported-reports)。生成案例时，两份报告的测试 ID 必须一致，修复前至少一项失败，两次都不能有跳过或运行错误，修复后必须全部通过。
- 测试重命名后，原 ID 会被标为缺失，需要维护者审核新 ID。新增通过的测试无法替代原有必跑项。
- 工具只读取测试结果，无法核实运行环境、检查断言内容或判断助手为什么漏跑测试。

## 参与贡献

[贡献指南](CONTRIBUTING.md)介绍了本地测试方法和示例数据要求。欢迎[反馈试用结果](https://github.com/September999999999/agent-regression/issues/new?template=pilot.md)，包括真实漏测、误报或安装问题。分享前请移除隐私信息。

## 许可证

[MIT](LICENSE)
