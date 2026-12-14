# Agent Regression

一个 AI 助手只跑了两个测试，全部通过。还有一个曾经抓住线上故障的测试，这次没跑。Agent Regression 能在代码评审里直接指出漏掉的是哪一条。

[英文首页](README.md) · [真实 pytest 示例](examples/checkout/README.md) · [CI 接入与判定规则](docs/integration.md) · [MIT 许可](LICENSE)

## 快速体验

下载 [v0.1.0 单文件工具](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz)，使用 `python3 agent-regression.pyz demo` 查看离线模拟演示。下面的完整示例使用真实 pytest 输出，业务场景为虚构的结账流程。

## 三步试用

进入源码目录，使用 Python 3.10 或更新版本。核心检查完全离线，无需模型账号、Docker 或第三方运行时依赖。

**1. 记录一次修复。** 示范商店承诺满 50 美元免运费，旧代码把大于等于写成了大于。修复前，40 美元与 60 美元的测试通过，50 美元的边界测试失败。修复后三个都通过。以下命令从两份 pytest 报告提取历史案例，保留测试标识和报告摘要。

```sh
python3 -m agent_regression.guard learn examples/checkout/before.xml examples/checkout/after.xml \
  --name checkout-42 -o .local/cases/checkout-42.json
```

**2. 检查一份全绿的报告。** 这次刻意漏掉 50 美元的测试，另外两项通过。命令返回 1，输出缺失的测试名。项目里可以用相同方法检查修改 AGENTS.md、CLAUDE.md 前后的两次运行。

```sh
python3 -m agent_regression.guard check .local/cases examples/checkout/partial.xml \
  --baseline examples/checkout/after.xml
```

**3. 复核补跑结果。** 必跑的三项已全部通过，新增测试也通过，命令返回 0。

```sh
python3 -m agent_regression.guard check .local/cases examples/checkout/current.xml \
  --baseline examples/checkout/partial.xml --format markdown
```

在真实项目里，先把同一组测试放到修复前后的代码上运行，人工确认失败原因，生成案例并交由维护者评审。建议先选一个有明确回归测试的旧故障。识别测试靠精确 ID，重命名应单独审核。工具依赖可信 CI 报告，不能判断断言是否被删、历史错误是否真实重现，也不能由两次差异直接推断模型因果。

## 在 GitHub Actions 中使用

已有受维护者审核的案例目录和本次测试生成的 JUnit XML 时，可以在测试步骤后加入以下配置。工具会将检查结果写入工作流摘要。

```yaml
- uses: September999999999/agent-regression@v0.1.0
  with:
    cases: trusted-cases/
    report: artifacts/candidate.xml
```

返回码 0 表示必跑测试全部通过，1 表示漏测、未通过或其他运行失败，2 表示命令或证据无效。确认测试用例与执行环境一致后再把结果作为合并条件。欢迎[反馈试用结果、误报或接入困难](https://github.com/September999999999/agent-regression/issues/new?template=pilot.md)，请勿粘贴敏感测试参数或完整内部日志。
