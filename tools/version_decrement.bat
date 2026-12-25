@echo off
REM Roll the last version segment in pyproject.toml back by one and print it.
setlocal
cd /d "%~dp0.."
uv run python "%~dp0release\version_number.py" decrement || exit /b 1
REM uv.lock records the project version too; resync it so a failed release leaves no change.
uv lock
exit /b %ERRORLEVEL%
