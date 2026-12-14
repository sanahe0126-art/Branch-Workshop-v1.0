@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 调试模式：会显示控制台输出，出错时不会闪退。
echo.
python "%~dp0run.py"
echo.
echo 程序已退出（退出码 %errorlevel%）。
pause