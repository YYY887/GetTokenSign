#!/bin/bash
set -e

APP_NAME="wangui-token"
VERSION="1.0.0"
DESCRIPTION="晚归签到Token获取工具"
MAINTAINER="Qiu_Cidaren"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DIST_DIR="$SCRIPT_DIR/dist"

echo "========================================="
echo "  $DESCRIPTION - 打包脚本"
echo "========================================="

# ── 1. 检查 PyInstaller ──
if ! command -v pyinstaller &>/dev/null; then
    echo "📦 正在安装 PyInstaller..."
    pip install pyinstaller
fi

# ── 2. PyInstaller 打包 ──
echo ""
echo "🔨 [1/2] 使用 PyInstaller 打包..."
cd "$SCRIPT_DIR"
pyinstaller --clean --noconfirm token_fetcher.spec

if [ ! -f "$DIST_DIR/$APP_NAME" ]; then
    echo "❌ PyInstaller 打包失败！"
    exit 1
fi
echo "✅ 可执行文件: $DIST_DIR/$APP_NAME"

# ── 3. 构建 .deb 包 ──
echo ""
echo "📦 [2/2] 构建 .deb 包..."

DEB_DIR="$DIST_DIR/deb_build"
rm -rf "$DEB_DIR"

# 目录结构
mkdir -p "$DEB_DIR/DEBIAN"
mkdir -p "$DEB_DIR/usr/bin"
mkdir -p "$DEB_DIR/usr/share/applications"
mkdir -p "$DEB_DIR/opt/$APP_NAME"

# 复制可执行文件和附属文件
cp "$DIST_DIR/$APP_NAME" "$DEB_DIR/opt/$APP_NAME/$APP_NAME"
cp "$SCRIPT_DIR/addon.py" "$DEB_DIR/opt/$APP_NAME/"
cp "$SCRIPT_DIR/proxy_manager.py" "$DEB_DIR/opt/$APP_NAME/"
cp "$SCRIPT_DIR/setup_env.py" "$DEB_DIR/opt/$APP_NAME/"
chmod +x "$DEB_DIR/opt/$APP_NAME/$APP_NAME"

# 创建启动脚本
cat > "$DEB_DIR/usr/bin/$APP_NAME" << 'EOF'
#!/bin/bash
cd /opt/wangui-token
exec ./wangui-token "$@"
EOF
chmod +x "$DEB_DIR/usr/bin/$APP_NAME"

# .desktop 文件
cat > "$DEB_DIR/usr/share/applications/${APP_NAME}.desktop" << EOF
[Desktop Entry]
Name=晚归签到Token获取工具
Comment=$DESCRIPTION
Exec=/usr/bin/$APP_NAME
Terminal=false
Type=Application
Categories=Utility;Network;
EOF

# DEBIAN/control
ARCH=$(dpkg --print-architecture 2>/dev/null || echo "amd64")
INSTALLED_SIZE=$(du -sk "$DEB_DIR/opt" | cut -f1)
cat > "$DEB_DIR/DEBIAN/control" << EOF
Package: $APP_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Installed-Size: $INSTALLED_SIZE
Maintainer: $MAINTAINER
Description: $DESCRIPTION
 使用 mitmproxy 自动抓取晚归签到系统的 Authorization Token。
EOF

# 构建 deb
DEB_FILE="$DIST_DIR/${APP_NAME}_${VERSION}_${ARCH}.deb"
dpkg-deb --build "$DEB_DIR" "$DEB_FILE"
rm -rf "$DEB_DIR"

echo ""
echo "========================================="
echo "  ✅ 打包完成！"
echo "========================================="
echo "  可执行文件: $DIST_DIR/$APP_NAME"
echo "  DEB 安装包: $DEB_FILE"
echo ""
echo "  安装 deb: sudo dpkg -i $DEB_FILE"
echo "  直接运行: ./$DIST_DIR/$APP_NAME"
echo "========================================="
