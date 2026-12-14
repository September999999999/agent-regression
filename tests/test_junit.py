"""Offline JUnit fixtures for evidence ingestion."""

import unittest

from agent_regression.guard.junit import parse_junit


class JUnitTests(unittest.TestCase):
    def test_pytest_layout(self):
        report = b"""<?xml version="1.0" encoding="utf-8"?>
        <testsuites><testsuite name="pytest" errors="1" failures="1" skipped="1"
           tests="4" time="0.012" timestamp="2026-01-01T00:00:00" hostname="ci">
          <properties><property name="arch" value="arm64" /></properties>
          <testcase classname="test_order" name="test_price[a::b &amp; c]" time="0.000"/>
          <testcase classname="test_order" name="test_return">
            <failure message="assert 1 == 2">output</failure>
            <system-out><![CDATA[<testcase name="extra" />]]></system-out>
          </testcase>
          <testcase classname="test_order" name="test_hold">
            <skipped type="pytest.skip" message="waiting"/>
          </testcase>
          <testcase classname="test_order" name="test_cancel">
            <error message="fixture failed"/>
          </testcase>
        </testsuite></testsuites>"""
        self.assertEqual(
            parse_junit(report),
            {
                "test_order::test_price[a::b & c]": "passed",
                "test_order::test_return": "failed",
                "test_order::test_hold": "skipped",
                "test_order::test_cancel": "error",
            },
        )

    def test_nested_suites_namespaces_and_fallbacks(self):
        report = b"""<testsuites xmlns="urn:ci" tests="3" failures="1">
          <testsuite name="first"><testsuite name="inside" tests="2">
            <testcase classname="A" file="b.py" name="m" status="run" result="completed"/>
            <testcase file="b.py" name="m" result="failed"/>
          </testsuite></testsuite>
          <testsuite name="second"><testcase name="m" status="ignored"/></testsuite>
        </testsuites>"""
        self.assertEqual(
            parse_junit(report),
            {"A::m": "passed", "b.py::m": "failed", "second::m": "skipped"},
        )

    def test_invalid_evidence(self):
        for data in (
            b"",
            b"not an XML file",
            b'<testsuite name="s"><testcase name="x">failed</testcase></testsuite>',
            b'<testsuite name="s"><testcase name="x" disabled="true"/></testsuite>',
            b'<testsuite name="s"><testcase name="x" retries="1"/></testsuite>',
            b"<testsuite/>",
            b"<testsuites/>",
            b'<testsuite><testcase name="missing-owner"/></testsuite>',
            b'<testsuite name="s"><testcase name="  "/></testsuite>',
            b'<testsuite name="s"><testcase name="x"/><testcase name="x"/></testsuite>',
            b'<testsuites><testsuite name="s"><testcase name="x"/></testsuite><testsuite name="s"><testcase name="y"/></testsuite></testsuites>',
            b'<testsuite name="s"><testcase name="x"/><error/></testsuite>',
            b'<testsuite name="s"><testcase name="x"/><failure/></testsuite>',
            b'<testsuite name="s" status="failed"><testcase name="x"/></testsuite>',
            b'<testsuite name="s"><testcase name="x" status="pending"/></testsuite>',
            b'<testsuite name="s"><testcase name="x" status="passed"><failure/></testcase></testsuite>',
            b'<testsuite name="s"><testcase name="x" status="passed" result="failed"/></testsuite>',
            b'<testsuite name="s"><testcase name="x"><rerunFailure/></testcase></testsuite>',
            b'<testsuite name="s"><testcase name="x"><failure/><error/></testcase></testsuite>',
            b'<testsuite name="s"><testcase name="x"><flakyFailure/></testcase></testsuite>',
            b'<testsuite name="s"><testcase name="x"><unknown/></testcase></testsuite>',
            b'<testsuite name="s"><testcase name="x"><system-out><failure/></system-out></testcase></testsuite>',
            b'<testsuites tests="1"><testsuite name="s"><testcase name="x"/></testsuite><testsuite name="t"><testcase name="y"/></testsuite></testsuites>',
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_junit(data)

    def test_false_totals(self):
        for attr in [
            'tests="2"',
            'errors="1"',
            'failures="1"',
            'skipped="1"',
            'disabled="1"',
            'passed="0"',
            'tests="-1"',
            'tests="?"',
        ]:
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                parse_junit(
                    f'<testsuite name="a" {attr}><testcase name="x"/></testsuite>'.encode()
                )

    def test_dtd_and_entities(self):
        xml = '<!DOCTYPE testsuite [<!ENTITY a "fake">]><testsuite name="s"><testcase name="&a;"/></testsuite>'
        for encoding in ("utf-8", "utf-16"):
            with (
                self.subTest(encoding=encoding),
                self.assertRaisesRegex(ValueError, "DOCTYPE"),
            ):
                parse_junit(xml.encode(encoding))

    def test_deeply_nested_suites(self):
        with self.assertRaises(ValueError):
            parse_junit(
                b"<testsuites>" * 100
                + b'<testsuite name="s"><testcase name="x"/></testsuite>'
                + b"</testsuites>" * 100
            )
