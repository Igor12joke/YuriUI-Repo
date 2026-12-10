import base64
import http.client
import json
import os
import shutil
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path
from PyQt6.QtCore import QRect, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen, QTransform
try:
    from PyQt6.QtMultimedia import QAudioFormat, QAudioSink
except ImportError:
    QAudioFormat = None
    QAudioSink = None
from PyQt6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QStackedWidget, QTabWidget, QVBoxLayout, QWidget,
)

DEFAULT_API_BASE = "http://zr9jlf49.free.tryportwarp.cc:17267"
DEFAULT_STREAM_BASE = "http://zr9jlf49.free.tryportwarp.cc:17265"


PLAN_RANK = {"free": 1, "trial": 1, "basic": 2, "pro": 3, "premium": 4}
TARIFFS = [
    ("Trial", 0),
    ("Basic", 150),
    ("Pro", 350),
    ("Premium", 700),
]
DEFAULT_GAMES = [
    {"id": "bp", "name": "Bad Piggies PC Edition", "min_plan": "Trial"},
    {"id": "cs-16", "name": "Counter-Strike 1.6", "min_plan": "Trial"},
    {"id": "gta-v-legacy", "name": "GTA V Legacy", "min_plan": "Premium"},
]

T_BF = {
    "ru": {
        "busy_msg": "Сервер занят! Сейчас играет {pl} ({gm})", "qual": "Качество: {q}", "snd_on": "Звук: ВКЛ", "snd_off": "Звук: ВЫКЛ",
        "menu": "Меню", "pad_on": "Геймпад: ВКЛ", "pad_off": "Геймпад: ВЫКЛ", "rot_on": "Поворот: 90 deg", "rot_off": "Поворот: 0 deg",
        "title": "BytesFree",
        "login_hdr": "Вход в BytesFree",
        "login_sub": "Подключение к серверу облачного гейминга",
        "num_ph": "Номер / Логин",
        "pass_ph": "Пароль",
        "login_btn": "Войти",
        "logout": "Выйти",
        "err_fields": "Введите номер и пароль",
        "login_ok": "Вход выполнен! Тариф: {p}",
        "bal": "{b} YP",
        "tab_games": "Игры",
        "tab_plans": "Тарифы",
        "tab_set": "Настройки",
        "play": "Играть",
        "need": "Нужен {p}",
        "stop": "Остановить",
        "launching": "Запуск {g} на сервере...",
        "waiting_frame": "Ожидание видеопотока (:1488/frame)...",
        "cur_plan": "Текущий тариф",
        "buy": "Купить за {p} YP",
        "plan_ok": "Тариф обновлен на {p}!",
        "srv_url": "Сервер авторизации (:8080):",
        "strm_url": "Сервер стрима (:1488):",
        "device": "Устройство:",
        "save_btn": "Сохранить и обновить",
        "saved": "Настройки сохранены",
        "srv_ver": "Сервер: {v}",
        "srv_off": "Сервер: офлайн / демо-режим",
        "tariffs_desc": {
            "Trial": "Стартовый доступ к базовым играм",
            "Basic": "Расширенный каталог игр",
            "Pro": "Требовательные 3D-игры и низкий пинг",
            "Premium": "Полный доступ и максимум FPS",
        },
    },
    "uk": {
        "busy_msg": "Сервер зайнятий! Зараз грає {pl} ({gm})", "qual": "Якість: {q}", "snd_on": "Звук: УВІМК", "snd_off": "Звук: ВИМК",
        "menu": "Меню", "pad_on": "Геймпад: УВІМК", "pad_off": "Геймпад: ВИМК", "rot_on": "Поворот: 90 deg", "rot_off": "Поворот: 0 deg",
        "title": "BytesFree",
        "login_hdr": "Вхід у BytesFree",
        "login_sub": "Підключення до сервера хмарного геймінгу",
        "num_ph": "Номер / Логін",
        "pass_ph": "Пароль",
        "login_btn": "Увійти",
        "logout": "Вийти",
        "err_fields": "Введіть номер і пароль",
        "login_ok": "Вхід виконано! Тариф: {p}",
        "bal": "{b} YP",
        "tab_games": "Ігри",
        "tab_plans": "Тарифи",
        "tab_set": "Налаштування",
        "play": "Грати",
        "need": "Потрібен {p}",
        "stop": "Зупинити",
        "launching": "Запуск {g} на сервері...",
        "waiting_frame": "Очікування відеопотоку (:1488/frame)...",
        "cur_plan": "Поточний тариф",
        "buy": "Купити за {p} YP",
        "plan_ok": "Тариф оновлено на {p}!",
        "srv_url": "Сервер авторизації (:8080):",
        "strm_url": "Сервер стріму (:1488):",
        "device": "Пристрій:",
        "save_btn": "Зберегти та оновити",
        "saved": "Налаштування збережено",
        "srv_ver": "Сервер: {v}",
        "srv_off": "Сервер: офлайн / демо-режим",
        "tariffs_desc": {
            "Trial": "Стартовий доступ до базових ігор",
            "Basic": "Розширений каталог ігор",
            "Pro": "Вимогливі 3D-ігри та низький пінг",
            "Premium": "Повний доступ та максимум FPS",
        },
    },
    "en": {
        "busy_msg": "Server busy! {pl} is playing ({gm})", "qual": "Quality: {q}", "snd_on": "Audio: ON", "snd_off": "Audio: OFF",
        "menu": "Menu", "pad_on": "Gamepad: ON", "pad_off": "Gamepad: OFF", "rot_on": "Rotate: 90 deg", "rot_off": "Rotate: 0 deg",
        "title": "BytesFree",
        "login_hdr": "BytesFree Sign In",
        "login_sub": "Connect to cloud gaming server",
        "num_ph": "Number / Login",
        "pass_ph": "Password",
        "login_btn": "Sign In",
        "logout": "Log out",
        "err_fields": "Enter number and password",
        "login_ok": "Signed in! Plan: {p}",
        "bal": "{b} YP",
        "tab_games": "Games",
        "tab_plans": "Plans",
        "tab_set": "Settings",
        "play": "Play",
        "need": "Need {p}",
        "stop": "Stop",
        "launching": "Launching {g} on server...",
        "waiting_frame": "Waiting for video stream (:1488/frame)...",
        "cur_plan": "Current plan",
        "buy": "Buy for {p} YP",
        "plan_ok": "Plan updated to {p}!",
        "srv_url": "Auth Server (:8080):",
        "strm_url": "Stream Server (:1488):",
        "device": "Device:",
        "save_btn": "Save & Refresh",
        "saved": "Settings saved",
        "srv_ver": "Server: {v}",
        "srv_off": "Server: offline / demo mode",
        "tariffs_desc": {
            "Trial": "Starter access to base games",
            "Basic": "Extended game catalog",
            "Pro": "3D games and low latency",
            "Premium": "Full access and max FPS",
        },
    },
}


class ApiWorker(QThread):
    done = pyqtSignal(object, str)

    def __init__(self, url: str, payload=None, timeout: float = 8.0):
        super().__init__()
        self.url = url
        self.payload = payload
        self.timeout = timeout

    def run(self):
        try:
            if self.payload is not None:
                body = json.dumps(self.payload).encode("utf-8")
                req = urllib.request.Request(
                    self.url, data=body,
                    headers={"Content-Type": "application/json"}, method="POST",
                )
            else:
                req = urllib.request.Request(self.url, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = json.loads(raw) if raw.strip() else {}
                self.done.emit(data, "")
        except urllib.error.HTTPError as exc:
            err_txt = f"HTTP {exc.code}"
            try:
                raw_e = exc.read().decode("utf-8", errors="replace")
                ed = json.loads(raw_e)
                if ed.get("error") == "busy":
                    err_txt = raw_e
                else:
                    err_txt = ed.get("error") or ed.get("detail") or err_txt
            except Exception:
                if raw_e:
                    err_txt = raw_e.strip()
            self.done.emit(None, err_txt)
        except Exception as exc:
            self.done.emit(None, str(exc))


class AudioWorker(QThread):
    chunk_ready = pyqtSignal(bytes)

    def __init__(self, audio_url: str):
        super().__init__()
        self.audio_url = audio_url
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        while not self._stop:
            try:
                req = urllib.request.Request(self.audio_url)
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    while not self._stop:
                        chunk = resp.read(2048)
                        if not chunk:
                            break
                        self.chunk_ready.emit(chunk)
            except Exception:
                if self._stop:
                    break
                time.sleep(0.6)


class FrameWorker(QThread):
    frame_ready = pyqtSignal(QImage, int)
    frame_err = pyqtSignal(str)

    def __init__(self, frame_url: str):
        super().__init__()
        self.frame_url = frame_url
        self.stream_url = frame_url[:-6] + "/stream" if frame_url.endswith("/frame") else frame_url
        self._stop = False
        self.rotate_portrait = True
        self._last_hash = None

    def stop(self):
        self._stop = True

    def _emit_jpeg(self, data: bytes, ms: int, rot_tx: QTransform):
        if not data or self._stop:
            return
        h = hash(data[:256]) ^ len(data)
        if h != self._last_hash:
            self._last_hash = h
            img = QImage.fromData(data, "JPG")
            if img.isNull():
                img = QImage.fromData(data)
            if not img.isNull():
                if self.rotate_portrait:
                    img = img.transformed(rot_tx, Qt.TransformationMode.FastTransformation)
                self.frame_ready.emit(img, ms)

    def _run_mjpeg(self, rot_tx: QTransform) -> bool:
        try:
            u = urllib.parse.urlparse(self.stream_url)
            conn_cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
            conn = conn_cls(u.hostname, u.port or (443 if u.scheme == "https" else 80), timeout=4.0)
            path = (u.path or "/stream") + (("?" + u.query) if u.query else "")
            conn.request("GET", path, headers={"Connection": "keep-alive"})
            resp = conn.getresponse()
            if resp.status != 200:
                conn.close()
                return False
            buf = bytearray()
            t_last = time.monotonic()
            while not self._stop:
                chunk = resp.read(16384)
                if not chunk:
                    break
                buf.extend(chunk)
                while not self._stop:
                    soi = buf.find(b"\xff\xd8")
                    if soi < 0:
                        if len(buf) > 65536:
                            del buf[:-2]
                        break
                    if soi > 0:
                        del buf[:soi]
                    eoi = buf.find(b"\xff\xd9", 2)
                    if eoi < 0:
                        break
                    jpg = bytes(buf[:eoi + 2])
                    del buf[:eoi + 2]
                    now = time.monotonic()
                    ms = int((now - t_last) * 1000)
                    t_last = now
                    self._emit_jpeg(jpg, ms, rot_tx)
            conn.close()
            return True
        except Exception:
            return False

    def run(self):
        rot_tx = QTransform().rotate(90)
        if self._run_mjpeg(rot_tx) and self._stop:
            return
        u = urllib.parse.urlparse(self.frame_url)
        conn_cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
        path = (u.path or "/frame") + (("?" + u.query) if u.query else "")
        conn = None
        last_etag = ""
        mjpeg_retry = 0
        while not self._stop:
            mjpeg_retry += 1
            if mjpeg_retry % 120 == 0:
                if self._run_mjpeg(rot_tx) and self._stop:
                    return
            t0 = time.monotonic()
            try:
                if conn is None:
                    conn = conn_cls(u.hostname, u.port or (443 if u.scheme == "https" else 80), timeout=2.5)
                headers = {"Connection": "keep-alive"}
                if last_etag:
                    headers["If-None-Match"] = last_etag
                conn.request("GET", path, headers=headers)
                resp = conn.getresponse()
                data = resp.read()
                ms = int((time.monotonic() - t0) * 1000)
                if resp.status == 304:
                    time.sleep(0.015)
                    continue
                if resp.status != 200:
                    if not self._stop:
                        self.frame_err.emit(f"HTTP {resp.status}")
                    time.sleep(0.15)
                    continue
                last_etag = resp.getheader("ETag") or last_etag
                self._emit_jpeg(data, ms, rot_tx)
            except Exception as exc:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
                    conn = None
                if not self._stop:
                    self.frame_err.emit(str(exc))
                time.sleep(0.15)
                continue
            elapsed = time.monotonic() - t0
            if elapsed < 0.033:
                time.sleep(0.033 - elapsed)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


class RotatedButton(QPushButton):
    def __init__(self, text: str, parent=None, radius: int = 16, bg_rgba=(20, 28, 48, 165), on_hold=None):
        super().__init__(text, parent)
        self.rot90 = True
        self.radius = radius
        self.bg_rgba = bg_rgba
        self.on_hold = on_hold
        self._pressed = False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def mousePressEvent(self, event):
        self._pressed = True
        self.update()
        if self.on_hold:
            self.on_hold("down")
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        self.update()
        if self.on_hold:
            self.on_hold("up")
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        r, g, b, a = self.bg_rgba
        if self._pressed:
            p.setBrush(QColor(108, 140, 255, 220))
        else:
            p.setBrush(QColor(r, g, b, a))
        p.setPen(QPen(QColor(255, 255, 255, 80), 1.2))
        p.drawRoundedRect(1, 1, w - 2, h - 2, self.radius, self.radius)
        p.setPen(QColor("#f8fafc"))
        p.setFont(QFont("Sans", 11, QFont.Weight.Bold))
        p.translate(w / 2.0, h / 2.0)
        if self.rot90:
            p.rotate(90)
            p.drawText(int(-h / 2.0), int(-w / 2.0), h, w, Qt.AlignmentFlag.AlignCenter, self.text())
        else:
            p.drawText(int(-w / 2.0), int(-h / 2.0), w, h, Qt.AlignmentFlag.AlignCenter, self.text())


class VirtualJoystick(QWidget):
    """Virtual analog stick (left=WASD, right=Mouse) with 90-deg rotation support."""

    def __init__(self, label: str, on_move, on_release=None, parent=None):
        super().__init__(parent)
        self.label = label
        self.on_move = on_move
        self.on_release = on_release
        self.rot90 = True
        self.nx = 0.0
        self.ny = 0.0
        self._dragging = False
        self.setFixedSize(112, 112)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def _update_pos(self, pos):
        cx, cy = self.width() / 2.0, self.height() / 2.0
        max_r = max(16.0, self.width() / 2.0 - 20.0)
        dx = pos.x() - cx
        dy = pos.y() - cy
        dist = (dx * dx + dy * dy) ** 0.5
        if dist > max_r:
            dx = dx * max_r / dist
            dy = dy * max_r / dist
        self.nx = dx / max_r
        self.ny = dy / max_r
        self.update()
        # Convert screen stick vector to game-axis vector when rotated 90 deg clockwise
        gx, gy = self.nx, self.ny
        if self.rot90:
            gx, gy = self.ny, -self.nx
        self.on_move(gx, gy)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._update_pos(event.position())

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._update_pos(event.position())

    def mouseReleaseEvent(self, event):
        if self._dragging:
            self._dragging = False
            self.nx = 0.0
            self.ny = 0.0
            self.update()
            if self.on_release:
                self.on_release()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        max_r = max(16.0, w / 2.0 - 20.0)

        p.setBrush(QColor(16, 22, 38, 125))
        p.setPen(QPen(QColor(255, 255, 255, 75), 1.5))
        p.drawEllipse(int(cx - max_r - 10), int(cy - max_r - 10), int((max_r + 10) * 2), int((max_r + 10) * 2))

        kx = cx + self.nx * max_r
        ky = cy + self.ny * max_r
        p.setBrush(QColor(108, 140, 255, 200) if self._dragging else QColor(56, 226, 199, 175))
        p.setPen(QPen(QColor("#ffffff"), 1.5))
        p.drawEllipse(int(kx - 18), int(ky - 18), 36, 36)

        p.setPen(QColor("#071514"))
        p.setFont(QFont("Sans", 9, QFont.Weight.Bold))
        p.translate(kx, ky)
        if self.rot90:
            p.rotate(90)
        p.drawText(-18, -18, 36, 36, Qt.AlignmentFlag.AlignCenter, self.label)


class StreamView(QWidget):
    def __init__(self, wait_text: str, on_touch=None, parent=None):
        super().__init__(parent)
        self.wait_text = wait_text
        self.on_touch = on_touch
        self.pixmap = None
        self.status_text = wait_text
        self.rotate_portrait = True
        self.cursor_x = 0.5
        self.cursor_y = 0.5
        self.fps = 0
        self.ping_ms = 0
        self._cnt = 0
        self._t0 = time.monotonic()
        self.setMinimumHeight(280)

    def set_frame(self, img: QImage, ms: int):
        self.pixmap = img
        self.ping_ms = ms
        self._cnt += 1
        now = time.monotonic()
        if now - self._t0 >= 1.0:
            self.fps = int(self._cnt / (now - self._t0))
            self._cnt = 0
            self._t0 = now
        self.update()

    def set_status(self, txt: str):
        self.status_text = txt
        self.update()

    def clear_stream(self):
        self.pixmap = None
        self.fps = 0
        self.ping_ms = 0
        self.status_text = self.wait_text
        self.update()

    def mousePressEvent(self, event):
        if self.on_touch and self.width() > 0 and self.height() > 0:
            nx = event.position().x() / self.width()
            ny = event.position().y() / self.height()
            if self.rotate_portrait:
                nx, ny = ny, 1.0 - nx
            self.on_touch(max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny)))

    def paintEvent(self, event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#090d18"))
        img = self.pixmap
        if img is not None and not img.isNull():
            iw, ih = img.width(), img.height()
            scale = min(w / max(1, iw), h / max(1, ih))
            dw, dh = int(iw * scale), int(ih * scale)
            x = (w - dw) // 2
            y = (h - dh) // 2
            p.drawImage(QRect(x, y, dw, dh), img)

            if self.rotate_portrait:
                sx = x + (1.0 - self.cursor_y) * dw
                sy = y + self.cursor_x * dh
            else:
                sx = x + self.cursor_x * dw
                sy = y + self.cursor_y * dh
            ix, iy = int(sx), int(sy)
            p.setPen(QPen(QColor("#ffffff"), 2))
            p.setBrush(QColor("#38e2c7"))
            p.drawEllipse(ix - 6, iy - 6, 12, 12)
            p.drawLine(ix - 12, iy, ix + 12, iy)
            p.drawLine(ix, iy - 12, ix, iy + 12)

            p.fillRect(10, 12, 150, 22, QColor(0, 0, 0, 150))
            p.setPen(QColor("#38e2c7"))
            p.setFont(QFont("Monospace", 9, QFont.Weight.Bold))
            p.drawText(16, 27, f"{self.fps} FPS | {self.ping_ms}ms")
        else:
            p.setPen(QColor("#9aa8cc"))
            p.setFont(QFont("Sans", 12, QFont.Weight.Bold))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.status_text)


class YuriApp(QWidget):
    def __init__(self, yuri_api, parent=None):
        super().__init__(parent)
        self.api = yuri_api
        lang = yuri_api.get_lang() if hasattr(yuri_api, "get_lang") else "ru"
        self.t = T_BF.get(lang, T_BF["ru"])
        data_dir = yuri_api.get_data_dir() if hasattr(yuri_api, "get_data_dir") else (Path.cwd() / "yuriui_data")
        self.cfg_file = Path(data_dir) / "bytesfree_real.json"
        self.cfg = self._load()

        self.games = list(DEFAULT_GAMES)
        self.active_game = None
        self.frame_worker = None
        self.audio_worker = None
        self.audio_sink = None
        self.audio_io = None
        self.sound_enabled = True
        self.quality_mode = "Med"
        self.workers = []

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")
        root.addWidget(self.stack, 1)

        # --- Page 0: Login ---
        lp = QWidget()
        lp.setStyleSheet("background: transparent;")
        lp_lay = QVBoxLayout(lp)
        lp_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setStyleSheet("background: rgba(24,32,56,0.85); border-radius: 20px; border: 1px solid rgba(255,255,255,0.16);")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 20, 18, 20)
        cl.setSpacing(10)

        lh = QLabel(self.t["login_hdr"])
        lh.setFont(QFont("Sans", 17, QFont.Weight.Bold))
        lh.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lh.setStyleSheet("background: transparent; border: none;")
        ls = QLabel(self.t["login_sub"])
        ls.setWordWrap(True)
        ls.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ls.setStyleSheet("font-size: 12px; color: #9aa8cc; background: transparent; border: none;")

        self.num_in = QLineEdit()
        self.num_in.setPlaceholderText(self.t["num_ph"])
        self.num_in.setFixedHeight(40)
        self.num_in.setStyleSheet("background: rgba(255,255,255,0.12); border-radius: 12px; padding: 0 12px; color: #fff; border: none;")

        self.pass_in = QLineEdit()
        self.pass_in.setPlaceholderText(self.t["pass_ph"])
        self.pass_in.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_in.setFixedHeight(40)
        self.pass_in.setStyleSheet("background: rgba(255,255,255,0.12); border-radius: 12px; padding: 0 12px; color: #fff; border: none;")
        self.pass_in.returnPressed.connect(self.handle_login)

        self.btn_login = QPushButton(self.t["login_btn"])
        self.btn_login.setFixedHeight(42)
        self.btn_login.setStyleSheet("background: #6c8cff; color: #fff; border-radius: 12px; font-weight: bold; border: none;")
        self.btn_login.clicked.connect(self.handle_login)

        cl.addWidget(lh)
        cl.addWidget(ls)
        cl.addWidget(self.num_in)
        cl.addWidget(self.pass_in)
        cl.addWidget(self.btn_login)

        lp_lay.addWidget(card)
        self.stack.addWidget(lp)

        # --- Page 1: Main Client ---
        mp = QWidget()
        mp.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(mp)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        top = QHBoxLayout()
        hdr = QLabel(self.t["title"])
        hdr.setFont(QFont("Sans", 16, QFont.Weight.Bold))
        hdr.setStyleSheet("background: transparent;")
        self.plan_lbl = QLabel("")
        self.plan_lbl.setStyleSheet("color: #38e2c7; font-weight: bold; background: transparent;")
        self.bal_lbl = QLabel("")
        self.bal_lbl.setStyleSheet("background: rgba(255,255,255,0.14); border-radius: 10px; padding: 4px 10px; font-weight: bold;")
        b_out = QPushButton(self.t["logout"])
        b_out.setFixedHeight(28)
        b_out.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 8px; padding: 0 8px; font-size: 10px; font-weight: bold;")
        b_out.clicked.connect(self.handle_logout)
        top.addWidget(hdr)
        top.addStretch()
        top.addWidget(self.plan_lbl)
        top.addWidget(self.bal_lbl)
        top.addWidget(b_out)
        lay.addLayout(top)

        tabs = QTabWidget()
        tabs.setStyleSheet(
            "QTabWidget { background: transparent; }"
            "QTabWidget::pane { border: none; background: transparent; }"
            "QTabBar::tab { padding: 7px 12px; border-radius: 12px; font-weight: bold; margin-right: 6px; background: rgba(255,255,255,0.12); color: #fff; }"
            "QTabBar::tab:selected { background: #6c8cff; color: #fff; }"
        )

        g_scroll = self._make_scroll()
        g_host = QWidget()
        g_host.setAutoFillBackground(False)
        g_host.setStyleSheet("background: transparent;")
        self.games_lay = QVBoxLayout(g_host)
        self.games_lay.setContentsMargins(0, 4, 0, 4)
        self.games_lay.setSpacing(8)
        g_scroll.setWidget(g_host)

        t_scroll = self._make_scroll()
        t_host = QWidget()
        t_host.setAutoFillBackground(False)
        t_host.setStyleSheet("background: transparent;")
        self.tariffs_lay = QVBoxLayout(t_host)
        self.tariffs_lay.setContentsMargins(0, 4, 0, 4)
        self.tariffs_lay.setSpacing(8)
        t_scroll.setWidget(t_host)

        s_host = QWidget()
        s_host.setAutoFillBackground(False)
        s_host.setStyleSheet("background: transparent;")
        s_lay = QVBoxLayout(s_host)
        s_lay.setContentsMargins(2, 6, 2, 6)
        s_lay.setSpacing(8)

        self.srv_in = QLineEdit(self.cfg.get("api_base", DEFAULT_API_BASE))
        self.srv_in.setFixedHeight(36)
        self.srv_in.setStyleSheet("background: rgba(255,255,255,0.12); border-radius: 10px; padding: 0 10px; color: #fff;")
        self.strm_in = QLineEdit(self._get_stream_base())
        self.strm_in.setFixedHeight(36)
        self.strm_in.setStyleSheet("background: rgba(255,255,255,0.12); border-radius: 10px; padding: 0 10px; color: #fff;")
        self.dev_cb = QComboBox()
        self.dev_cb.addItems(["PC", "Mobile"])
        self.dev_cb.setCurrentText(self.cfg.get("device", "PC"))
        self.dev_cb.setFixedHeight(36)
        self.dev_cb.setStyleSheet("background: rgba(255,255,255,0.12); border-radius: 10px; padding: 0 10px; color: #fff;")

        b_save = QPushButton(self.t["save_btn"])
        b_save.setFixedHeight(38)
        b_save.setStyleSheet("background: #38e2c7; color: #071514; border-radius: 12px; font-weight: bold;")
        b_save.clicked.connect(self.save_settings)
        self.ver_lbl = QLabel(self.t["srv_off"])
        self.ver_lbl.setStyleSheet("font-size: 12px; color: #9aa8cc; background: transparent;")

        s_lay.addWidget(QLabel(self.t["srv_url"]))
        s_lay.addWidget(self.srv_in)
        s_lay.addWidget(QLabel(self.t["strm_url"]))
        s_lay.addWidget(self.strm_in)
        s_lay.addWidget(QLabel(self.t["device"]))
        s_lay.addWidget(self.dev_cb)
        s_lay.addWidget(b_save)
        s_lay.addWidget(self.ver_lbl)
        s_lay.addStretch()

        tabs.addTab(g_scroll, self.t["tab_games"])
        tabs.addTab(t_scroll, self.t["tab_plans"])
        tabs.addTab(s_host, self.t["tab_set"])
        lay.addWidget(tabs, 1)
        self.stack.addWidget(mp)

        # --- Page 2: Fullscreen Portrait-Rotated Stream + Centered Top Menu + Gamepad Overlay ---
        sp = QWidget()
        sp.setStyleSheet("background: transparent;")
        sp_lay = QVBoxLayout(sp)
        sp_lay.setContentsMargins(0, 0, 0, 0)
        sp_lay.setSpacing(0)

        self.stream_view = StreamView(self.t["waiting_frame"], on_touch=self._send_touch)
        sp_lay.addWidget(self.stream_view, 1)

        # Floating top-center Menu button (rotates with screen)
        self.sess_menu_btn = RotatedButton(self.t["menu"], sp, radius=15, bg_rgba=(16, 22, 38, 200))
        self.sess_menu_btn.setFixedSize(34, 92)
        self.sess_menu_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sess_menu_btn.clicked.connect(self._toggle_sess_menu)

        # Floating menu panel with explicit size so buttons are never clipped
        self.sess_menu_box = QFrame(sp)
        self.sess_menu_box.setFixedSize(250, 304)
        self.sess_menu_box.setStyleSheet(
            "background: rgba(18,24,42,0.95); border-radius: 18px; border: 2px solid rgba(108,140,255,0.65);"
        )
        sm_lay = QVBoxLayout(self.sess_menu_box)
        sm_lay.setContentsMargins(14, 14, 14, 14)
        sm_lay.setSpacing(8)
        self.sess_title_lbl = QLabel("")
        self.sess_title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sess_title_lbl.setWordWrap(True)
        self.sess_title_lbl.setStyleSheet("color: #38e2c7; font-size: 13px; font-weight: bold; background: transparent; border: none;")
        self.btn_toggle_pad = QPushButton(self.t["pad_on"])
        self.btn_toggle_rot = QPushButton(self.t["rot_on"])
        self.btn_toggle_qual = QPushButton(self.t["qual"].format(q=self.quality_mode))
        self.btn_toggle_snd = QPushButton(self.t["snd_on"])
        b_stop = QPushButton(self.t["stop"])
        for mb, bg in (
            (self.btn_toggle_pad, "rgba(255,255,255,0.18)"),
            (self.btn_toggle_rot, "rgba(255,255,255,0.18)"),
            (self.btn_toggle_qual, "rgba(255,255,255,0.18)"),
            (self.btn_toggle_snd, "rgba(255,255,255,0.18)"),
            (b_stop, "#e0315a"),
        ):
            mb.setFixedHeight(40)
            mb.setStyleSheet(f"background: {bg}; color: #fff; border-radius: 12px; font-size: 13px; font-weight: bold; border: none;")
        self.btn_toggle_pad.clicked.connect(self._toggle_gamepad)
        self.btn_toggle_rot.clicked.connect(self._toggle_rotate)
        self.btn_toggle_qual.clicked.connect(self._cycle_quality)
        self.btn_toggle_snd.clicked.connect(self._toggle_sound)
        b_stop.clicked.connect(self.stop_game)
        sm_lay.addWidget(self.sess_title_lbl)
        sm_lay.addWidget(self.btn_toggle_pad)
        sm_lay.addWidget(self.btn_toggle_rot)
        sm_lay.addWidget(self.btn_toggle_qual)
        sm_lay.addWidget(self.btn_toggle_snd)
        sm_lay.addWidget(b_stop)
        self.sess_menu_box.hide()

        # Gamepad Controls Overlay (left-hand & right-hand clusters for portrait-rotated landscape play)
        self.pad_visible = True
        self.pad_buttons = []
        self.wasd_active = set()
        self.mouse_vec = (0.0, 0.0)
        self._mouse_inflight = False
        self.mouse_timer = QTimer(self)
        self.mouse_timer.timeout.connect(self._tick_mouse_stick)

        self.stick_wasd = VirtualJoystick("WASD", self._on_wasd_stick, self._on_wasd_release, sp)
        self.stick_mouse = VirtualJoystick("AIM", self._on_mouse_stick, self._on_mouse_release, sp)

        pad_specs = [("SPC", "space"), ("E", "e"), ("LMB", "lmb"), ("ESC", "esc")]
        for label, key_id in pad_specs:
            pb = RotatedButton(
                label, sp, radius=16, bg_rgba=(20, 28, 48, 155),
                on_hold=lambda st, k=key_id, l=label: self._send_key(k, l, st),
            )
            pb.setFixedSize(42, 42)
            self.pad_buttons.append((key_id, pb))

        self.sp_page = sp
        sp.resizeEvent = self._layout_session_overlay
        self.stack.addWidget(sp)

        self.refresh_ui()
        if self.cfg.get("user"):
            self.load_games_and_version()

    def _make_scroll(self):
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        sc.viewport().setAutoFillBackground(False)
        sc.viewport().setStyleSheet("background: transparent;")
        return sc

    def _get_stream_base(self) -> str:
        sb = str(self.cfg.get("stream_base", "")).strip()
        if sb:
            return sb.rstrip("/")
        return DEFAULT_STREAM_BASE

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_ui()

    def is_background_active(self) -> bool:
        return bool(self.active_game)

    def _toast(self, msg: str):
        if hasattr(self.api, "toast"):
            self.api.toast("BytesFree", msg)

    def _load(self):
        if self.cfg_file.exists():
            try:
                d = json.loads(self.cfg_file.read_text(encoding="utf-8"))
                if "100.116.174.119" in str(d.get("api_base", "")):
                    d["api_base"] = DEFAULT_API_BASE
                if "100.116.174.119" in str(d.get("stream_base", "")):
                    d["stream_base"] = DEFAULT_STREAM_BASE
                return d
            except Exception:
                pass
        return {"api_base": DEFAULT_API_BASE, "stream_base": DEFAULT_STREAM_BASE, "device": "PC", "user": None}

    def _save(self):
        self.cfg_file.parent.mkdir(parents=True, exist_ok=True)
        self.cfg_file.write_text(json.dumps(self.cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    def _run_url(self, full_url: str, payload, cb):
        w = ApiWorker(full_url, payload)
        w.done.connect(cb)
        self.workers.append(w)
        w.finished.connect(lambda: self.workers.remove(w) if w in self.workers else None)
        w.start()

    def _run_api(self, path: str, payload, cb):
        base = str(self.cfg.get("api_base", DEFAULT_API_BASE)).rstrip("/")
        self._run_url(base + path, payload, cb)

    def handle_login(self):
        num = self.num_in.text().strip()
        pw = self.pass_in.text()
        if not num or not pw:
            self._toast(self.t["err_fields"])
            return
        self.btn_login.setEnabled(False)
        def on_done(data, err):
            self.btn_login.setEnabled(True)
            if err or not isinstance(data, dict):
                self._toast(err or "Connection error")
                return
            self.cfg["user"] = {
                "number": data.get("number") or num,
                "name": data.get("name") or num,
                "password": pw,
                "plan": data.get("plan") or "free",
            }
            self._save()
            self.refresh_ui()
            self.load_games_and_version()
            self._toast(self.t["login_ok"].format(p=self.cfg["user"]["plan"]))
        self._run_api("/api/usercheck/userrequest", {"number": num, "password": pw}, on_done)

    def handle_logout(self):
        self.stop_game()
        self.cfg["user"] = None
        self._save()
        self.refresh_ui()

    def load_games_and_version(self):
        def on_games(data, err):
            if not err and isinstance(data, dict) and isinstance(data.get("games"), list) and data["games"]:
                self.games = data["games"]
                self.refresh_ui()
        def on_ver(data, err):
            if not err and isinstance(data, dict):
                v = f"{data.get('name', 'BytesFree')} v{data.get('version', '?')}"
                self.ver_lbl.setText(self.t["srv_ver"].format(v=v))
            else:
                self.ver_lbl.setText(self.t["srv_off"])
        self._run_api("/api/games", None, on_games)
        self._run_api("/version", None, on_ver)

    def save_settings(self):
        u1 = self.srv_in.text().strip().rstrip("/")
        u2 = self.strm_in.text().strip().rstrip("/")
        if u1:
            self.cfg["api_base"] = u1
        if u2:
            self.cfg["stream_base"] = u2
        self.cfg["device"] = self.dev_cb.currentText()
        self._save()
        self.refresh_ui()
        self.load_games_and_version()
        self._toast(self.t["saved"])

    def refresh_ui(self):
        user = self.cfg.get("user")
        if not user:
            self.stack.setCurrentIndex(0)
            return
        self.stack.setCurrentIndex(2 if self.active_game else 1)

        bal = self.api.get_balance() if hasattr(self.api, "get_balance") else 0
        plan = str(user.get("plan", "free")).strip()
        u_rank = PLAN_RANK.get(plan.lower(), 1)
        self.plan_lbl.setText(f"{user.get('name', user.get('number'))} | {plan}")
        self.bal_lbl.setText(self.t["bal"].format(b=bal))

        while self.games_lay.count():
            it = self.games_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for idx, g in enumerate(self.games):
            title = g.get("name") or g.get("title") or g.get("id") or f"Game #{idx + 1}"
            gid = g.get("id") or title
            req = str(g.get("min_plan") or "Trial").strip()
            unlocked = u_rank >= PLAN_RANK.get(req.lower(), 1)
            card = QFrame()
            card.setStyleSheet("background: rgba(33,44,74,0.78); border-radius: 14px; border: 1px solid rgba(255,255,255,0.12);")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(12, 10, 12, 10)
            info = QVBoxLayout()
            tl = QLabel(str(title))
            tl.setWordWrap(True)
            tl.setFont(QFont("Sans", 13, QFont.Weight.Bold))
            tl.setStyleSheet("background: transparent; border: none;")
            dl = QLabel(f"ID: {gid} | {req}")
            dl.setStyleSheet("font-size: 11px; color: #9aa8cc; background: transparent; border: none;")
            info.addWidget(tl)
            info.addWidget(dl)
            b = QPushButton(self.t["play"] if unlocked else self.t["need"].format(p=req))
            b.setFixedHeight(34)
            if unlocked:
                b.setStyleSheet("background: #6c8cff; color: #fff; border-radius: 10px; padding: 0 12px; font-weight: bold; border: none;")
                b.clicked.connect(lambda _, g_id=gid, gt=title: self.launch_game(g_id, gt))
            else:
                b.setStyleSheet("background: rgba(255,255,255,0.12); color: #ff5c7c; border-radius: 10px; padding: 0 12px; font-weight: bold; border: none;")
                b.clicked.connect(lambda _, rq=req: self._toast(self.t["need"].format(p=rq)))
            cl.addLayout(info, 1)
            cl.addWidget(b)
            self.games_lay.addWidget(card)
        self.games_lay.addStretch()

        while self.tariffs_lay.count():
            it = self.tariffs_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for pname, price in TARIFFS:
            is_cur = (plan.lower() == pname.lower())
            desc = self.t["tariffs_desc"].get(pname, "")
            card = QFrame()
            card.setStyleSheet("background: rgba(33,44,74,0.78); border-radius: 14px; border: 1px solid rgba(255,255,255,0.12);")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(12, 10, 12, 10)
            info = QVBoxLayout()
            tl = QLabel(f"{pname} ({price} YP)")
            tl.setFont(QFont("Sans", 13, QFont.Weight.Bold))
            tl.setStyleSheet("background: transparent; border: none;")
            dl = QLabel(desc)
            dl.setStyleSheet("font-size: 11px; color: #9aa8cc; background: transparent; border: none;")
            info.addWidget(tl)
            info.addWidget(dl)
            b = QPushButton(self.t["cur_plan"] if is_cur else self.t["buy"].format(p=price))
            b.setFixedHeight(34)
            b.setEnabled(not is_cur)
            if is_cur:
                b.setStyleSheet("background: rgba(56,226,199,0.22); color: #38e2c7; border-radius: 10px; padding: 0 12px; font-weight: bold; border: none;")
            else:
                b.setStyleSheet("background: #38e2c7; color: #071514; border-radius: 10px; padding: 0 12px; font-weight: bold; border: none;")
                b.clicked.connect(lambda _, pn=pname, pr=price: self.buy_tariff(pn, pr))
            cl.addLayout(info, 1)
            cl.addWidget(b)
            self.tariffs_lay.addWidget(card)
        self.tariffs_lay.addStretch()

    def _layout_session_overlay(self, event=None):
        sp = self.sp_page
        w, h = sp.width(), sp.height()
        rot = self.stream_view.rotate_portrait
        self.sess_menu_btn.rot90 = rot
        self.stick_wasd.rot90 = rot
        self.stick_mouse.rot90 = rot
        if rot:
            self.sess_menu_btn.setFixedSize(44, 118)
            self.sess_menu_btn.move((w - 44) // 2, 10)
            self.sess_menu_box.move((w - self.sess_menu_box.width()) // 2, max(136, (h - self.sess_menu_box.height()) // 2))
            # Left hand (top when holding horizontally) = WASD stick; Right hand (bottom) = Mouse stick + buttons
            self.stick_wasd.move(16, 44)
            self.stick_mouse.move(16, max(160, h - 126))
            coords = {
                "lmb": (w - 60, max(160, h - 60)),
                "space": (w - 108, max(160, h - 60)),
                "e": (w - 60, max(110, h - 110)),
                "esc": (w - 108, max(110, h - 110)),
            }
        else:
            self.sess_menu_btn.setFixedSize(118, 38)
            self.sess_menu_btn.move((w - 118) // 2, 10)
            self.sess_menu_box.move((w - self.sess_menu_box.width()) // 2, 54)
            self.stick_wasd.move(14, max(60, h - 126))
            self.stick_mouse.move(max(130, w - 126), max(60, h - 126))
            coords = {
                "lmb": (max(130, w - 176), max(60, h - 56)),
                "space": (max(130, w - 176), max(60, h - 106)),
                "e": (max(130, w - 224), max(60, h - 56)),
                "esc": (max(130, w - 224), max(60, h - 106)),
            }
        self.sess_menu_btn.raise_()
        self.sess_menu_box.raise_()
        for st in (self.stick_wasd, self.stick_mouse):
            st.setVisible(self.pad_visible)
            st.update()
            st.raise_()
        for key_id, pb in self.pad_buttons:
            pb.rot90 = rot
            px, py = coords.get(key_id, (10, 10))
            pb.move(max(6, min(w - 50, px)), max(6, min(h - 50, py)))
            pb.setVisible(self.pad_visible)
            pb.update()
            pb.raise_()

    def _toggle_sess_menu(self):
        vis = not self.sess_menu_box.isVisible()
        self.sess_menu_box.setVisible(vis)
        if vis:
            self.sess_menu_box.raise_()

    def _toggle_gamepad(self):
        self.pad_visible = not self.pad_visible
        self.btn_toggle_pad.setText(self.t["pad_on"] if self.pad_visible else self.t["pad_off"])
        self.stick_wasd.setVisible(self.pad_visible)
        self.stick_mouse.setVisible(self.pad_visible)
        for _, pb in self.pad_buttons:
            pb.setVisible(self.pad_visible)

    def _toggle_rotate(self):
        self.stream_view.rotate_portrait = not self.stream_view.rotate_portrait
        if self.frame_worker is not None:
            self.frame_worker.rotate_portrait = self.stream_view.rotate_portrait
        self.btn_toggle_rot.setText(self.t["rot_on"] if self.stream_view.rotate_portrait else self.t["rot_off"])
        self._layout_session_overlay()
        self.stream_view.update()

    def _on_wasd_stick(self, gx: float, gy: float):
        want = set()
        if gy < -0.30:
            want.add("w")
        elif gy > 0.30:
            want.add("s")
        if gx < -0.30:
            want.add("a")
        elif gx > 0.30:
            want.add("d")
        for k in self.wasd_active - want:
            self._send_key(k, k.upper(), "up")
        for k in want - self.wasd_active:
            self._send_key(k, k.upper(), "down")
        self.wasd_active = want

    def _on_wasd_release(self):
        for k in list(self.wasd_active):
            self._send_key(k, k.upper(), "up")
        self.wasd_active.clear()

    def _on_mouse_stick(self, gx: float, gy: float):
        self.mouse_vec = (gx, gy)
        if not self.mouse_timer.isActive():
            self.mouse_timer.start(45)

    def _on_mouse_release(self):
        self.mouse_vec = (0.0, 0.0)
        self.mouse_timer.stop()

    def _tick_mouse_stick(self):
        gx, gy = self.mouse_vec
        if abs(gx) < 0.08 and abs(gy) < 0.08:
            return
        dx = gx * 26.0
        dy = gy * 26.0
        self.stream_view.cursor_x = max(0.0, min(1.0, self.stream_view.cursor_x + dx / 1280.0))
        self.stream_view.cursor_y = max(0.0, min(1.0, self.stream_view.cursor_y + dy / 720.0))
        self.stream_view.update()
        if self._mouse_inflight:
            return
        self._mouse_inflight = True
        s_base = self._get_stream_base()
        def on_mv(data, err):
            self._mouse_inflight = False
            if not err and isinstance(data, dict) and "mx" in data and "my" in data:
                self.stream_view.cursor_x = float(data["mx"])
                self.stream_view.cursor_y = float(data["my"])
                self.stream_view.update()
        self._run_url(s_base + "/input", {"type": "mouse_move", "dx": dx, "dy": dy}, on_mv)

    def _send_key(self, key_id: str, label: str, state: str = "tap"):
        self.stream_view.set_status(f"Key: {label} ({state})")
        s_base = self._get_stream_base()
        self._run_url(s_base + "/input", {"type": "key", "key": key_id, "state": state}, lambda d, e: None)

    def _send_touch(self, nx: float, ny: float):
        self.stream_view.cursor_x = nx
        self.stream_view.cursor_y = ny
        self.stream_view.update()
        s_base = self._get_stream_base()
        self._run_url(s_base + "/input", {"type": "click", "x": nx, "y": ny}, lambda d, e: None)

    def _cycle_quality(self):
        order = ["Low", "Med", "High"]
        idx = (order.index(self.quality_mode) + 1) % len(order) if self.quality_mode in order else 1
        self.quality_mode = order[idx]
        self.btn_toggle_qual.setText(self.t["qual"].format(q=self.quality_mode))
        s_base = self._get_stream_base()
        self._run_url(s_base + "/mode", {"quality": self.quality_mode.lower()}, lambda d, e: None)

    def _toggle_sound(self):
        self.sound_enabled = not self.sound_enabled
        self.btn_toggle_snd.setText(self.t["snd_on"] if self.sound_enabled else self.t["snd_off"])
        if self.sound_enabled and self.active_game:
            self._start_audio(self._get_stream_base() + "/audio")
        else:
            self._stop_audio()

    def _start_audio(self, audio_url: str):
        self._stop_audio()
        if not self.sound_enabled or QAudioFormat is None or QAudioSink is None:
            return
        try:
            fmt = QAudioFormat()
            fmt.setSampleRate(22050)
            fmt.setChannelCount(1)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            sink = QAudioSink(fmt, self)
            io_dev = sink.start()
            self.audio_sink = sink
            self.audio_io = io_dev
            aw = AudioWorker(audio_url)
            aw.chunk_ready.connect(lambda data: self.audio_io.write(data) if self.audio_io else None)
            self.audio_worker = aw
            aw.start()
        except Exception:
            self._stop_audio()

    def _stop_audio(self):
        if self.audio_worker is not None:
            self.audio_worker.stop()
            self.audio_worker.wait(500)
            self.audio_worker = None
        if self.audio_sink is not None:
            try:
                self.audio_sink.stop()
            except Exception:
                pass
            self.audio_sink = None
            self.audio_io = None

    def launch_game(self, gid: str, title: str):
        self.active_game = title
        self.sess_title_lbl.setText(str(title))
        self.stream_view.clear_stream()
        self.stream_view.set_status(self.t["launching"].format(g=title))
        self.sess_menu_box.hide()
        self.stack.setCurrentIndex(2)
        self._layout_session_overlay()

        s_base = self._get_stream_base()
        user = self.cfg.get("user") or {}
        player_name = str(user.get("name") or user.get("number") or "Player")
        def on_launched(data, err):
            if not self.active_game:
                return
            if err:
                msg = err
                try:
                    ed = json.loads(err)
                    if ed.get("error") == "busy":
                        msg = self.t["busy_msg"].format(pl=ed.get("player", "?"), gm=ed.get("game", "?"))
                except Exception:
                    pass
                self.active_game = None
                self._toast(msg)
                self.refresh_ui()
                return
            self.stream_view.set_status(self.t["waiting_frame"])
            self._start_frame_loop(s_base + "/frame")
            self._start_audio(s_base + "/audio")
        self._run_url(s_base + "/launch", {"game_id": str(gid), "player": player_name}, on_launched)

    def _start_frame_loop(self, frame_url: str):
        self._stop_frame_loop()
        self._stop_audio()
        fw = FrameWorker(frame_url)
        fw.rotate_portrait = self.stream_view.rotate_portrait
        fw.frame_ready.connect(self.stream_view.set_frame)
        fw.frame_err.connect(lambda e: self.stream_view.set_status(f"Stream: {e}") if self.stream_view.pixmap is None else None)
        self.frame_worker = fw
        fw.start()

    def _stop_frame_loop(self):
        if self.frame_worker is not None:
            self.frame_worker.stop()
            self.frame_worker.wait(800)
            self.frame_worker = None

    def stop_game(self):
        self._on_wasd_release()
        self._on_mouse_release()
        was_active = bool(self.active_game)
        self.active_game = None
        self._stop_frame_loop()
        self.stream_view.clear_stream()
        if was_active:
            s_base = self._get_stream_base()
            self._run_url(s_base + "/stop", {}, lambda d, e: None)
        self.refresh_ui()

    def buy_tariff(self, pname: str, price: int):
        user = self.cfg.get("user")
        if not user:
            return
        if price > 0 and hasattr(self.api, "rem_money"):
            if self.api.rem_money(price) != "success":
                return
        def on_done(data, err):
            if err or not isinstance(data, dict):
                if price > 0 and hasattr(self.api, "send_money"):
                    self.api.send_money(price)
                self._toast(err or "Server error")
                return
            user["plan"] = data.get("plan") or pname
            self._save()
            self.refresh_ui()
            self._toast(self.t["plan_ok"].format(p=user["plan"]))
        self._run_api("/api/tariff/purchase", {
            "number": user.get("number"),
            "password": user.get("password"),
            "plan": pname,
        }, on_done)
