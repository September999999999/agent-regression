"""Read JUnit test evidence without importing a test runner or running code."""

from collections import Counter
from xml.etree import ElementTree as ET


class _TreeBuilder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("JUnit XML must not contain a DOCTYPE or entity declarations")


_OUTCOMES = {"error": "error", "failure": "failed", "skipped": "skipped"}
_STATES = {
    "pass": "passed",
    "passed": "passed",
    "success": "passed",
    "fail": "failed",
    "failed": "failed",
    "failure": "failed",
    "error": "error",
    "skipped": "skipped",
    "ignored": "skipped",
    "disabled": "skipped",
    "notrun": "skipped",
    "suppressed": "skipped",
    # GoogleTest records whether it ran separately from the outcome.
    "run": None,
    "completed": None,
}


def _status(node: ET.Element, key: str) -> str:
    if (node.text or "").strip() or any((c.tail or "").strip() for c in node):
        raise ValueError(f"Unexpected text in JUnit {node.tag} {key!r}")
    states = []
    if node.tag == "testcase":
        for name in (
            "disabled",
            "skipped",
            "failed",
            "failure",
            "error",
            "success",
            "rerun",
            "retries",
        ):
            if name in node.attrib:
                raise ValueError(f"Unsupported JUnit {name} attribute for {key!r}")
    for name in ("status", "result", "outcome"):
        if name in node.attrib:
            value = node.get(name).strip().lower()
            if value not in _STATES:
                raise ValueError(f"Unknown JUnit {name} {value!r} for {key!r}")
            if _STATES[value]:
                states.append(_STATES[value])
    if node.tag != "testcase" and any(s != "passed" for s in states):
        raise ValueError(f"Non-passing JUnit suite status for {key!r}")
    if len(set(states)) > 1:
        raise ValueError(f"Conflicting JUnit status attributes for {key!r}")
    return states[0] if states else ""


def _metadata(node: ET.Element) -> bool:
    if node.tag == "properties":
        if any(p.tag != "property" or len(p) for p in node):
            raise ValueError("Unexpected element in JUnit properties")
        return True
    return node.tag in {"system-out", "system-err"} and not len(node)


def _outcome(case: ET.Element, key: str) -> str:
    state = _status(case, key)
    markers = []
    for child in case:
        if _metadata(child):
            continue
        if child.tag not in _OUTCOMES or len(child):
            raise ValueError(f"Unsupported JUnit marker {child.tag!r} for {key!r}")
        markers.append(_OUTCOMES[child.tag])
    if len(markers) > 1 or (markers and state and state != markers[0]):
        raise ValueError(f"Ambiguous JUnit outcome for {key!r}")
    return markers[0] if markers else state or "passed"


def _validate_counts(suite: ET.Element, counts: Counter) -> None:
    expected = {
        "tests": sum(counts.values()),
        "errors": counts["error"],
        "failures": counts["failed"],
        "skipped": counts["skipped"],
        "passed": counts["passed"],
    }
    for field, count in expected.items():
        value = suite.get(field)
        if value is not None and (
            not value.isascii() or not value.isdecimal() or int(value) != count
        ):
            raise ValueError(
                f"JUnit {field}={value!r} disagrees with {count} test records"
            )
    disabled = suite.get("disabled", "0")
    if (
        not disabled.isascii()
        or not disabled.isdecimal()
        or int(disabled) > counts["skipped"]
    ):
        raise ValueError("JUnit disabled count lacks matching skipped test records")


def parse_junit(raw: bytes) -> dict[str, str]:
    """Read classname::name identities, falling back to file, then a unique suite.

    Suite counts include descendants. Ambiguous reports and retries are errors.
    """
    if not isinstance(raw, bytes):
        raise ValueError("Expected JUnit XML bytes")
    try:
        root = ET.fromstring(raw, parser=ET.XMLParser(target=_TreeBuilder()))
    except (ET.ParseError, LookupError, UnicodeError) as exc:
        raise ValueError(f"Invalid JUnit XML ({exc})") from exc
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    names = Counter(s.get("name") for s in root.iter("testsuite"))
    results = {}

    def walk(node, depth):
        if depth > 64 or node.tag not in ("testsuites", "testsuite"):
            raise ValueError("Invalid JUnit suite hierarchy")
        suite = node.get("name", "")
        _status(node, suite)
        counts = Counter()
        for child in node:
            if child.tag in ("testsuite", "testsuites"):
                counts.update(walk(child, depth + 1))
            elif child.tag == "testcase" and node.tag == "testsuite":
                owner = child.get("classname") or child.get("file")
                if not owner and names[suite] == 1:
                    owner = suite
                name = child.get("name", "")
                if (
                    not owner
                    or not owner.strip()
                    or not name.strip()
                    or "::" in owner
                    or owner.endswith(":")
                ):
                    raise ValueError("Missing or ambiguous JUnit test identity")
                key = f"{owner}::{name}"
                if key in results:
                    raise ValueError(f"Duplicate JUnit test {key!r}")
                results[key] = _outcome(child, key)
                counts[results[key]] += 1
            elif not _metadata(child):
                raise ValueError(f"Unexpected JUnit suite child {child.tag!r}")
        _validate_counts(node, counts)
        return counts

    walk(root, 0)
    if not results:
        raise ValueError("JUnit report contains no tests")
    return results
