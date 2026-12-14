<h1 align="center">Agent Regression</h1>

<p align="center">
  <strong>Catch missing regression tests in AI-assisted pull requests.</strong>
</p>

<p align="center">
  <a href="https://github.com/September999999999/agent-regression/actions/workflows/test.yml"><img alt="CI status" src="https://github.com/September999999999/agent-regression/actions/workflows/test.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/September999999999/agent-regression/releases/tag/v0.1.0"><img alt="Preview v0.1.0" src="https://img.shields.io/badge/preview-v0.1.0-8250df"></a>
  <a href="pyproject.toml"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2f855a"></a>
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

[Quick start](#quick-start) · [Installation](#installation) · [Example](#example) · [GitHub Actions](#github-actions) · [CLI reference](#cli-reference) · [Contributing](#contributing)

Agent Regression is an offline CLI and GitHub Action. Give it the test reports from before and after a bug fix. It records which tests caught the bug and checks that those tests still pass in later runs.

Suppose shipping is free on orders of **50 dollars or more**. A coding agent tests orders of 40 and 60 dollars. Both pass. The report omits the test for exactly 50 dollars that caught the original bug.

```text
Agent Regression · BLOCK
1 case(s) · 3 required test(s) · 2 reported
1 lost · 0 recovered (case/test pairs)
  MISSING   checkout-42 · target · test_checkout::test_free_shipping_at_threshold (lost)
```

## Quick start

Run the simulated checkout demo with **Python 3.10+** and curl. Once downloaded, the CLI runs offline with no third-party runtime dependencies, API keys or model calls.

```sh
curl -fsSLO https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz
python3 agent-regression.pyz demo
```

The demo shows `BLOCK` when the boundary test is missing and `PASS` when it returns. The demo itself exits with code `0`.

## Installation

Choose one distribution from the [v0.1.0 release](https://github.com/September999999999/agent-regression/releases/tag/v0.1.0). [SHA-256 checksums](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/SHA256SUMS) are available for both files.

| Distribution | How to run |
| --- | --- |
| [Portable CLI](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz) | Use `python3 agent-regression.pyz` in place of `agent-regression` |
| [Python wheel](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent_regression-0.1.0-py3-none-any.whl) | Install the downloaded file in a virtual environment to get the `agent-regression` command |

```sh
python3 -m pip install ./agent_regression-0.1.0-py3-none-any.whl
agent-regression --version
```

## Example

The source checkout includes [four captured pytest reports](examples/checkout/README.md) for a fictional store. You can run this example without installing the CLI.

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/September999999999/agent-regression.git
cd agent-regression
```

### 1. Record a confirmed fix

Run the same test IDs with the same reporter on both versions, including the new regression test. Review why the test failed. In this example, the store charged shipping on orders of exactly 50 dollars.

```sh
python3 -m agent_regression.guard learn \
  examples/checkout/before.xml examples/checkout/after.xml \
  --name checkout-42 -o .local/cases/checkout-42.json
```

| Test | Before | After | Role in future runs |
| --- | --- | --- | --- |
| Below the threshold | Pass | Pass | Guard |
| Exactly at the threshold | Fail | Pass | Target |
| Above the threshold | Pass | Pass | Guard |

Both targets and guards must pass in future reports. Review the generated JSON before committing it to your project. The CLI refuses to overwrite a case. On repeat runs, reuse the file or choose a new output path.

### 2. Detect an omitted test

The following check **intentionally exits with code 1**. The report contains two passing tests and omits the target.

```sh
python3 -m agent_regression.guard check \
  .local/cases/checkout-42.json examples/checkout/partial.xml \
  --baseline examples/checkout/after.xml
```

### 3. Verify the next run

All three required tests and one additional test pass. The check exits with code `0` and reports one recovered test.

```sh
python3 -m agent_regression.guard check \
  .local/cases/checkout-42.json examples/checkout/current.xml \
  --baseline examples/checkout/partial.xml --format markdown
```

## GitHub Actions

Add this step after your test runner writes its report. Use a Linux runner with Bash and Python 3.10+. Supply reviewed case files from a trusted revision and a fresh report from the current job.

```yaml
- name: Check regression tests
  uses: September999999999/agent-regression@v0.1.0
  with:
    cases: trusted-cases/
    report: artifacts/candidate.xml
```

The action writes a Markdown job summary. Keep your test runner's own exit check. See the [integration guide](docs/integration.md#github-actions) and [working CI workflow](.github/workflows/test.yml).

## CLI reference

| Command | Purpose |
| --- | --- |
| `agent-regression demo` | Show a simulated omission and recovery |
| `agent-regression learn BEFORE AFTER --name ID -o CASE.json` | Record tests that failed then passed, plus tests that passed in both runs |
| `agent-regression check CASES REPORT` | Check one case file or every JSON file directly inside a directory |

Use `check --baseline PREVIOUS` to see lost and recovered tests. The required tests stay the same. Set `--format` to `text` (default), `json` or `markdown`.

| Exit code | Meaning |
| --- | --- |
| `0` | All required tests passed and the report contains no other failures or errors |
| `1` | A required test is missing, skipped, failed or errored, another test failed or errored, or the runner reported a nonzero exit |
| `2` | Invalid command, incompatible reports or ambiguous evidence |

### Report requirements

- Use [JUnit XML or JSON](docs/integration.md#supported-reports) consistently. Learning requires identical test IDs, at least one initial failure, no skips or errors, and a fully passing fixed run.
- A renamed test counts as missing until a maintainer reviews the new ID. Additional passing tests cannot replace a required one.
- The CLI reads test results. It cannot verify the runner, inspect assertions or establish why an agent omitted a test.

## Contributing

See the [contribution guide](CONTRIBUTING.md) for local tests and fixture guidelines. [Report a pilot result](https://github.com/September999999999/agent-regression/issues/new?template=pilot.md) to share a missed test, false alarm or installation issue. Remove private data before sharing reports.

## License

[MIT](LICENSE)
