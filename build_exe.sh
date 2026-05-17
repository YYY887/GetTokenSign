#!/bin/bash
set -e

echo "========================================="
echo "  晚归签到Token获取工具 - 打包脚本"
echo "========================================="
echo ""

# 检查 PyInstaller
if ! command -v pyinstaller &>/dev/null; then
    echo "📦 正在安装 PyInstaller..."
    pip install pyinstaller
fi

# 检查依赖
echo "📦 检查依赖..."
pip install PyQt6 mitmproxy

# 清理旧文件
echo "🧹 清理旧文件..."
rm -rf dist build

# 打包
echo ""
echo "🔨 开始打包..."
pyinstaller --clean --noconfirm token_fetcher_windows.spec

if [ ! -f "dist/晚归签到Token获取工具" ] && [ ! -f "dist/晚归签到Token获取工具.exe" ]; then
    echo "❌ 打包失败！"
    exit 1
fi

echo ""
echo "========================================="
echo "  ✅ 打包完成！"
echo "========================================="
if [ -f "dist/晚归签到Token获取工具.exe" ]; then
    echo "  可执行文件: dist/晚归签到Token获取工具.exe"
else
    echo "  可执行文件: dist/晚归签到Token获取工具"
fi
echo "========================================="
echo ""
