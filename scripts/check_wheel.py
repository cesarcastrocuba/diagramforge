"""Build the wheel and check that it ships every token file, schema and icon pack."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "diagramforge"
DATA = ("tokens", "schemas", "icons/packs")


def main() -> int:
    expected = {
        path.relative_to(PACKAGE.parent).as_posix()
        for folder in DATA
        for path in (PACKAGE / folder).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(
            [sys.executable, "-m", "pip", "wheel", "--no-deps", "-q", "-w", out, str(ROOT)],
            check=True,
        )
        wheel = next(Path(out).glob("diagramforge-*.whl"))
        shipped = set(zipfile.ZipFile(wheel).namelist())
    missing = sorted(expected - shipped)
    for name in missing:
        print(f"check-wheel: not in the wheel: {name}", file=sys.stderr)
    print(f"check-wheel: {len(expected) - len(missing)} of {len(expected)} data files shipped")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
