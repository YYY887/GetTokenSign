import os
import sys
import subprocess
import venv

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(SCRIPT_DIR, ".venv")
MITMPROXY_VERSION = "mitmproxy==11.0.2"


def _venv_python() -> str:
    if sys.platform == "win32":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def _venv_mitmdump() -> str:
    if sys.platform == "win32":
        return os.path.join(VENV_DIR, "Scripts", "mitmdump.exe")
    return os.path.join(VENV_DIR, "bin", "mitmdump")


def is_ready() -> bool:
    return os.path.exists(_venv_mitmdump())


def ensure_venv(progress_cb=None) -> bool:
    def log(msg):
        if progress_cb:
            progress_cb(msg)
        else:
            print(msg)

    if is_ready():
        return True

    log("首次使用：正在初始化环境，请稍候...")

    if not os.path.exists(VENV_DIR):
        log("正在创建虚拟环境...")
        try:
            venv.create(VENV_DIR, with_pip=True)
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

    if not is_ready():
        log("安装完成但未找到 mitmdump，请检查网络后重试")
        return False

    # 生成证书
    cert_path = os.path.join(os.path.expanduser("~"), ".mitmproxy", "mitmproxy-ca-cert.pem")
    if not os.path.exists(cert_path):
        log("正在生成 mitmproxy CA 证书...")
        proc = subprocess.Popen([_venv_mitmdump(), "--version"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()

    log("环境初始化完成！")
    return True


def get_mitmdump_path() -> str:
    return _venv_mitmdump()
