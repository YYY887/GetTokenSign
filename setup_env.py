import os
import sys
import subprocess
import venv
import shutil
from typing import Optional

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(SCRIPT_DIR, ".venv")
MITMPROXY_VERSION = "mitmproxy==11.0.2"


def _find_python() -> str:
    """找到系统真实的 Python 解释器（打包后 sys.executable 是 exe，不能用）"""
    # 如果是打包后的 exe，sys.executable 不是真正的 python
    if getattr(sys, 'frozen', False):
        # 依次尝试常见的 python 命令
        for cmd in ('python3', 'python', 'python3.11', 'python3.10', 'python3.9'):
            path = shutil.which(cmd)
            if path:
                return path
        raise RuntimeError("找不到系统 Python，请先安装 Python 3.9+")
    return sys.executable


def _venv_python() -> str:
    if sys.platform == "win32":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def _venv_mitmdump() -> str:
    if sys.platform == "win32":
        return os.path.join(VENV_DIR, "Scripts", "mitmdump.exe")
    return os.path.join(VENV_DIR, "bin", "mitmdump")


def _can_run(path: str) -> bool:
    if not path or not os.path.exists(path):
        return False

    try:
        result = subprocess.run(
            [path, "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
            check=False
        )
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _system_mitmdump() -> Optional[str]:
    path = shutil.which("mitmdump")
    if path and _can_run(path):
        return path
    return None


def is_ready() -> bool:
    return _can_run(_venv_mitmdump()) or _system_mitmdump() is not None


def _repair_scripts() -> bool:
    if not os.path.exists(_venv_python()):
        return False

    code = (
        "import sys;"
        "from mitmproxy.tools.main import mitmdump;"
        "sys.exit(mitmdump())"
    )

    if sys.platform == "win32":
        return False

    script = _venv_mitmdump()
    try:
        with open(script, "w", encoding="utf-8") as f:
            f.write(f"#!{_venv_python()}\n{code}\n")
        os.chmod(script, 0o755)
    except OSError:
        return False

    return _can_run(script)


def ensure_venv(progress_cb=None) -> bool:
    def log(msg):
        if progress_cb:
            progress_cb(msg)
        else:
            print(msg)

    if _can_run(_venv_mitmdump()):
        return True

    if _repair_scripts():
        log("已修复 mitmdump 启动脚本")
        return True

    if _system_mitmdump():
        return True

    log("首次使用：正在初始化环境，请稍候...")

    if not os.path.exists(VENV_DIR):
        log("正在创建虚拟环境...")
        try:
            python = _find_python()
            subprocess.run([python, "-m", "venv", VENV_DIR], check=True)
        except Exception as e:
            log(f"创建虚拟环境失败：{e}")
            return False

    log("正在升级 pip...")
    subprocess.run([_venv_python(), "-m", "pip", "install", "--upgrade", "pip", "-q"], check=False)

    log(f"正在安装 {MITMPROXY_VERSION}，首次约需 1~3 分钟...")
    result = subprocess.run(
        [_venv_python(), "-m", "pip", "install", MITMPROXY_VERSION, "-q"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        log(f"安装失败：{result.stderr.strip()}")
        return False

    if not _can_run(_venv_mitmdump()) and not _repair_scripts():
        log("安装完成但未找到 mitmdump，请检查网络后重试")
        return False

    # 生成证书
    cert_path = os.path.join(os.path.expanduser("~"), ".mitmproxy", "mitmproxy-ca-cert.pem")
    if not os.path.exists(cert_path):
        log("正在生成 mitmproxy CA 证书...")
        proc = subprocess.Popen([get_mitmdump_path(), "--version"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()

    log("环境初始化完成！")
    return True


def get_mitmdump_path() -> str:
    if _can_run(_venv_mitmdump()) or _repair_scripts():
        return _venv_mitmdump()

    path = _system_mitmdump()
    if path:
        return path

    raise FileNotFoundError("未找到可用的 mitmdump，请重新初始化环境")
