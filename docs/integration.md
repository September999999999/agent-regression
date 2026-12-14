# Put a historical bug into CI

Start with one issue that a maintainer has already confirmed. Pick a test that failed for that specific reason and a few nearby tests that passed. Keep the selection small enough to run on every relevant PR.

## Learn the case

Run the exact same tests with the same reporter on both code versions. Apply the regression test itself on both versions. If your PR changes the test name or edits its assertions, make sure the two input reports still exercise the same assertions.

```sh
agent-regression learn before.xml after.xml --name issue-123 -o cases/123.json
```

The sample [checkout generator](../examples/checkout/generate.py) shows how to produce both reports using pytest. On a real project you can use `python -m pytest tests/test_checkout.py --junitxml=before.xml` and repeat with `after.xml` on the fixed version. Review the original failure. Learning rejects mismatched test sets, skips, setup errors, no failing target or an incomplete fix. JSON input with a runner exit code must use 1 before and 0 after. Report digests are for provenance. They cannot authenticate the runner.

Inspect the generated JSON before committing it. Keep its directory dedicated to case files. Every JSON file directly inside the directory is checked. The tool never copies logs or assertion text to the case. IDs and parameters may themselves contain sensitive data, so use safe names.

## Check a later run

```sh
agent-regression check cases/ candidate.xml --baseline previous.xml --format markdown
agent-regression check cases/ candidate.xml --format json
```

Use a single case file to check only that issue. If two cases share a test, the required test count deduplicates it, while findings and changes count case/test pairs. The optional baseline gives context. Passing the check always requires the current report to contain every required ID as passed. Extra failures and errors also block. Additional skipped tests outside the case are ignored. Keep your normal test runner exit check.

| Exit | Meaning | Response |
|---|---|---|
| 0 | All required tests passed | Continue regular CI |
| 1 | Required test absent or not passed, extra failure or error, or nonzero runner exit | Run missing tests or investigate reported failures |
| 2 | Incomplete input, incompatible format, duplicate IDs, bad counts or invalid command | Correct the evidence or command |

When changing agent instructions, collect reports in comparable workspaces and run the check on each. Keep the task, runner and test inventory stable. Repeating runs helps distinguish general behavior from a single missed test. A changed status alone cannot prove what caused it.

## GitHub Actions

The [composite action](../action.yml) runs on a Linux runner with Python 3.10+ and Bash. It adds a Markdown summary to the job and returns the checker exit code. The example assumes an existing Python 3.10+ setup, reviewed case files in `trusted-cases/` and fresh test output. Add the step after the test runner writes its report.

```yaml
- name: Check historical regression tests
  uses: September999999999/agent-regression@v0.1.0
  with:
    cases: trusted-cases/
    report: artifacts/candidate.xml
    baseline: artifacts/previous.xml
```

The baseline input is optional. The [project workflow](../.github/workflows/test.yml) exercises the action from its own checkout. For a required check, pin the action to a reviewed commit and use cases from a trusted revision. Keep the independent test runner check and avoid reusing earlier reports for the candidate.

## Supported reports

- **JUnit XML** uses `classname::name`, falling back to `file` or a unique containing suite name. Parameter suffixes matter. Include one record per identity, with consistent suite counters. Ambiguous retries and unknown outcome markers are rejected. Produce one consolidated report per comparison. Keep the same reporter across runs, even when both reporters emit XML.
- **JSON** accepts `{"tests":[{"id":"checkout::free_shipping","status":"passed"}],"exit":0}`. Exit is optional. Status is one of `passed`, `failed`, `error` and `skipped`. IDs are exact. A JSON case cannot be paired with XML.
- Inputs must fit in 32 MiB each. Merge sharded output upstream and review intentional renames explicitly. A missing test can indicate a renamed ID or changed matrix rather than a bug. The tool reads reports, never executes test commands or contacts a model provider.
