import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, create_autospec

import pytest

from ftp_account_readers import (
    FtpAccount,
    FtpProtocol,
    is_deploy_tool_available,
    read_deploy_tool,
)

WEB = {
    "name": "Web",
    "server": "ftp.example.com",
    "user": "bob",
    "password": "p'w",
    "port": 0,
    "transferType": "FTP",
    "root": "/",
}
VENDOR = {
    "name": "Vendor",
    "server": "sftp.example.com",
    "user": "sam",
    "password": "",
    "port": 0,
    "transferType": "SFTP",
    "root": "/vendor/",
}


@pytest.fixture
def tool(tmp_path: Path) -> Path:
    path = tmp_path / "deploy-tool"
    path.mkdir()
    (path / "export_ftp.php").write_text("<?php", encoding="utf-8")
    return path


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "config_example.php"
    path.write_text("<?php", encoding="utf-8")
    return path


def _php(monkeypatch: pytest.MonkeyPatch, stdout: str, returncode: int = 0) -> MagicMock:
    result = subprocess.CompletedProcess([], returncode, stdout=stdout, stderr="php stderr")
    run: MagicMock = create_autospec(subprocess.run, return_value=result)
    monkeypatch.setattr("ftp_account_readers.deploy_tool.subprocess.run", run)
    return run


def test_maps_exported_entries(monkeypatch: pytest.MonkeyPatch, tool: Path, config: Path) -> None:
    _php(monkeypatch, "12:00 - loading\n" + json.dumps([WEB, VENDOR]) + "\n")

    assert read_deploy_tool(tool, config) == [
        FtpAccount("Web", "ftp.example.com", "bob", "p'w", 21, FtpProtocol.FTP),
        FtpAccount(
            "Vendor",
            "sftp.example.com",
            "sam",
            "",
            22,
            FtpProtocol.SFTP,
            remote_dir="/vendor",
        ),
    ]


def test_runs_bundled_php_in_the_tool_folder(
    monkeypatch: pytest.MonkeyPatch, tool: Path, config: Path
) -> None:
    run = _php(monkeypatch, json.dumps([WEB]))

    read_deploy_tool(tool, config)

    assert run.call_args.args[0] == [
        str(tool / r"php\php.exe"),
        str(tool / "export_ftp.php"),
        str(config),
    ]
    assert run.call_args.kwargs["cwd"] == tool
    assert run.call_args.kwargs["timeout"] == 30


def test_explicit_port_is_kept(monkeypatch: pytest.MonkeyPatch, tool: Path, config: Path) -> None:
    _php(monkeypatch, json.dumps([{**WEB, "port": 2121, "transferType": "FTPS"}]))

    (account,) = read_deploy_tool(tool, config)

    assert (account.protocol, account.port) == (FtpProtocol.FTPS, 2121)


@pytest.mark.parametrize("stdout, returncode", [("Exit: [Config] Invalid!\n", 0), ("[]", 1)])
def test_missing_json_or_failed_exit_raises_with_output(
    monkeypatch: pytest.MonkeyPatch, tool: Path, config: Path, stdout: str, returncode: int
) -> None:
    _php(monkeypatch, stdout, returncode)

    with pytest.raises(RuntimeError, match="Deploy tool could not read the config:") as error:
        read_deploy_tool(tool, config)

    assert stdout.strip() in str(error.value)
    assert "php stderr" in str(error.value)


def test_unknown_transfer_type_raises(
    monkeypatch: pytest.MonkeyPatch, tool: Path, config: Path
) -> None:
    _php(monkeypatch, json.dumps([{**WEB, "transferType": "SCP"}]))

    with pytest.raises(RuntimeError, match="Deploy tool: unknown transferType 'SCP'"):
        read_deploy_tool(tool, config)


def test_available_only_with_export_script(tmp_path: Path, tool: Path) -> None:
    assert is_deploy_tool_available(tool)
    assert not is_deploy_tool_available(tmp_path)
    assert not is_deploy_tool_available(None)
