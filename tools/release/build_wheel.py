"""Build the release wheel with the README install command pinned to the current version.

The wheel embeds the README, so the pin is written before the build and restored when the
build fails. The tag it names is created by ``release-tool create`` after this step.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from version_number import PYPROJECT, read_version

_PIN = re.compile(rb"(python-ftp-account-readers\.git@)v?\d+(?:\.\d+)+")


def pin_readme(content: bytes, version: str) -> bytes:
    pinned, count = _PIN.subn(rb"\g<1>" + version.encode(), content)
    if count != 1:
        raise ValueError(f"expected one pinned install command in README.md, found {count}")
    return pinned


def build_wheel(root: Path = PYPROJECT.parent) -> int:
    readme = root / "README.md"
    original = readme.read_bytes()
    returncode = 1
    try:
        readme.write_bytes(pin_readme(original, read_version(root / PYPROJECT.name)))
        returncode = subprocess.run(["uv", "build", "--wheel"], cwd=root).returncode
    finally:
        if returncode != 0:
            readme.write_bytes(original)
    return returncode


if __name__ == "__main__":
    sys.exit(build_wheel())
