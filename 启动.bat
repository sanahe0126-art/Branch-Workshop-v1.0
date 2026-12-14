@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo [错误] 没有找到 Python。
    echo 请先安装 Python 3.9 或更高版本，安装时勾选 "Add Python to PATH"。
    echo 下载地址：https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

python -c "import PyQt5" >nul 2>nul
if errorlevel 1 (
    echo 首次运行，正在安装界面依赖 PyQt5，请稍等...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [错误] 依赖安装失败。请手动执行：
        echo     python -m pip install PyQt5
        echo.
        pause
        exit /b 1
    )
)

start "" pythonw "%~dp0run.py"
exit /b 0