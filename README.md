<h1 align="center">Agent Regression</h1>

<p align="center">
  <strong>“All 1,000 tests passed,” says your AI agent.</strong><br>
  <strong>“I clicked Pay once. Why was I charged twice?”</strong>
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

**Agent Regression flags missing tests before you merge an AI-generated PR.** Give it the test reports from before and after a bug fix. It checks future JUnit XML or JSON reports for the exact tests that caught that bug.

Imagine a payment times out. The app retries and charges the customer twice. You fix it and add a test. Weeks later, your coding agent opens a PR. **Both main and the PR show 1,000 passed, 0 failed.** Here's what changed.

```diff
  999 unchanged tests
- test_retry_charges_once
+ test_receipt_logo
```

Would you merge a payment change on the strength of a passing logo test?

```text
Agent Regression · BLOCK
1 case(s) · 1 required test(s) · 1000 reported
1 lost · 0 recovered (case/test pairs)
  MISSING   payments-42 · target · test_retry_charges_once (lost)
```

[Quick start](#quick-start) · [Installation](#installation) · [Example](#example) · [GitHub Actions](#github-actions) · [CLI reference](#cli-reference) · [Contributing](#contributing)

## Quick start

All you need is **Python 3.10+** and curl. Once downloaded, the single-file CLI runs offline with no third-party dependencies, API keys or model calls.

```sh
curl -fsSLO https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz
python3 agent-regression.pyz --version
```

Already have reports from a bug fix? [Build your first case](docs/integration.md#learn-the-case). Otherwise, [try the payment example](#example) with the portable CLI.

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

Reproduce the missing test with simulated JSON reports. Everything runs locally. No payment requests are made. Download the portable CLI above, then run the steps in the same Bash or zsh session.

<details>
<summary><strong>Set up the example · Expand and run this snippet to generate five reports</strong></summary>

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

### 1. Capture the test that caught the double charge

`test_retry_charges_once` failed before the fix and passed afterward. The `learn` command records it as a target. For a real fix, confirm the failure cause and review the generated case.

```sh
python3 agent-regression.pyz learn "$work/before.json" "$work/after.json" \
  --name payments-42 -o "$work/case.json"
```

### 2. Check the green PR

The PR traded the retry test for a receipt logo test. The pass count stayed the same. The check names the missing test and **intentionally exits with code 1**.

```sh
python3 agent-regression.pyz check "$work/case.json" "$work/pr.json" \
  --baseline "$work/main.json"
```

### 3. Run the missing test

Keep both tests. With all 1,001 tests passing, the check reports `1 recovered` and exits with code `0`.

```sh
python3 agent-regression.pyz check "$work/case.json" "$work/fixed.json" \
  --baseline "$work/pr.json" --format markdown
```

A missing test means the PR left the payment retry unverified. Run that test to find out whether the bug actually returned.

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
