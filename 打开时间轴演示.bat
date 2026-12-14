@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem 打开时间轴演示工程（14 个版本、5 个模块、3 个成员）
set "BRANCHCRAFT_HOME=%~dp0artifacts\timeline-demo\.apphome"
start "" pythonw "%~dp0run.py"
exit /b 0