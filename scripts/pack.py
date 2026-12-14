"""Build a portable, deterministic CLI with only Python's standard library."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import argparse

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("dest", type=Path, nargs="?", default=ROOT / "dist/agent-regression.pyz")
out = p.parse_args().dest
out.parent.mkdir(exist_ok=True, parents=True)
with ZipFile(out, "w") as z:

    def add(path, content):
        z.writestr(ZipInfo(path), content, compress_type=ZIP_DEFLATED)

    add(
        "__main__.py",
        "from agent_regression.guard.cli import main\nraise SystemExit(main())\n",
    )
    add("agent_regression/__init__.py", b"")
    add("LICENSE", (ROOT / "LICENSE").read_bytes())
    for file in sorted((ROOT / "agent_regression/guard").glob("*.py")):
        add(file.relative_to(ROOT).as_posix(), file.read_bytes())
print(out)
