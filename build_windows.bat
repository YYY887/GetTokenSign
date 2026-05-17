@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo =========================================
echo   晚归签到Token获取工具 - Windows打包脚本
echo =========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

REM 检查 PyInstaller
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo 📦 正在安装 PyInstaller...
    pip install pyinstaller
)

REM 检查依赖
echo 📦 检查依赖...
pip install PyQt6 mitmproxy

REM 清理旧文件
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build

REM 打包
echo.
echo 🔨 开始打包...
pyinstaller --clean --noconfirm token_fetcher.spec

if not exist "dist\晚归签到Token获取工具.exe" (
    echo ❌ 打包失败！
    pause
    exit /b 1
)

echo.
echo =========================================
echo   ✅ 打包完成！
echo =========================================
echo   可执行文件: dist\晚归签到Token获取工具.exe
echo =========================================
echo.
pause
