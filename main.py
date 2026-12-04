import json
import os
import random
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve,
    QObject,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QSize,
    Qt,
    QThread,
    QTimer,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

# === ОФИЦИАЛЬНЫЙ РЕПОЗИТОРИЙ YURISTORE И OTA (ЗАДАЁТСЯ ТОЛЬКО В КОДЕ) ===
YURIUI_VERSION = "3.0.7"
STORE_GITHUB_REPO = "Igor12joke/YuriUI-Repo"
OTA_GITHUB_REPO = "Igor12joke/YuriUI-Repo"


WALLET_SKINS = [
    ("Genshin Impact", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#141b4d"/><stop offset="100%" stop-color="#3b2678"/></linearGradient></defs>
      <rect width="400" height="210" rx="22" fill="url(#g)" stroke="#f5d57a" stroke-width="3"/>
      <circle cx="320" cy="50" r="2.5" fill="#fff"/><circle cx="280" cy="34" r="1.8" fill="#fff"/><circle cx="360" cy="82" r="2" fill="#f5d57a"/>
      <polygon points="315,58 332,96 370,113 332,130 315,168 298,130 260,113 298,96" fill="#7cf7ff" stroke="#ffffff" stroke-width="2.5"/>
      <text x="26" y="44" fill="#f5d57a" font-family="sans-serif" font-size="18" font-weight="bold">GENSHIN IMPACT</text>
      <text x="26" y="66" fill="#cbd5ff" font-family="sans-serif" font-size="11">TEYVAT TRAVELER PASS</text>
      <text x="26" y="182" fill="#f5d57a" font-family="sans-serif" font-size="12" font-weight="bold">PRIMOGEM EDITION</text>
    </svg>"""),
    ("Minecraft", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#1b2b1a" stroke="#56d364" stroke-width="3"/>
      <rect x="275" y="45" width="90" height="90" rx="8" fill="#2d4a2b" stroke="#56d364" stroke-width="2"/>
      <rect x="292" y="62" width="56" height="56" fill="#46e6d4"/>
      <rect x="304" y="74" width="20" height="20" fill="#a8fff5"/>
      <text x="26" y="44" fill="#56d364" font-family="monospace" font-size="19" font-weight="bold">MINECRAFT</text>
      <text x="26" y="66" fill="#b6e3bd" font-family="monospace" font-size="11">DIAMOND BLOCK CLUB</text>
      <text x="26" y="182" fill="#46e6d4" font-family="monospace" font-size="12" font-weight="bold">CRAFT // SURVIVAL</text>
    </svg>"""),
    ("Garrys Mod", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#0d2347" stroke="#2d9cff" stroke-width="3"/>
      <rect x="276" y="46" width="94" height="94" rx="18" fill="#1688ff"/>
      <text x="323" y="114" text-anchor="middle" fill="#ffffff" font-family="sans-serif" font-size="64" font-weight="bold">g</text>
      <line x1="26" y1="125" x2="265" y2="95" stroke="#5ce1ff" stroke-width="3" stroke-dasharray="8 6"/>
      <text x="26" y="44" fill="#ffffff" font-family="sans-serif" font-size="18" font-weight="bold">GARRY'S MOD</text>
      <text x="26" y="66" fill="#8fd3ff" font-family="sans-serif" font-size="11">SANDBOX // PHYSGUN</text>
      <text x="26" y="182" fill="#5ce1ff" font-family="sans-serif" font-size="12" font-weight="bold">SOURCE ENGINE</text>
    </svg>"""),
    ("Half-Life 2", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#1f1812" stroke="#ff7a18" stroke-width="3"/>
      <circle cx="318" cy="105" r="52" fill="#2b2016" stroke="#ff7a18" stroke-width="5"/>
      <text x="318" y="128" text-anchor="middle" fill="#ff7a18" font-family="sans-serif" font-size="64" font-weight="bold">λ</text>
      <text x="26" y="44" fill="#ff7a18" font-family="sans-serif" font-size="19" font-weight="bold">HALF-LIFE 2</text>
      <text x="26" y="66" fill="#e0b589" font-family="sans-serif" font-size="11">CITY 17 // BLACK MESA</text>
      <text x="26" y="182" fill="#ff9e44" font-family="sans-serif" font-size="12" font-weight="bold">HEV SUIT MK V</text>
    </svg>"""),
    ("ULTRAKILL", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#1a060b" stroke="#ff2e55" stroke-width="3"/>
      <polygon points="270,55 365,55 340,145 295,145" fill="#1e3c8c" stroke="#ffd426" stroke-width="3"/>
      <circle cx="318" cy="96" r="18" fill="#ffd426"/>
      <text x="26" y="44" fill="#ff2e55" font-family="sans-serif" font-size="20" font-weight="bold">ULTRAKILL</text>
      <text x="26" y="66" fill="#ff99ad" font-family="sans-serif" font-size="11">MANKIND IS DEAD // BLOOD IS FUEL</text>
      <text x="26" y="182" fill="#ffd426" font-family="sans-serif" font-size="12" font-weight="bold">SUPREME MACHINE V1</text>
    </svg>"""),
    ("GTA V", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <defs><linearGradient id="gta" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#143b24"/><stop offset="100%" stop-color="#0b1824"/></linearGradient></defs>
      <rect width="400" height="210" rx="22" fill="url(#gta)" stroke="#4ade80" stroke-width="3"/>
      <circle cx="325" cy="96" r="46" fill="#f97316" fill-opacity="0.85"/>
      <rect x="270" y="114" width="110" height="32" fill="#0b1824" fill-opacity="0.7"/>
      <text x="26" y="46" fill="#4ade80" font-family="sans-serif" font-size="21" font-weight="bold">GRAND THEFT AUTO V</text>
      <text x="26" y="68" fill="#bbf7d0" font-family="sans-serif" font-size="11">LOS SANTOS // VINEWOOD</text>
      <text x="26" y="182" fill="#4ade80" font-family="sans-serif" font-size="12" font-weight="bold">MAZE BANK VIP</text>
    </svg>"""),
    ("Terraria", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#0d2538" stroke="#38bdf8" stroke-width="3"/>
      <path d="M275 125 L365 125 L350 155 L290 155 Z" fill="#7c4a2d"/>
      <rect x="272" y="115" width="96" height="12" rx="4" fill="#22c55e"/>
      <circle cx="320" cy="82" r="24" fill="#22c55e" stroke="#86efac" stroke-width="3"/>
      <text x="26" y="44" fill="#38bdf8" font-family="sans-serif" font-size="20" font-weight="bold">TERRARIA</text>
      <text x="26" y="66" fill="#bae6fd" font-family="sans-serif" font-size="11">DIG // FIGHT // EXPLORE</text>
      <text x="26" y="182" fill="#4ade80" font-family="sans-serif" font-size="12" font-weight="bold">FLOATING ISLAND</text>
    </svg>"""),
    ("Cyberpunk 2077", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#171408" stroke="#facc15" stroke-width="3"/>
      <rect x="268" y="48" width="102" height="102" rx="14" fill="#facc15"/>
      <polygon points="295,66 345,66 320,104 345,104 295,138 312,104 290,104" fill="#0ea5e9"/>
      <text x="26" y="44" fill="#facc15" font-family="sans-serif" font-size="19" font-weight="bold">CYBERPUNK 2077</text>
      <text x="26" y="66" fill="#38bdf8" font-family="sans-serif" font-size="11">NIGHT CITY // SAMURAI</text>
      <text x="26" y="182" fill="#facc15" font-family="sans-serif" font-size="12" font-weight="bold">EDGERUNNER PASS</text>
    </svg>"""),
    ("Portal", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <rect width="400" height="210" rx="22" fill="#121821" stroke="#38bdf8" stroke-width="3"/>
      <ellipse cx="288" cy="105" rx="22" ry="48" fill="none" stroke="#38bdf8" stroke-width="6"/>
      <ellipse cx="348" cy="105" rx="22" ry="48" fill="none" stroke="#fb923c" stroke-width="6"/>
      <text x="26" y="44" fill="#ffffff" font-family="sans-serif" font-size="20" font-weight="bold">PORTAL 2</text>
      <text x="26" y="66" fill="#94a3b8" font-family="sans-serif" font-size="11">APERTURE SCIENCE</text>
      <text x="26" y="182" fill="#fb923c" font-family="sans-serif" font-size="12" font-weight="bold">TEST SUBJECT PASS</text>
    </svg>"""),
    ("BytesFree Cloud", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 210">
      <defs><linearGradient id="bf" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#172347"/><stop offset="100%" stop-color="#0b1020"/></linearGradient></defs>
      <rect width="400" height="210" rx="22" fill="url(#bf)" stroke="#38e2c7" stroke-width="3"/>
      <polygon points="322,52 368,78 368,132 322,158 276,132 276,78" fill="none" stroke="#38e2c7" stroke-width="5"/>
      <polygon points="308,84 344,105 308,126" fill="#6c8cff"/>
      <text x="26" y="44" fill="#38e2c7" font-family="sans-serif" font-size="20" font-weight="bold">BYTESFREE CLOUD</text>
      <text x="26" y="66" fill="#cbd5ff" font-family="sans-serif" font-size="11">CLOUD GAMING // TURBOWARP</text>
      <text x="26" y="182" fill="#6c8cff" font-family="sans-serif" font-size="12" font-weight="bold">PRO // PREMIUM ACCESS</text>
    </svg>"""),
]

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "yuriui_data"
ICONS_DIR = DATA_DIR / "icons"
SKINS_DIR = DATA_DIR / "skins"
STATE_FILE = DATA_DIR / "state.json"


def load_state() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_FILE.exists():
        try:
            st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(st.get("apps"), list):
                return st
        except Exception:
            pass
    st = {
        "balance": 576,
        "wallet_skin": 0,
        "wallet_id": f"{random.randint(100, 999)} {random.randint(100, 999)}",
        "dark_theme": False,
        "clock_24h": True,
        "apps": [],
    }
    save_state(st)
    return st


def save_state(state: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


class YuriNativeAPI:
    def __init__(self, window: "YuriUIWindow"):
        self.window = window

    def get_balance(self) -> int:
        return int(self.window.state.get("balance", 0))

    def send_money(self, amount: int) -> str:
        amount = int(amount)
        if amount > 0:
            self.window.state["balance"] += amount
            save_state(self.window.state)
            self.window.refresh_wallet()
            self.window.show_toast("Wallet", f"Successfully Received {amount} YP!")
            return "success"
        return "error"

    def rem_money(self, amount: int) -> str:
        amount = int(amount)
        if self.window.state["balance"] >= amount:
            self.window.state["balance"] -= amount
            save_state(self.window.state)
            self.window.refresh_wallet()
            self.window.show_toast("Wallet", f"Successfully Payed {amount} YP!")
            return "success"
        self.window.show_toast("Wallet", "Insufficient Funds. Nothing Was Changed.")
        return "notenough"


class YuriBridge(QObject):
    def __init__(self, window: "YuriUIWindow"):
        super().__init__()
        self.window = window

    @pyqtSlot(str, result=str)
    def handleMessage(self, msg: str) -> str:
        msg = msg.strip()
        if msg.startswith("send.money(") and msg.endswith(")"):
            try:
                amount = int(float(msg[11:-1]))
            except ValueError:
                return "error"
            if amount > 0:
                self.window.state["balance"] += amount
                save_state(self.window.state)
                self.window.refresh_wallet()
                self.window.show_toast("Wallet", f"Successfully Received {amount} YP!")
                return "success"
        elif msg.startswith("rem.money(") and msg.endswith(")"):
            try:
                amount = int(float(msg[10:-1]))
            except ValueError:
                return "error"
            if self.window.state["balance"] >= amount:
                self.window.state["balance"] -= amount
                save_state(self.window.state)
                self.window.refresh_wallet()
                self.window.show_toast("Wallet", f"Successfully Payed {amount} YP!")
                return "success"
            else:
                self.window.show_toast("Wallet", "Insufficient Funds. Nothing Was Changed.")
                return "notenough"
        return "ignored"


BRIDGE_PRELOAD_JS = """
(function() {
  if (window._yuriBridgeInstalled) return;
  window._yuriBridgeInstalled = true;
  var s = document.createElement('script');
  s.src = 'qrc:///qtwebchannel/qwebchannel.js';
  s.onload = function() {
    new QWebChannel(qt.webChannelTransport, function(channel) {
      window._yuriBridge = channel.objects.yuriBridge;
    });
  };
  (document.head || document.documentElement).appendChild(s);

  var origPost = window.parent.postMessage.bind(window.parent);
  window.parent.postMessage = function(msg, targetOrigin) {
    var text = String(msg || '').trim();
    if ((text.startsWith('send.money(') || text.startsWith('rem.money(')) && window._yuriBridge) {
      window._yuriBridge.handleMessage(text, function(reply) {
        window.dispatchEvent(new MessageEvent('message', { data: reply }));
      });
      return;
    }
    try { origPost(msg, targetOrigin); } catch (e) {}
  };
})();
"""


class GitHubCatalogWorker(QThread):
    finished_catalog = pyqtSignal(list, str)

    def __init__(self, repo: str):
        super().__init__()
        self.repo = repo.strip().strip("/")

    def _fetch_json(self, url: str):
        req = urllib.request.Request(url, headers={"User-Agent": "YuriUI-Store/3.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def run(self):
        if not self.repo or self.repo == "OWNER/REPO" or "/" not in self.repo:
            self.finished_catalog.emit([], "Репозиторий ещё не привязан (задай STORE_GITHUB_REPO в main.py)")
            return
        items = []
        for branch in ("main", "master"):
            try:
                data = self._fetch_json(f"https://raw.githubusercontent.com/{self.repo}/{branch}/store.json")
                if isinstance(data, list):
                    for entry in data:
                        if isinstance(entry, dict) and entry.get("ypkg_url"):
                            items.append({
                                "name": entry.get("name", "App"),
                                "desc": entry.get("desc", ""),
                                "url": entry["ypkg_url"],
                            })
                    if items:
                        self.finished_catalog.emit(items, "")
                        return
            except Exception:
                pass

        for sub in ("", "apps"):
            api_url = f"https://api.github.com/repos/{self.repo}/contents/{sub}".rstrip("/")
            try:
                entries = self._fetch_json(api_url)
                if isinstance(entries, list):
                    for f in entries:
                        name = f.get("name", "")
                        dl = f.get("download_url")
                        if dl and (name.endswith(".ypkg") or name.endswith(".zip")):
                            items.append({"name": Path(name).stem, "desc": name, "url": dl})
            except Exception:
                pass

        if items:
            self.finished_catalog.emit(items, "")
        else:
            self.finished_catalog.emit([], "В репозитории пока нет .ypkg или store.json")


class GitHubDownloadWorker(QThread):
    finished_download = pyqtSignal(str, str, str)

    def __init__(self, url: str, app_name: str):
        super().__init__()
        self.url = url
        self.app_name = app_name

    def run(self):
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": "YuriUI-Store/3.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            fd, tmp_path = tempfile.mkstemp(suffix=".ypkg")
            os.close(fd)
            Path(tmp_path).write_bytes(data)
            self.finished_download.emit(tmp_path, self.app_name, "")
        except Exception as exc:
            self.finished_download.emit("", self.app_name, str(exc))


def parse_ver(v: str):
    parts = []
    for x in v.strip().lstrip("vV").split("."):
        try:
            parts.append(int(x))
        except ValueError:
            parts.append(0)
    return tuple(parts)


class OtaCheckWorker(QThread):
    finished_check = pyqtSignal(dict, str)

    def __init__(self, repo: str):
        super().__init__()
        self.repo = repo.strip().strip("/")

    def run(self):
        if not self.repo or self.repo == "OWNER/REPO" or "/" not in self.repo:
            self.finished_check.emit({}, "OTA репо не задан (OTA_GITHUB_REPO в main.py)")
            return
        for branch in ("main", "master"):
            url = f"https://raw.githubusercontent.com/{self.repo}/{branch}/ota.json"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "YuriUI-OTA/3.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and data.get("version") and data.get("download_url"):
                    self.finished_check.emit(data, "")
                    return
            except Exception:
                pass
        self.finished_check.emit({}, "Не найден ota.json в репозитории")


class OtaInstallWorker(QThread):
    finished_install = pyqtSignal(bool, str)

    def __init__(self, download_url: str, target_dir: Path):
        super().__init__()
        self.download_url = download_url
        self.target_dir = target_dir

    def run(self):
        try:
            req = urllib.request.Request(self.download_url, headers={"User-Agent": "YuriUI-OTA/3.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = resp.read()
            main_file = self.target_dir / "main.py"
            if main_file.exists():
                (self.target_dir / "main.py.bak").write_bytes(main_file.read_bytes())

            if self.download_url.lower().endswith(".zip"):
                fd, tmp = tempfile.mkstemp(suffix=".zip")
                os.close(fd)
                Path(tmp).write_bytes(payload)
                with zipfile.ZipFile(tmp, "r") as zf:
                    zf.extractall(self.target_dir)
                try:
                    os.remove(tmp)
                except Exception:
                    pass
            else:
                main_file.write_bytes(payload)
            self.finished_install.emit(True, "Обновление установлено! Перезапуск...")
        except Exception as exc:
            self.finished_install.emit(False, f"Ошибка OTA: {exc}")


class WallpaperCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dark = False

    def set_dark(self, dark: bool):
        self.dark = dark
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        if self.dark:
            p.fillRect(0, 0, w, h, QColor("#1c1d22"))
            star_color = QColor(255, 255, 255, 28)
        else:
            p.fillRect(0, 0, w, h, QColor("#8e8e93"))
            star_color = QColor(235, 235, 240, 175)

        cx, cy = w * 0.80, h * 0.80
        r_outer = min(w, h) * 0.34
        r_inner = r_outer * 0.22
        path = QPainterPath()
        pts = [
            QPointF(cx, cy - r_outer),
            QPointF(cx + r_inner, cy - r_inner),
            QPointF(cx + r_outer, cy),
            QPointF(cx + r_inner, cy + r_inner),
            QPointF(cx, cy + r_outer),
            QPointF(cx - r_inner, cy + r_inner),
            QPointF(cx - r_outer, cy),
            QPointF(cx - r_inner, cy - r_inner),
        ]
        path.moveTo(pts[0])
        for i in range(0, 8, 2):
            path.quadTo(pts[(i + 1) % 8], pts[(i + 2) % 8])
        p.setBrush(star_color)
        p.setPen(QPen(QColor(255, 255, 255, 50), 1.5))
        p.drawPath(path)


class BlurredControlCenter(QWidget):
    """Шторка с реальным блюром фона и иконками, вылетающими из батарейки (Circ Out)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bg_pixmap = None

    def set_blur_snapshot(self, pixmap: QPixmap):
        # Быстрый качественный блюр через downscale -> smooth upscale
        w, h = pixmap.width(), pixmap.height()
        small = pixmap.scaled(max(1, w // 18), max(1, h // 18), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.bg_pixmap = small.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.bg_pixmap:
            p.drawPixmap(0, 0, self.bg_pixmap)
        p.fillRect(self.rect(), QColor(28, 26, 34, 145))


class BatteryHandle(QLabel):
    """Иконка батарейки в углу — потяни вниз (или нажми), чтобы открыть шторку."""

    def __init__(self, on_pull_open, on_pull_close, is_open_fn, parent=None):
        super().__init__("100", parent)
        self.on_pull_open = on_pull_open
        self.on_pull_close = on_pull_close
        self.is_open_fn = is_open_fn
        self.start_y = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mousePressEvent(self, event):
        self.start_y = event.globalPosition().y()

    def mouseReleaseEvent(self, event):
        if self.start_y is None:
            return
        dy = event.globalPosition().y() - self.start_y
        self.start_y = None
        if dy > 16:
            if not self.is_open_fn():
                self.on_pull_open()
        elif dy < -16:
            if self.is_open_fn():
                self.on_pull_close()
        elif abs(dy) <= 6:
            if self.is_open_fn():
                self.on_pull_close()
            else:
                self.on_pull_open()


class GesturePill(QFrame):
    def __init__(self, on_drag_start, on_drag_move, on_drag_end, parent=None):
        super().__init__(parent)
        self.on_drag_start = on_drag_start
        self.on_drag_move = on_drag_move
        self.on_drag_end = on_drag_end
        self.start_pos = None
        self.setFixedHeight(28)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 6, 0, 8)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pill = QFrame()
        self.pill.setFixedSize(134, 5)
        self.pill.setStyleSheet("background: rgba(255,255,255,0.72); border-radius: 2px;")
        lay.addWidget(self.pill)

    def mousePressEvent(self, event):
        self.start_pos = event.globalPosition()
        self.on_drag_start()

    def mouseMoveEvent(self, event):
        if self.start_pos is not None:
            dx = event.globalPosition().x() - self.start_pos.x()
            dy = self.start_pos.y() - event.globalPosition().y()
            self.on_drag_move(dx, dy)

    def mouseReleaseEvent(self, event):
        if self.start_pos is not None:
            dx = event.globalPosition().x() - self.start_pos.x()
            dy = self.start_pos.y() - event.globalPosition().y()
            self.start_pos = None
            self.on_drag_end(dx, dy)


class YuriUIWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.state = load_state()
        self.setWindowTitle(f"YuriUI V{YURIUI_VERSION}")
        self.setFixedSize(460, 880)

        self.canvas = WallpaperCanvas(self)
        self.setCentralWidget(self.canvas)

        self.W, self.H = 460, 880
        self.active_anims = []
        self.cc_open = False
        self.current_view = "home"
        self.workers = []
        self.pending_ota_url = ""
        self.last_origin_rect = QRect(self.W // 2 - 40, self.H - 120, 80, 80)

        # Home View
        self.home_view = QWidget(self.canvas)
        self.home_view.setGeometry(0, 42, self.W, self.H - 70)
        self.build_home_view()

        # App Views with explicit solid/glass backgrounds so apps never lose background!
        self.wallet_view = QFrame(self.canvas)
        self.wallet_view.setGeometry(0, 42, self.W, self.H - 70)
        self.wallet_view.hide()
        self.build_wallet_view()

        self.store_view = QFrame(self.canvas)
        self.store_view.setGeometry(0, 42, self.W, self.H - 70)
        self.store_view.hide()
        self.build_store_view()

        self.settings_view = QFrame(self.canvas)
        self.settings_view.setGeometry(0, 42, self.W, self.H - 70)
        self.settings_view.hide()
        self.build_settings_view()

        self.app_view = QFrame(self.canvas)
        self.app_view.setGeometry(0, 42, self.W, self.H - 70)
        self.app_view.hide()
        self.build_app_view()

        # Blurred Control Center Overlay (full screen blur + tiles animating from Battery Icon)
        self.cc_overlay = BlurredControlCenter(self.canvas)
        self.cc_overlay.setGeometry(0, 0, self.W, self.H)
        self.cc_overlay.hide()
        self.cc_opacity = QGraphicsOpacityEffect(self.cc_overlay)
        self.cc_overlay.setGraphicsEffect(self.cc_opacity)
        self.cc_overlay.mousePressEvent = lambda e: self.close_cc()
        self.build_control_center()

        # Status Bar
        self.status_bar = QFrame(self.canvas)
        self.status_bar.setGeometry(0, 0, self.W, 40)
        sb_lay = QHBoxLayout(self.status_bar)
        sb_lay.setContentsMargins(18, 8, 18, 4)
        self.clock_lbl = QLabel("21:45")
        self.clock_lbl.setFont(QFont("Sans", 12, QFont.Weight.Bold))

        self.bat_lbl = BatteryHandle(self.open_cc, self.close_cc, lambda: self.cc_open, self.status_bar)
        self.bat_lbl.setFont(QFont("Sans", 10, QFont.Weight.Bold))
        self.bat_lbl.setStyleSheet("background: rgba(50,50,55,0.8); color: #ddd; padding: 3px 10px; border-radius: 7px;")
        sb_lay.addWidget(self.clock_lbl)
        sb_lay.addStretch()
        sb_lay.addWidget(self.bat_lbl)

        # Big Toast Banner
        self.toast_banner = QLabel("", self.canvas)
        self.toast_banner.setGeometry(24, -80, self.W - 48, 56)
        self.toast_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toast_banner.setWordWrap(True)
        self.toast_banner.setStyleSheet(
            "background: rgba(30, 34, 46, 0.94); color: #fff; border-radius: 20px; padding: 8px 14px; font-weight: bold;"
        )

        # Bottom Gesture Pill
        self.view_anim = None
        self.icon_anim = None
        self.active_icon_widget = None
        self.active_icon_style = ""
        self.active_icon_size = QSize()
        self.floating_icon = QPushButton(self.canvas)
        self.floating_icon.hide()
        self.floating_icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.gesture_pill = GesturePill(self.on_pill_start, self.on_pill_move, self.on_pill_end, self.canvas)
        self.gesture_pill.setGeometry(0, self.H - 28, self.W, 28)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

        self.apply_theme()
        self.refresh_apps_grid()
        self.refresh_wallet()

    def build_home_view(self):
        lay = QVBoxLayout(self.home_view)
        lay.setContentsMargins(18, 22, 18, 16)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        self.apps_container = QWidget()
        self.apps_container.setStyleSheet("background: transparent;")
        self.apps_grid = QGridLayout(self.apps_container)
        self.apps_grid.setSpacing(16)
        self.apps_grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self.apps_container)
        lay.addWidget(scroll, 1)

        dock = QFrame()
        dock.setFixedHeight(84)
        dock.setStyleSheet("background: rgba(255,255,255,0.22); border-radius: 28px;")
        d_lay = QHBoxLayout(dock)
        d_lay.setContentsMargins(24, 10, 24, 10)
        d_lay.setSpacing(18)

        b_set = QPushButton("Set")
        b_wal = QPushButton("Pay")
        b_store = QPushButton("App")
        self.dock_store_btn = b_store
        for b in (b_set, b_wal, b_store):
            b.setFixedSize(58, 58)
            b.setFont(QFont("Sans", 13, QFont.Weight.Bold))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet("background: rgba(255,255,255,0.35); color: #18181c; border-radius: 18px; border: none;")

        b_set.clicked.connect(lambda: self.animate_to_view("settings", b_set))
        b_wal.clicked.connect(lambda: self.animate_to_view("wallet", b_wal))
        b_store.clicked.connect(lambda: self.animate_to_view("store", b_store))

        d_lay.addWidget(b_set)
        d_lay.addWidget(b_wal)
        d_lay.addWidget(b_store)
        lay.addWidget(dock)

    def build_store_view(self):
        lay = QVBoxLayout(self.store_view)
        lay.setContentsMargins(18, 22, 18, 18)
        lay.setSpacing(12)

        top = QHBoxLayout()
        hdr = QLabel("YuriStore")
        hdr.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        refresh_btn = QPushButton("Обновить")
        refresh_btn.setFixedHeight(38)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet("background: #4c66f5; color: #fff; border-radius: 14px; padding: 0 14px; font-weight: bold;")
        refresh_btn.clicked.connect(self.fetch_github_store)
        top.addWidget(hdr)
        top.addStretch()
        top.addWidget(refresh_btn)
        lay.addLayout(top)

        self.store_status_lbl = QLabel("Официальный каталог YuriStore")
        self.store_status_lbl.setWordWrap(True)
        self.store_status_lbl.setStyleSheet("font-size: 12px; background: transparent;")
        lay.addWidget(self.store_status_lbl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        self.store_list_widget = QWidget()
        self.store_list_widget.setStyleSheet("background: transparent;")
        self.store_list_layout = QVBoxLayout(self.store_list_widget)
        self.store_list_layout.setSpacing(10)
        self.store_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.store_list_widget)
        lay.addWidget(scroll, 1)

    def fetch_github_store(self):
        self.store_status_lbl.setText("Загрузка каталога...")
        worker = GitHubCatalogWorker(STORE_GITHUB_REPO)
        worker.finished_catalog.connect(self.on_store_catalog_loaded)
        self.workers.append(worker)
        worker.finished.connect(lambda: self.workers.remove(worker) if worker in self.workers else None)
        worker.start()

    def on_store_catalog_loaded(self, items: list, err: str):
        while self.store_list_layout.count():
            it = self.store_list_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        if err:
            self.store_status_lbl.setText(err)
            return

        self.store_status_lbl.setText(f"Доступно программ: {len(items)}")
        for item in items:
            card = QFrame()
            card.setStyleSheet("background: rgba(255,255,255,0.14); border-radius: 18px;")
            c_lay = QHBoxLayout(card)
            c_lay.setContentsMargins(14, 12, 14, 12)

            info = QVBoxLayout()
            t_lbl = QLabel(item["name"])
            t_lbl.setFont(QFont("Sans", 13, QFont.Weight.Bold))
            d_lbl = QLabel(item["desc"])
            d_lbl.setStyleSheet("font-size: 11px; opacity: 0.8;")
            info.addWidget(t_lbl)
            info.addWidget(d_lbl)

            inst_btn = QPushButton("Установить")
            inst_btn.setFixedHeight(38)
            inst_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            inst_btn.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 12px; padding: 0 14px; font-weight: bold;")
            inst_btn.clicked.connect(lambda _, u=item["url"], n=item["name"]: self.install_from_github(u, n))

            c_lay.addLayout(info, 1)
            c_lay.addWidget(inst_btn)
            self.store_list_layout.addWidget(card)

    def install_from_github(self, url: str, name: str):
        self.show_toast("YuriStore", f"Скачиваю {name}...")
        worker = GitHubDownloadWorker(url, name)
        worker.finished_download.connect(self.on_github_downloaded)
        self.workers.append(worker)
        worker.finished.connect(lambda: self.workers.remove(worker) if worker in self.workers else None)
        worker.start()

    def on_github_downloaded(self, tmp_path: str, name: str, err: str):
        if err or not tmp_path:
            self.show_toast("YuriStore", f"Ошибка загрузки {name}: {err}")
            return
        self._install_ypkg_file(tmp_path, fallback_name=name)
        try:
            os.remove(tmp_path)
        except Exception:
            pass

    def build_wallet_view(self):
        lay = QVBoxLayout(self.wallet_view)
        lay.setContentsMargins(24, 28, 24, 24)
        lay.setSpacing(14)

        self.wallet_card_lbl = QLabel()
        self.wallet_card_lbl.setFixedSize(400, 210)
        self.wallet_card_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.wallet_card_lbl, 0, Qt.AlignmentFlag.AlignCenter)

        nav = QHBoxLayout()
        btn_prev = QPushButton("<")
        btn_next = QPushButton(">")
        self.skin_name_lbl = QLabel("Genshin Impact")
        self.skin_name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.skin_name_lbl.setFont(QFont("Sans", 11, QFont.Weight.Bold))
        for b in (btn_prev, btn_next):
            b.setFixedSize(42, 34)
            b.setStyleSheet("background: rgba(255,255,255,0.22); border-radius: 10px; font-weight: bold;")
        btn_prev.clicked.connect(lambda: self.switch_wallet_skin(-1))
        btn_next.clicked.connect(lambda: self.switch_wallet_skin(1))
        nav.addWidget(btn_prev)
        nav.addWidget(self.skin_name_lbl, 1)
        nav.addWidget(btn_next)
        lay.addLayout(nav)

        self.wallet_bal_lbl = QLabel("Your Balance : 576 YP")
        self.wallet_bal_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wallet_bal_lbl.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        lay.addWidget(self.wallet_bal_lbl)
        lay.addStretch()

    def switch_wallet_skin(self, delta: int):
        idx = int(self.state.get("wallet_skin", 0))
        idx = (idx + delta) % len(WALLET_SKINS)
        self.state["wallet_skin"] = idx
        save_state(self.state)
        self.refresh_wallet()

    def build_settings_view(self):
        lay = QVBoxLayout(self.settings_view)
        lay.setContentsMargins(20, 24, 20, 20)
        lay.setSpacing(14)

        banner = QLabel(f"YuriUI V{YURIUI_VERSION}")
        banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        banner.setFixedHeight(74)
        banner.setStyleSheet("background: rgba(255,255,255,0.16); color: #ff6b57; font-size: 19px; font-weight: bold; border-radius: 24px;")
        lay.addWidget(banner)

        self.btn_clock = QPushButton("Clock Type: 24H")
        self.btn_theme = QPushButton("Theme: Light / Dark")
        for b in (self.btn_clock, self.btn_theme):
            b.setFixedHeight(52)
            b.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 22px; font-weight: bold; font-size: 14px; border: none;")
            lay.addWidget(b)

        self.btn_clock.clicked.connect(self.toggle_clock)
        self.btn_theme.clicked.connect(self.toggle_theme)

        self.ota_status_lbl = QLabel(f"Текущая версия: {YURIUI_VERSION}")
        self.ota_status_lbl.setWordWrap(True)
        self.ota_status_lbl.setStyleSheet("font-size: 12px; background: transparent;")
        lay.addWidget(self.ota_status_lbl)

        row_ota = QHBoxLayout()
        self.btn_ota_check = QPushButton("Проверить OTA")
        self.btn_ota_check.setFixedHeight(44)
        self.btn_ota_check.setStyleSheet("background: #4c66f5; color: #fff; border-radius: 16px; font-weight: bold;")
        self.btn_ota_check.clicked.connect(self.check_ota_update)

        self.btn_ota_install = QPushButton("Установить обновление")
        self.btn_ota_install.setFixedHeight(44)
        self.btn_ota_install.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 16px; font-weight: bold;")
        self.btn_ota_install.setVisible(False)
        self.btn_ota_install.clicked.connect(self.install_ota_update)

        row_ota.addWidget(self.btn_ota_check)
        row_ota.addWidget(self.btn_ota_install)
        lay.addLayout(row_ota)

        scroll_set = QScrollArea()
        scroll_set.setWidgetResizable(True)
        scroll_set.setFrameShape(QFrame.Shape.NoFrame)
        scroll_set.setStyleSheet("background: transparent;")
        set_apps_widget = QWidget()
        set_apps_widget.setStyleSheet("background: transparent;")
        self.settings_apps_box = QVBoxLayout(set_apps_widget)
        self.settings_apps_box.setSpacing(8)
        self.settings_apps_box.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll_set.setWidget(set_apps_widget)
        lay.addWidget(scroll_set, 1)

    def build_app_view(self):
        self.app_layout = QVBoxLayout(self.app_view)
        self.app_layout.setContentsMargins(0, 0, 0, 0)
        self.webview = QWebEngineView()
        self.channel = QWebChannel(self.webview.page())
        self.bridge = YuriBridge(self)
        self.channel.registerObject("yuriBridge", self.bridge)
        self.webview.page().setWebChannel(self.channel)
        self.native_widget = None
        self.webview_snapshot = QLabel()
        self.webview_snapshot.setScaledContents(True)
        self.webview_snapshot.hide()
        self.app_layout.addWidget(self.webview)
        self.app_layout.addWidget(self.webview_snapshot)

    def build_control_center(self):
        # Плитки позиционируются абсолютно, чтобы красиво лететь из батарейки (Circ Out)
        self.cc_tiles = []
        specs = [
            ("Wi-Fi", QRect(32, 92, 180, 68), lambda: self.show_toast("Control Center", "Wi-Fi: Connected")),
            ("Store", QRect(226, 92, 96, 68), lambda: self.animate_to_view("store", self.dock_store_btn)),
            ("Theme", QRect(334, 92, 96, 68), self.toggle_theme),
        ]
        for text, target_rect, cb in specs:
            btn = QPushButton(text, self.cc_overlay)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet("background: rgba(255,255,255,0.34); color: #fff; border-radius: 26px; font-weight: bold; font-size: 14px; border: 1px solid rgba(255,255,255,0.22);")
            btn.clicked.connect(cb)
            self.cc_tiles.append((btn, target_rect))

    def _battery_origin_rect(self) -> QRect:
        pos = self.bat_lbl.mapTo(self.canvas, QPoint(0, 0))
        return QRect(pos.x(), pos.y(), self.bat_lbl.width(), self.bat_lbl.height())

    def open_cc(self):
        if self.cc_open:
            return
        self.cc_open = True
        # Снимаем кадр экрана для блюра перед показом шторки
        self.cc_overlay.hide()
        snap = self.canvas.grab()
        self.cc_overlay.set_blur_snapshot(snap)

        self.cc_overlay.show()
        self.cc_overlay.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

        origin = self._battery_origin_rect()
        grp = QParallelAnimationGroup(self)

        fade = QPropertyAnimation(self.cc_opacity, b"opacity")
        fade.setDuration(320)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCirc)
        grp.addAnimation(fade)

        for btn, target_rect in self.cc_tiles:
            btn.setGeometry(origin)
            a = QPropertyAnimation(btn, b"geometry")
            a.setDuration(420)
            a.setStartValue(origin)
            a.setEndValue(target_rect)
            a.setEasingCurve(QEasingCurve.Type.OutCirc)
            grp.addAnimation(a)

        self.active_anims.append(grp)
        grp.finished.connect(lambda: self.active_anims.remove(grp) if grp in self.active_anims else None)
        grp.start()

    def close_cc(self):
        if not self.cc_open:
            return
        self.cc_open = False
        origin = self._battery_origin_rect()
        grp = QParallelAnimationGroup(self)

        fade = QPropertyAnimation(self.cc_opacity, b"opacity")
        fade.setDuration(260)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCirc)
        grp.addAnimation(fade)

        for btn, _ in self.cc_tiles:
            a = QPropertyAnimation(btn, b"geometry")
            a.setDuration(280)
            a.setStartValue(btn.geometry())
            a.setEndValue(origin)
            a.setEasingCurve(QEasingCurve.Type.OutCirc)
            grp.addAnimation(a)

        def done():
            if not self.cc_open:
                self.cc_overlay.hide()
            if grp in self.active_anims:
                self.active_anims.remove(grp)

        self.active_anims.append(grp)
        grp.finished.connect(done)
        grp.start()

    def _source_rect_for_widget(self, w: QWidget | None) -> QRect:
        if w is not None:
            p = w.mapTo(self.canvas, QPoint(0, 0))
            return QRect(p.x(), p.y(), w.width(), w.height())
        return QRect(self.W // 2 - 40, self.H - 120, 80, 80)

    def _active_target_widget(self):
        views = {
            "wallet": self.wallet_view,
            "store": self.store_view,
            "settings": self.settings_view,
            "app": self.app_view,
        }
        return views.get(self.current_view)

    def _stop_view_anim(self):
        for a_name in ("view_anim", "icon_anim"):
            a = getattr(self, a_name, None)
            if a is not None:
                try:
                    a.stop()
                except Exception:
                    pass
                setattr(self, a_name, None)
        self.icon_anim = None
        self.active_icon_widget = None
        self.active_icon_style = ""
        self.active_icon_size = QSize()
        self.floating_icon = QPushButton(self.canvas)
        self.floating_icon.hide()
        self.floating_icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def _freeze_webview_for_anim(self):
        if self.current_view == "app" and self.webview.isVisible():
            snap = self.webview.grab()
            self.webview_snapshot.setPixmap(snap)
            self.webview.hide()
            self.webview_snapshot.show()

    def _unfreeze_webview(self):
        if self.webview_snapshot.isVisible():
            self.webview_snapshot.hide()
            self.webview_snapshot.clear()
            if self.native_widget is None:
                self.webview.show()

    def _restore_active_icon(self):
        if isinstance(self.active_icon_widget, QPushButton):
            if self.active_icon_style:
                self.active_icon_widget.setStyleSheet(self.active_icon_style)
            if not self.active_icon_size.isEmpty():
                self.active_icon_widget.setIconSize(self.active_icon_size)
        self.active_icon_widget = None
        self.active_icon_style = ""

    def _prep_floating_icon(self, source_widget: QWidget | None):
        if self.active_icon_widget is not None and self.active_icon_widget is not source_widget:
            self._restore_active_icon()
        if isinstance(source_widget, QPushButton):
            if self.active_icon_widget is not source_widget:
                self.active_icon_style = source_widget.styleSheet()
                self.active_icon_size = source_widget.iconSize()
            self.active_icon_widget = source_widget
            self.floating_icon.setIcon(source_widget.icon())
            self.floating_icon.setIconSize(self.active_icon_size)
            self.floating_icon.setText(source_widget.text())
            self.floating_icon.setFont(source_widget.font())
            self.floating_icon.setStyleSheet(self.active_icon_style)
            # Делаем оригинал невидимым БЕЗ hide(), чтобы layout дока и сетки не сдвигался!
            source_widget.setStyleSheet("background: transparent; color: transparent; border: none;")
            source_widget.setIconSize(QSize(0, 0))
            self.floating_icon.setGeometry(self.last_origin_rect)
            self.floating_icon.show()
            self.floating_icon.raise_()
        else:
            self.active_icon_widget = None
            self.floating_icon.hide()

    def _sync_floating_icon(self, win_geo: QRect):
        if not self.floating_icon.isVisible() or not isinstance(self.active_icon_widget, QPushButton):
            return
        full_h = max(1, self.H - 70)
        t = max(0.0, min(1.0, (win_geo.height() - self.last_origin_rect.height()) / max(1, full_h - self.last_origin_rect.height())))
        iw = int(self.last_origin_rect.width() + (96 - self.last_origin_rect.width()) * t * 0.4)
        ih = int(self.last_origin_rect.height() + (96 - self.last_origin_rect.height()) * t * 0.4)
        ix = win_geo.center().x() - iw // 2
        iy = win_geo.y() + int((win_geo.height() - ih) * (0.5 - 0.15 * t))
        self.floating_icon.setGeometry(ix, iy, iw, ih)
        self.floating_icon.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

    def _finish_floating_icon(self):
        self.floating_icon.hide()
        self._restore_active_icon()

    def animate_to_view(self, view_name: str, source_widget: QWidget | None = None):
        if self.cc_open:
            self.close_cc()
        self._stop_view_anim()
        self._unfreeze_webview()

        views = {
            "home": self.home_view,
            "wallet": self.wallet_view,
            "store": self.store_view,
            "settings": self.settings_view,
            "app": self.app_view,
        }
        target = views[view_name]
        for k, v in views.items():
            if k not in (view_name, "home"):
                v.hide()

        if view_name == "settings":
            self.refresh_settings_apps()
        elif view_name == "store":
            self.fetch_github_store()

        if self.current_view == view_name and target.isVisible():
            start_geo = target.geometry()
        else:
            start_geo = self._source_rect_for_widget(source_widget)
            self.last_origin_rect = start_geo
            self._prep_floating_icon(source_widget)

        self.current_view = view_name
        end_geo = QRect(0, 42, self.W, self.H - 70)

        target.setMinimumSize(0, 0)
        target.setGeometry(start_geo)
        target.show()
        target.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()
        self.toast_banner.raise_()

        anim = QPropertyAnimation(target, b"geometry", self)
        anim.setDuration(380)
        anim.setStartValue(start_geo)
        anim.setEndValue(end_geo)
        curve = QEasingCurve(QEasingCurve.Type.OutBack)
        curve.setOvershoot(0.5)
        anim.setEasingCurve(curve)

        if isinstance(self.active_icon_widget, QPushButton):
            icon_end = QRect(end_geo.center().x() - 48, end_geo.y() + 140, 96, 96)
            ianim = QPropertyAnimation(self.floating_icon, b"geometry", self)
            ianim.setDuration(260)
            ianim.setStartValue(self.floating_icon.geometry())
            ianim.setEndValue(icon_end)
            ianim.setEasingCurve(QEasingCurve.Type.OutExpo)
            ianim.finished.connect(lambda: self.floating_icon.hide() if self.icon_anim is ianim else None)
            self.icon_anim = ianim
            ianim.start()

        def on_open_done():
            if self.view_anim is anim:
                self.floating_icon.hide()
                self.view_anim = None

        anim.finished.connect(on_open_done)
        self.view_anim = anim
        anim.start()

    def on_pill_start(self):
        if self.cc_open or self.current_view == "home":
            return
        self._stop_view_anim()
        self._freeze_webview_for_anim()
        if isinstance(self.active_icon_widget, QPushButton):
            self.floating_icon.show()
            self.floating_icon.raise_()

    def on_pill_move(self, dx: float, dy: float):
        if self.cc_open or self.current_view == "home":
            return
        cur = self._active_target_widget()
        if not cur:
            return
        cur.setMinimumSize(0, 0)
        if cur.layout():
            cur.layout().setSizeConstraint(cur.layout().SizeConstraint.SetNoConstraint)
        progress = max(0.0, min(1.0, dy / 320.0))
        scale = 1.0 - progress * 0.55
        nw = max(90, int(self.W * scale))
        nh = max(140, int((self.H - 70) * scale))
        cx = int(self.W / 2 + dx * 0.85)
        cy = int(42 + (self.H - 70) / 2 - dy * 0.72)
        nx = max(-40, min(self.W - nw + 40, cx - nw // 2))
        ny = max(42, min(self.H - 90, cy - nh // 2))
        cur.setGeometry(nx, ny, nw, nh)
        self._sync_floating_icon(cur.geometry())

    def on_pill_end(self, dx: float, dy: float):
        if self.cc_open:
            self.close_cc()
            return
        if self.current_view == "home":
            return
        if dy > 65 or (abs(dx) < 8 and abs(dy) <= 8):
            self.gesture_go_home()
        else:
            cur = self._active_target_widget()
            if not cur:
                return
            self._stop_view_anim()
            anim = QPropertyAnimation(cur, b"geometry", self)
            anim.setDuration(300)
            anim.setStartValue(cur.geometry())
            anim.setEndValue(QRect(0, 42, self.W, self.H - 70))
            curve = QEasingCurve(QEasingCurve.Type.OutBack)
            curve.setOvershoot(0.7)
            anim.setEasingCurve(curve)

            def on_spring_done():
                self.floating_icon.hide()
                self._unfreeze_webview()
                if self.view_anim is anim:
                    self.view_anim = None

            anim.finished.connect(on_spring_done)
            self.view_anim = anim
            anim.start()

    def gesture_go_home(self):
        if self.cc_open:
            self.close_cc()
            return
        if self.current_view == "home":
            self._finish_floating_icon()
            return
        cur = self._active_target_widget()
        if not cur:
            self._finish_floating_icon()
            return
        self._stop_view_anim()
        self._freeze_webview_for_anim()

        cur.setMinimumSize(0, 0)
        if cur.layout():
            cur.layout().setSizeConstraint(cur.layout().SizeConstraint.SetNoConstraint)

        start_rect = cur.geometry()
        end_rect = self.last_origin_rect

        anim = QPropertyAnimation(cur, b"geometry", self)
        anim.setDuration(260)
        anim.setStartValue(start_rect)
        anim.setEndValue(end_rect)
        anim.setEasingCurve(QEasingCurve.Type.OutQuint)

        if isinstance(self.active_icon_widget, QPushButton):
            icon_start = self.floating_icon.geometry() if self.floating_icon.isVisible() else QRect(
                start_rect.center().x() - 40, start_rect.center().y() - 40, 80, 80
            )
            self.floating_icon.setGeometry(icon_start)
            self.floating_icon.show()
            self.floating_icon.raise_()
            self.status_bar.raise_()
            self.gesture_pill.raise_()

            ianim = QPropertyAnimation(self.floating_icon, b"geometry", self)
            ianim.setDuration(260)
            ianim.setStartValue(icon_start)
            ianim.setEndValue(end_rect)
            ianim.setEasingCurve(QEasingCurve.Type.OutQuint)
            self.icon_anim = ianim
            ianim.start()

        def finish_close():
            cur.hide()
            self._unfreeze_webview()
            self._finish_floating_icon()
            if cur is self.app_view:
                self.webview.setHtml("")
                self._clear_native_widget()
            self.home_view.show()
            self.current_view = "home"
            self.view_anim = None
            self.icon_anim = None

        anim.finished.connect(finish_close)
        # Страховка на случай прерывания анимации: через 280мс гарантированно убираем floating_icon, если уже дома
        QTimer.singleShot(280, lambda: self._finish_floating_icon() if self.current_view == "home" else None)
        self.view_anim = anim
        anim.start()

    def show_toast(self, sender: str, text: str):
        self.toast_banner.setText(f"{sender}: {text}")
        self.toast_banner.raise_()
        a1 = QPropertyAnimation(self.toast_banner, b"pos", self)
        a1.setDuration(280)
        a1.setStartValue(QPoint(24, -80))
        a1.setEndValue(QPoint(24, 46))
        a1.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.active_anims.append(a1)
        a1.finished.connect(lambda: self.active_anims.remove(a1) if a1 in self.active_anims else None)
        a1.start()

        def hide_toast():
            a2 = QPropertyAnimation(self.toast_banner, b"pos", self)
            a2.setDuration(260)
            a2.setStartValue(self.toast_banner.pos())
            a2.setEndValue(QPoint(24, -80))
            a2.setEasingCurve(QEasingCurve.Type.OutCubic)
            self.active_anims.append(a2)
            a2.finished.connect(lambda: self.active_anims.remove(a2) if a2 in self.active_anims else None)
            a2.start()

        QTimer.singleShot(3000, hide_toast)

    def update_clock(self):
        fmt = "%H:%M" if self.state.get("clock_24h", True) else "%I:%M %p"
        self.clock_lbl.setText(time.strftime(fmt))

    def check_ota_update(self):
        self.ota_status_lbl.setText("Проверка обновлений...")
        self.btn_ota_install.setVisible(False)
        w = OtaCheckWorker(OTA_GITHUB_REPO)
        w.finished_check.connect(self.on_ota_checked)
        self.workers.append(w)
        w.finished.connect(lambda: self.workers.remove(w) if w in self.workers else None)
        w.start()

    def on_ota_checked(self, data: dict, err: str):
        if err:
            self.ota_status_lbl.setText(err)
            return
        remote_ver = str(data.get("version", ""))
        changelog = str(data.get("changelog", ""))
        if parse_ver(remote_ver) > parse_ver(YURIUI_VERSION):
            self.pending_ota_url = str(data.get("download_url", ""))
            self.ota_status_lbl.setText(f"Доступна новая версия {remote_ver}: {changelog}")
            self.btn_ota_install.setVisible(True)
            self.show_toast("Updates", f"Доступно обновление YuriUI {remote_ver}!")
        else:
            self.ota_status_lbl.setText(f"Установлена актуальная версия ({YURIUI_VERSION})")

    def install_ota_update(self):
        if not self.pending_ota_url:
            return
        self.ota_status_lbl.setText("Скачивание и установка OTA...")
        self.btn_ota_install.setEnabled(False)
        w = OtaInstallWorker(self.pending_ota_url, BASE_DIR)
        w.finished_install.connect(self.on_ota_installed)
        self.workers.append(w)
        w.finished.connect(lambda: self.workers.remove(w) if w in self.workers else None)
        w.start()

    def _restart_app(self):
        subprocess.Popen([sys.executable, str(BASE_DIR / "main.py")], cwd=str(BASE_DIR))
        QApplication.quit()

    def on_ota_installed(self, ok: bool, msg: str):
        self.ota_status_lbl.setText(msg)
        self.btn_ota_install.setEnabled(True)
        if ok:
            self.show_toast("Updates", msg)
            QTimer.singleShot(1000, self._restart_app)

    def toggle_clock(self):
        self.state["clock_24h"] = not self.state.get("clock_24h", True)
        self.btn_clock.setText("Clock Type: " + ("24H" if self.state["clock_24h"] else "12H"))
        save_state(self.state)
        self.update_clock()

    def toggle_theme(self):
        self.state["dark_theme"] = not self.state.get("dark_theme", False)
        save_state(self.state)
        self.apply_theme()

    def apply_theme(self):
        dark = self.state.get("dark_theme", False)
        self.canvas.set_dark(dark)
        fg = "#f3f6ff" if dark else "#1b1c20"
        panel_bg = "#141824" if dark else "#dfe4ef"
        for panel in (self.wallet_view, self.store_view, self.settings_view, self.app_view):
            panel.setMinimumSize(0, 0)
            if panel.layout():
                panel.layout().setSizeConstraint(panel.layout().SizeConstraint.SetNoConstraint)
            panel.setStyleSheet(f"QFrame {{ background: {panel_bg}; color: {fg}; border-radius: 26px; }} QLabel {{ background: transparent; color: {fg}; }}")
        self.clock_lbl.setStyleSheet(f"color: {fg}; background: transparent;")
        self.wallet_bal_lbl.setStyleSheet(f"color: {fg}; background: transparent;")
        self.store_status_lbl.setStyleSheet(f"color: {fg}; font-size: 12px; background: transparent;")

    def refresh_wallet(self):
        self.wallet_bal_lbl.setText(f"Your Balance : {self.state['balance']} YP")
        idx = int(self.state.get("wallet_skin", 0)) % len(WALLET_SKINS)
        name, svg_code = WALLET_SKINS[idx]
        SKINS_DIR.mkdir(parents=True, exist_ok=True)
        svg_path = SKINS_DIR / f"skin_{idx}.svg"
        svg_path.write_text(svg_code, encoding="utf-8")
        pm = QIcon(str(svg_path)).pixmap(400, 210)
        self.wallet_card_lbl.setPixmap(pm)
        self.skin_name_lbl.setText(f"{name} ({idx + 1}/{len(WALLET_SKINS)})")

    def _install_ypkg_file(self, path: str, fallback_name=""):
        try:
            with zipfile.ZipFile(path, "r") as zf:
                names = zf.namelist()
                code = ""
                app_type = "html"
                for cand in ("app.py", "code.ycide", "index.html", "game.html"):
                    if cand in names:
                        code = zf.read(cand).decode("utf-8", errors="replace")
                        app_type = "qt6" if cand == "app.py" else "html"
                        break
                if not code.strip():
                    self.show_toast("YuriStore", "Ошибка: нет кода в пакете")
                    return
                app_name = fallback_name or Path(path).stem
                if "name.txt" in names:
                    app_name = zf.read("name.txt").decode("utf-8", errors="replace").strip() or app_name
                app_id = f"app_{int(time.time() * 1000)}_{len(self.state['apps'])}"
                icon_path = ""
                for ic in ("icon.png", "icon.svg", "game_icon.svg"):
                    if ic in names:
                        out_ic = ICONS_DIR / f"{app_id}{Path(ic).suffix}"
                        out_ic.write_bytes(zf.read(ic))
                        icon_path = str(out_ic)
                        break
            self.state["apps"] = [a for a in self.state["apps"] if a["name"] != app_name]
            self.state["apps"].append({"id": app_id, "name": app_name, "icon": icon_path, "type": app_type, "html": code})
            save_state(self.state)
            self.refresh_apps_grid()
            self.show_toast("YuriStore", f"Установлено: {app_name}!")
        except Exception as exc:
            self.show_toast("YuriStore", f"Ошибка: {exc}")

    def refresh_apps_grid(self):
        while self.apps_grid.count():
            it = self.apps_grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        for idx, app_info in enumerate(self.state.get("apps", [])):
            box = QWidget()
            box.setStyleSheet("background: transparent;")
            lay = QVBoxLayout(box)
            lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.setSpacing(6)

            btn = QPushButton()
            btn.setFixedSize(78, 78)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet("background: rgba(24,24,28,0.88); border-radius: 22px; border: 2px solid rgba(255,255,255,0.22); color: #fff; font-weight: bold;")
            ic = app_info.get("icon", "")
            if ic and os.path.exists(ic):
                btn.setIcon(QIcon(ic))
                btn.setIconSize(QSize(64, 64))
            else:
                btn.setText(app_info["name"][:2].upper())
            btn.clicked.connect(lambda _, a=app_info, b=btn: self.launch_app(a, b))

            lbl = QLabel(app_info["name"])
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("color: #fff; font-size: 12px; font-weight: bold; background: transparent;")
            lay.addWidget(btn)
            lay.addWidget(lbl)
            self.apps_grid.addWidget(box, idx // 4, idx % 4)

    def refresh_settings_apps(self):
        while self.settings_apps_box.count():
            it = self.settings_apps_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for app_info in self.state.get("apps", []):
            row = QFrame()
            row.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 16px;")
            r_lay = QHBoxLayout(row)
            r_lay.addWidget(QLabel(app_info["name"]))
            r_lay.addStretch()
            del_b = QPushButton("Удалить")
            del_b.clicked.connect(lambda _, aid=app_info["id"]: self.delete_app(aid))
            r_lay.addWidget(del_b)
            self.settings_apps_box.addWidget(row)

    def delete_app(self, app_id: str):
        self.state["apps"] = [a for a in self.state.get("apps", []) if a["id"] != app_id]
        save_state(self.state)
        self.refresh_apps_grid()
        self.refresh_settings_apps()

    def _clear_native_widget(self):
        if self.native_widget is not None:
            self.app_layout.removeWidget(self.native_widget)
            self.native_widget.deleteLater()
            self.native_widget = None

    def launch_app(self, app_info: dict, source_widget: QWidget | None = None):
        self._clear_native_widget()
        code = app_info.get("html", "")
        is_qt6 = app_info.get("type") == "qt6" or "class YuriApp" in code
        if is_qt6:
            self.webview.hide()
            ns = {}
            try:
                exec(compile(code, app_info["name"], "exec"), ns)
                cls = ns.get("YuriApp")
                if cls:
                    self.native_widget = cls(YuriNativeAPI(self), self.app_view)
                    self.app_layout.addWidget(self.native_widget)
                    self.animate_to_view("app", source_widget)
                    return
            except Exception as exc:
                self.show_toast("YuriUI", f"Ошибка Qt6: {exc}")
                return
        self.webview.show()
        inject = f"<script>{BRIDGE_PRELOAD_JS}</script>"
        html = code.replace("<head>", "<head>" + inject, 1) if "<head>" in code else (inject + code)
        self.webview.setHtml(html)
        self.animate_to_view("app", source_widget)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = YuriUIWindow()
    win.show()
    sys.exit(app.exec())
