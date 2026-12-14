@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem 用演示用的配置目录启动，里面已经有模拟运行留下的“最近工程”
set "BRANCHCRAFT_HOME=%~dp0artifacts\simulation\.apphome"
start "" pythonw "%~dp0run.py"
exit /b 0