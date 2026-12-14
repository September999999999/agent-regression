# Contributing

A useful first contribution is a small regression case from a project you maintain, a minimal example of a report dialect that fails to parse, or a reproducible false positive. Use the [pilot template](.github/ISSUE_TEMPLATE/pilot.md) to explain how a finding affected a real decision.

Please remove credentials, runner paths, hostnames, private identifiers and personal data. Prefer small synthetic fixtures to entire raw logs. Only include materials you have permission to share. Explain what you verified, including the expected failing ID, the protection tests, the report producer and version, and the change that restored coverage.

From a checkout, run the offline suite and portable CLI with Python 3.10+.

```sh
python3 -m unittest tests.test_guard tests.test_junit
python3 scripts/pack.py
python3 dist/agent-regression.pyz demo
```

Run the full offline suite with `python3 -m unittest discover`. Include a failing example for each behavior change and cover both the expected success and the nearest invalid input. Keep CLI dependencies in the standard library.
