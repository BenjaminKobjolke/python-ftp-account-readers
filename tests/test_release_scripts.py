"""Release scripts in tools/release: version bump and README install pin."""

import subprocess
from pathlib import Path
from unittest.mock import create_autospec

import build_wheel
import pytest
import version_number

README = b'# x\r\nuv add "x @ git+https://h/o/python-ftp-account-readers.git@v0.1.0"\r\n'
PINNED = README.replace(b"@v0.1.0", b"@0.1.1")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_bytes(b'[project]\r\nversion = "0.1.1"\r\n')
    (tmp_path / "README.md").write_bytes(README)
    return tmp_path


def _fake_uv(monkeypatch: pytest.MonkeyPatch, returncode: int) -> None:
    result = subprocess.CompletedProcess(["uv"], returncode)
    monkeypatch.setattr(subprocess, "run", create_autospec(subprocess.run, return_value=result))


def test_version_shift_round_trips(project: Path) -> None:
    pyproject = project / "pyproject.toml"
    original = pyproject.read_bytes()
    assert version_number.shift_patch(1, pyproject) == "0.1.2"
    assert version_number.shift_patch(-1, pyproject) == "0.1.1"
    assert pyproject.read_bytes() == original


def test_version_shift_below_zero_fails(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "0.1.0"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="below patch 0"):
        version_number.shift_patch(-1, pyproject)


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_pin_replaces_legacy_and_plain_tags(newline: bytes) -> None:
    readme = README.replace(b"\r\n", newline)
    pinned = build_wheel.pin_readme(readme, "0.1.1")
    assert pinned == PINNED.replace(b"\r\n", newline)
    assert build_wheel.pin_readme(pinned, "0.1.10") == pinned.replace(b"@0.1.1", b"@0.1.10")


@pytest.mark.parametrize("readme", [b"no pin", README * 2])
def test_pin_requires_exactly_one_match(readme: bytes) -> None:
    with pytest.raises(ValueError, match="expected one pinned install command"):
        build_wheel.pin_readme(readme, "0.1.1")


@pytest.mark.parametrize(("returncode", "expected"), [(0, PINNED), (2, README)])
def test_build_keeps_the_pin_only_on_success(
    project: Path, monkeypatch: pytest.MonkeyPatch, returncode: int, expected: bytes
) -> None:
    _fake_uv(monkeypatch, returncode)
    assert build_wheel.build_wheel(project) == returncode
    assert (project / "README.md").read_bytes() == expected
