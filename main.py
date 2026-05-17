"""
Token 获取工具 - 独立 GUI
使用 mitmproxy 拦截微信请求自动获取 UserToken
"""
# freeze_support 必须在最顶部，防止 PyInstaller 打包后无限弹窗
import multiprocessing
multiprocessing.freeze_support()

import os
import sys
import threading
import urllib.request
import json
import base64
from datetime import datetime

from PyQt6 import QtCore, QtWidgets, QtGui, QtSvg
from PyQt6.QtCore import QThread, pyqtSignal, QByteArray
from PyQt6.QtGui import QIcon, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication, QWidget

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(SCRIPT_DIR, "token.txt")
UA_INFO_FILE = os.path.join(SCRIPT_DIR, "ua_info.json")
AUTHORIZE_URL = "https://xhbcs.henau.edu.cn"

# ── 颜色 ──────────────────────────────────────────────────────────────────────
C_PRIMARY      = "#1976D2"
C_PRIMARY_DARK = "#1565C0"
C_PRIMARY_LIGHT= "#E3F2FD"
C_BG           = "#F5F5F5"
C_CARD         = "#FFFFFF"
C_DIVIDER      = "#E0E0E0"
C_TEXT         = "#212121"
C_TEXT2        = "#757575"
C_SUCCESS      = "#388E3C"
C_ERROR        = "#D32F2F"
C_WARN         = "#F57C00"
C_ACCENT       = "#FF5252"

STYLE = f"""
* {{
    font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    color: {C_TEXT};
}}
QWidget#root {{ background: {C_BG}; }}

QFrame#card {{
    background: {C_CARD};
    border: 1px solid {C_DIVIDER};
    border-radius: 8px;
}}

QLabel#title {{
    font-size: 18px;
    font-weight: bold;
    color: {C_TEXT};
}}
QLabel#subtitle {{
    font-size: 12px;
    color: {C_TEXT2};
}}
QLabel#section {{
    font-size: 11px;
    font-weight: bold;
    color: {C_PRIMARY};
    letter-spacing: 1px;
}}

QTextBrowser#log {{
    background: #FAFAFA;
    border: 1px solid {C_DIVIDER};
    border-radius: 6px;
    color: {C_TEXT};
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
    padding: 6px;
}}

QLineEdit#token_input {{
    background: {C_CARD};
    border: 1px solid {C_DIVIDER};
    border-radius: 6px;
    color: {C_TEXT};
    font-size: 13px;
    padding: 7px 10px;
}}
QLineEdit#token_input:focus {{
    border: 1px solid {C_PRIMARY};
}}

QLineEdit#url_input {{
    background: {C_BG};
    border: 1px solid {C_DIVIDER};
    border-radius: 6px;
    color: {C_TEXT2};
    font-size: 12px;
    padding: 6px 10px;
}}

QPushButton#btn_primary {{
    background: {C_PRIMARY};
    color: white;
    border: none;
    border-radius: 6px;
    padding: 9px 20px;
    font-size: 13px;
    font-weight: bold;
}}
QPushButton#btn_primary:hover {{ background: {C_PRIMARY_DARK}; }}
QPushButton#btn_primary:disabled {{
    background: {C_DIVIDER};
    color: {C_TEXT2};
}}

QPushButton#btn_danger {{
    background: white;
    color: {C_ACCENT};
    border: 1px solid {C_ACCENT};
    border-radius: 6px;
    padding: 9px 20px;
    font-size: 13px;
    font-weight: bold;
}}
QPushButton#btn_danger:hover {{ background: #FFF5F5; }}
QPushButton#btn_danger:disabled {{
    color: {C_DIVIDER};
    border-color: {C_DIVIDER};
}}

QPushButton#btn_outline {{
    background: white;
    color: {C_PRIMARY};
    border: 1px solid {C_PRIMARY};
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 12px;
}}
QPushButton#btn_outline:hover {{ background: {C_PRIMARY_LIGHT}; }}

QLabel#status_ok  {{ color: {C_SUCCESS}; font-size: 12px; font-weight: bold; }}
QLabel#status_err {{ color: {C_ERROR};   font-size: 12px; font-weight: bold; }}
QLabel#status_ing {{ color: {C_WARN};    font-size: 12px; }}
"""

# ── SVG 图标工具 ──────────────────────────────────────────────────────────────
def svg_icon(svg_str: str, size: int = 16, color: str = C_TEXT) -> QIcon:
    """把 SVG 字符串渲染成 QIcon"""
    svg_str = svg_str.replace("currentColor", color)
    renderer = QSvgRenderer(QByteArray(svg_str.encode()))
    pixmap = QPixmap(size, size)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)

# Material Design SVG 路径
SVG_KEY = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M12.65 10C11.83 7.67 9.61 6 7 6c-3.31 0-6 2.69-6 6s2.69 6 6 6c2.61 0 4.83-1.67 5.65-4H17v4h4v-4h2v-4H12.65zM7 14c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2z"/></svg>'
SVG_PLAY = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M8 5v14l11-7z"/></svg>'
SVG_STOP = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M6 6h12v12H6z"/></svg>'
SVG_COPY = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/></svg>'
SVG_CHECK= '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/></svg>'
SVG_LINK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1zM8 13h8v-2H8v2zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5z"/></svg>'
SVG_INFO = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/></svg>'


class SetupWorker(QThread):
    log = pyqtSignal(str)
    done = pyqtSignal(bool)

    def run(self):
        sys.path.insert(0, SCRIPT_DIR)
        try:
            from setup_env import ensure_venv
            ok = ensure_venv(progress_cb=lambda m: self.log.emit(m))
        except Exception as e:
            self.log.emit(f"初始化异常：{e}")
            ok = False
        self.done.emit(ok)


class MitmWorker(QThread):
    log = pyqtSignal(str)
    token_found = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._proc = None

    def run(self):
        sys.path.insert(0, SCRIPT_DIR)
        from setup_env import get_mitmdump_path
        from proxy_manager import ProxyManager
        import subprocess

        proxy = ProxyManager()
        addon_path = os.path.join(SCRIPT_DIR, "addon.py")

        if os.path.exists(TOKEN_FILE):
            os.remove(TOKEN_FILE)

        try:
            self.log.emit("正在配置系统代理...")
            proxy.enable_proxy()
            self.log.emit("mitmproxy 已启动，监听端口 8888")
            self.log.emit(f"请在浏览器中打开链接并登录\n")

            self._proc = subprocess.Popen(
                [get_mitmdump_path(), "-s", addon_path,
                 "--listen-port", "8888", "--quiet",
                 "--set", "console_eventlog_verbosity=error"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1
            )

            for line in self._proc.stdout:
                line = line.rstrip()
                if line:
                    self.log.emit(line)
                if os.path.exists(TOKEN_FILE):
                    with open(TOKEN_FILE, "r", encoding="utf-8") as f:
                        token = f.read().strip()
                    if token:
                        self.token_found.emit(token)
                        break

            if self._proc.poll() is None:
                self._proc.terminate()
                self._proc.wait(timeout=3)

        except Exception as e:
            self.log.emit(f"错误：{e}")
        finally:
            try:
                proxy.disable_proxy()
                self.log.emit("已恢复系统代理设置")
            except Exception:
                pass
            self.finished.emit()

    def stop(self):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()


class TokenFetcherWindow(QWidget):
    _log_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._setup_worker = None
        self._mitm_worker = None
        self._log_signal.connect(self._append_log)
        self._build_ui()
        self._auto_init()

    def _build_ui(self):
        self.setWindowTitle("晚归签到Token获取工具")
        self.setWindowIcon(svg_icon(SVG_KEY, 32, C_PRIMARY))
        self.setMinimumSize(580, 620)
        self.resize(580, 700)
        self.setObjectName("root")
        self.setStyleSheet(STYLE)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        # ── 标题 ──────────────────────────────────────────────────────────
        hdr = QtWidgets.QHBoxLayout()
        icon_lbl = QtWidgets.QLabel()
        icon_lbl.setPixmap(svg_icon(SVG_KEY, 28, C_PRIMARY).pixmap(28, 28))
        title_col = QtWidgets.QVBoxLayout()
        title_col.setSpacing(2)
        lbl_title = QtWidgets.QLabel("晚归签到Token获取工具")
        lbl_title.setObjectName("title")
        lbl_sub = QtWidgets.QLabel("Qiu_Cidaren · 自动抓取授权 Token")
        lbl_sub.setObjectName("subtitle")
        title_col.addWidget(lbl_title)
        title_col.addWidget(lbl_sub)
        hdr.addWidget(icon_lbl)
        hdr.addSpacing(10)
        hdr.addLayout(title_col)
        hdr.addStretch()
        root.addLayout(hdr)

        # ── 步骤卡片 ──────────────────────────────────────────────────────
        card_steps = QtWidgets.QFrame()
        card_steps.setObjectName("card")
        sl = QtWidgets.QVBoxLayout(card_steps)
        sl.setContentsMargins(16, 12, 16, 12)
        sl.setSpacing(10)

        sec1 = QtWidgets.QLabel("使用步骤")
        sec1.setObjectName("section")
        sl.addWidget(sec1)

        steps = [
            (SVG_PLAY, "点击「开始获取」，自动配置系统代理并启动抓包"),
            (SVG_LINK, "在浏览器中打开下方链接并登录"),
            (SVG_CHECK,"登录后 Token 自动填入，验证通过后复制使用"),
        ]
        for svg, text in steps:
            row = QtWidgets.QHBoxLayout()
            row.setSpacing(10)
            ico = QtWidgets.QLabel()
            ico.setPixmap(svg_icon(svg, 16, C_PRIMARY).pixmap(16, 16))
            ico.setFixedSize(16, 16)
            lbl = QtWidgets.QLabel(text)
            lbl.setStyleSheet(f"color: {C_TEXT}; font-size: 13px;")
            row.addWidget(ico)
            row.addWidget(lbl)
            row.addStretch()
            sl.addLayout(row)

        root.addWidget(card_steps)

        # ── 授权链接 ──────────────────────────────────────────────────────
        url_card = QtWidgets.QFrame()
        url_card.setObjectName("card")
        ul = QtWidgets.QHBoxLayout(url_card)
        ul.setContentsMargins(12, 10, 12, 10)
        ul.setSpacing(8)

        url_ico = QtWidgets.QLabel()
        url_ico.setPixmap(svg_icon(SVG_LINK, 16, C_TEXT2).pixmap(16, 16))
        self.url_edit = QtWidgets.QLineEdit(AUTHORIZE_URL)
        self.url_edit.setObjectName("url_input")
        self.url_edit.setReadOnly(True)

        self.btn_copy_url = QtWidgets.QPushButton("复制链接")
        self.btn_copy_url.setObjectName("btn_outline")
        self.btn_copy_url.setIcon(svg_icon(SVG_COPY, 14, C_PRIMARY))
        self.btn_copy_url.setFixedWidth(90)
        self.btn_copy_url.clicked.connect(self._copy_url)

        ul.addWidget(url_ico)
        ul.addWidget(self.url_edit)
        ul.addWidget(self.btn_copy_url)
        root.addWidget(url_card)

        # ── 日志区 ────────────────────────────────────────────────────────
        log_card = QtWidgets.QFrame()
        log_card.setObjectName("card")
        log_card.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Expanding
        )
        ll = QtWidgets.QVBoxLayout(log_card)
        ll.setContentsMargins(12, 10, 12, 10)
        ll.setSpacing(6)

        log_hdr = QtWidgets.QHBoxLayout()
        log_sec = QtWidgets.QLabel("运行日志")
        log_sec.setObjectName("section")
        self.btn_clear = QtWidgets.QPushButton("清空")
        self.btn_clear.setObjectName("btn_outline")
        self.btn_clear.setFixedWidth(50)
        self.btn_clear.setFixedHeight(22)
        self.btn_clear.setStyleSheet(f"font-size: 11px; padding: 2px 8px; color: {C_TEXT2}; border-color: {C_DIVIDER};")
        log_hdr.addWidget(log_sec)
        log_hdr.addStretch()
        log_hdr.addWidget(self.btn_clear)
        ll.addLayout(log_hdr)

        self.log_box = QtWidgets.QTextBrowser()
        self.log_box.setObjectName("log")
        self.log_box.setMinimumHeight(200)
        self.log_box.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Expanding
        )
        ll.addWidget(self.log_box)

        # 连接清空按钮（log_box 已创建）
        self.btn_clear.clicked.connect(self.log_box.clear)
        root.addWidget(log_card)

        # ── 分隔线 ────────────────────────────────────────────────────────
        divider = QtWidgets.QFrame()
        divider.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        divider.setStyleSheet(f"color: {C_DIVIDER}; margin: 4px 0;")
        root.addWidget(divider)

        # ── Token 结果 ────────────────────────────────────────────────────
        token_card = QtWidgets.QFrame()
        token_card.setObjectName("card")
        tl = QtWidgets.QVBoxLayout(token_card)
        tl.setContentsMargins(16, 12, 16, 12)
        tl.setSpacing(8)

        token_sec = QtWidgets.QLabel("获取到的 Token")
        token_sec.setObjectName("section")
        tl.addWidget(token_sec)

        token_row = QtWidgets.QHBoxLayout()
        token_row.setSpacing(8)
        self.token_edit = QtWidgets.QLineEdit()
        self.token_edit.setObjectName("token_input")
        self.token_edit.setPlaceholderText("等待获取...")
        self.token_edit.setMinimumHeight(36)

        self.btn_verify = QtWidgets.QPushButton("验证")
        self.btn_verify.setObjectName("btn_outline")
        self.btn_verify.setIcon(svg_icon(SVG_CHECK, 14, C_PRIMARY))
        self.btn_verify.setFixedWidth(64)
        self.btn_verify.clicked.connect(self._verify_token)

        self.btn_fetch = QtWidgets.QPushButton("获取")
        self.btn_fetch.setObjectName("btn_outline")
        self.btn_fetch.setIcon(svg_icon(SVG_INFO, 14, C_PRIMARY))
        self.btn_fetch.setFixedWidth(64)
        self.btn_fetch.clicked.connect(self._fetch_checkin_data)

        self.btn_copy_token = QtWidgets.QPushButton("复制")
        self.btn_copy_token.setObjectName("btn_outline")
        self.btn_copy_token.setIcon(svg_icon(SVG_COPY, 14, C_PRIMARY))
        self.btn_copy_token.setFixedWidth(64)
        self.btn_copy_token.setEnabled(False)
        self.btn_copy_token.clicked.connect(self._copy_token)

        token_row.addWidget(self.token_edit)
        token_row.addWidget(self.btn_verify)
        token_row.addWidget(self.btn_fetch)
        token_row.addWidget(self.btn_copy_token)
        tl.addLayout(token_row)

        self.verify_label = QtWidgets.QLabel("")
        self.verify_label.setFixedHeight(18)
        tl.addWidget(self.verify_label)

        self.token_expiry_label = QtWidgets.QLabel("")
        self.token_expiry_label.setStyleSheet(f"color: {C_TEXT2}; font-size: 11px;")
        self.token_expiry_label.setFixedHeight(16)
        tl.addWidget(self.token_expiry_label)
        root.addWidget(token_card)

        # ── 签到数据卡片 ────────────────────────────────────────────────────
        checkin_card = QtWidgets.QFrame()
        checkin_card.setObjectName("card")
        checkin_layout = QtWidgets.QVBoxLayout(checkin_card)
        checkin_layout.setContentsMargins(16, 12, 16, 12)
        checkin_layout.setSpacing(8)

        checkin_hdr = QtWidgets.QHBoxLayout()
        checkin_sec = QtWidgets.QLabel("签到数据 (JSON)")
        checkin_sec.setObjectName("section")

        self.btn_copy_json = QtWidgets.QPushButton("复制 JSON")
        self.btn_copy_json.setObjectName("btn_outline")
        self.btn_copy_json.setIcon(svg_icon(SVG_COPY, 14, C_PRIMARY))
        self.btn_copy_json.setFixedWidth(90)
        self.btn_copy_json.setEnabled(False)
        self.btn_copy_json.clicked.connect(self._copy_json)

        checkin_hdr.addWidget(checkin_sec)
        checkin_hdr.addStretch()
        checkin_hdr.addWidget(self.btn_copy_json)
        checkin_layout.addLayout(checkin_hdr)

        self.json_text = QtWidgets.QTextBrowser()
        self.json_text.setObjectName("log")
        self.json_text.setMaximumHeight(180)
        self.json_text.setPlaceholderText("等待获取签到数据...")
        checkin_layout.addWidget(self.json_text)

        root.addWidget(checkin_card)

        # ── 操作按钮 ──────────────────────────────────────────────────────
        btn_row = QtWidgets.QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_start = QtWidgets.QPushButton("  开始获取")
        self.btn_start.setObjectName("btn_primary")
        self.btn_start.setIcon(svg_icon(SVG_PLAY, 16, "white"))
        self.btn_start.setMinimumHeight(40)
        self.btn_start.clicked.connect(self._start)

        self.btn_stop = QtWidgets.QPushButton("  停止")
        self.btn_stop.setObjectName("btn_danger")
        self.btn_stop.setIcon(svg_icon(SVG_STOP, 16, C_ACCENT))
        self.btn_stop.setMinimumHeight(40)
        self.btn_stop.setFixedWidth(110)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop)

        btn_row.addWidget(self.btn_start)
        btn_row.addWidget(self.btn_stop)
        root.addLayout(btn_row)

    # ── 逻辑 ──────────────────────────────────────────────────────────────────
    def _copy_url(self):
        QApplication.clipboard().setText(AUTHORIZE_URL)
        self.btn_copy_url.setText("已复制")
        self.btn_copy_url.setIcon(svg_icon(SVG_CHECK, 14, C_SUCCESS))
        QtCore.QTimer.singleShot(1500, lambda: (
            self.btn_copy_url.setText("复制链接"),
            self.btn_copy_url.setIcon(svg_icon(SVG_COPY, 14, C_PRIMARY))
        ))

    def _copy_token(self):
        QApplication.clipboard().setText(self.token_edit.text())
        self.btn_copy_token.setText("已复制")
        self.btn_copy_token.setIcon(svg_icon(SVG_CHECK, 14, C_SUCCESS))
        QtCore.QTimer.singleShot(1500, lambda: (
            self.btn_copy_token.setText("复制"),
            self.btn_copy_token.setIcon(svg_icon(SVG_COPY, 14, C_PRIMARY))
        ))

    def _copy_json(self):
        if hasattr(self, '_checkin_json_data'):
            QApplication.clipboard().setText(self._checkin_json_data)
            self.btn_copy_json.setText("已复制")
            self.btn_copy_json.setIcon(svg_icon(SVG_CHECK, 14, C_SUCCESS))
            QtCore.QTimer.singleShot(1500, lambda: (
                self.btn_copy_json.setText("复制 JSON"),
                self.btn_copy_json.setIcon(svg_icon(SVG_COPY, 14, C_PRIMARY))
            ))

    def _append_log(self, msg: str):
        self.log_box.append(msg)
        self.log_box.verticalScrollBar().setValue(
            self.log_box.verticalScrollBar().maximum()
        )

    def _auto_init(self):
        sys.path.insert(0, SCRIPT_DIR)
        from setup_env import is_ready
        if not is_ready():
            self._append_log("首次使用，正在初始化环境...")
            self.btn_start.setEnabled(False)
            self._setup_worker = SetupWorker()
            self._setup_worker.log.connect(self._append_log)
            self._setup_worker.done.connect(self._on_setup_done)
            self._setup_worker.start()
        else:
            self._append_log("环境就绪，点击「开始获取」启动抓包")

    def _on_setup_done(self, ok: bool):
        if ok:
            self._append_log("环境初始化完成")
            self.btn_start.setEnabled(True)
        else:
            self._append_log("初始化失败，请检查网络后重启")

    def _start(self):
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.token_edit.clear()
        self.btn_copy_token.setEnabled(False)
        self.verify_label.setText("")
        self.token_expiry_label.setText("")
        self.json_text.clear()
        self.btn_copy_json.setEnabled(False)
        self._checkin_json_data = ""
        self._append_log("\n" + "─" * 44)

        self._mitm_worker = MitmWorker()
        self._mitm_worker.log.connect(self._append_log)
        self._mitm_worker.token_found.connect(self._on_token_found)
        self._mitm_worker.finished.connect(self._on_mitm_finished)
        self._mitm_worker.start()

    def _stop(self):
        if self._mitm_worker:
            self._mitm_worker.stop()

    def _on_token_found(self, token: str):
        self.token_edit.setText(token)
        self.btn_copy_token.setEnabled(True)
        self._append_log("\nToken 获取成功，正在验证有效性...")
        self._update_token_expiry(token)
        threading.Thread(target=self._do_verify, args=(token,), daemon=True).start()

        # 自动获取签到数据
        self._append_log("正在获取签到数据...")
        threading.Thread(target=self._do_fetch_checkin, args=(token,), daemon=True).start()

    def _verify_token(self):
        token = self.token_edit.text().strip()
        if not token:
            self.verify_label.setStyleSheet(f"color: {C_ERROR}; font-size: 12px;")
            self.verify_label.setText("请先填入 Token")
            return
        self.verify_label.setStyleSheet(f"color: {C_WARN}; font-size: 12px;")
        self.verify_label.setText("验证中...")
        self.btn_verify.setEnabled(False)
        threading.Thread(target=self._do_verify, args=(token,), daemon=True).start()

    def _fetch_checkin_data(self):
        token = self.token_edit.text().strip()
        if not token:
            self.json_text.setPlainText("请先填入 Token")
            return

        self.json_text.setPlainText("正在获取签到数据...")
        self.btn_fetch.setEnabled(False)
        threading.Thread(target=self._do_fetch_checkin, args=(token,), daemon=True).start()

    def _do_verify(self, token: str):
        VERIFY_URL = "https://xhbcs.henau.edu.cn/api/checkin/available-rules"
        headers = {
            "Host": "xhbcs.henau.edu.cn",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
            "Accept": "application/json, text/plain, */*",
            "Authorization": f"Bearer {token}",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
            "Referer": "https://xhbcs.henau.edu.cn/",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
        }
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            req = urllib.request.Request(VERIFY_URL, headers=headers)
            with opener.open(req, timeout=8) as resp:
                valid = resp.getcode() == 200
        except Exception:
            valid = False
        QtCore.QMetaObject.invokeMethod(
            self, "_on_verify_result",
            QtCore.Qt.ConnectionType.QueuedConnection,
            QtCore.Q_ARG(bool, valid)
        )

    def _do_fetch_checkin(self, token: str):
        from datetime import datetime
        current_date = datetime.now()
        start_date = current_date.replace(day=1).strftime("%Y-%m-%d")
        end_date = current_date.strftime("%Y-%m-%d")

        RECORDS_URL = f"https://xhbcs.henau.edu.cn/api/checkin/records?ruleId=1&startDate={start_date}&endDate={end_date}"
        headers = {
            "Host": "xhbcs.henau.edu.cn",
            "Accept": "application/json, text/plain, */*",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
            "Authorization": f"Bearer {token}",
            "Sec-Fetch-Dest": "empty",
            "Referer": "https://xhbcs.henau.edu.cn/",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
        }

        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            req = urllib.request.Request(RECORDS_URL, headers=headers)

            with opener.open(req, timeout=10) as resp:
                if resp.getcode() != 200:
                    result = {"error": f"HTTP {resp.getcode()}"}
                else:
                    data = json.loads(resp.read().decode('utf-8'))

                    if data.get("code") != 200:
                        # 接口返回错误，使用默认模板
                        result = {
                            "token": token,
                            "ruleId": "1",
                            "latitude": "",
                            "longitude": "",
                            "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
                            "deviceModel": "iPhone",
                            "deviceSystem": "iOS",
                            "locationAddress": "",
                            "city": "",
                            "road": "",
                            "poi": "",
                            "_note": f"接口返回错误: {data.get('message', '未知错误')}，请手动填写经纬度等信息"
                        }
                    else:
                        records = data.get("data", [])
                        if not records:
                            # 没有签到记录，使用默认模板
                            result = {
                                "token": token,
                                "ruleId": "1",
                                "latitude": "",
                                "longitude": "",
                                "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.73(0x1800492d) NetType/4G Language/zh_CN",
                                "deviceModel": "iPhone",
                                "deviceSystem": "iOS",
                                "locationAddress": "",
                                "city": "",
                                "road": "",
                                "poi": "",
                                "_note": "没有找到签到记录，请手动填写经纬度等信息"
                            }
                        else:
                            # 找到签到记录，提取最早的一条
                            earliest = min(records, key=lambda x: x.get("createTime", ""))
                            result = {
                                "token": token,
                                "ruleId": str(earliest.get("timeWindowId", "1")),
                                "latitude": str(earliest.get("latitude", "")),
                                "longitude": str(earliest.get("longitude", "")),
                                "userAgent": earliest.get("deviceInfo", ""),
                                "deviceModel": earliest.get("deviceModel", "iPhone").replace("Apple ", ""),
                                "deviceSystem": earliest.get("deviceSystem", "iOS"),
                                "locationAddress": earliest.get("locationAddress", ""),
                                "city": "",
                                "road": "",
                                "poi": ""
                            }
        except Exception as e:
            result = {"error": str(e)}

        QtCore.QMetaObject.invokeMethod(
            self, "_on_fetch_result",
            QtCore.Qt.ConnectionType.QueuedConnection,
            QtCore.Q_ARG(str, json.dumps(result, ensure_ascii=False))
        )

    @QtCore.pyqtSlot(bool)
    def _on_verify_result(self, valid: bool):
        self.btn_verify.setEnabled(True)
        if valid:
            self.verify_label.setStyleSheet(f"color: {C_SUCCESS}; font-size: 12px; font-weight: bold;")
            self.verify_label.setText("Token 有效，可以使用")
            self._append_log("Token 验证通过")
        else:
            self.verify_label.setStyleSheet(f"color: {C_ERROR}; font-size: 12px; font-weight: bold;")
            self.verify_label.setText("Token 已失效，请重新获取")
            self._append_log("Token 已失效")

    @QtCore.pyqtSlot(str)
    def _on_fetch_result(self, result_json: str):
        self.btn_fetch.setEnabled(True)
        try:
            result = json.loads(result_json)
            if "error" in result:
                self.json_text.setPlainText(f"获取失败: {result['error']}")
                self.btn_copy_json.setEnabled(False)
            else:
                json_str = json.dumps(result, indent=2, ensure_ascii=False)
                self._checkin_json_data = json_str
                self.json_text.setPlainText(json_str)
                self.btn_copy_json.setEnabled(True)
                self._append_log("签到数据获取成功")
        except Exception as e:
            self.json_text.setPlainText(f"解析结果失败: {e}")
            self.btn_copy_json.setEnabled(False)

    def _update_token_expiry(self, token: str):
        """解析并显示 JWT token 过期时间"""
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return

            payload = parts[1]
            padding = 4 - len(payload) % 4
            if padding != 4:
                payload += '=' * padding

            decoded = base64.urlsafe_b64decode(payload)
            payload_data = json.loads(decoded)

            exp_timestamp = payload_data.get('exp')
            if not exp_timestamp:
                return

            exp_datetime = datetime.fromtimestamp(exp_timestamp)
            now = datetime.now()
            days_remaining = (exp_datetime - now).days

            if days_remaining > 0:
                self.token_expiry_label.setText(f"Token 有效期至 {exp_datetime.strftime('%Y-%m-%d %H:%M:%S')} (剩余 {days_remaining} 天)")
                self.token_expiry_label.setStyleSheet(f"color: {C_SUCCESS}; font-size: 11px;")
            else:
                self.token_expiry_label.setText(f"Token 已于 {exp_datetime.strftime('%Y-%m-%d %H:%M:%S')} 过期")
                self.token_expiry_label.setStyleSheet(f"color: {C_ERROR}; font-size: 11px;")

        except Exception as e:
            self.token_expiry_label.setText(f"无法解析 Token 过期时间")
            self.token_expiry_label.setStyleSheet(f"color: {C_TEXT2}; font-size: 11px;")

    def _on_mitm_finished(self):
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)



if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = TokenFetcherWindow()
    win.show()
    sys.exit(app.exec())
