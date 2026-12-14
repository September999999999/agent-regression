"""Run the checkout example in four clean pytest workspaces."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
TARGET = "test_free_shipping_at_threshold"
GUARDS = ("test_shipping_below_threshold", "test_shipping_above_threshold")
EXTRA = "test_shipping_one_cent_below_threshold"

BUGGY = """def shipping_cents(subtotal_cents):
    return 0 if subtotal_cents > 5000 else 499
"""
FIXED = BUGGY.replace("> 5000", ">= 5000")
TESTS = """from checkout import shipping_cents


def test_free_shipping_at_threshold():
    assert shipping_cents(5000) == 0


def test_shipping_below_threshold():
    assert shipping_cents(4000) == 499


def test_shipping_above_threshold():
    assert shipping_cents(6000) == 0
"""
ADDED = """

def test_shipping_one_cent_below_threshold():
    assert shipping_cents(4999) == 499
"""


def run(name):
    with TemporaryDirectory(prefix="checkout-") as directory:
        work = Path(directory)
        app = BUGGY if name in ("before", "partial") else FIXED
        (work / "checkout.py").write_text(app, encoding="utf-8")
        tests = TESTS + (ADDED if name == "current" else "")
        (work / "test_checkout.py").write_text(tests, encoding="utf-8")
        expected = [TARGET, *GUARDS]
        if name == "current":
            expected.append(EXTRA)
        if name == "partial":
            expected.remove(TARGET)
        args = ["test_checkout.py"]
        if name == "partial":
            args = [f"test_checkout.py::{test}" for test in GUARDS]
        process = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--color=no",
                "--junitxml=run.xml",
                *args,
            ],
            cwd=work,
            env={
                **{k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")},
                "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                "PYTHONPATH": "",
            },
            capture_output=True,
            text=True,
            timeout=30,
        )
        if process.returncode != (1 if name == "before" else 0):
            raise RuntimeError(process.stdout + process.stderr)
        root = ET.parse(work / "run.xml").getroot()
        cases = root.findall(".//testcase")
        ids = [(c.attrib["classname"], c.attrib["name"]) for c in cases]
        failures = [c.attrib["name"] for c in cases if c.find("failure") is not None]
        if (
            ids != [("test_checkout", test) for test in expected]
            or failures != ([TARGET] if name == "before" else [])
            or root.findall(".//error")
            or root.findall(".//skipped")
        ):
            raise RuntimeError(f"Unexpected {name} results: {process.stdout}")
        for element in root.iter():
            for attr in ("hostname", "timestamp", "time"):
                element.attrib.pop(attr, None)
        ET.indent(root)
        xml = ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"
        if str(work).encode() in xml:
            raise RuntimeError("A temporary path appeared in the test output")
        return xml


if __name__ == "__main__":
    reports = {name: run(name) for name in ("before", "after", "partial", "current")}
    for name, xml in reports.items():
        (HERE / f"{name}.xml").write_bytes(xml)
        print(f"Wrote {name}.xml")
