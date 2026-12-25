@echo off
REM Test, analyze and build dist\python_ftp_account_readers-<version>-py3-none-any.whl.
REM Does not bump the version: tools\release_create.bat does that before calling this.
setlocal
cd /d "%~dp0.."
call "%~dp0run_tests.bat" || exit /b 1
call "%~dp0analyze_code.bat" || exit /b 1
uv run python "%~dp0release\build_wheel.py"
exit /b %ERRORLEVEL%
