@echo off
cd /d "%~dp0"
chcp 65001 >nul
setlocal
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -B -m shixing_ai.deepseek_report
) else (
  python -B -m shixing_ai.deepseek_report
)
pause
