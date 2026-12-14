<h1 align="center">Agent Regression</h1>

<p align="center">
  <strong>在代码评审中发现 AI 编程助手漏跑的回归测试。</strong>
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

[快速开始](#快速开始) · [安装](#安装) · [完整示例](#完整示例) · [GitHub Actions](#github-actions) · [命令参考](#命令参考) · [参与贡献](#参与贡献)

Agent Regression 提供离线命令行工具和 GitHub Action。它从修复前后的两份测试报告中找出曾经复现故障的测试，再检查后续报告里这些测试是否仍然通过。

假设商店承诺**满 50 美元免运费**。AI 编程助手测了 40 美元和 60 美元的订单，两项都通过了。可当初发现问题的测试恰好是 50 美元的订单。这次漏跑了它，工具就会指出具体的测试名。

```text
Agent Regression · BLOCK
1 case(s) · 3 required test(s) · 2 reported
1 lost · 0 recovered (case/test pairs)
  MISSING   checkout-42 · target · test_checkout::test_free_shipping_at_threshold (lost)
```

## 快速开始

使用 **Python 3.10 或更高版本**和 curl 运行模拟演示。工具下载后即可离线使用，无需安装第三方运行时依赖，也无需 API 密钥或调用模型。

```sh
curl -fsSLO https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz
python3 agent-regression.pyz demo
```

演示先显示漏测时的 `BLOCK`，再显示补跑后的 `PASS`。演示命令本身正常结束，退出码为 `0`。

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

源码仓库包含虚构商店的[四份真实 pytest 报告](examples/checkout/README.md)。以下命令直接使用源码，无需安装命令行工具。

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/September999999999/agent-regression.git
cd agent-regression
```

### 1. 记录一次已确认的修复

使用同一种报告格式，在修复前后的代码上运行同一组测试，包括新增的回归测试。先人工核实失败原因。本例中，旧代码会向订单金额恰好为 50 美元的顾客收取运费。

```sh
python3 -m agent_regression.guard learn \
  examples/checkout/before.xml examples/checkout/after.xml \
  --name checkout-42 -o .local/cases/checkout-42.json
```

| 测试 | 修复前 | 修复后 | 后续检查中的角色 |
| --- | --- | --- | --- |
| 低于免邮门槛 | 通过 | 通过 | 保护测试 |
| 恰好达到门槛 | 失败 | 通过 | 目标测试 |
| 高于免邮门槛 | 通过 | 通过 | 保护测试 |

目标测试和保护测试都必须通过。把生成的 JSON 提交到项目之前，请先审核测试清单。命令不会覆盖已有文件，重复运行时可直接复用案例，或指定新的输出路径。

### 2. 发现漏测

下面的检查**预期返回退出码 1**。这份报告中两项测试都通过了，但缺少复现原始故障的目标测试。

```sh
python3 -m agent_regression.guard check \
  .local/cases/checkout-42.json examples/checkout/partial.xml \
  --baseline examples/checkout/after.xml
```

### 3. 验证补跑结果

补跑后，三项必跑测试和一项新增测试全部通过。命令返回 `0`，并在 Markdown 报告中标出恢复的那项测试。

```sh
python3 -m agent_regression.guard check \
  .local/cases/checkout-42.json examples/checkout/current.xml \
  --baseline examples/checkout/partial.xml --format markdown
```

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
