"""Exercise the Windows release launcher without running a real release."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
pytestmark = pytest.mark.skipif(os.name != "nt", reason="requires Windows batch execution")


@pytest.fixture
def launcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tools = tmp_path / "tools"
    checkout = tmp_path / "release tool"
    tools.mkdir()
    checkout.mkdir()
    (checkout / "pyproject.toml").touch()
    (tools / "config.bat").write_text(
        f'@set "RELEASE_TOOL_DIR={checkout}"\n@exit /b 0\n', encoding="utf-8"
    )
    (checkout / "uv.cmd").write_text(
        "@echo off\n"
        "echo Auth prompts: [%GIT_TERMINAL_PROMPT%] [%GCM_INTERACTIVE%] [%GH_PROMPT_DISABLED%]\n"
        "echo Git askpass: %GIT_ASKPASS%\n"
        'set /p "release_answer=Publish? "\n'
        "echo Answer: %release_answer%\n"
        "exit /b 17\n",
        encoding="utf-8",
    )
    for variable in ("GIT_TERMINAL_PROMPT", "GCM_INTERACTIVE", "GH_PROMPT_DISABLED"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("GIT_ASKPASS", "terminal-askpass")
    monkeypatch.setenv("PATH", str(checkout), prepend=os.pathsep)
    batch = tools / "release_create.bat"
    shutil.copyfile(TOOLS / batch.name, batch)
    return batch


def _run_launcher(launcher: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["cmd.exe", "/d", "/c", "call", str(launcher)],
        cwd=launcher.parents[1],
        input="n\n",
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


@pytest.mark.parametrize("watcher_run", [False, True])
def test_release_launcher_passes_input_and_controls_authentication(
    launcher: Path, monkeypatch: pytest.MonkeyPatch, *, watcher_run: bool
) -> None:
    if watcher_run:
        monkeypatch.setenv("TICKETS_WATCHER_COMMAND_RUN", "1")
        launcher = launcher.rename(launcher.with_name(".tw-run-1-release_create.bat"))
    else:
        monkeypatch.delenv("TICKETS_WATCHER_COMMAND_RUN", raising=False)

    result = _run_launcher(launcher)

    assert result.returncode == 17, result.stderr
    assert "Answer: n" in result.stdout
    prompt_flags = "[0] [false] [1]" if watcher_run else "[] [] []"
    assert f"Auth prompts: {prompt_flags}" in result.stdout
    askpass = "false" if watcher_run else "terminal-askpass"
    assert f"Git askpass: {askpass}" in result.stdout


@pytest.mark.parametrize("watcher_run", [False, True])
def test_config_failure_is_reported_to_watcher(
    launcher: Path, monkeypatch: pytest.MonkeyPatch, *, watcher_run: bool
) -> None:
    monkeypatch.setenv("TICKETS_WATCHER_COMMAND_RUN", "1" if watcher_run else "0")
    config = launcher.with_name("config.bat")
    config.write_text(
        config.read_text(encoding="utf-8").replace("exit /b 0", "exit /b 7"), encoding="utf-8"
    )

    result = _run_launcher(launcher)

    assert result.returncode == (7 if watcher_run else 17), result.stderr
    assert ("config.bat failed." in result.stdout) == watcher_run
