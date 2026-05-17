# 晚归签到Token获取工具

自动获取晚归签到系统的 Token 和签到数据。

## 功能特性

- 🔐 自动拦截并获取有效的 Authorization Token
- 📱 自动获取签到记录数据（经纬度、设备信息等）
- ⏰ 显示 Token 过期时间和剩余天数
- 📋 一键复制完整的签到 JSON 数据
- 🖥️ 图形化界面，操作简单

## 下载使用

### Windows 用户

1. 前往 [Releases](../../releases) 页面下载最新的 `晚归签到Token获取工具.exe`
2. 双击运行即可

或者从 [Actions](../../actions) 页面下载最新构建的版本。

### Linux 用户

```bash
# 克隆项目
git clone <repository-url>
cd token_fetcher

# 安装依赖
pip install PyQt6 mitmproxy

# 运行
python main.py
```

## 使用说明

1. 点击「开始获取」按钮
2. 在浏览器中打开 https://xhbcs.henau.edu.cn 并登录
3. Token 自动获取并显示
4. 点击「获取」按钮获取签到数据
5. 点击「复制 JSON」复制完整的签到数据

## 签到数据格式

```json
{
  "token": "eyJ...",
  "ruleId": "1",
  "latitude": "34.1392026",
  "longitude": "113.7989778",
  "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_4 like Mac OS X)...",
  "deviceModel": "Apple iPhone",
  "deviceSystem": "iOS 26.4",
  "locationAddress": "34.139203, 113.798978",
  "city": "",
  "road": "",
  "poi": ""
}
```

## 开发

### 本地打包

**Windows:**
```bash
pip install PyQt6 mitmproxy pyinstaller
build_windows.bat
```

**Linux:**
```bash
pip install PyQt6 mitmproxy pyinstaller
./build_exe.sh
```

### 项目结构

- `main.py` - GUI 主程序
- `addon.py` - mitmproxy 插件
- `proxy_manager.py` - 系统代理管理
- `setup_env.py` - 环境初始化
- `checkin_fetcher.py` - 签到数据获取

## 技术栈

- PyQt6 - GUI 框架
- mitmproxy - HTTP 代理和拦截
- PyInstaller - 打包工具

## License

MIT
