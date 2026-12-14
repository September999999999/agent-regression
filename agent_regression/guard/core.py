"""Learn confirmed historical regressions, then check later test reports."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

from .junit import parse_junit

SCHEMA = "agent-regression/v1"
STATUSES = {"passed", "failed", "skipped", "error"}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return result


def name(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or value.strip() != value
        or not value.isprintable()
        or len(value) > 4096
    ):
        raise ValueError(
            "Expected a printable, non-empty identifier without surrounding whitespace"
        )
    return value


def read(path):
    with Path(path).open("rb") as f:
        data = f.read(32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024:
        raise ValueError("Reports must fit in 32 MiB")
    return data


@dataclass(frozen=True)
class Report:
    kind: str
    digest: str
    results: dict[str, str]
    exit_code: int | None


def parse(data):
    """Read the original ID space. Never infer a path from a class name."""
    digest = sha256(data).hexdigest()
    if not data.lstrip().startswith(b"{"):
        return Report(
            "junit", digest, {name(k): v for k, v in parse_junit(data).items()}, None
        )
    obj = json.loads(data, object_pairs_hook=unique)
    if not isinstance(obj.get("tests"), list) or not obj["tests"]:
        raise ValueError("Expected a non-empty JSON tests array")
    results = {}
    for row in obj["tests"]:
        if not isinstance(row, dict):
            raise ValueError("Expected a test object")
        key = name(row.get("id"))
        status = row.get("status")
        if key in results or not isinstance(status, str) or status not in STATUSES:
            raise ValueError(f"Duplicate or invalid result for {key!r}")
        results[key] = status
    code = obj.get("exit")
    if "exit" in obj and type(code) is not int:
        raise ValueError("Invalid test runner exit code")
    return Report("json", digest, results, code)


def learn(case_name, before, after):
    if before.kind != after.kind or before.results.keys() != after.results.keys():
        raise ValueError(
            "Run the same selected tests with the same reporter before and after the fix"
        )
    if before.exit_code not in (None, 1) or after.exit_code not in (None, 0):
        raise ValueError("Unexpected runner exit codes for a failing then passing run")
    if set(before.results.values()) - {"passed", "failed"} or set(
        after.results.values()
    ) != {"passed"}:
        raise ValueError(
            "Expected only passing or failing tests before and all tests passing after"
        )
    targets = sorted(k for k, v in before.results.items() if v == "failed")
    if not targets:
        raise ValueError("No failing test was fixed")
    return dict(
        schema=SCHEMA,
        case=name(case_name),
        kind=before.kind,
        targets=targets,
        guards=sorted(k for k, v in before.results.items() if v == "passed"),
        before_sha256=before.digest,
        after_sha256=after.digest,
    )


def validate(case):
    keys = {
        "schema",
        "case",
        "kind",
        "targets",
        "guards",
        "before_sha256",
        "after_sha256",
    }
    if (
        not isinstance(case, dict)
        or set(case) != keys
        or case["schema"] != SCHEMA
        or case["kind"] not in ("json", "junit")
        or not case["targets"]
    ):
        raise ValueError("Invalid regression case or schema version")
    name(case["case"])
    for key in ("before_sha256", "after_sha256"):
        if not re.fullmatch(r"[a-f0-9]{64}", name(case[key])):
            raise ValueError("Invalid source digest")
    if case["before_sha256"] == case["after_sha256"]:
        raise ValueError("Identical source digests")
    if not all(isinstance(case[k], list) for k in ("targets", "guards")):
        raise ValueError("Expected lists of target and guard tests")
    ids = [name(x) for x in case["targets"] + case["guards"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Each test must occur once within a case")


def load_cases(path):
    p = Path(path)
    paths = sorted(p.glob("*.json")) if p.is_dir() else [p]
    if not paths:
        raise ValueError("No JSON cases in this directory")
    return [json.loads(read(f), object_pairs_hook=unique) for f in paths]


def check(cases, current, baseline=None):
    if not cases:
        raise ValueError("No cases supplied")
    seen = set()
    tested = set()
    items = []
    for case in cases:
        validate(case)
        if case["kind"] != current.kind or (baseline and baseline.kind != current.kind):
            raise ValueError("Case and reports must use the same ID format")
        if case["case"] in seen:
            raise ValueError("Duplicate case name")
        seen.add(case["case"])
        for role in ("targets", "guards"):
            for test in case[role]:
                now = current.results.get(test, "missing")
                was = baseline.results.get(test, "missing") if baseline else None
                change = None
                if baseline:
                    if was == "passed" and now != "passed":
                        change = "lost"
                    elif was != "passed" and now == "passed":
                        change = "recovered"
                items.append(
                    dict(
                        case=case["case"],
                        role=role[:-1],
                        test=test,
                        status=now,
                        previous=was,
                        change=change,
                    )
                )
                tested.add(test)
    unrelated = {
        k: v
        for k, v in current.results.items()
        if k not in tested and v in ("error", "failed")
    }
    failed = sum(i["status"] != "passed" for i in items)
    return dict(
        passed=not (failed or unrelated or current.exit_code),
        cases=len(seen),
        required=len(tested),
        reported=len(current.results),
        current_sha256=current.digest,
        baseline_sha256=baseline.digest if baseline else None,
        runner_exit=current.exit_code,
        other_failures=unrelated,
        outcomes=dict(Counter(i["status"] for i in items)),
        lost=sum(i["change"] == "lost" for i in items),
        recovered=sum(i["change"] == "recovered" for i in items),
        items=items,
    )
