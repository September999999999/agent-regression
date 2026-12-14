"""Offline checks against the captured pytest example."""

from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest

from agent_regression.guard.cli import main, render
from agent_regression.guard.core import check, learn, parse

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/checkout"


def report(name):
    return parse((EX / (name + ".xml")).read_bytes())


def cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(map(str, args)))
    return code, out.getvalue(), err.getvalue()


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.pre = report("before")
        self.post = report("after")
        self.partial = report("partial")
        self.case = learn("shipping", self.pre, self.post)

    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Path(temp) / "cases"
            path = store / "shipping.json"
            args = (
                "learn",
                EX / "before.xml",
                EX / "after.xml",
                "--name",
                "shipping",
                "-o",
                path,
            )
            self.assertEqual(cli(*args)[0], 0)
            self.assertEqual(cli(*args)[0], 2)
            self.assertNotIn("499", path.read_text().split('"before_sha256"')[0])
            self.assertEqual(cli("check", store, EX / "current.xml")[0], 0)
            code, output, err = cli(
                "check",
                store,
                EX / "partial.xml",
                "--format",
                "json",
                "--baseline",
                EX / "after.xml",
            )
            self.assertEqual((code, err), (1, ""))
            self.assertEqual(json.loads(output)["lost"], 1)
            self.assertEqual(cli("check", store, EX / "before.xml")[0], 1)
            self.assertEqual(cli("check", store, EX / "missing.xml")[0], 2)
            path.write_text("{}")
            self.assertEqual(cli("check", store, EX / "after.xml")[0], 2)

    def test_all_green_missing_target(self):
        data = check([self.case], self.partial, self.post)
        self.assertFalse(data["passed"])
        self.assertEqual(
            self.case["targets"], ["test_checkout::test_free_shipping_at_threshold"]
        )
        self.assertEqual(data["outcomes"], {"passed": 2, "missing": 1})
        self.assertEqual(data["items"][0]["change"], "lost")
        self.assertEqual(
            check([self.case], report("current"), self.partial)["recovered"], 1
        )

    def test_skip_is_not_a_pass(self):
        xml = (
            (EX / "after.xml")
            .read_bytes()
            .replace(b'skipped="0"', b'skipped="1"')
            .replace(b" />", b"><skipped /></testcase>", 1)
        )
        skipped = parse(xml)
        self.assertFalse(check([self.case], skipped)["passed"])
        with self.assertRaises(ValueError):
            learn("bug", self.pre, skipped)

    def test_duplicates_mixed_formats_and_missing_targets(self):
        current = parse(b'{"tests":[{"id":"x","status":"passed"}]}')
        for cases in (
            [],
            [self.case] * 2,
            [dict(self.case, targets=[])],
            [dict(self.case, guards=self.case["targets"])],
            [dict(self.case, kind="json")],
        ):
            with self.assertRaises(ValueError):
                check(cases, self.post)
        with self.assertRaises(ValueError):
            check([self.case], self.post, current)
        for rows in (
            b'{"tests":[]}',
            b'{"tests":[{"id":"x","status":"passed","status":"failed"}]}',
            b'{"tests":[{"id":"x","status":"passed"},{"id":"x","status":"passed"}]}',
        ):
            with self.assertRaises(ValueError):
                parse(rows)

    def test_learning_is_strict(self):
        for red, green in (
            (self.post, self.post),
            (self.pre, self.partial),
            (self.pre, self.pre),
        ):
            with self.assertRaises(ValueError):
                learn("foo", red, green)

    def test_cannot_hide_other_failures(self):
        xml = (
            (EX / "current.xml")
            .read_bytes()
            .replace(b'failures="0"', b'failures="1"')
            .replace(
                b'test_shipping_one_cent_below_threshold" />',
                b'test_shipping_one_cent_below_threshold"><failure /></testcase>',
            )
        )
        r = check([self.case], parse(xml))
        self.assertFalse(r["passed"])
        self.assertEqual(len(r["other_failures"]), 1)

    def test_markdown_format(self):
        d = check([dict(self.case, case="example | <file>")], self.partial)
        self.assertIn("&#124; &lt;file&gt;", render(d, "markdown"))
