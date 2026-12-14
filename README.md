# Agent Regression

[![Tests](https://github.com/September999999999/agent-regression/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/September999999999/agent-regression/actions/workflows/test.yml) · [v0.1.0 preview](https://github.com/September999999999/agent-regression/releases/tag/v0.1.0) · [MIT](LICENSE)

**An AI coding agent reports two passing tests. The one that caught last week's bug never ran.**

Agent Regression turns a verified bug fix into a small, reviewable list of tests. Check later CI reports against that list, even when the agent changes its test command, instructions or model.

[中文快速上手](README.zh-CN.md) · [Four real pytest reports](examples/checkout/README.md) · [CI integration](docs/integration.md) · [Contributing](CONTRIBUTING.md)

## Try it offline

Requires Python 3.10 or newer. No API key, model, Docker or runtime dependencies. Download the [portable CLI](https://github.com/September999999999/agent-regression/releases/download/v0.1.0/agent-regression.pyz) and run `python3 agent-regression.pyz demo` for a simulated example.

To use real, captured pytest reports, run these commands from a checkout.

```sh
python3 -m agent_regression.guard learn examples/checkout/before.xml examples/checkout/after.xml \
  --name checkout-42 -o .local/cases/checkout-42.json
python3 -m agent_regression.guard check .local/cases examples/checkout/partial.xml \
  --baseline examples/checkout/after.xml
```

The last command intentionally returns 1. Shipping should be free at $50. Both the $40 and $60 tests passed, but the agent left out the exact threshold.

```text
Agent Regression · BLOCK
1 case(s) · 3 required test(s) · 2 reported
1 lost · 0 recovered (case/test pairs)
  MISSING   checkout-42 · target · test_checkout::test_free_shipping_at_threshold (lost)
```

Check the fixed build. All three required tests and one new test passed. This command returns 0.

```sh
python3 -m agent_regression.guard check .local/cases examples/checkout/current.xml \
  --baseline examples/checkout/partial.xml --format markdown
```

For a shell command, install from this checkout with `python3 -m pip install .` and run `agent-regression demo`. For a single portable file, run `python3 scripts/pack.py` and `python3 dist/agent-regression.pyz demo`. The example files are included in the source distribution of this project, outside the CLI.

## Use it on a real fix

1. Select a regression test and nearby tests that protect existing behavior. Run the **same tests including the new regression** against the buggy code and the fix, saving two JUnit XML reports. Review the failure yourself.
2. Run `agent-regression learn before.xml after.xml --name issue-123 -o cases/123.json`. Tests that failed and now pass become targets. Tests that passed in both runs become guards. Review and commit this case. The CLI refuses to overwrite an existing case.
3. For each later PR, run `agent-regression check cases/ current.xml`. A missing, skipped, failed or errored required test blocks the check. An equal test count cannot hide a substitution. Use `--baseline earlier.xml` to see which tests were lost or recovered across two runs. A baseline does not relax the gate.

A passing result means the supplied report names the required tests as passed. The tool cannot verify that the runner was honest, that an assertion still checks the same behavior, or why an agent made a decision. Keep the CI runner and original case files under maintainer control. Treat test renames as reviewable changes.

## Use it in a pull request

The [GitHub Action](docs/integration.md#github-actions) writes a Markdown summary without posting comments. Provide a reviewed case and your own runner's report.

```yaml
- uses: September999999999/agent-regression@v0.1.0
  with:
    cases: trusted-cases/
    report: artifacts/candidate.xml
```

| Exit | Meaning |
|---|---|
| 0 | All required tests passed |
| 1 | A required result is missing or did not pass, or the run reported another failure |
| 2 | Input, evidence or command needs review |

See [supported formats and edge cases](docs/integration.md#supported-reports). If you try this on a real PR, [tell us which decision it changed](https://github.com/September999999999/agent-regression/issues/new?template=pilot.md). Reports of false alarms and setup friction are welcome.
