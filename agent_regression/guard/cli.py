"""CLI and CI output for Agent Regression."""

import argparse
from html import escape
import json
from pathlib import Path
import sys

from .core import check, learn, load_cases, parse, read


def render(report, style):
    if style == "json":
        return json.dumps(report, ensure_ascii=True, indent=2)
    md = style == "markdown"
    outcome = "PASS" if report["passed"] else "BLOCK"
    lines = [
        ("### " if md else "") + f"Agent Regression · {outcome}",
        f"{report['cases']} case(s) · {report['required']} required test(s) · {report['reported']} reported",
    ]
    if report["baseline_sha256"]:
        lines.append(
            f"{report['lost']} lost · {report['recovered']} recovered (case/test pairs)"
        )

    def field(s):
        return "<code>" + escape(s).replace("|", "&#124;") + "</code>" if md else s

    rows = [i for i in report["items"] if i["status"] != "passed" or i["change"]]
    if rows and md:
        lines += [
            "",
            "| Case | Role | Test | Baseline | Current | Change |",
            "|---|---|---|---|---|---|",
        ]
    for r in rows:
        cells = [
            field(r["case"]),
            r["role"],
            field(r["test"]),
            r["previous"] or "—",
            r["status"],
            r["change"] or "—",
        ]
        lines.append(
            "| " + " | ".join(cells) + " |"
            if md
            else f"  {r['status'].upper():9} {cells[0]} · {cells[1]} · {cells[2]}"
            + (f" ({cells[-1]})" if r["change"] else "")
        )
    for key, value in report["other_failures"].items():
        lines.append(f"- Additional {value} test {field(key)}")
    if report["runner_exit"]:
        lines.append(f"Runner exit code {report['runner_exit']}")
    if any(r["status"] == "missing" for r in rows):
        lines += [
            "",
            "Re-run the missing tests or review their IDs if they were renamed.",
        ]
    return "\n".join(lines)


def demo():
    def sample(omit=False, red=False, extra=False):
        rows = [
            dict(
                id="test_checkout::test_shipping_" + side + "_threshold",
                status="passed",
            )
            for side in ("below", "above")
        ]
        if not omit:
            rows.append(
                dict(
                    id="test_checkout::test_free_shipping_at_threshold",
                    status="failed" if red else "passed",
                )
            )
        if extra:
            rows.append(
                dict(
                    id="test_checkout::test_shipping_one_cent_below_threshold",
                    status="passed",
                )
            )
        return parse(json.dumps({"tests": rows}).encode())

    before, after, partial = sample(red=True), sample(), sample(omit=True)
    cases = [learn("checkout-42", before, after)]
    print(
        "Offline demo · simulated reports\n\nTwo passing tests cover $40 and $60. Did we check free shipping at $50?"
    )
    print(render(check(cases, partial, after), "text"))
    print("\nAfter restoring the $50 test and adding a $49.99 test")
    print(render(check(cases, sample(extra=True), partial), "text"))


def main(argv=None):
    app = argparse.ArgumentParser(
        prog="agent-regression",
        description="Check whether a test run still covers known, previously fixed bugs.",
    )
    app.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    commands = app.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="show a missing test and its recovery offline")
    learn_cmd = commands.add_parser("learn", help="capture one historical fix")
    learn_cmd.add_argument("before", type=Path)
    learn_cmd.add_argument("after", type=Path)
    learn_cmd.add_argument("--name", required=True)
    learn_cmd.add_argument(
        "-o", "--output", type=Path, help="write a new case instead of stdout"
    )
    gate = commands.add_parser(
        "check", help="check a report against a case or a folder of cases"
    )
    gate.add_argument("cases", type=Path)
    gate.add_argument("report", type=Path)
    gate.add_argument(
        "--baseline",
        type=Path,
        help="also list tests lost or recovered vs. this report",
    )
    gate.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    args = app.parse_args(argv)
    try:
        if args.command == "demo":
            demo()
        elif args.command == "learn":
            case = learn(args.name, parse(read(args.before)), parse(read(args.after)))
            result = json.dumps(case, ensure_ascii=False, indent=2)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with args.output.open("x", encoding="utf-8") as f:
                    f.write(result + "\n")
            else:
                print(result)
        else:
            data = check(
                load_cases(args.cases),
                parse(read(args.report)),
                parse(read(args.baseline)) if args.baseline else None,
            )
            print(render(data, args.format))
            return 0 if data["passed"] else 1
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Invalid evidence — {exc}", file=sys.stderr)
        return 2
    return 0
