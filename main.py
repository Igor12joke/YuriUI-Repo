import re
import gc
import hashlib
import hmac
import json
import math
import os
# === YURI_ANIMATION_CONFIG_26_3 ===
ANIMATION_CONFIG = {
    "time_allTmp": 0.47,
    "valScaleApp": 90,
    "valScaleWallpaper": 128,
    "cubic_ratioParam": "cubic-bezier(0.00,0.75,1.00,1.00)",
    "cubic_allParam": "cubic-bezier(0.00,0.48,1.00,1.00)",
    "timeHidingIconAppTmp": 0.3,
    "delayHidingIconAppTmp": 0,
    "positionIconOpening": "top",
    "sizeIconOpening": "100%",
    "valTimeTransform": 0.75,
    "valDampingTransform": 0,
    "timeScale": 0.7,
    "valDampingScale": 0,
    "valEasing": 0,
    "timeShowingIconAppTmp": 0.31,
    "delayShowingIconAppTmp": 0.17,
    "sensitivityNavBarValue": 0.15,
    "maxDragNavValue": 150,
    "easingForUnlockAnimation": 0.25,
    "speedForUnlockAnimation": 0.6,
    "animationGroupForUnlockAnimation": 1,
    "animationForUnlockAnimation": 1
}
YURI_ANIM_TIME_ALL = ANIMATION_CONFIG['time_allTmp']
YURI_ANIM_SCALE_APP = ANIMATION_CONFIG['valScaleApp']
YURI_ANIM_SCALE_WALLPAPER = ANIMATION_CONFIG['valScaleWallpaper']
YURI_ANIM_TIME_SCALE = ANIMATION_CONFIG['timeScale']
YURI_ANIM_TIME_TRANSFORM = ANIMATION_CONFIG['valTimeTransform']
YURI_ANIM_UNLOCK_SPEED = ANIMATION_CONFIG['speedForUnlockAnimation']
YURI_ANIM_UNLOCK_EASING = ANIMATION_CONFIG['easingForUnlockAnimation']
# === END YURI_ANIMATION_CONFIG_26_3 ===

os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--renderer-process-limit=1 --disable-features=SpareRendererForSitePerProcess,BackForwardCache --js-flags=--max-old-space-size=64")
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import io
import secrets
import zipfile

YPKG_ENC_MAGIC = b"YPKGENC1"
YPKG_ENC_VERSION = 1
YPKG_ENC_ITERATIONS = 200000
YPKG_ENC_PASSWORD = "YPKG800AENCC"


def _ypkg_keystream_block(enc_key: bytes, nonce: bytes, counter: int) -> bytes:
    return hashlib.sha256(enc_key + nonce + struct.pack(">Q", counter)).digest()


def _ypkg_xor_stream(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    n = len(data)
    if n == 0:
        return b""
    out = bytearray(n)
    mv = memoryview(data)
    base_hash = hashlib.sha256(enc_key + nonce)
    pack_q = struct.Struct(">Q").pack
    from_b = int.from_bytes
    full_end = n - (n % 32)
    counter = 0
    for offset in range(0, full_end, 32):
        h = base_hash.copy()
        h.update(pack_q(counter))
        ks = h.digest()
        out[offset:offset + 32] = (from_b(mv[offset:offset + 32], "big") ^ from_b(ks, "big")).to_bytes(32, "big")
        counter += 1
    if full_end < n:
        rem = n - full_end
        h = base_hash.copy()
        h.update(pack_q(counter))
        ks = h.digest()[:rem]
        out[full_end:n] = (from_b(mv[full_end:n], "big") ^ from_b(ks, "big")).to_bytes(rem, "big")
    return bytes(out)


def ypkg_encrypt_bytes(zip_bytes: bytes, password: str = YPKG_ENC_PASSWORD) -> bytes:
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        YPKG_ENC_ITERATIONS,
        dklen=64,
    )
    enc_key, mac_key = derived[:32], derived[32:64]
    header = YPKG_ENC_MAGIC + bytes([YPKG_ENC_VERSION]) + struct.pack(">I", YPKG_ENC_ITERATIONS) + salt + nonce
    ciphertext = _ypkg_xor_stream(zip_bytes, enc_key, nonce)
    tag = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    return header + ciphertext + tag


def ypkg_decrypt_bytes(raw_bytes: bytes, password: str = YPKG_ENC_PASSWORD) -> bytes:
    if len(raw_bytes) < 77 or not raw_bytes.startswith(YPKG_ENC_MAGIC):
        raise ValueError("Invalid YPKGENC1 header")
    version = raw_bytes[8]
    if version != YPKG_ENC_VERSION:
        raise ValueError(f"Unsupported YPKGENC version: {version}")
    iters = struct.unpack(">I", raw_bytes[9:13])[0]
    salt = raw_bytes[13:29]
    nonce = raw_bytes[29:45]
    ciphertext = raw_bytes[45:-32]
    tag = raw_bytes[-32:]
    header = raw_bytes[:45]
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iters,
        dklen=64,
    )
    enc_key, mac_key = derived[:32], derived[32:64]
    expected = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("YPKG authentication failed (wrong password or corrupted file)")
    return _ypkg_xor_stream(ciphertext, enc_key, nonce)


def open_ypkg_zip(path_or_bytes, mode: str = "r") -> zipfile.ZipFile:
    if isinstance(path_or_bytes, (bytes, bytearray)):
        raw = bytes(path_or_bytes)
    else:
        raw = Path(path_or_bytes).read_bytes()
    if raw.startswith(YPKG_ENC_MAGIC):
        plain = ypkg_decrypt_bytes(raw, YPKG_ENC_PASSWORD)
        return zipfile.ZipFile(io.BytesIO(plain), mode)
    return zipfile.ZipFile(io.BytesIO(raw), mode)

from pathlib import Path

from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtCore import (
    QRectF,
    QEasingCurve,
    QEvent,
    QObject,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation, QVariantAnimation,
    QRect,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    pyqtProperty,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import QColor, QFont, QIcon, QKeyEvent, QMouseEvent, QPainter, QPainterPath, QLinearGradient, QRadialGradient, QPen, QBrush, QPixmap, QSurfaceFormat
try:
    from PyQt6.QtWebChannel import QWebChannel
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except ImportError:
    QWebChannel = None
    QWebEngineView = None
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QLineEdit,
    QListWidget, QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QAbstractButton, QPushButton,
    QScrollArea,
    QSlider,
    QStackedLayout,
    QStackedWidget,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# === OFFICIAL YURISTORE AND OTA REPOSITORY (SET IN CODE ONLY) ===
YURIUI_VERSION = "26.6.2"

HYPEROS_ANIM_CONFIG = {
    "time_allTmp": 0.47,
    "valScaleApp": 90,
    "valScaleWallpaper": 128,
    "cubic_ratioParam": (0.00, 0.75, 1.00, 1.00),
    "cubic_allParam": (0.00, 0.48, 1.00, 1.00),
    "timeHidingIconAppTmp": 0.3,
    "delayHidingIconAppTmp": 0,
    "positionIconOpening": "top",
    "sizeIconOpening": "100%",
    "valTimeTransform": 0.75,
    "valDampingTransform": 0,
    "timeScale": 0.7,
    "valDampingScale": 0,
    "valEasing": 0,
    "timeShowingIconAppTmp": 0.31,
    "delayShowingIconAppTmp": 0.17,
    "sensitivityNavBarValue": 0.15,
    "maxDragNavValue": 150,
}


def _make_bezier_curve(x1: float, y1: float, x2: float, y2: float) -> QEasingCurve:
    cx1 = max(0.0, min(1.0, float(x1)))
    cy1 = float(y1)
    cx2 = max(0.0, min(1.0, float(x2)))
    cy2 = float(y2)
    c = QEasingCurve(QEasingCurve.Type.BezierSpline)
    c.addCubicBezierSegment(QPointF(cx1, cy1), QPointF(cx2, cy2), QPointF(1.0, 1.0))
    return c


def _originos_close_curves(cfg: dict) -> tuple[QEasingCurve, QEasingCurve]:
    """OriginOS_web closing curves: separate transform and scale bezier splines."""
    ex = max(0.0, min(1.0, float(cfg.get("valEasing", 0.25))))
    d_tf = float(cfg.get("valDampingTransform", 0.0))
    d_sc = float(cfg.get("valDampingScale", 0.0))
    c_tf = _make_bezier_curve(0.25, 0.1, ex, 1.0 + d_tf)
    c_sc = _make_bezier_curve(0.25, 0.1, ex, 1.0 + d_sc)
    return c_tf, c_sc


def _parse_icon_size_factor(raw) -> float:
    if isinstance(raw, (int, float)):
        v = float(raw)
        return max(0.3, min(1.6, v / 100.0 if v > 3.0 else v))
    s = str(raw or "100%").strip()
    if s.endswith("%"):
        try:
            return max(0.3, min(1.6, float(s[:-1]) / 100.0))
        except Exception:
            return 1.0
    try:
        v = float(s)
        return max(0.3, min(1.6, v / 100.0 if v > 3.0 else v))
    except Exception:
        return 1.0

# --- DPI_CONFIG_DEFAULTS_START ---
DEFAULT_DPI_CONFIG = {
    "dpi_scale": 1.0,
    "fullscreen": False,
    "target_width": 1280,
    "target_height": 800,
    "sb_height": 40,
    "sb_pad_left": 18,
    "sb_pad_top": 8,
    "sb_pad_right": 18,
    "sb_pad_bottom": 4,
    "gesture_bar_h": 38,
    "clock_font_pt": 12,
    "bat_font_pt": 10,
    "hw_accel": True,
    "gl_backend": "auto",
}
# --- DPI_CONFIG_DEFAULTS_END ---


def get_dpi_config_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "dpi_config.json")


def load_dpi_config() -> dict:
    cfg = dict(DEFAULT_DPI_CONFIG)
    p = get_dpi_config_path()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except Exception:
            pass
    return cfg


def is_termux_env() -> bool:
    if os.environ.get("TERMUX_VERSION"):
        return True
    if "com.termux" in os.environ.get("PREFIX", ""):
        return True
    if os.path.exists("/data/data/com.termux"):
        return True
    return False


def configure_hardware_acceleration(dpi_cfg: dict):
    """Configure hardware GPU/OpenGL/WebEngine acceleration (including Termux / proot)."""
    hw = bool(dpi_cfg.get("hw_accel", True))
    if "--software-gl" in sys.argv[1:]:
        hw = False
    backend = str(dpi_cfg.get("gl_backend", "auto")).lower()
    in_termux = is_termux_env()

    if not hw or backend == "software":
        os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
            "--disable-gpu --renderer-process-limit=1 "
            "--disable-features=SpareRendererForSitePerProcess,BackForwardCache "
            "--js-flags=--max-old-space-size=64"
        )
        return

    # Auto-detect VirGL socket in Termux / proot
    virgl_sockets = (
        "/tmp/.virgl_test",
        "/data/data/com.termux/files/usr/tmp/.virgl_test",
    )
    has_virgl = any(os.path.exists(s) for s in virgl_sockets)
    if backend == "virpipe" or (backend == "auto" and in_termux and has_virgl):
        os.environ.setdefault("GALLIUM_DRIVER", "virpipe")
        os.environ.setdefault("MESA_GL_VERSION_OVERRIDE", "4.3")
        os.environ.setdefault("MESA_GLSL_VERSION_OVERRIDE", "430")
    elif backend == "gles":
        os.environ.setdefault("QT_OPENGL", "es2")
        os.environ.setdefault("QT_XCB_GL_INTEGRATION", "xcb_egl")

    os.environ.setdefault("QSG_RENDER_LOOP", "threaded")

    gpu_flags = (
        "--ignore-gpu-blocklist --enable-gpu-rasterization "
        "--enable-accelerated-2d-canvas "
        "--renderer-process-limit=1 "
        "--disable-features=SpareRendererForSitePerProcess,BackForwardCache "
        "--js-flags=--max-old-space-size=64"
    )
    if in_termux or backend in ("virpipe", "gles"):
        gpu_flags = "--no-sandbox --disable-gpu-sandbox " + gpu_flags
    if backend == "gles":
        gpu_flags = "--use-gl=angle --use-angle=gles " + gpu_flags

    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = gpu_flags

    try:
        fmt = QSurfaceFormat()
        fmt.setSwapBehavior(QSurfaceFormat.SwapBehavior.DoubleBuffer)
        fmt.setSwapInterval(1)
        if backend == "gles":
            fmt.setRenderableType(QSurfaceFormat.RenderableType.OpenGLES)
        QSurfaceFormat.setDefaultFormat(fmt)
    except Exception:
        pass
STORE_GITHUB_REPO = "Igor12joke/YuriUI-Repo"
OTA_GITHUB_REPO = "Igor12joke/YuriUI-Repo"

def _load_supported_langs():
    langs = [("en", "English (Built-in)")]
    packs_dir = Path(__file__).resolve().parent / "yuriui_data" / "lang_packs"
    if packs_dir.is_dir():
        for pf in sorted(packs_dir.glob("*.json")):
            try:
                meta = json.loads(pf.read_text(encoding="utf-8"))
                code = str(meta.get("code", pf.stem)).strip().lower()
                if code in ("en", "ru", "rus", "russian"):
                    continue
                label = str(meta.get("native_name") or meta.get("name") or code)
                langs.append((code, f"{label} (Pack)"))
            except Exception:
                continue
    return langs

SUPPORTED_LANGS = _load_supported_langs()

I18N = {
    "uk": {
        "tab_general": "Загальні",
        "tab_display": "Екран",
        "tab_apps": "Програми",
        "lang_label": "Мова системи",
        "clock_prefix": "Формат часу",
        "clock_24": "24Г",
        "clock_12": "12Г",
        "theme_prefix": "Тема",
        "theme_dark": "Темна",
        "theme_light": "Світла",
        "ota_current": "Поточна версія: {ver}",
        "ota_check": "Перевірити OTA",
        "ota_install": "Встановити оновлення",
        "ota_checking": "Перевірка оновлень...",
        "ota_avail": "Доступна нова версія {ver}: {log}",
        "ota_toast_avail": "Доступне оновлення YuriUI {ver}!",
        "ota_uptodate": "Встановлено актуальну версію ({ver})",
        "ota_downloading": "Завантаження та встановлення OTA...",
        "rerun_setup": "Запустити Сетапер (базовий пак)",
        "setup_welcome": "Ласкаво просимо в YuriUI",
        "setup_desc": "Сетапер встановить базовий пакет програм (Нотатки, Калькулятор, Браузер, Годинник, Файли) та налаштує систему.",
        "setup_theme": "Змінити тему ({theme})",
        "setup_finish": "Встановити базовий пак і почати",
        "setup_done_added": "Встановлено базових програм: {n}",
        "setup_done_exists": "Базовий пакет уже встановлено",
        "store_refresh": "Оновити",
        "store_official": "Офіційний каталог YuriStore",
        "store_loading": "Завантаження каталогу...",
        "store_count": "Доступно програм: {n}",
        "store_installed_dot": "Встановлено • ",
        "store_tap_details": "Натисни на назву для деталей",
        "store_open": "Відкрити",
        "store_update": "Оновити",
        "wp_pick": "Обрати шпалери...",
        "wp_reset": "Скинути шпалери",
        "wp_set_ok": "Шпалери оновлено!",
        "wp_rst_ok": "Стандартні шпалери відновлено",
        "store_install": "Встановити",
        "store_reinstall": "Перевстановити",
        "store_status_inst": "Статус: Встановлено",
        "store_status_not": "Статус: Не встановлено",
        "store_no_desc": "Опис відсутній",
        "store_pkg": "Пакет: {url}",
        "store_downloading": "Завантажую {name}...",
        "store_dl_err": "Помилка завантаження {name}: {err}",
        "store_no_code": "Помилка: немає коду в пакеті",
        "store_installed_toast": "Встановлено: {name}!",
        "store_err_toast": "Помилка: {err}",
        "wallet_balance": "Баланс: {bal} YP",
        "app_delete": "Видалити",
        "cc_wifi": "Wi-Fi",
        "cc_store": "Магазин",
        "cc_theme": "Тема",
        "cc_wifi_ok": "Wi-Fi: Підключено",
        "qt6_err": "Помилка Qt6: {err}",
        "set_title": "Налаштування",
        "set_back": "< Назад",
        "set_about": "Про систему",
        "set_langs": "Мови",
        "set_apps": "Програми",
        "set_display": "Дисплей",
        "set_cc": "Центр керування",
        "set_lock": "Екран блокування",
        "about_ver": "Версія OS: {ver}",
        "about_res": "Екран: {w} x {h}",
        "ota_btn_check": "Перевірити оновлення",
        "ota_btn_update": "Оновити",
        "lock_toggle": "Екран блокування: {val}",
        "lock_on": "Увімк.",
        "lock_off": "Вимк.",
        "lock_style": "Годинник блокування: {val}",
        "lock_center": "По центру",
        "lock_top": "Зверху",
        "nc_title": "Сповіщення",
        "nc_clear": "Очистити",
        "nc_empty": "Немає нових сповіщень",
        "lock_hint": "Свайп вгору для розблокування",
        "lock_notifs": "Сповіщень: {n}",
        "vol_label": "Гучність",
        "pin_title": "PIN-код блокування",
        "pin_ph": "Новий PIN (4-6 цифр)",
        "pin_set": "Встановити PIN",
        "pin_clear": "Прибрати PIN",
        "pin_saved": "PIN-код збережено!",
        "pin_removed": "PIN-код прибрано!",
        "pin_invalid": "Введіть 4-6 цифр",
        "pin_enter": "Введіть PIN-код",
        "pin_wrong": "Невірний PIN",
        "pin_cancel": "Назад",
        "cc_bt": "Bluetooth",
        "cc_bright": "Яскравість",
        "cc_vol": "Звук",
        "cc_dnd": "Тиша",
        "cc_lock": "Блок",
        "cc_wallet": "Гаманець",
        "cc_settings": "Налаштування",
        "pin_dlg_title": "Новий PIN (4-6 цифр)",
        "pin_ok": "Зберегти",
        "kbd_toggle": "Екранна клавіатура: {val}",
        "rec_title": "Нещодавні",
        "rec_clear": "Закрити всі",
        "rec_empty": "Немає запущених програм",
        "rec_open": "Відкрити",
        "rec_bg": "У фоні",
        "wal_id": "ID: {wid}",
        "wal_copy": "Копіювати",
        "wal_copied": "ID гаманця скопійовано!",
        "wal_topup": "Поповнити",
        "wal_send": "Переказ",
        "wal_promo": "Промокод",
        "wal_daily": "Бонус",
        "wal_hist": "Історія операцій",
        "wal_no_hist": "Операцій поки немає",
        "wal_enter_amt": "Сума (YP):",
        "wal_enter_to": "ID отримувача (напр. 123 456):",
        "wal_enter_note": "Коментар (необов'язково):",
        "wal_enter_promo": "Введіть промокод (YURIUI, VIP, BONUS):",
        "wal_bad_amt": "Введіть коректну суму > 0",
        "wal_no_funds": "Недостатньо коштів на балансі",
        "wal_sent_ok": "Переказано {amt} YP на {to}",
        "wal_topup_ok": "Поповнено на +{amt} YP",
        "wal_daily_ok": "Щоденний бонус: +25 YP!",
        "wal_daily_wait": "Бонус вже отримано сьогодні",
        "wal_promo_ok": "Промокод {code}: +{amt} YP!",
        "wal_promo_used": "Цей промокод вже використано",
        "wal_promo_bad": "Невірний промокод",
        "wal_ok": "Підтвердити",
        "wal_cancel": "Скасувати",
        "ac_title": "Античіт YuriOS",
        "ac_msg": "Виявлено чітерство ({reason})! Ваш баланс скинуто до 0 YP.",
        "ac_r_tx": "занадто висока транзакція",
        "ac_r_sig": "підміна балансу у файлі",
        "ac_r_rec": "фальшивий ігровий рекорд",
    },
    "en": {
        "tab_general": "General",
        "tab_display": "Display",
        "tab_apps": "Apps",
        "lang_label": "System Language",
        "clock_prefix": "Clock Type",
        "clock_24": "24H",
        "clock_12": "12H",
        "theme_prefix": "Theme",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "ota_current": "Current version: {ver}",
        "ota_check": "Check OTA",
        "ota_install": "Install Update",
        "ota_checking": "Checking for updates...",
        "ota_avail": "New version {ver} available: {log}",
        "ota_toast_avail": "YuriUI {ver} update available!",
        "ota_uptodate": "Up to date ({ver})",
        "ota_downloading": "Downloading and installing OTA...",
        "rerun_setup": "Run Setup Wizard (Base Pack)",
        "setup_welcome": "Welcome to YuriUI",
        "setup_desc": "Setup will install the base app pack (Notes, Calculator, Browser, Clock, Files) and configure the system.",
        "setup_theme": "Switch Theme ({theme})",
        "setup_finish": "Install Base Pack & Start",
        "setup_done_added": "Base apps installed: {n}",
        "setup_done_exists": "Base pack is already installed",
        "store_refresh": "Refresh",
        "store_official": "Official YuriStore Catalog",
        "store_loading": "Loading catalog...",
        "store_count": "Available apps: {n}",
        "store_installed_dot": "Installed • ",
        "store_tap_details": "Tap name for details",
        "store_open": "Open",
        "store_update": "Update",
        "wp_pick": "Choose Wallpaper...",
        "wp_reset": "Reset Wallpaper",
        "wp_set_ok": "Wallpaper updated!",
        "wp_rst_ok": "Default wallpaper restored",
        "store_install": "Install",
        "store_reinstall": "Reinstall",
        "store_status_inst": "Status: Installed",
        "store_status_not": "Status: Not installed",
        "store_no_desc": "No description",
        "store_pkg": "Package: {url}",
        "store_downloading": "Downloading {name}...",
        "store_dl_err": "Download error {name}: {err}",
        "store_no_code": "Error: no code in package",
        "store_installed_toast": "Installed: {name}!",
        "store_err_toast": "Error: {err}",
        "wallet_balance": "Your Balance: {bal} YP",
        "app_delete": "Delete",
        "cc_wifi": "Wi-Fi",
        "cc_store": "Store",
        "cc_theme": "Theme",
        "cc_wifi_ok": "Wi-Fi: Connected",
        "qt6_err": "Qt6 error: {err}",
        "set_title": "Settings",
        "set_back": "< Back",
        "set_about": "About",
        "set_langs": "Languages",
        "set_apps": "Apps",
        "set_home": "Home Screen",
        "set_display": "Display",
        "set_cc": "Control Center",
        "set_lock": "Lock Screen",
        "about_ver": "OS Version: {ver}",
        "about_res": "Display: {w} x {h}",
        "ota_btn_check": "Check for Updates",
        "ota_btn_update": "Update",
        "lock_toggle": "Lock Screen: {val}",
        "lock_on": "On",
        "lock_off": "Off",
        "lock_style": "Lock Clock: {val}",
        "lock_center": "Centered",
        "lock_top": "Top",
        "nc_title": "Notifications",
        "nc_clear": "Clear",
        "nc_empty": "No notifications",
        "lock_hint": "Swipe up to unlock",
        "lock_notifs": "Notifications: {n}",
        "vol_label": "Volume",
        "pin_title": "Lock Screen PIN",
        "pin_ph": "New PIN (4-6 digits)",
        "pin_set": "Set PIN",
        "pin_clear": "Remove PIN",
        "pin_saved": "PIN saved!",
        "pin_removed": "PIN removed!",
        "pin_invalid": "Enter 4-6 digits",
        "pin_enter": "Enter PIN",
        "pin_wrong": "Wrong PIN",
        "pin_cancel": "Back",
        "cc_bt": "Bluetooth",
        "cc_bright": "Brightness",
        "cc_vol": "Volume",
        "cc_dnd": "DND",
        "cc_lock": "Lock",
        "cc_wallet": "Wallet",
        "cc_settings": "Settings",
        "pin_dlg_title": "New PIN (4-6 digits)",
        "pin_ok": "Save",
        "kbd_toggle": "On-Screen Keyboard: {val}",
        "rec_title": "Recents",
        "rec_clear": "Clear All",
        "rec_empty": "No running apps",
        "rec_open": "Open",
        "rec_bg": "Active",
        "wal_id": "ID: {wid}",
        "wal_copy": "Copy",
        "wal_copied": "Wallet ID copied!",
        "wal_topup": "Top Up",
        "wal_send": "Transfer",
        "wal_promo": "Promo",
        "wal_daily": "Bonus",
        "wal_hist": "Transaction History",
        "wal_no_hist": "No transactions yet",
        "wal_enter_amt": "Amount (YP):",
        "wal_enter_to": "Recipient ID (e.g. 123 456):",
        "wal_enter_note": "Note (optional):",
        "wal_enter_promo": "Enter promo code (YURIUI, VIP, BONUS):",
        "wal_bad_amt": "Enter a valid amount > 0",
        "wal_no_funds": "Insufficient balance",
        "wal_sent_ok": "Sent {amt} YP to {to}",
        "wal_topup_ok": "Topped up +{amt} YP",
        "wal_daily_ok": "Daily bonus: +25 YP!",
        "wal_daily_wait": "Daily bonus already claimed today",
        "wal_promo_ok": "Promo {code}: +{amt} YP!",
        "wal_promo_used": "Promo code already used",
        "wal_promo_bad": "Invalid promo code",
        "wal_ok": "Confirm",
        "wal_cancel": "Cancel",
        "ac_title": "YuriOS Anti-Cheat",
        "ac_msg": "Cheating detected ({reason})! Your balance has been reset to 0 YP.",
        "ac_r_tx": "suspiciously high transaction",
        "ac_r_sig": "tampered balance signature",
        "ac_r_rec": "fake game high score",
    },
}



DOCK_APP_SVGS = {
    "settings": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" fill="none">
  <rect x="0" y="0" width="128" height="128" rx="28" fill="#1b2234"/>
  <circle cx="64" cy="64" r="20" stroke="#e2e8f0" stroke-width="10"/>
  <path d="M64 22 V34 M64 94 V106 M22 64 H34 M94 64 H106 M34 34 L43 43 M85 85 L94 94 M94 34 L85 43 M43 85 L34 94" stroke="#6c8cff" stroke-width="10" stroke-linecap="round"/>
</svg>""",
    "wallet": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" fill="none">
  <rect x="0" y="0" width="128" height="128" rx="28" fill="#16292d"/>
  <rect x="22" y="34" width="84" height="60" rx="14" stroke="#38e2c7" stroke-width="9"/>
  <line x1="22" y1="52" x2="106" y2="52" stroke="#38e2c7" stroke-width="9"/>
  <rect x="68" y="66" width="26" height="14" rx="7" fill="#f8fafc"/>
</svg>""",
    "store": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" fill="none">
  <rect x="0" y="0" width="128" height="128" rx="28" fill="#231c38"/>
  <path d="M28 48 H100 L94 100 H34 Z" stroke="#a78bfa" stroke-width="9" stroke-linejoin="round"/>
  <path d="M46 48 V38 A18 18 0 0 1 82 38 V48" stroke="#38e2c7" stroke-width="9" stroke-linecap="round"/>
  <path d="M52 68 L64 82 L76 68" stroke="#f8fafc" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
}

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

def _load_base_system_apps():
    from pathlib import Path
    sys_dir = Path(__file__).resolve().parent / "system_apps"
    if not sys_dir.is_dir():
        return []
    order_file = sys_dir / "_order.json"
    keys = []
    if order_file.is_file():
        try:
            keys = json.loads(order_file.read_text(encoding="utf-8"))
        except Exception:
            keys = []
    found_dirs = {p.name: p for p in sorted(sys_dir.iterdir()) if p.is_dir() and not p.name.startswith("_")}
    ordered = [k for k in keys if k in found_dirs] + [k for k in found_dirs if k not in keys]
    apps = []
    for k in ordered:
        app_d = found_dirs[k]
        runme = app_d / "runme.script"
        if not runme.is_file():
            continue
        code = runme.read_text(encoding="utf-8", errors="replace")
        name_f = app_d / "name.txt"
        name = name_f.read_text(encoding="utf-8", errors="replace").strip() if name_f.is_file() else k
        meta = {}
        meta_f = app_d / "_meta.json"
        if meta_f.is_file():
            try:
                meta = json.loads(meta_f.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        entry = {
            "key": k,
            "name": name,
            "titles": meta.get("titles", {"uk": name, "en": name}),
            "pkg_dir": str(app_d),
            "assets_dir": str(app_d / "Assests"),
            "libs_dir": str(app_d / "Libs"),
            "bins_dir": str(app_d / "Bins"),
        }
        if meta.get("icon"):
            entry["icon"] = meta["icon"]
        elif (app_d / "Assests" / "icon.svg").is_file():
            entry["icon"] = (app_d / "Assests" / "icon.svg").read_text(encoding="utf-8", errors="replace")
        elif (app_d / "Assests" / "icon.png").is_file():
            entry["icon_path"] = str(app_d / "Assests" / "icon.png")
        if meta.get("html_mode"):
            entry["html"] = code
        else:
            entry["code"] = code
        for extra_k, extra_v in meta.items():
            if extra_k not in ("titles", "icon", "html_mode") and extra_k not in entry:
                entry[extra_k] = extra_v
        apps.append(entry)
    return apps


BASE_SYSTEM_APPS = _load_base_system_apps()

STORE_APP_I18N = {
    "YP Catcher": {
        "titles": {"uk": "YP Catcher", "en": "YP Catcher"},
        "descs": {"uk": "Лови монети YP в аркадній міні-грі", "en": "Catch YP coins in an arcade mini-game"},
    },
    "BytesFree": {
        "titles": {"uk": "BytesFree", "en": "BytesFree"},
        "descs": {"uk": "Утиліта для швидкого перегляду пам'яті", "en": "Quick storage and memory utility"},
    },
    "Telegram": {
        "titles": {"uk": "Telegram", "en": "Telegram"},
        "descs": {"uk": "Нативний клієнт Telegram з чатами та медіа", "en": "Native Telegram client with chats and media"},
    },
    "Музыка": {
        "titles": {"uk": "Музика", "en": "Music"},
        "descs": {"uk": "Аудіоплеєр з фоновим відтворенням", "en": "Audio player with background playback"},
    },
    "Погода": {
        "titles": {"uk": "Погода", "en": "Weather"},
        "descs": {"uk": "Поточна погода та прогноз за містом", "en": "Current weather and city forecast"},
    },
    "Терминал": {
        "titles": {"uk": "Термінал", "en": "Terminal"},
        "descs": {"uk": "Вбудована консоль Linux/Shell", "en": "Built-in Linux/Shell console"},
    },
    "Рисовалка": {
        "titles": {"uk": "Малювалка", "en": "Paint"},
        "descs": {"uk": "Графічний редактор з пензлями та кольорами", "en": "Drawing app with brushes and colors"},
    },
    "Монитор": {
        "titles": {"uk": "Монітор", "en": "Monitor"},
        "descs": {"uk": "Системний монітор CPU, RAM та диска", "en": "System monitor for CPU, RAM and disk"},
    },
    "2048 YP": {
        "titles": {"uk": "2048 YP", "en": "2048 YP"},
        "descs": {"uk": "Головоломка 2048 з нагородами у YP", "en": "2048 puzzle game with YP rewards"},
    },
    "Камера": {
        "titles": {"uk": "Камера", "en": "Camera"},
        "descs": {"uk": "Фотозйомка зі збереженням у YFS/Pictures", "en": "Photo camera saving to YFS/Pictures"},
    },
    "Галерея": {
        "titles": {"uk": "Галерея", "en": "Gallery"},
        "descs": {"uk": "Перегляд, гортання та видалення фото з YFS/Pictures", "en": "Browse, swipe and delete photos from YFS/Pictures"},
    },
    "Алгебра": {
        "titles": {"uk": "Алгебра", "en": "Algebra"},
        "descs": {"uk": "Розв'язувач рівнянь, систем 2x2 та наукових виразів", "en": "Equation, 2x2 system and scientific expression solver"},
    },
    "Геометрия": {
        "titles": {"uk": "Геометрія", "en": "Geometry"},
        "descs": {"uk": "Калькулятор 2D/3D фігур з візуальними кресленнями", "en": "2D/3D shape calculator with visual diagrams"},
    },
    "Физика": {
        "titles": {"uk": "Фізика", "en": "Physics"},
        "descs": {"uk": "Кінематика, закон Ома, енергія та довідник констант", "en": "Kinematics, Ohm law, energy and constants reference"},
    },
    "Фин. грамотность": {
        "titles": {"uk": "Фін. грамотність", "en": "Finance"},
        "descs": {"uk": "Складний відсоток, бюджет 50/30/20 та кредитний калькулятор", "en": "Compound interest, 50/30/20 budget and loan calculator"},
    },
    "PDF Ридер": {
        "titles": {"uk": "PDF Рідер", "en": "PDF Reader"},
        "descs": {"uk": "Читання та масштабування PDF з YFS/Documents та Downloads", "en": "Read and zoom PDF files from YFS/Documents & Downloads"},
    },
    "QEMU": {
        "titles": {"uk": "QEMU", "en": "QEMU"},
        "descs": {"uk": "Headless QEMU ВМ (x86_64 / ARM64) з VNC, тачпадом та клавіатурою", "en": "Headless QEMU VM (x86_64 / ARM64) with VNC, touchpad & VKB"},
    },
    "Yandere 3D": {
        "titles": {"uk": "Yandere 3D", "en": "Yandere 3D"},
        "descs": {"uk": "2-поверхова школа в 3D, кабінети, ліхтарик і +15 YP", "en": "2-story 3D school exploration with +15 YP reward"},
    },
    "Диктофон": {
        "titles": {"uk": "Диктофон", "en": "Recorder"},
        "descs": {"uk": "Запис голосу з мікрофона та прослуховування записів", "en": "Voice recorder and playback"},
    },
    "Календарь": {
        "titles": {"uk": "Календар", "en": "Calendar"},
        "descs": {"uk": "Календар з подіями та нагадуваннями", "en": "Calendar with events and reminders"},
    },
    "Конвертер": {
        "titles": {"uk": "Конвертер", "en": "Converter"},
        "descs": {"uk": "Конвертер довжини, ваги, температури, даних та швидкості", "en": "Unit converter for length, weight, temp, data and speed"},
    },
    "Задачи": {
        "titles": {"uk": "Завдання", "en": "Tasks"},
        "descs": {"uk": "Список справ з прогресом та бонусом +2 YP за завдання", "en": "To-do list with progress and +2 YP per task"},
    },
    "Змейка YP": {
        "titles": {"uk": "Змійка YP", "en": "Snake YP"},
        "descs": {"uk": "Класична змійка з рекордами та бонусом +5 YP", "en": "Classic snake with high scores and +5 YP bonus"},
    },
    "Пароли": {
        "titles": {"uk": "Паролі", "en": "Passwords"},
        "descs": {"uk": "Генератор надійних паролів з налаштуванням довжини", "en": "Strong password generator with length settings"},
    },
}

STORE_ALIAS_TO_KEY = {}
for _k, _v in STORE_APP_I18N.items():
    STORE_ALIAS_TO_KEY[_k.lower()] = _k
    for _t in _v["titles"].values():
        STORE_ALIAS_TO_KEY[_t.lower()] = _k

BASE_APP_BY_KEY = {a['key']: a for a in BASE_SYSTEM_APPS}
BASE_APP_NAMES = {a['name'] for a in BASE_SYSTEM_APPS} | {'Секундомер'}

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "yuriui_data"
ICONS_DIR = DATA_DIR / "icons"
SKINS_DIR = DATA_DIR / "skins"
STATE_FILE = DATA_DIR / "state.json"



def get_system_specs(base_dir: Path) -> dict:
    py_ver = platform.python_version()
    kern = platform.release()
    if len(kern) > 22:
        kern = kern[:20] + ".."
    ram_str = "N/A"
    try:
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        ram_str = f"{kb / (1024 * 1024):.1f} GB"
                        break
        elif sys.platform.startswith("win"):
            import ctypes
            class MEMSTAT(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            ms = MEMSTAT()
            ms.dwLength = ctypes.sizeof(MEMSTAT)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                ram_str = f"{ms.ullTotalPhys / (1024 ** 3):.1f} GB"
    except Exception:
        pass
    disk_str = "N/A"
    try:
        du = shutil.disk_usage(str(base_dir))
        used_g = du.used / (1024 ** 3)
        tot_g = du.total / (1024 ** 3)
        disk_str = f"{used_g:.0f} / {tot_g:.0f} GB"
    except Exception:
        pass
    return {
        "python": py_ver,
        "yuriui": YURIUI_VERSION,
        "kernel": kern,
        "ram": ram_str,
        "disk": disk_str,
    }

_YP_SECRET = b"YuriOS_v3_SecureBalance_Key_2026_!#"
MAX_VALID_TX_DELTA = 1000
RECORD_LIMITS = {
    "snake_best.json": 3000,
    "yp_catcher.json": 5000,
    "game2048.json": 200000,
}

def _sign_balance(bal: int, wid: str) -> str:
    msg = f"{int(bal)}:{wid}".encode("utf-8")
    return hmac.new(_YP_SECRET, msg, hashlib.sha256).hexdigest()

def _scan_fake_records() -> bool:
    cheated = False
    for fname, limit in RECORD_LIMITS.items():
        fp = DATA_DIR / fname
        if fp.exists():
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                best = int(data.get("best", 0)) if isinstance(data, dict) else 0
                if best < 0 or best > limit:
                    data["best"] = 0
                    fp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                    cheated = True
            except Exception:
                pass
    return cheated

def load_state() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_FILE.exists():
        try:
            st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(st.get("apps"), list):
                bal = int(st.get("balance", 0))
                wid = str(st.get("wallet_id", "000 000"))
                sig = str(st.get("balance_sig", ""))
                expected = _sign_balance(bal, wid)
                cheat_reason = ""
                if sig:
                    if not hmac.compare_digest(sig, expected) or bal < 0:
                        cheat_reason = "ac_r_sig"
                else:
                    if bal < 0 or bal > 10000:
                        cheat_reason = "ac_r_tx"
                if not cheat_reason:
                    for tx in st.get("wallet_history", []):
                        if int(tx.get("delta", 0)) > MAX_VALID_TX_DELTA:
                            cheat_reason = "ac_r_tx"
                            break
                if _scan_fake_records():
                    cheat_reason = cheat_reason or "ac_r_rec"
                if cheat_reason:
                    st["balance"] = 0
                    st["anticheat_reason"] = cheat_reason
                    st["wallet_history"] = [{
                        "time": time.strftime("%d.%m %H:%M"),
                        "delta": 0,
                        "title": "Anti-Cheat: Balance Reset (0 YP)",
                    }]
                    save_state(st)
                elif not sig:
                    save_state(st)
                return st
        except Exception:
            pass
    st = {
        "balance": 576,
        "wallet_skin": 0,
        "wallet_id": f"{random.randint(100, 999)} {random.randint(100, 999)}",
        "wallet_history": [],
        "used_promos": [],
        "daily_bonus_date": "",
        "dark_theme": False,
        "clock_24h": True,
        "setup_done": False,
        "lang": "en",
        "volume": 70,
        "lock_pin": "",
        "brightness": 100,
        "wifi_on": True,
        "bt_on": False,
        "dnd_on": False,
        "osk_enabled": True,
        "apps": [],
    }
    save_state(st)
    return st


def save_state(state: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    bal = max(0, int(state.get("balance", 0)))
    state["balance"] = bal
    state["balance_sig"] = _sign_balance(bal, str(state.get("wallet_id", "000 000")))
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")



def _merge_lang_packs_into_i18n():
    packs_dir = Path(__file__).resolve().parent / "yuriui_data" / "lang_packs"
    if not packs_dir.is_dir() or "en" not in I18N:
        return
    base = dict(I18N["en"])
    for pf in sorted(packs_dir.glob("*.json")):
        try:
            meta = json.loads(pf.read_text(encoding="utf-8"))
            code = str(meta.get("code", pf.stem)).strip().lower()
            if code in ("en", "ru", "rus", "russian"):
                continue
            if code not in I18N:
                I18N[code] = dict(base)
            else:
                for bk, bv in base.items():
                    I18N[code].setdefault(bk, bv)
            strs = meta.get("strings", {})
            if isinstance(strs, dict):
                legacy_map = {
                    "settings.about": "set_about",
                    "settings.language": "set_langs",
                    "settings.display": "set_display",
                    "settings.updates": "ota_btn_check",
                    "cc.title": "cc_title",
                    "app.store": "cc_store",
                    "common.delete": "app_delete",
                    "settings.lang_builtin": "lang_label",
                }
                for sk, sv in strs.items():
                    if not isinstance(sv, str):
                        continue
                    if sk in base:
                        I18N[code][sk] = sv
                    if sk in legacy_map and legacy_map[sk] in base:
                        I18N[code][legacy_map[sk]] = sv
        except Exception:
            continue

_merge_lang_packs_into_i18n()

class YuriNativeAPI:
    def __init__(self, window: "YuriUIWindow"):
        self.window = window

    def get_lang(self) -> str:
        return str(self.window.state.get("lang", "en"))

    def get_ui_mode(self) -> str:
        return str(getattr(self.window, "ui_mode", "mobile"))

    def is_gamepad_connected(self) -> bool:
        return bool(hasattr(self.window, "gamepad") and self.window.gamepad.is_connected())

    def get_data_dir(self) -> Path:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return DATA_DIR

    def get_yfs_dir(self) -> Path:
        yfs = DATA_DIR / "YFS"
        yfs.mkdir(parents=True, exist_ok=True)
        for sub in ("Documents", "Downloads", "Music", "Pictures", "System"):
            (yfs / sub).mkdir(exist_ok=True)
        return yfs

    def get_balance(self) -> int:
        return int(self.window.state.get("balance", 0))

    def add_yp(self, amount: int, reason: str = "App Reward") -> str:
        amount = int(amount)
        if 0 < amount <= 100:
            self.window.record_wallet_tx(amount, reason or "App Reward")
            self.window.show_toast("Wallet", f"+{amount} YP ({reason})")
            return "success"
        return "error"

    def toast(self, title: str, msg: str):
        self.window.show_toast(title, msg)

    def send_money(self, amount: int) -> str:
        amount = int(amount)
        if 0 < amount <= 100:
            self.window.record_wallet_tx(amount, "App Transfer In")
            self.window.show_toast("Wallet", f"Successfully Received {amount} YP!")
            return "success"
        return "error"

    def rem_money(self, amount: int) -> str:
        amount = int(amount)
        if self.window.state["balance"] >= amount:
            self.window.record_wallet_tx(-amount, "App Payment")
            self.window.show_toast("Wallet", f"Successfully Payed {amount} YP!")
            return "success"
        self.window.show_toast("Wallet", "Insufficient Funds. Nothing Was Changed.")
        return "notenough"

    def install_ypkg(self, path: str) -> str:
        try:
            p = Path(str(path)).expanduser().resolve()
            if not p.is_file() or p.suffix.lower() != ".ypkg":
                self.window.show_toast("Package Installer", "Invalid .ypkg package")
                return "error"
            self.window.show_ypkg_installer_dialog(str(p), fallback_name=p.stem)
            return "opened"
        except Exception as exc:
            self.window.show_toast("Package Installer", f"Error: {exc}")
            return "error"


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
            if 0 < amount <= 100:
                self.window.record_wallet_tx(amount, "WebApp Reward")
                self.window.show_toast("Wallet", f"Successfully Received {amount} YP!")
                return "success"
        elif msg.startswith("rem.money(") and msg.endswith(")"):
            try:
                amount = int(float(msg[10:-1]))
            except ValueError:
                return "error"
            if self.window.state["balance"] >= amount:
                self.window.record_wallet_tx(-amount, "WebApp Payment")
                self.window.show_toast("Wallet", f"Successfully Payed {amount} YP!")
                return "success"
            else:
                self.window.show_toast("Wallet", "Insufficient Funds. Nothing Was Changed.")
                return "notenough"
        elif msg.startswith("install.ypkg(") and msg.endswith(")"):
            pkg_path = msg[13:-1].strip().strip('"').strip("'")
            if pkg_path and Path(pkg_path).is_file():
                self.window.show_ypkg_installer_dialog(pkg_path, fallback_name=Path(pkg_path).stem)
                return "opened"
            return "error"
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

    def _fetch_json(self, url: str, raw_github_api: bool = False):
        headers = {"User-Agent": "YuriUI-Store/3.2", "Cache-Control": "no-cache"}
        if raw_github_api:
            headers["Accept"] = "application/vnd.github.raw+json"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def run(self):
        if not self.repo or self.repo == "OWNER/REPO" or "/" not in self.repo:
            self.finished_catalog.emit([], "Repository is not linked yet (set STORE_GITHUB_REPO in main.py)")
            return
        items = []
        # 1. Bypass raw.githubusercontent.com 5-min CDN cache via GitHub Contents API
        for branch in ("master", "main"):
            try:
                data = self._fetch_json(
                    f"https://api.github.com/repos/{self.repo}/contents/store.json?ref={branch}",
                    raw_github_api=True,
                )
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
        # 2. Fallback to raw.githubusercontent.com
        for branch in ("master", "main"):
            try:
                data = self._fetch_json(f"https://raw.githubusercontent.com/{self.repo}/{branch}/store.json?t={int(time.time())}")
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

        for sub in ("store_apps", ""):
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
            self.finished_catalog.emit([], "No .ypkg packages or store.json found in repository")


class GitHubDownloadWorker(QThread):
    finished_download = pyqtSignal(str, str, str)

    def __init__(self, url: str, app_name: str):
        super().__init__()
        self.url = url
        self.app_name = app_name

    def run(self):
        try:
            data = None
            prefix = f"https://raw.githubusercontent.com/{STORE_GITHUB_REPO}/"
            if self.url.startswith(prefix):
                rest = self.url[len(prefix):].split("?")[0]
                if "/" in rest:
                    branch, rel_path = rest.split("/", 1)
                    api_url = f"https://api.github.com/repos/{STORE_GITHUB_REPO}/contents/{rel_path}?ref={branch}"
                    try:
                        req = urllib.request.Request(
                            api_url,
                            headers={
                                "User-Agent": "YuriUI-Store/3.2",
                                "Accept": "application/vnd.github.raw+json",
                                "Cache-Control": "no-cache",
                            },
                        )
                        with urllib.request.urlopen(req, timeout=20) as resp:
                            data = resp.read()
                    except Exception:
                        data = None
            if not data:
                req = urllib.request.Request(self.url, headers={"User-Agent": "YuriUI-Store/3.2", "Cache-Control": "no-cache"})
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
            self.finished_check.emit({}, "OTA repository is not configured (set OTA_GITHUB_REPO in main.py)")
            return
        # 1. Try GitHub Contents API first (bypasses 5-minute raw.githubusercontent.com CDN cache!)
        for branch in ("master", "main"):
            api_url = f"https://api.github.com/repos/{self.repo}/contents/ota.json?ref={branch}"
            try:
                req = urllib.request.Request(
                    api_url,
                    headers={
                        "User-Agent": "YuriUI-OTA/3.2",
                        "Accept": "application/vnd.github.raw+json",
                        "Cache-Control": "no-cache",
                    },
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and data.get("version") and data.get("download_url"):
                    self.finished_check.emit(data, "")
                    return
            except Exception:
                pass
        # 2. Fallback to raw.githubusercontent.com
        for branch in ("master", "main"):
            url = f"https://raw.githubusercontent.com/{self.repo}/{branch}/ota.json?t={int(time.time())}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "YuriUI-OTA/3.2", "Cache-Control": "no-cache", "Pragma": "no-cache"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and data.get("version") and data.get("download_url"):
                    self.finished_check.emit(data, "")
                    return
            except Exception:
                pass
        self.finished_check.emit({}, "ota.json not found in repository")


class OtaInstallWorker(QThread):
    finished_install = pyqtSignal(bool, str)

    def __init__(self, download_url: str, target_dir: Path):
        super().__init__()
        self.download_url = download_url
        self.target_dir = target_dir

    def _download_with_curl(self, url: str, dest: Path) -> bool:
        curl_bin = shutil.which("curl")
        if curl_bin:
            res = subprocess.run(
                [curl_bin, "-fsSL", "--connect-timeout", "12", "--max-time", "60", "-H", "Cache-Control: no-cache", url, "-o", str(dest)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and dest.exists() and dest.stat().st_size > 0:
                return True
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "YuriUI-OTA/4.2", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=45) as resp:
                dest.write_bytes(resp.read())
            return dest.exists() and dest.stat().st_size > 0
        except Exception:
            return False

    def _safe_sync_tree(self, src_root: Path):
        preserve_top = {"yuriui_data", "dpi_config.json", ".git", "main.py.bak", "__pycache__"}
        for item in src_root.iterdir():
            if item.name in preserve_top:
                continue
            dst = self.target_dir / item.name
            if item.is_dir():
                for sub_root, dirs, files in os.walk(item):
                    rel = Path(sub_root).relative_to(item)
                    if rel.parts and rel.parts[0] in preserve_top:
                        continue
                    (dst / rel).mkdir(parents=True, exist_ok=True)
                    for fn in files:
                        shutil.copy2(Path(sub_root) / fn, dst / rel / fn)
            else:
                shutil.copy2(item, dst)

    def run(self):
        try:
            main_file = self.target_dir / "main.py"
            if main_file.exists():
                (self.target_dir / "main.py.bak").write_bytes(main_file.read_bytes())

            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                zip_file = tmp_path / "ota_repo.zip"
                synced = False

                if OTA_GITHUB_REPO in self.download_url and not self.download_url.lower().endswith(".zip"):
                    for branch in ("master", "main"):
                        arch_url = f"https://codeload.github.com/{OTA_GITHUB_REPO}/zip/refs/heads/{branch}?t={int(time.time())}"
                        if self._download_with_curl(arch_url, zip_file):
                            extract_dir = tmp_path / "extracted"
                            with zipfile.ZipFile(zip_file, "r") as zf:
                                zf.extractall(extract_dir)
                            subdirs = [d for d in extract_dir.iterdir() if d.is_dir()]
                            src_root = subdirs[0] if len(subdirs) == 1 else extract_dir
                            if (src_root / "main.py").exists():
                                self._safe_sync_tree(src_root)
                                synced = True
                                break

                if not synced:
                    dl_u = self.download_url + ("&" if "?" in self.download_url else "?") + f"t={int(time.time())}"
                    if self.download_url.lower().endswith(".zip"):
                        if not self._download_with_curl(dl_u, zip_file):
                            raise RuntimeError("curl download failed")
                        extract_dir = tmp_path / "extracted_zip"
                        with zipfile.ZipFile(zip_file, "r") as zf:
                            zf.extractall(extract_dir)
                        self._safe_sync_tree(extract_dir)
                    else:
                        dl_main = tmp_path / "main.py"
                        if not self._download_with_curl(dl_u, dl_main):
                            raise RuntimeError("curl download failed")
                        shutil.copy2(dl_main, main_file)

            self.finished_install.emit(True, "Update installed via curl! Restarting...")
        except Exception as exc:
            self.finished_install.emit(False, f"Ошибка OTA: {exc}")


class WallpaperCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dark = False
        self._star_angle = 0.0
        self._custom_wp_path = ""
        self._custom_wp_pm = None

    def get_star_angle(self) -> float:
        return self._star_angle

    def set_star_angle(self, val: float):
        self._star_angle = float(val)
        self._blur_cache = None
        self.update()

    starAngle = pyqtProperty(float, get_star_angle, set_star_angle)

    def set_custom_wallpaper(self, path: str):
        self._custom_wp_path = str(path or "").strip()
        self._custom_wp_pm = None
        if self._custom_wp_path and os.path.exists(self._custom_wp_path):
            pm = QPixmap(self._custom_wp_path)
            if not pm.isNull():
                tw = max(420, self.width())
                th = max(740, self.height())
                if pm.width() > tw * 1.3 or pm.height() > th * 1.3:
                    pm = pm.scaled(tw, th, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                self._custom_wp_pm = pm
        self._blur_cache = None
        self.update()

    def set_dark(self, dark: bool):
        self.dark = dark
        self._blur_cache = None
        self.update()

    def get_blurred_wallpaper(self) -> QPixmap:
        w, h = max(1, self.width()), max(1, self.height())
        if getattr(self, "_blur_cache", None) is not None and self._blur_cache.size() == QSize(w, h):
            return self._blur_cache
        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        self._paint_bg(p, w, h)
        p.end()
        s1 = pm.scaled(max(1, w // 3), max(1, h // 3), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s2 = s1.scaled(max(1, w // 10), max(1, h // 10), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s3 = s2.scaled(max(1, w // 4), max(1, h // 4), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._blur_cache = s3.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return self._blur_cache

    def paintEvent(self, event):
        p = QPainter(self)
        self._paint_bg(p, self.width(), self.height())

    def _paint_bg(self, p: QPainter, w: int, h: int):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if getattr(self, "_custom_wp_pm", None) is not None and not self._custom_wp_pm.isNull():
            scaled = self._custom_wp_pm.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            sx = max(0, (scaled.width() - w) // 2)
            sy = max(0, (scaled.height() - h) // 2)
            p.drawPixmap(0, 0, scaled, sx, sy, w, h)
            return

        if getattr(self.parent(), "pc_mode", False):
            bg = QLinearGradient(0, 0, w, h)
            bg.setColorAt(0.0, QColor(4, 12, 32))
            bg.setColorAt(0.5, QColor(9, 28, 72))
            bg.setColorAt(1.0, QColor(5, 16, 42))
            p.fillRect(0, 0, w, h, bg)
            cx, cy = w * 0.52, h * 0.46
            for idx, (rx, ry, ang, col) in enumerate((
                (w * 0.24, h * 0.34, -22, QColor(37, 99, 235, 120)),
                (w * 0.20, h * 0.30, 18, QColor(56, 189, 248, 105)),
                (w * 0.16, h * 0.24, 52, QColor(99, 102, 241, 115)),
                (w * 0.14, h * 0.20, -55, QColor(14, 165, 233, 130)),
            )):
                p.save()
                p.translate(cx, cy)
                p.rotate(ang)
                grad = QRadialGradient(0, 0, max(rx, ry))
                grad.setColorAt(0.0, col)
                grad.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
                p.setBrush(grad)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(0, 0), rx, ry)
                p.restore()
            return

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
        p.save()
        p.translate(cx, cy)
        p.rotate(self._star_angle)
        p.translate(-cx, -cy)
        p.setBrush(star_color)
        p.setPen(QPen(QColor(255, 255, 255, 50), 1.5))
        p.drawPath(path)
        p.restore()




class LauncherPager(QWidget):
    """Horizontal launcher with 4x5 pages and smooth left/right swipe."""

    def __init__(self, on_page_changed=None, parent=None):
        super().__init__(parent)
        self.on_page_changed = on_page_changed
        self.pages = []
        self.current_page = 0
        self._pressed = False
        self._dragging = False
        self._press_gpos = QPoint(0, 0)
        self._last_gpos = QPoint(0, 0)
        self._last_t = 0.0
        self._vel_x = 0.0
        self._start_track_x = 0
        self._wheel_lock_until = 0.0
        self.track_anim = None

        self.setStyleSheet("background: transparent;")
        self.pages_track = QWidget(self)
        self.pages_track.setStyleSheet("background: transparent;")
        self.track_lay = QHBoxLayout(self.pages_track)
        self.track_lay.setContentsMargins(0, 0, 0, 0)
        self.track_lay.setSpacing(0)
        self.installEventFilter(self)

    def set_pages(self, page_widgets):
        if self.track_anim is not None:
            self.track_anim.stop()
            self.track_anim = None
        while self.track_lay.count():
            it = self.track_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.pages = list(page_widgets)
        for pw in self.pages:
            self.track_lay.addWidget(pw)
            pw.installEventFilter(self)
            for ch in pw.findChildren(QWidget):
                ch.installEventFilter(self)
        if not self.pages:
            self.current_page = 0
        else:
            self.current_page = max(0, min(self.current_page, len(self.pages) - 1))
        self._sync_layout()
        if self.on_page_changed:
            self.on_page_changed(self.current_page, max(1, len(self.pages)))

    def _sync_layout(self):
        vw = max(1, self.width())
        vh = max(1, self.height())
        cnt = max(1, len(self.pages))
        for pw in self.pages:
            pw.setFixedSize(vw, vh)
        self.pages_track.setFixedSize(cnt * vw, vh)
        self.pages_track.move(-self.current_page * vw, 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_layout()

        if hasattr(self, "lock_overlay"):
            self.lock_overlay.setGeometry(0, 0, self.W, self.H)
            if getattr(self, "lock_open", False):
                self._hide_views_for_lock()
                self.lock_overlay.show()
                self.lock_overlay.raise_()

    def go_to_page(self, idx: int, animate: bool = True):
        cnt = max(1, len(self.pages))
        idx = max(0, min(idx, cnt - 1))
        self.current_page = idx
        target_x = -idx * max(1, self.width())
        if self.track_anim is not None:
            self.track_anim.stop()
            self.track_anim = None
        if animate:
            anim = QPropertyAnimation(self.pages_track, b"pos", self)
            anim.setDuration(310)
            anim.setStartValue(self.pages_track.pos())
            anim.setEndValue(QPoint(target_x, 0))
            curve = QEasingCurve(QEasingCurve.Type.OutBack)
            curve.setOvershoot(0.38)
            anim.setEasingCurve(curve)
            self.track_anim = anim
            anim.start()
        else:
            self.pages_track.move(target_x, 0)
        if self.on_page_changed:
            self.on_page_changed(self.current_page, cnt)

    def wheelEvent(self, event):
        now = time.monotonic()
        if now < self._wheel_lock_until:
            event.accept()
            return
        dx = event.angleDelta().x()
        dy = event.angleDelta().y()
        delta = dx if abs(dx) >= abs(dy) else dy
        if delta < -25 and self.current_page < len(self.pages) - 1:
            self._wheel_lock_until = now + 0.25
            self.go_to_page(self.current_page + 1)
            event.accept()
        elif delta > 25 and self.current_page > 0:
            self._wheel_lock_until = now + 0.25
            self.go_to_page(self.current_page - 1)
            event.accept()

    def _yurios_show_power_menu(self):
        try:
            if not bool(getattr(self, "is_yurios", False)):
                return
            mode = str(getattr(self, "ui_mode", "mobile") or "mobile").lower()
            if mode not in ("mobile", "phone", "tablet"):
                return
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
            if getattr(self, "_power_menu_open", False):
                return
            self._power_menu_open = True
            dlg = QDialog(self, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
            dlg.setWindowTitle("Power")
            dlg.setModal(True)
            dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
            dlg.finished.connect(lambda _=None: setattr(self, "_power_menu_open", False))
            lay = QVBoxLayout(dlg)
            lbl = QLabel("Power Menu")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(lbl)
            row = QHBoxLayout()
            btn_off = QPushButton("Power OFF")
            btn_rst = QPushButton("Restart")
            btn_off.clicked.connect(lambda: (_yurios_systemctl_power("poweroff"), dlg.accept()))
            btn_rst.clicked.connect(lambda: (_yurios_systemctl_power("reboot"), dlg.accept()))
            row.addWidget(btn_off)
            row.addWidget(btn_rst)
            lay.addLayout(row)
            dlg.show()
        except Exception:
            pass

    def _yurios_on_power_key_press(self):
        if not bool(getattr(self, "is_yurios", False)):
            return False
        mode = str(getattr(self, "ui_mode", "mobile") or "mobile").lower()
        if mode not in ("mobile", "phone", "tablet"):
            return False
        t = getattr(self, "_power_hold_timer", None)
        if t is None:
            t = QTimer(self)
            t.setSingleShot(True)
            t.timeout.connect(self._yurios_show_power_menu)
            self._power_hold_timer = t
        # Do not reset an already running 5s hold timer on X11 key auto-repeat
        if not t.isActive():
            t.start(5000)
        return True

    def _yurios_on_power_key_release(self):
        t = getattr(self, "_power_hold_timer", None)
        if t is not None and t.isActive():
            t.stop()

    def eventFilter(self, obj, event):
        et = event.type()
        if et == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self._dragging = False
            self._press_gpos = event.globalPosition().toPoint()
            self._last_gpos = self._press_gpos
            self._last_t = time.monotonic()
            self._vel_x = 0.0
            self._start_track_x = self.pages_track.x()
            if self.track_anim is not None:
                self.track_anim.stop()
                self.track_anim = None
            return False
        if et == QEvent.Type.MouseMove and self._pressed:
            cur = event.globalPosition().toPoint()
            now_t = time.monotonic()
            dt = max(0.001, now_t - self._last_t)
            self._vel_x = (cur.x() - self._last_gpos.x()) / dt
            self._last_gpos = cur
            self._last_t = now_t
            dx = cur.x() - self._press_gpos.x()
            dy = cur.y() - self._press_gpos.y()
            if not self._dragging and abs(dx) > 10 and abs(dx) >= abs(dy) * 0.85:
                self._dragging = True
                if isinstance(obj, QPushButton):
                    obj.setDown(False)
            if self._dragging:
                vw = max(1, self.width())
                cnt = max(1, len(self.pages))
                raw_x = self._start_track_x + dx
                min_x = -(cnt - 1) * vw
                if raw_x > 0:
                    raw_x = int(raw_x * 0.28)
                elif raw_x < min_x:
                    raw_x = int(min_x + (raw_x - min_x) * 0.28)
                self.pages_track.move(raw_x, 0)
                return True
        if et == QEvent.Type.MouseButtonRelease and self._pressed:
            self._pressed = False
            if self._dragging:
                self._dragging = False
                dx = event.globalPosition().toPoint().x() - self._press_gpos.x()
                vx = self._vel_x
                if isinstance(obj, QPushButton):
                    obj.setDown(False)
                target = self.current_page
                if (dx < -42 or vx < -280) and self.current_page < len(self.pages) - 1:
                    target += 1
                elif (dx > 42 or vx > 280) and self.current_page > 0:
                    target -= 1
                self.go_to_page(target, animate=True)
                return True
        return super().eventFilter(obj, event)


def _find_wallpaper_canvas(widget: QWidget):
    win = widget.window()
    if win is not None:
        c = win.findChild(WallpaperCanvas)
        if c is not None:
            return c
    return None


def _draw_refracted_backdrop(p: QPainter, widget: QWidget, canvas: WallpaperCanvas, w: int, h: int, inset: int = 3):
    return


class LiquidGlassPanel(QFrame):
    def __init__(self, parent=None, radius=20.0, tint_dark=(16, 22, 38, 210), tint_light=(240, 244, 252, 225), top_only=False):
        super().__init__(parent)
        r = int(radius)
        bg = f'rgba({tint_dark[0]}, {tint_dark[1]}, {tint_dark[2]}, {min(255, int(tint_dark[3]))})'
        self.setStyleSheet(f'QFrame {{ background: {bg}; border-radius: {r}px; border: 1px solid rgba(255,255,255,0.14); }}')
    def set_dark(self, dark: bool):
        pass
class LiquidGlassButton(QPushButton):
    def __init__(self, text='', parent=None, radius=16.0, accent=False):
        super().__init__(text, parent)
        r = int(radius)
        bg = '#4c66f5' if accent else 'rgba(255,255,255,0.12)'
        self.setStyleSheet(f'QPushButton {{ background: {bg}; color: #f8fafc; border-radius: {r}px; border: 1px solid rgba(255,255,255,0.18); padding: 0 12px; }} QPushButton:hover {{ background: rgba(255,255,255,0.20); }}')
    def set_dark(self, dark: bool):
        pass
class BlurredDock(QFrame):
    def __init__(self, canvas: WallpaperCanvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.glass_mode = "liquid"
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def set_glass_mode(self, mode: str):
        self.glass_mode = mode if mode in ("liquid", "frozen", "soft") else "liquid"
        self.update()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r_rect = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
        path = QPainterPath()
        path.addRoundedRect(r_rect, 28.0, 28.0)

        p.save()
        p.setClipPath(path)
        _draw_refracted_backdrop(p, self, self.canvas, w, h, inset=4)

        gm = self.glass_mode
        if gm == "liquid":
            base_c = QColor(14, 20, 38, 62) if self.canvas.dark else QColor(255, 255, 255, 38)
            p.fillRect(self.rect(), base_c)
            hl = QLinearGradient(0, 0, 0, h)
            hl.setColorAt(0.0, QColor(255, 255, 255, 148))
            hl.setColorAt(0.14, QColor(255, 255, 255, 48))
            hl.setColorAt(0.52, QColor(145, 225, 255, 14))
            hl.setColorAt(0.86, QColor(56, 226, 199, 32))
            hl.setColorAt(1.0, QColor(255, 255, 255, 76))
            p.fillRect(self.rect(), hl)

            sheen = QLinearGradient(0, 0, w * 0.7, h)
            sheen.setColorAt(0.0, QColor(255, 255, 255, 58))
            sheen.setColorAt(0.42, QColor(255, 255, 255, 10))
            sheen.setColorAt(1.0, QColor(120, 220, 255, 20))
            p.fillRect(self.rect(), sheen)

            p.setPen(QPen(QColor(255, 255, 255, 72), 3.6))
            p.drawRoundedRect(r_rect.adjusted(2.2, 2.2, -2.2, -2.2), 26.0, 26.0)
            rim_grad = QLinearGradient(0, 0, w, h)
            rim_grad.setColorAt(0.0, QColor(255, 255, 255, 215))
            rim_grad.setColorAt(0.35, QColor(175, 240, 255, 115))
            rim_grad.setColorAt(0.75, QColor(56, 226, 199, 130))
            rim_grad.setColorAt(1.0, QColor(255, 255, 255, 175))
            p.restore()
            p.setPen(QPen(QColor(115, 220, 255, 65), 3.5))
            p.drawRoundedRect(r_rect.adjusted(1.5, 1.5, -1.5, -1.5), 27.0, 27.0)
            p.setPen(QPen(QBrush(rim_grad), 1.45))
            p.drawRoundedRect(r_rect, 28.0, 28.0)
            return
        elif gm == "frozen":
            base_c = QColor(20, 32, 54, 134) if self.canvas.dark else QColor(220, 236, 255, 104)
            p.fillRect(self.rect(), base_c)
            rim_color = QColor(218, 240, 255, 165)
            glow_color = QColor(160, 215, 255, 55)
        else:
            base_c = QColor(24, 26, 36, 122) if self.canvas.dark else QColor(255, 255, 255, 78)
            p.fillRect(self.rect(), base_c)
            rim_color = QColor(255, 255, 255, 86)
            glow_color = QColor(255, 255, 255, 26)

        p.restore()
        p.setPen(QPen(glow_color, 3.0))
        p.drawRoundedRect(r_rect.adjusted(1.5, 1.5, -1.5, -1.5), 27.0, 27.0)
        p.setPen(QPen(rim_color, 1.4))
        p.drawRoundedRect(r_rect, 28.0, 28.0)


class BlurredControlCenter(QWidget):
    """Control center and notification shade with Real Liquid Glass + Highlights & Glow."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bg_pixmap = None
        self.glass_mode = "liquid"

    def set_glass_mode(self, mode: str):
        self.glass_mode = mode if mode in ("liquid", "frozen", "soft") else "liquid"
        self.update()

    def set_blur_snapshot(self, pixmap: QPixmap):
        w, h = pixmap.width(), pixmap.height()
        div = 11 if self.glass_mode == "liquid" else (24 if self.glass_mode == "frozen" else 18)
        s1 = pixmap.scaled(max(1, w // 3), max(1, h // 3), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s2 = s1.scaled(max(1, w // div), max(1, h // div), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        s3 = s2.scaled(max(1, w // 4), max(1, h // 4), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.bg_pixmap = s3.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.bg_pixmap:
            p.drawPixmap(0, 0, self.bg_pixmap)
        gm = self.glass_mode
        if gm == "liquid":
            p.fillRect(self.rect(), QColor(12, 18, 34, 86))
            glow = QLinearGradient(0, 0, 0, self.height())
            glow.setColorAt(0.0, QColor(180, 238, 255, 62))
            glow.setColorAt(0.22, QColor(255, 255, 255, 20))
            glow.setColorAt(0.70, QColor(76, 102, 245, 16))
            glow.setColorAt(1.0, QColor(56, 226, 199, 38))
            p.fillRect(self.rect(), glow)
        elif gm == "frozen":
            p.fillRect(self.rect(), QColor(18, 28, 46, 148))
            frost = QLinearGradient(0, 0, self.width(), self.height())
            frost.setColorAt(0.0, QColor(215, 238, 255, 36))
            frost.setColorAt(1.0, QColor(165, 205, 255, 18))
            p.fillRect(self.rect(), frost)
        else:
            p.fillRect(self.rect(), QColor(26, 26, 34, 138))


class GlassTileButton(QPushButton):
    """Real Liquid Glass tile with live background refraction and cursor-tracking highlight."""

    def __init__(self, text="", parent=None, radius=22.0):
        super().__init__(text, parent)
        self.glass_mode = "liquid"
        self.tone = "off"
        self.radius = float(radius)
        self._hovered = False
        self._pressed = False
        self._hover_pos = None
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("QPushButton { background: transparent; border: none; padding: 0px; }")

    def set_glass_style(self, mode: str, tone: str = "off"):
        self.glass_mode = mode if mode in ("liquid", "frozen", "soft") else "liquid"
        self.tone = tone
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self._hover_pos = event.position()
        self.update()
        super().enterEvent(event)

    def mouseMoveEvent(self, event):
        self._hover_pos = event.position()
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._pressed = False
        self._hover_pos = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self._pressed = True
        self._hover_pos = event.position()
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect_f = QRectF(0.9, 0.9, w - 1.8, h - 1.8)
        r = min(self.radius, rect_f.width() / 2.0, rect_f.height() / 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect_f, r, r)

        p.save()
        p.setClipPath(path)

        gm = self.glass_mode
        tone = self.tone
        boost = 20 if self._hovered else 0
        if self._pressed:
            boost = -10

        if gm == "liquid" and tone == "off":
            canvas = _find_wallpaper_canvas(self)
            _draw_refracted_backdrop(p, self, canvas, w, h, inset=3)

        def _clamp(val):
            return max(0, min(255, val))

        if gm == "liquid":
            grad = QLinearGradient(0, 0, 0, h)
            if tone == "on":
                grad.setColorAt(0.0, QColor(148, 174, 255, _clamp(235 + boost)))
                grad.setColorAt(0.22, QColor(92, 118, 248, _clamp(224 + boost)))
                grad.setColorAt(0.70, QColor(68, 92, 232, _clamp(220 + boost)))
                grad.setColorAt(1.0, QColor(50, 74, 212, _clamp(234 + boost)))
            elif tone == "teal":
                grad.setColorAt(0.0, QColor(128, 250, 232, _clamp(235 + boost)))
                grad.setColorAt(0.22, QColor(38, 205, 178, _clamp(224 + boost)))
                grad.setColorAt(0.70, QColor(22, 180, 155, _clamp(220 + boost)))
                grad.setColorAt(1.0, QColor(14, 150, 130, _clamp(234 + boost)))
            elif tone == "recents_on":
                grad.setColorAt(0.0, QColor(56, 226, 199, _clamp(112 + boost)))
                grad.setColorAt(1.0, QColor(24, 191, 165, _clamp(64 + boost)))
            else:
                grad.setColorAt(0.0, QColor(255, 255, 255, _clamp(88 + boost)))
                grad.setColorAt(0.20, QColor(255, 255, 255, _clamp(34 + boost)))
                grad.setColorAt(0.72, QColor(180, 225, 255, _clamp(18 + boost)))
                grad.setColorAt(1.0, QColor(255, 255, 255, _clamp(54 + boost)))
            p.fillRect(self.rect(), grad)

            if self._hovered and self._hover_pos is not None:
                rad_g = QRadialGradient(self._hover_pos, max(w, h) * 0.65)
                rad_g.setColorAt(0.0, QColor(255, 255, 255, 92))
                rad_g.setColorAt(0.45, QColor(160, 235, 255, 28))
                rad_g.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.fillRect(self.rect(), rad_g)

            sheen = QLinearGradient(0, 0, w * 0.72, h * 0.65)
            sheen.setColorAt(0.0, QColor(255, 255, 255, 48 if tone != "off" else 40))
            sheen.setColorAt(0.45, QColor(255, 255, 255, 8))
            sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(self.rect(), sheen)
        elif gm == "frozen":
            grad = QLinearGradient(0, 0, w, h)
            if tone == "on":
                grad.setColorAt(0.0, QColor(96, 126, 255, _clamp(226 + boost)))
                grad.setColorAt(1.0, QColor(64, 88, 218, _clamp(222 + boost)))
            elif tone == "teal":
                grad.setColorAt(0.0, QColor(48, 215, 190, _clamp(226 + boost)))
                grad.setColorAt(1.0, QColor(18, 165, 142, _clamp(222 + boost)))
            elif tone == "recents_on":
                grad.setColorAt(0.0, QColor(56, 226, 199, _clamp(96 + boost)))
                grad.setColorAt(1.0, QColor(24, 191, 165, _clamp(58 + boost)))
            else:
                grad.setColorAt(0.0, QColor(215, 236, 255, _clamp(74 + boost)))
                grad.setColorAt(1.0, QColor(180, 214, 255, _clamp(42 + boost)))
            p.fillRect(self.rect(), grad)
        else:
            if tone == "on":
                bg = QColor(76, 102, 245, _clamp(214 + boost))
            elif tone == "teal":
                bg = QColor(24, 191, 165, _clamp(214 + boost))
            elif tone == "recents_on":
                bg = QColor(36, 198, 174, _clamp(96 + boost))
            else:
                bg = QColor(255, 255, 255, _clamp(46 + boost))
            p.fillRect(self.rect(), bg)

        p.restore()

        if gm == "liquid":
            if tone == "recents_on":
                p.setPen(QPen(QColor(56, 226, 199, 64), 2.4))
                p.drawPath(path)
                rim_grad = QLinearGradient(0, 0, w, h)
                rim_grad.setColorAt(0.0, QColor(175, 255, 240, 185))
                rim_grad.setColorAt(0.5, QColor(72, 232, 206, 95))
                rim_grad.setColorAt(1.0, QColor(135, 248, 230, 155))
                p.setPen(QPen(QBrush(rim_grad), 1.25))
                p.drawPath(path)
            else:
                p.setPen(QPen(QColor(150, 230, 255, 52), 2.6))
                p.drawPath(path)
                rim_grad = QLinearGradient(0, 0, w, h)
                rim_grad.setColorAt(0.0, QColor(255, 255, 255, 195 if tone != "off" else 175))
                rim_grad.setColorAt(0.45, QColor(185, 240, 255, 72))
                rim_grad.setColorAt(1.0, QColor(120, 230, 255, 135))
                p.setPen(QPen(QBrush(rim_grad), 1.25))
                p.drawPath(path)
        elif gm == "frozen":
            rim_c = QColor(130, 245, 225, 140) if tone == "recents_on" else QColor(215, 238, 255, 128)
            p.setPen(QPen(rim_c, 1.15))
            p.drawPath(path)
        else:
            rim_c = QColor(56, 226, 199, 115) if tone == "recents_on" else QColor(255, 255, 255, 68)
            p.setPen(QPen(rim_c, 1.0))
            p.drawPath(path)

        ic = self.icon()
        if not ic.isNull():
            sz = self.iconSize()
            iw, ih = sz.width(), sz.height()
            ix = (w - iw) // 2
            iy = (h - ih) // 2
            ic.paint(p, ix, iy, iw, ih)
        p.end()


class GlassCardFrame(QFrame):
    """Notification and widget card with Real Liquid Glass and optical refraction."""

    def __init__(self, glass_mode="liquid", radius=20.0, parent=None):
        super().__init__(parent)
        self.glass_mode = glass_mode if glass_mode in ("liquid", "frozen", "soft") else "liquid"
        self.radius = float(radius)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("QFrame { background: transparent; border: none; }")

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 6 or h < 6:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect_f = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
        r = min(self.radius, rect_f.width() / 2.0, rect_f.height() / 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect_f, r, r)
        p.save()
        p.setClipPath(path)
        gm = self.glass_mode
        if gm == "liquid":
            canvas = _find_wallpaper_canvas(self)
            _draw_refracted_backdrop(p, self, canvas, w, h, inset=4)
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0.0, QColor(255, 255, 255, 82))
            g.setColorAt(0.18, QColor(255, 255, 255, 34))
            g.setColorAt(0.65, QColor(20, 30, 52, 92))
            g.setColorAt(1.0, QColor(14, 22, 42, 134))
            p.fillRect(self.rect(), g)
        elif gm == "frozen":
            g = QLinearGradient(0, 0, w, h)
            g.setColorAt(0.0, QColor(215, 238, 255, 64))
            g.setColorAt(1.0, QColor(24, 38, 64, 172))
            p.fillRect(self.rect(), g)
        else:
            p.fillRect(self.rect(), QColor(24, 28, 42, 158))
        p.restore()
        if gm == "liquid":
            p.setPen(QPen(QColor(135, 225, 255, 52), 2.4))
            p.drawPath(path)
            rim = QLinearGradient(0, 0, w, h)
            rim.setColorAt(0.0, QColor(255, 255, 255, 185))
            rim.setColorAt(0.45, QColor(180, 235, 255, 68))
            rim.setColorAt(1.0, QColor(90, 232, 210, 128))
            p.setPen(QPen(QBrush(rim), 1.3))
        elif gm == "frozen":
            p.setPen(QPen(QColor(210, 236, 255, 118), 1.1))
        else:
            p.setPen(QPen(QColor(255, 255, 255, 56), 1.0))
        p.drawPath(path)
        p.end()


class BatteryHandle(QLabel):
    """HyperOS-style status bar battery pill handle - pull down or click to open Control Center."""

    def __init__(self, on_pull_open, on_pull_close, is_open_fn, parent=None, text="100"):
        super().__init__(text, parent)
        self.on_pull_open = on_pull_open
        self.on_pull_close = on_pull_close
        self.is_open_fn = is_open_fn
        self.start_y = None
        self._pct = 100
        self._charging = False
        self.setMinimumWidth(52)
        self.setFixedHeight(22)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def setText(self, text: str):
        digits = "".join(ch for ch in str(text) if ch.isdigit())
        if digits:
            self._pct = max(0, min(100, int(digits)))
        self._charging = ("+" in str(text)) or ("chg" in str(text).lower())
        self.update()

    def set_battery_state(self, pct: int, charging: bool = False):
        self._pct = max(0, min(100, int(pct)))
        self._charging = bool(charging)
        super().setText(f"{self._pct}%{'+' if charging else ''}")
        self.update()

    def paintEvent(self, event):
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QPainter, QColor, QPen, QFont
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        cap_w = 3.0
        body_w = max(22.0, w - cap_w - 4.0)
        body = QRectF(1.0, 3.0, body_w, h - 6.0)
        cap = QRectF(body.right() + 1.5, h * 0.34, cap_w, h * 0.32)

        border_col = QColor(255, 255, 255, 195)
        p.setPen(QPen(border_col, 1.5))
        p.setBrush(QColor(255, 255, 255, 36))
        p.drawRoundedRect(body, 5.0, 5.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(border_col)
        p.drawRoundedRect(cap, 1.5, 1.5)

        if self._charging:
            fill_col = QColor(52, 211, 153)
        elif self._pct <= 20:
            fill_col = QColor(248, 113, 113)
        else:
            fill_col = QColor(255, 255, 255, 235)

        inner = body.adjusted(2.0, 2.0, -2.0, -2.0)
        fill_w = max(2.0, inner.width() * (self._pct / 100.0))
        p.setBrush(fill_col)
        p.drawRoundedRect(QRectF(inner.left(), inner.top(), fill_w, inner.height()), 3.2, 3.2)

        p.setPen(QColor(15, 23, 42) if fill_w > inner.width() * 0.55 else QColor(255, 255, 255))
        f = QFont("Sans", 8, QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(body, Qt.AlignmentFlag.AlignCenter, f"{self._pct}")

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
        self.last_y = 0.0
        self.start_t = 0.0
        self.last_t = 0.0
        self.vel_y = 0.0
        self.setFixedHeight(38)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 16, 0, 8)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pill = QFrame()
        self.pill.setFixedSize(134, 5)
        self.pill.setStyleSheet("background: rgba(255,255,255,0.72); border-radius: 2px;")
        lay.addWidget(self.pill)

    def mousePressEvent(self, event):
        self.start_pos = event.globalPosition()
        self.last_y = self.start_pos.y()
        self.start_t = time.monotonic()
        self.last_t = self.start_t
        self.vel_y = 0.0
        self.on_drag_start()

    def mouseMoveEvent(self, event):
        if self.start_pos is not None:
            now = time.monotonic()
            pos = event.globalPosition()
            dt = max(0.008, now - self.last_t)
            inst_v = (self.last_y - pos.y()) / dt
            self.vel_y = self.vel_y * 0.55 + inst_v * 0.45
            self.last_y = pos.y()
            self.last_t = now
            dx = pos.x() - self.start_pos.x()
            dy = self.start_pos.y() - pos.y()
            self.on_drag_move(dx, dy)

    def mouseReleaseEvent(self, event):
        if self.start_pos is not None:
            dx = event.globalPosition().x() - self.start_pos.x()
            dy = self.start_pos.y() - event.globalPosition().y()
            v = max(0.0, self.vel_y)
            hold_ms = (time.monotonic() - self.start_t) * 1000.0
            self.start_pos = None
            self.on_drag_end(dx, dy, v, hold_ms)




class VolumeHUD(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.vol = 70
        self.setFixedWidth(44)
        self.setMinimumHeight(168)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setStyleSheet(
            "background: rgba(18, 22, 34, 0.88);"
            "border-radius: 22px;"
            "border: 1px solid rgba(255, 255, 255, 0.18);"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(7, 8, 7, 10)
        lay.setSpacing(6)

        self.track = QFrame()
        self.track.setFixedWidth(26)
        self.track.setStyleSheet("background: rgba(255, 255, 255, 0.14); border-radius: 13px; border: none;")
        self.fill = QFrame(self.track)
        self.fill.setStyleSheet(
            "background: qlineargradient(x1:0, y1:1, x2:0, y2:0, stop:0 #2563eb, stop:1 #38bdf8);"
            "border-radius: 12px; border: none;"
        )

        self.pct_lbl = QLabel("70%")
        self.pct_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pct_lbl.setStyleSheet("color: #f8fafc; font-size: 10px; font-weight: 700; background: transparent; border: none;")

        lay.addWidget(self.track, 1, Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(self.pct_lbl)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.set_volume(self.vol)

    def set_volume(self, vol: int):
        self.vol = max(0, min(100, int(vol)))
        self.pct_lbl.setText("MUTE" if self.vol == 0 else f"{self.vol}%")
        tw = max(1, self.track.width() or 26)
        th = max(1, self.track.height() or 124)
        fh = int(th * self.vol / 100.0)
        self.fill.setGeometry(0, th - fh, tw, fh)




class PinSetupOverlay(QFrame):
    def __init__(self, tr_fn, on_save, parent=None):
        super().__init__(parent)
        self.tr_fn = tr_fn
        self.on_save = on_save
        self.pin_val = ""
        self.setStyleSheet("QFrame { background: rgba(16, 20, 32, 0.94); } QLabel { color: #f3f6ff; background: transparent; }")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 68, 28, 46)
        lay.setSpacing(12)

        self.hdr_lbl = QLabel("")
        self.hdr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hdr_lbl.setFont(QFont("Sans", 17, QFont.Weight.Bold))

        self.dots_lbl = QLabel("- - - -")
        self.dots_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dots_lbl.setFont(QFont("Sans", 24, QFont.Weight.Bold))
        self.dots_lbl.setFixedHeight(44)
        self.dots_lbl.setStyleSheet("color: #38e2c7; letter-spacing: 6px;")

        self.err_lbl = QLabel("")
        self.err_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.err_lbl.setStyleSheet("color: #f87171; font-size: 12px; font-weight: bold;")

        grid = QGridLayout()
        grid.setSpacing(10)
        keys = [
            ("1", 0, 0), ("2", 0, 1), ("3", 0, 2),
            ("4", 1, 0), ("5", 1, 1), ("6", 1, 2),
            ("7", 2, 0), ("8", 2, 1), ("9", 2, 2),
            ("DEL", 3, 0), ("0", 3, 1), ("OK", 3, 2),
        ]
        for label, r, c in keys:
            b = QPushButton(label)
            b.setFixedSize(78, 54)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFont(QFont("Sans", 15, QFont.Weight.Bold))
            if label == "OK":
                b.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 18px;")
            elif label == "DEL":
                b.setStyleSheet("background: #e0315a; color: #fff; border-radius: 18px;")
            else:
                b.setStyleSheet("background: rgba(255,255,255,0.16); color: #fff; border-radius: 18px;")
            b.clicked.connect(lambda _, k=label: self._press(k))
            grid.addWidget(b, r, c, Qt.AlignmentFlag.AlignCenter)

        self.btn_cancel = QPushButton("")
        self.btn_cancel.setFixedHeight(44)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 14px; font-weight: bold;")
        self.btn_cancel.clicked.connect(self.hide)

        lay.addStretch()
        lay.addWidget(self.hdr_lbl)
        lay.addWidget(self.dots_lbl)
        lay.addWidget(self.err_lbl)
        lay.addLayout(grid)
        lay.addSpacing(8)
        lay.addWidget(self.btn_cancel)
        lay.addStretch()

    def open_sheet(self):
        self.pin_val = ""
        self.hdr_lbl.setText(self.tr_fn("pin_dlg_title"))
        self.btn_cancel.setText(self.tr_fn("pin_cancel"))
        self.dots_lbl.setText("- - - -")
        self.err_lbl.setText("")
        self.show()
        self.raise_()

    def _press(self, k: str):
        if k == "DEL":
            self.pin_val = self.pin_val[:-1]
            self.err_lbl.setText("")
        elif k == "OK":
            if 4 <= len(self.pin_val) <= 6:
                self.hide()
                self.on_save(self.pin_val)
            else:
                self.err_lbl.setText(self.tr_fn("pin_invalid"))
            return
        elif k.isdigit() and len(self.pin_val) < 6:
            self.pin_val += k
            self.err_lbl.setText("")
        self.dots_lbl.setText("* " * len(self.pin_val) if self.pin_val else "- - - -")

class OnScreenKeyboard(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: rgba(18, 22, 34, 0.96); border-top: 1px solid rgba(255,255,255,0.18); border-radius: 18px;")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.shift = False
        self.mode = "en"  # "en", "uk", "num"
        self.last_lang = "en"

        self.layouts = {
            "en": [
                list("qwertyuiop"),
                list("asdfghjkl"),
                ["SHIFT"] + list("zxcvbnm") + ["DEL"],
                ["123", "LANG", "SPACE", "ENTER", "HIDE"],
            ],
            "uk": [
                list("йцукенгшщзх"),
                list("фівапролджє"),
                ["SHIFT"] + list("ячсмитьбюї") + ["DEL"],
                ["123", "LANG", "SPACE", "ENTER", "HIDE"],
            ],
            "num": [
                list("1234567890"),
                list('-/:;()$&@"'),
                [".", ",", "?", "!", "'", "+", "=", "*", "DEL"],
                ["ABC", "LANG", "SPACE", "ENTER", "HIDE"],
            ],
        }

        self.root_lay = QVBoxLayout(self)
        self.root_lay.setContentsMargins(6, 8, 6, 8)
        self.root_lay.setSpacing(6)
        self._build_keys()

    def set_lang_mode(self, lang: str):
        if lang in ("uk", "en"):
            self.last_lang = lang
            if self.mode != "num":
                self.mode = lang
                self._build_keys()

    def _clear_lay(self, lay):
        while lay.count():
            it = lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                self._clear_lay(it.layout())

    def _build_keys(self):
        self._clear_lay(self.root_lay)
        rows = self.layouts.get(self.mode, self.layouts["en"])
        for r_idx, row in enumerate(rows):
            hl = QHBoxLayout()
            hl.setSpacing(4)
            for key in row:
                disp = key
                if key == "SPACE":
                    disp = self.mode.upper()
                elif key == "HIDE":
                    disp = "v"
                elif key == "ENTER":
                    disp = "OK"
                elif key == "LANG":
                    disp = {"en": "EN", "uk": "UA"}.get(self.last_lang, "EN")
                elif len(key) == 1 and self.shift and self.mode != "num":
                    disp = key.upper()

                b = QPushButton(disp)
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.setFixedHeight(38)
                if key == "SPACE":
                    stretch = 4
                elif key in ("SHIFT", "DEL", "ENTER", "123", "ABC", "LANG", "HIDE"):
                    stretch = 2
                else:
                    stretch = 1

                if key == "ENTER":
                    bg = "#18bfa5; color: #071514"
                elif key in ("DEL", "HIDE"):
                    bg = "rgba(224,49,90,0.75); color: #fff"
                elif key in ("SHIFT",) and self.shift:
                    bg = "#4c66f5; color: #fff"
                elif key in ("123", "ABC", "LANG", "SHIFT"):
                    bg = "rgba(255,255,255,0.22); color: #fff"
                else:
                    bg = "rgba(255,255,255,0.14); color: #fff"

                b.setStyleSheet(f"background: {bg}; border-radius: 9px; font-weight: bold; font-size: 13px; border: none;")
                if key == "DEL":
                    b.setAutoRepeat(True)
                    b.setAutoRepeatDelay(500)
                    b.setAutoRepeatInterval(65)
                b.clicked.connect(lambda _, k=key: self._on_key(k))
                hl.addWidget(b, stretch)
            self.root_lay.addLayout(hl)

    def _on_key(self, key: str):
        if key == "HIDE":
            self.hide()
            return
        if key == "SHIFT":
            self.shift = not self.shift
            self._build_keys()
            return
        if key == "123":
            self.mode = "num"
            self._build_keys()
            return
        if key == "ABC":
            self.mode = self.last_lang
            self._build_keys()
            return
        if key == "LANG":
            order = ["en", "uk"]
            nxt = order[(order.index(self.last_lang) + 1) % len(order)] if self.last_lang in order else "en"
            self.last_lang = nxt
            self.mode = nxt
            self._build_keys()
            return

        fw = QApplication.focusWidget()
        if fw is None:
            return
        if key == "DEL":
            QApplication.sendEvent(fw, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Backspace, Qt.KeyboardModifier.NoModifier))
            QApplication.sendEvent(fw, QKeyEvent(QEvent.Type.KeyRelease, Qt.Key.Key_Backspace, Qt.KeyboardModifier.NoModifier))
            return
        if key == "ENTER":
            QApplication.sendEvent(fw, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
            QApplication.sendEvent(fw, QKeyEvent(QEvent.Type.KeyRelease, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
            return

        ch = " " if key == "SPACE" else (key.upper() if self.shift and self.mode != "num" else key)
        QApplication.sendEvent(fw, QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, ch))
        QApplication.sendEvent(fw, QKeyEvent(QEvent.Type.KeyRelease, 0, Qt.KeyboardModifier.NoModifier, ch))
        if self.shift and self.mode != "num":
            self.shift = False
            self._build_keys()


class _IridescentAboutBg(QWidget):
    """Full-bleed shimmering aurora background for Settings (overlaps status bar & gesture pill, active only when visible)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = 0.0
        self._dark = True
        self._tmr = QTimer(self)
        self._tmr.setInterval(45)
        self._tmr.timeout.connect(self._tick)

    def set_dark(self, dark: bool):
        self._dark = bool(dark)
        self.update()

    def _tick(self):
        self._phase = (self._phase + 0.035) % (2.0 * math.pi)
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._tmr.isActive():
            self._tmr.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        if self._tmr.isActive():
            self._tmr.stop()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 4 or h < 4:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        base_grad = QLinearGradient(0, 0, w, h)
        if self._dark:
            base_grad.setColorAt(0.0, QColor(16, 20, 36))
            base_grad.setColorAt(0.5, QColor(20, 26, 48))
            base_grad.setColorAt(1.0, QColor(14, 22, 38))
            blobs = [
                (0.30 + 0.18 * math.sin(self._phase), 0.22 + 0.12 * math.cos(self._phase * 0.9), max(w, h) * 0.58, QColor(99, 102, 241, 52)),
                (0.72 + 0.16 * math.cos(self._phase * 0.8), 0.48 + 0.16 * math.sin(self._phase * 1.1), max(w, h) * 0.52, QColor(56, 226, 199, 42)),
                (0.42 + 0.20 * math.sin(self._phase * 1.2 + 1.4), 0.80 + 0.10 * math.cos(self._phase), max(w, h) * 0.50, QColor(168, 85, 247, 38)),
            ]
        else:
            base_grad.setColorAt(0.0, QColor(218, 226, 244))
            base_grad.setColorAt(0.5, QColor(228, 234, 248))
            base_grad.setColorAt(1.0, QColor(214, 228, 242))
            blobs = [
                (0.30 + 0.18 * math.sin(self._phase), 0.22 + 0.12 * math.cos(self._phase * 0.9), max(w, h) * 0.58, QColor(99, 102, 241, 46)),
                (0.72 + 0.16 * math.cos(self._phase * 0.8), 0.48 + 0.16 * math.sin(self._phase * 1.1), max(w, h) * 0.52, QColor(20, 184, 166, 38)),
                (0.42 + 0.20 * math.sin(self._phase * 1.2 + 1.4), 0.80 + 0.10 * math.cos(self._phase), max(w, h) * 0.50, QColor(168, 85, 247, 34)),
            ]
        p.fillRect(0, 0, w, h, base_grad)
        for bx, by, rad, col in blobs:
            rg = QRadialGradient(w * bx, h * by, rad)
            rg.setColorAt(0.0, col)
            rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
            p.fillRect(0, 0, w, h, rg)
        p.end()

class _FrostedPinButton(QPushButton):
    def __init__(self, text: str, overlay, parent=None):
        super().__init__(text, parent)
        self._overlay = overlay
        self._hovered = False
        self._pressed = False
        self.setFixedSize(68, 68)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFont(QFont("Sans", 18 if len(text) == 1 else 13, QFont.Weight.Bold))
        self.setStyleSheet("background: transparent; border: none; color: #ffffff;")

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addEllipse(1.0, 1.0, float(w - 2), float(h - 2))
        p.setClipPath(path)

        blur_pm = self._overlay.get_bg_blur() if self._overlay else None
        if blur_pm is not None and not blur_pm.isNull():
            pos_in_ov = self.mapTo(self._overlay, QPoint(0, 0))
            p.drawPixmap(0, 0, blur_pm, pos_in_ov.x(), pos_in_ov.y(), w, h)

        alpha = 98 if self._pressed else (74 if self._hovered else 54)
        p.fillRect(0, 0, w, h, QColor(255, 255, 255, alpha))
        p.setClipping(False)
        p.setPen(QPen(QColor(255, 255, 255, 135 if self._pressed else 95), 1.4))
        p.drawEllipse(1, 1, w - 2, h - 2)

        p.setPen(QColor(255, 255, 255))
        p.setFont(self.font())
        p.drawText(0, 0, w, h, Qt.AlignmentFlag.AlignCenter, self.text())
        p.end()


class LockScreenOverlay(QWidget):
    def __init__(self, on_unlock, get_pin_fn, tr_fn, on_drag_opacity, parent=None):
        super().__init__(parent)
        self.on_unlock = on_unlock
        self.get_pin_fn = get_pin_fn
        self.tr_fn = tr_fn
        self.on_drag_opacity = on_drag_opacity
        self.bg_pixmap = None
        self.start_y = None
        self.entered_pin = ""
        self.swipe_anim = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        root.addWidget(self.stack)

        # Page 0: Clock + Swipe Up
        p_clock = QWidget()
        p_clock.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(p_clock)
        lay.setContentsMargins(24, 68, 24, 48)
        lay.setSpacing(8)

        self.top_spacer = QWidget()
        self.top_spacer.setStyleSheet("background: transparent;")
        self.clk_lbl = QLabel("21:45")
        self.clk_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.clk_lbl.setFont(QFont("Sans", 54, QFont.Weight.Bold))
        self.clk_lbl.setStyleSheet("color: #ffffff; background: transparent;")

        self.date_lbl = QLabel("")
        self.date_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.date_lbl.setStyleSheet("color: rgba(255,255,255,0.88); font-size: 15px; background: transparent;")

        self.notif_lbl = QLabel("")
        self.notif_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.notif_lbl.setStyleSheet("color: #38e2c7; font-size: 13px; font-weight: bold; background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.24); border-radius: 14px; padding: 6px 14px;")

        self.hint_lbl = QLabel("")
        self.hint_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_lbl.setWordWrap(True)
        self.hint_lbl.setStyleSheet("color: rgba(255,255,255,0.82); font-size: 12px; font-weight: bold; background: transparent;")

        lay.addWidget(self.top_spacer, 1)
        lay.addWidget(self.clk_lbl)
        lay.addWidget(self.date_lbl)
        lay.addSpacing(12)
        lay.addWidget(self.notif_lbl, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addStretch(2)
        lay.addWidget(self.hint_lbl)
        self.stack.addWidget(p_clock)

        # Page 1: PIN Keypad with circular light frosted blur buttons
        p_pin = QWidget()
        p_pin.setStyleSheet("background: transparent;")
        pl = QVBoxLayout(p_pin)
        pl.setContentsMargins(32, 68, 32, 42)
        pl.setSpacing(14)

        self.pin_prompt_lbl = QLabel("")
        self.pin_prompt_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pin_prompt_lbl.setFont(QFont("Sans", 17, QFont.Weight.Bold))
        self.pin_prompt_lbl.setStyleSheet("color: #ffffff; background: transparent;")

        self.pin_dots_lbl = QLabel("")
        self.pin_dots_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pin_dots_lbl.setFont(QFont("Sans", 24, QFont.Weight.Bold))
        self.pin_dots_lbl.setFixedHeight(44)
        self.pin_dots_lbl.setStyleSheet("color: #38e2c7; background: transparent; letter-spacing: 6px;")

        self.pin_err_lbl = QLabel("")
        self.pin_err_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pin_err_lbl.setStyleSheet("color: #f87171; font-size: 12px; font-weight: bold; background: transparent;")

        grid = QGridLayout()
        grid.setSpacing(14)
        keys = [
            ("1", 0, 0), ("2", 0, 1), ("3", 0, 2),
            ("4", 1, 0), ("5", 1, 1), ("6", 1, 2),
            ("7", 2, 0), ("8", 2, 1), ("9", 2, 2),
            ("C", 3, 0), ("0", 3, 1), ("DEL", 3, 2),
        ]
        for label, r, c in keys:
            b = _FrostedPinButton(label, self, p_pin)
            b.clicked.connect(lambda _, k=label: self._on_pin_key(k))
            grid.addWidget(b, r, c, Qt.AlignmentFlag.AlignCenter)

        pl.addStretch()
        pl.addWidget(self.pin_prompt_lbl)
        pl.addWidget(self.pin_dots_lbl)
        pl.addWidget(self.pin_err_lbl)
        pl.addLayout(grid)
        pl.addStretch()
        self.stack.addWidget(p_pin)

    def get_bg_blur(self):
        par = self.parent()
        if par is not None and hasattr(par, "get_blurred_wallpaper"):
            return par.get_blurred_wallpaper()
        return None

    def reset_view(self):
        self.entered_pin = ""
        self.pin_err_lbl.setText("")
        self.pin_dots_lbl.setText("")
        self.stack.setCurrentIndex(0)
        self.move(0, 0)
        self.update()

    def _on_pin_key(self, k: str):
        if k == "C":
            self.entered_pin = ""
            self.pin_err_lbl.setText("")
            self.stack.setCurrentIndex(0)
            self.update()
            return
        if k == "DEL":
            self.entered_pin = self.entered_pin[:-1]
        elif len(self.entered_pin) < 6:
            self.entered_pin += k
        self.pin_dots_lbl.setText("* " * len(self.entered_pin))
        target = self.get_pin_fn()
        if self.entered_pin == target:
            self.pin_err_lbl.setText("")
            self.on_unlock()
        elif len(self.entered_pin) >= len(target):
            self.pin_err_lbl.setText(self.tr_fn("pin_wrong"))
            self.entered_pin = ""
            QTimer.singleShot(250, lambda: self.pin_dots_lbl.setText(""))

    def set_clock_style(self, center: bool):
        self.top_spacer.setVisible(center)

    def paintEvent(self, event):
        p = QPainter(self)
        blur_pm = self.get_bg_blur()
        if blur_pm is not None and not blur_pm.isNull():
            p.drawPixmap(0, 0, blur_pm)
        veil = 128 if self.stack.currentIndex() == 1 else 82
        p.fillRect(0, 0, self.width(), self.height(), QColor(10, 14, 26, veil))
        p.end()

    def mousePressEvent(self, event):
        if self.stack.currentIndex() != 0:
            return
        if self.swipe_anim is not None:
            try:
                self.swipe_anim.stop()
            except Exception:
                pass
            self.swipe_anim = None
        self.start_y = event.globalPosition().y()

    def mouseMoveEvent(self, event):
        if self.start_y is None or self.stack.currentIndex() != 0:
            return
        dy = max(0.0, self.start_y - event.globalPosition().y())
        self.move(0, int(-dy * 0.85))
        op = max(0.25, 1.0 - dy / 420.0)
        self.on_drag_opacity(op)

    def mouseReleaseEvent(self, event):
        if self.start_y is None or self.stack.currentIndex() != 0:
            return
        dy = self.start_y - event.globalPosition().y()
        self.start_y = None
        if dy > 75:
            pin = self.get_pin_fn()
            if pin:
                self._snap_back(show_pin=True)
            else:
                self.on_unlock()
        else:
            self._snap_back(show_pin=False)

    def _snap_back(self, show_pin: bool):
        self.on_drag_opacity(1.0)
        anim = QPropertyAnimation(self, b"pos", self)
        anim.setDuration(260)
        anim.setStartValue(self.pos())
        anim.setEndValue(QPoint(0, 0))
        anim.setEasingCurve(QEasingCurve.Type.OutExpo)
        def done():
            if show_pin:
                self.entered_pin = ""
                self.pin_err_lbl.setText("")
                self.pin_dots_lbl.setText("")
                self.pin_prompt_lbl.setText(self.tr_fn("pin_enter"))
                self.stack.setCurrentIndex(1)
                self.update()
        anim.finished.connect(done)
        self.swipe_anim = anim
        anim.start()

class _RecentsStackView(QWidget):
    """iOS-style horizontal stacked card switcher with finger/mouse drag scrolling and swipe-up to close."""

    def __init__(self, on_open, on_kill, empty_text_fn, parent=None):
        super().__init__(parent)
        self.on_open = on_open
        self.on_kill = on_kill
        self.empty_text_fn = empty_text_fn
        self.cards = []
        self._scroll_pos = 0.0
        self._snap_anim = None
        self._drag_mode = ""
        self._press_pos = QPointF()
        self._last_pos = QPointF()
        self._press_scroll = 0.0
        self._card_lift_y = 0.0
        self._active_lift_idx = -1
        self._hit_rects = []
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def get_scroll_pos(self) -> float:
        return self._scroll_pos

    def set_scroll_pos(self, v: float):
        mx = max(0.0, float(len(self.cards) - 1))
        self._scroll_pos = max(-0.35, min(mx + 0.35, float(v)))
        self.update()

    scrollPos = pyqtProperty(float, get_scroll_pos, set_scroll_pos)

    def set_cards(self, cards: list):
        self.cards = cards
        mx = max(0.0, float(len(self.cards) - 1))
        self._scroll_pos = max(0.0, min(mx, self._scroll_pos))
        self._card_lift_y = 0.0
        self._active_lift_idx = -1
        self.update()

    def _animate_scroll_to(self, target: float):
        if self._snap_anim is not None:
            try:
                self._snap_anim.stop()
            except Exception:
                pass
        mx = max(0.0, float(len(self.cards) - 1))
        target = max(0.0, min(mx, float(target)))
        a = QPropertyAnimation(self, b"scrollPos", self)
        a.setDuration(260)
        a.setStartValue(self._scroll_pos)
        a.setEndValue(target)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._snap_anim = a
        a.start()

    def wheelEvent(self, event):
        if not self.cards:
            return
        delta = event.angleDelta().y() or event.angleDelta().x()
        step = -1 if delta > 0 else 1
        cur = round(self._scroll_pos)
        self._animate_scroll_to(cur + step)
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self._snap_anim is not None:
                try:
                    self._snap_anim.stop()
                except Exception:
                    pass
            self._press_pos = event.position()
            self._last_pos = event.position()
            self._press_scroll = self._scroll_pos
            self._drag_mode = ""
            self._card_lift_y = 0.0
            self._active_lift_idx = -1
            for idx, crect, _ in reversed(self._hit_rects):
                if crect.contains(event.position().toPoint()):
                    self._active_lift_idx = idx
                    break
            event.accept()

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton) or not self.cards:
            return
        dx = event.position().x() - self._press_pos.x()
        dy = event.position().y() - self._press_pos.y()
        if not self._drag_mode:
            if abs(dx) > 8 or abs(dy) > 8:
                if abs(dy) > abs(dx) * 1.25 and self._active_lift_idx >= 0 and dy < 0:
                    self._drag_mode = "vert"
                else:
                    self._drag_mode = "horiz"
        if self._drag_mode == "horiz":
            self.set_scroll_pos(self._press_scroll - dx / 130.0)
        elif self._drag_mode == "vert":
            self._card_lift_y = min(0.0, dy)
            self.update()
        self._last_pos = event.position()
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        dy = event.position().y() - self._press_pos.y()
        if self._drag_mode == "vert" and self._active_lift_idx >= 0:
            if dy < -65 and 0 <= self._active_lift_idx < len(self.cards):
                vk = self.cards[self._active_lift_idx]["vkey"]
                self._card_lift_y = 0.0
                self._active_lift_idx = -1
                self.on_kill(vk)
                return
            self._card_lift_y = 0.0
            self._active_lift_idx = -1
            self.update()
            return
        if self._drag_mode == "horiz":
            self._animate_scroll_to(round(self._scroll_pos))
            return
        pt = event.position().toPoint()
        for idx, crect, xrect in reversed(self._hit_rects):
            if xrect.contains(pt):
                self.on_kill(self.cards[idx]["vkey"])
                return
            if crect.contains(pt):
                c = self.cards[idx]
                self.on_open(c["vkey"], c["info"], c["btn"])
                return
        event.accept()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self._hit_rects = []
        if not self.cards:
            p.setPen(QColor(255, 255, 255, 190))
            p.setFont(QFont("Sans", 13))
            p.drawText(QRect(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, self.empty_text_fn())
            p.end()
            return

        base_cw = min(int(w * 0.68), 252)
        base_ch = min(int(h * 0.78), 430)
        order = sorted(range(len(self.cards)), key=lambda i: abs(i - self._scroll_pos), reverse=True)
        for idx in order:
            off = idx - self._scroll_pos
            if abs(off) > 2.6:
                continue
            scale = max(0.74, 1.0 - abs(off) * 0.10)
            cw = int(base_cw * scale)
            ch = int(base_ch * scale)
            cx = int(w * 0.50 + off * (base_cw * 0.36))
            cy = int(h * 0.53)
            if idx == self._active_lift_idx and self._card_lift_y < 0:
                cy += int(self._card_lift_y)
            rx = cx - cw // 2
            ry = cy - ch // 2
            alpha = max(0.32, 1.0 - abs(off) * 0.24)
            if idx == self._active_lift_idx and self._card_lift_y < 0:
                alpha *= max(0.25, 1.0 + self._card_lift_y / 180.0)

            p.save()
            p.setOpacity(alpha)
            card = self.cards[idx]

            hdr_y = ry - 32
            if not card["icon_pm"].isNull():
                p.drawPixmap(QRect(rx + 2, hdr_y, 24, 24), card["icon_pm"])
            p.setPen(QColor("#f3f6ff"))
            p.setFont(QFont("Sans", 11, QFont.Weight.Bold))
            p.drawText(QRect(rx + 32, hdr_y, cw - 60, 24), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, card["title"])

            x_rect = QRect(rx + cw - 24, hdr_y + 1, 22, 22)
            p.setBrush(QColor(224, 49, 90, 220))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(x_rect)
            p.setPen(QPen(QColor("#ffffff"), 1.6))
            p.drawLine(x_rect.left() + 6, x_rect.top() + 6, x_rect.right() - 6, x_rect.bottom() - 6)
            p.drawLine(x_rect.right() - 6, x_rect.top() + 6, x_rect.left() + 6, x_rect.bottom() - 6)

            crect = QRect(rx, ry, cw, ch)
            path = QPainterPath()
            path.addRoundedRect(QRectF(crect), 20.0, 20.0)
            p.save()
            p.setClipPath(path)
            snap = card["snap_pm"]
            if snap is not None and not snap.isNull():
                p.drawPixmap(crect, snap)
            else:
                p.fillRect(crect, QColor(18, 22, 34))
                if not card["icon_pm"].isNull():
                    p.drawPixmap(QRect(cx - 28, cy - 28, 56, 56), card["icon_pm"])
            p.restore()
            p.setPen(QPen(QColor(56, 226, 199, 190) if card["is_bg"] else QColor(255, 255, 255, 110), 1.6))
            p.drawPath(path)
            p.restore()
            self._hit_rects.append((idx, crect, x_rect))
        p.end()


class _AnimSnapCard(QWidget):
    """Lightweight 60-FPS GPU/Painter proxy card: squircle background morphs without stretching icon."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.app_pm = QPixmap()
        self.icon_pm = QPixmap()
        self.icon_alpha = 0.0
        self.icon_rot = 0.0
        self.icon_fixed_side = 52
        self.is_closing = False
        self.anim_start_ms = 0.0
        self.anim_dur_ms = 400.0
        self.radius = 22.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 2 or h < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath()
        r = min(self.radius, w / 2.0, h / 2.0)
        path.addRoundedRect(QRectF(0, 0, w, h), r, r)
        p.setClipPath(path)

        p.fillRect(0, 0, w, h, QColor(20, 24, 36))
        ia = max(0.0, min(1.0, self.icon_alpha))
        if not self.app_pm.isNull():
            app_op = max(0.0, min(1.0, 1.0 - ia))
            if app_op > 0.01:
                p.save()
                p.setOpacity(app_op)
                p.drawPixmap(QRect(0, 0, w, h), self.app_pm)
                p.restore()
        if ia > 0.01 and not self.icon_pm.isNull():
            p.save()
            p.setOpacity(ia)
            p.fillRect(0, 0, w, h, QColor(22, 26, 40, int(185 * ia)))
            size_fac = _parse_icon_size_factor(HYPEROS_ANIM_CONFIG.get("sizeIconOpening", "100%"))
            base_side = min(w, h) * 0.78
            side = max(28, int(min(max(w, h), base_side * size_fac)))
            ix = (w - side) // 2
            pos_mode = str(HYPEROS_ANIM_CONFIG.get("positionIconOpening", "top")).strip().lower()
            if pos_mode == "top":
                iy = max(0, min(h - side, int((h - side) * 0.18)))
            elif pos_mode == "bottom":
                iy = max(0, min(h - side, int((h - side) * 0.82)))
            else:
                iy = (h - side) // 2
            p.drawPixmap(QRect(ix, iy, side, side), self.icon_pm)
            p.restore()
        p.end()





def _yurios_wifi_interfaces():
    import shutil, subprocess
    ifaces = []
    if not shutil.which("ip"):
        return ifaces
    try:
        out = subprocess.check_output(["ip", "-o", "link", "show"], text=True, stderr=subprocess.DEVNULL, timeout=4)
        for line in out.splitlines():
            parts = line.split(":")
            if len(parts) < 2:
                continue
            name = parts[1].strip().split("@")[0]
            if name.startswith(("wlan", "wlp", "wl")):
                state = "UP" if "state UP" in line else ("DOWN" if "state DOWN" in line else "UNKNOWN")
                ifaces.append((name, state))
    except Exception:
        pass
    return ifaces

def _yurios_wifi_rfkill_blocked():
    import shutil, subprocess
    if not shutil.which("rfkill"):
        return False
    try:
        out = subprocess.check_output(["rfkill", "list", "wifi"], text=True, stderr=subprocess.DEVNULL, timeout=4)
        low = out.lower()
        return ("soft blocked: yes" in low) or ("hard blocked: yes" in low)
    except Exception:
        return False

def _yurios_wifi_set_link(enable: bool):
    import shutil, subprocess
    if enable and shutil.which("rfkill"):
        try:
            subprocess.Popen(["rfkill", "unblock", "wifi"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    if not shutil.which("ip"):
        return
    for name, _ in _yurios_wifi_interfaces():
        try:
            subprocess.Popen(["ip", "link", "set", name, "up" if enable else "down"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

def _yurios_wifi_scan():
    import shutil, subprocess
    nets = []
    nmcli_bin = shutil.which("nmcli") or next((p for p in ("/usr/sbin/nmcli", "/usr/bin/nmcli") if os.path.exists(p)), None)
    if nmcli_bin:
        try:
            out = subprocess.check_output([nmcli_bin, "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes"], text=True, stderr=subprocess.DEVNULL, timeout=8)
            seen = set()
            for line in out.splitlines():
                parts = line.split(":")
                ssid = (parts[0] if parts else "").strip()
                if not ssid or ssid in seen:
                    continue
                seen.add(ssid)
                sig = parts[1].strip() if len(parts) > 1 else "?"
                sec = parts[2].strip() if len(parts) > 2 else ""
                nets.append((ssid, sig, sec))
            return nets
        except Exception as e:
            _yurios_net_log(f"WIFI_SCAN_ERR: {e}")
            pass
    if not nmcli_bin:
        _yurios_net_log("WIFI_SCAN_WARN: nmcli not found")
    return nets

def _yurios_net_log(msg: str):
    try:
        import time
        from pathlib import Path
        base = Path(globals().get("DATA_DIR") or globals().get("BASE_DIR") or Path.home() / ".local/share/yuriui")
        base.mkdir(parents=True, exist_ok=True)
        log_path = base / "yurios_net.log"
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with log_path.open("a", encoding="utf-8", errors="ignore") as lf:
            lf.write(f"[{ts}] {msg}\n")
    except Exception:
        pass

def _yurios_bt_status() -> tuple[str, bool]:
    import shutil, subprocess
    from pathlib import Path
    rf_blocked = False
    if shutil.which("rfkill"):
        try:
            out = subprocess.check_output(["rfkill", "list", "bluetooth"], text=True, stderr=subprocess.DEVNULL, timeout=3)
            low = out.lower()
            rf_blocked = ("soft blocked: yes" in low) or ("hard blocked: yes" in low)
        except Exception:
            pass
    hci_up = Path("/sys/class/bluetooth").is_dir() and any(Path("/sys/class/bluetooth").iterdir())
    svc_active = False
    if shutil.which("systemctl"):
        try:
            r = subprocess.run(["systemctl", "is-active", "bluetooth.service"], capture_output=True, text=True, timeout=3)
            svc_active = (r.stdout.strip() == "active")
        except Exception:
            pass
    parts = []
    parts.append("hci:ok" if hci_up else "hci:none")
    parts.append("svc:active" if svc_active else "svc:inactive")
    if rf_blocked:
        parts.append("rfkill")
    return " | ".join(parts), (hci_up and svc_active and not rf_blocked)

def _yurios_wifi_connect(ssid: str, password: str = ""):
    import shutil, subprocess
    ifaces = _yurios_wifi_interfaces()
    if not ifaces:
        msg = "no wifi interface (wlan0/wlp*) detected; check firmware/driver"
        _yurios_net_log(f"WIFI_CONNECT_FAIL ssid={ssid}: {msg}")
        return False, msg
    if _yurios_wifi_rfkill_blocked():
        _yurios_wifi_set_link(True)
    if shutil.which("nmcli"):
        cmd = ["nmcli", "dev", "wifi", "connect", ssid]
        if password:
            cmd += ["password", password]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=18)
            detail = (res.stdout or res.stderr or "").strip() or f"rc={res.returncode}"
            if res.returncode == 0:
                _yurios_net_log(f"WIFI_CONNECT_OK ssid={ssid}: {detail}")
                return True, detail
            _yurios_net_log(f"WIFI_CONNECT_FAIL ssid={ssid}: {detail}")
            return False, f"nmcli: {detail}"
        except Exception as e:
            _yurios_net_log(f"WIFI_CONNECT_ERR ssid={ssid}: {e}")
            return False, f"nmcli error: {e}"
    _yurios_net_log(f"WIFI_CONNECT_FAIL ssid={ssid}: nmcli not available")
    return False, "nmcli not available"



def _yuriui_run_runtime_app(kind: str, script_path: str, input_text: str = "", window_id: int | None = None):
    """Run Pygame, Tkinter, or simple stdin/stdout Python apps under YuriUI 26.6.2."""
    import os, subprocess, sys
    kind = (kind or "stdio").strip().lower()
    env = os.environ.copy()
    env.setdefault("YURIOS", "1")
    if window_id:
        env["YURIUI_WINDOW_ID"] = str(int(window_id))
        env.setdefault("SDL_WINDOWID", str(int(window_id)))
    if kind == "pygame":
        env.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        return subprocess.run([sys.executable, script_path], env=env, capture_output=True, text=True, timeout=60)
    if kind == "tkinter":
        if env.get("DISPLAY") and window_id:
            env["YURIUI_TK_PARENT_WID"] = str(int(window_id))
        return subprocess.run([sys.executable, script_path], env=env, capture_output=True, text=True, timeout=60)
    return subprocess.run(
        [sys.executable, script_path],
        env=env,
        input=input_text,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _yuriui_launch_embedded_app(script_path: str, parent_widget=None, stdin_lines: list[str] | None = None):
    """Run console (input/print), Tkinter, or PyQt6 apps inside YuriUI without rewriting source code."""
    import os, subprocess, sys
    from pathlib import Path

    p = Path(script_path)
    if not p.is_file():
        return False, f"script not found: {script_path}"
    src = p.read_text(encoding="utf-8", errors="replace")
    env = os.environ.copy()
    env.setdefault("YURIOS", "1")

    # 1. Tkinter app: embed via X11 container winId if available
    if "tkinter" in src or "tk.Tk(" in src:
        wid = ""
        if parent_widget is not None and hasattr(parent_widget, "winId"):
            try:
                wid = str(int(parent_widget.winId()))
            except Exception:
                wid = ""
        if wid and env.get("DISPLAY"):
            env["YURIUI_TK_PARENT_WID"] = wid
        try:
            proc = subprocess.Popen([sys.executable, str(p)], env=env)
            return True, f"tkinter pid={proc.pid}"
        except Exception as e:
            return False, f"tkinter launch failed: {e}"

    # 2. Console input/print app: feed stdin_lines and capture output
    if "input(" in src:
        payload = "\n".join(stdin_lines or []) + ("\n" if stdin_lines else "")
        try:
            res = subprocess.run(
                [sys.executable, str(p)],
                env=env,
                input=payload,
                capture_output=True,
                text=True,
                timeout=30,
            )
            out = (res.stdout or "") + (("\nERR:\n" + res.stderr) if res.stderr else "")
            return res.returncode == 0, out.strip()
        except Exception as e:
            return False, f"console run failed: {e}"

    # 3. Fallback to existing runtime runner
    res = _yuriui_run_runtime_app("stdio", str(p), "\n".join(stdin_lines or []))
    return res.returncode == 0, (res.stdout or res.stderr or "").strip()

def _detect_yuriui_rendering_info() -> tuple[str, str]:
    """Return (backend_label, criteria_reason) for OpenGL/EGL/Vulkan/Mesa detection."""
    import os, shutil, subprocess
    from pathlib import Path

    env_sw = os.environ.get("LIBGL_ALWAYS_SOFTWARE", "").strip().lower() in ("1", "true", "yes")
    env_hints = " ".join(
        str(os.environ.get(k, "")).lower()
        for k in ("LIBGL_ALWAYS_SOFTWARE", "QT_QUICK_BACKEND", "MESA_LOADER_DRIVER_OVERRIDE", "QT_XCB_GL_INTEGRATION")
    )
    if env_sw or any(sw in env_hints for sw in ("llvmpipe", "softpipe", "swiftshader")):
        return "CPU", "env software-rasterizer override"

    drm_drivers = []
    drm_root = Path("/sys/class/drm")
    if drm_root.is_dir():
        for p in drm_root.glob("card*-*/device/uevent"):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore").lower()
                for drv in ("msm", "freedreno", "panfrost", "lima", "amdgpu", "nouveau", "i915", "xe", "virtio"):
                    if f"driver={drv}" in txt and drv not in drm_drivers:
                        drm_drivers.append(drv)
            except Exception:
                pass

    egl_gpu = None
    if shutil.which("eglinfo"):
        try:
            out = subprocess.check_output(["eglinfo", "-B"], text=True, stderr=subprocess.DEVNULL, timeout=3)
            low = out.lower()
            if any(sw in low for sw in ("llvmpipe", "softpipe", "lavapipe", "swiftshader")):
                return "CPU", "eglinfo reports software rasterizer"
            for line in out.splitlines():
                if "renderer" in line.lower() and ":" in line:
                    egl_gpu = line.split(":", 1)[1].strip()
                    break
        except Exception:
            pass

    if shutil.which("glxinfo"):
        try:
            out = subprocess.check_output(["glxinfo", "-B"], text=True, stderr=subprocess.DEVNULL, timeout=3)
            low = out.lower()
            for sw in ("llvmpipe", "softpipe", "lavapipe", "swiftshader", "software rasterizer"):
                if sw in low:
                    return "CPU", f"glxinfo software ({sw})"
            for line in out.splitlines():
                if "renderer string:" in line.lower():
                    renderer = line.split(":", 1)[1].strip()
                    return "GPU", f"OpenGL/GLX: {renderer}"
        except Exception:
            pass

    if shutil.which("vulkaninfo"):
        try:
            out = subprocess.check_output(["vulkaninfo", "--summary"], text=True, stderr=subprocess.DEVNULL, timeout=4)
            low = out.lower()
            for drv in ("turnip", "freedreno", "radv", "anv", "nvvk", "panvk"):
                if drv in low:
                    return "GPU (Vulkan)", f"Vulkan ICD: {drv}"
            if "lavapipe" in low:
                return "CPU", "Vulkan lavapipe software ICD"
        except Exception:
            pass

    mesa_drv = os.environ.get("MESA_LOADER_DRIVER_OVERRIDE", "").strip().lower()
    if mesa_drv in ("msm", "freedreno", "turnip", "iris", "radeonsi", "nouveau", "panfrost"):
        if drm_drivers or Path("/dev/dri/renderD128").exists():
            return "GPU (EGL/Mesa)", f"Mesa override={mesa_drv}, DRM={','.join(drm_drivers) or 'renderD128'}"

    if egl_gpu:
        return "GPU (EGL)", f"EGL renderer: {egl_gpu}"

    if drm_drivers:
        return "GPU (DRM)", f"DRM driver: {','.join(drm_drivers)}"

    return "CPU", "no GPU/EGL/Vulkan/DRM driver detected"


def _detect_yuriui_rendering_backend() -> str:
    """Detect whether rendering uses CPU (llvmpipe/softpipe/swiftshader) or GPU."""
    backend, _ = _detect_yuriui_rendering_info()
    return backend




def _yurios_systemctl_power(action: str):
    """Execute poweroff or reboot via systemctl on YuriOS."""
    import shutil, subprocess
    cmd_action = "poweroff" if action == "poweroff" else "reboot"
    if shutil.which("systemctl"):
        try:
            subprocess.Popen(
                ["systemctl", cmd_action],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            return True
        except Exception:
            return False
    return False

def _yurios_check_vulkan_turnip() -> tuple[bool, str]:
    """Verify Vulkan/Turnip ICD availability before enabling Zink."""
    import os, shutil, subprocess
    from pathlib import Path

    icd_env = os.environ.get("VK_ICD_FILENAMES", "").strip()
    candidates = []
    if icd_env:
        candidates.extend(p.strip() for p in icd_env.split(":") if p.strip())
    candidates.extend([
        "/etc/vulkan/icd.d/freedreno_icd.aarch64.json",
        "/opt/turnip/freedreno_icd.json",
    ])
    icd_path = next((p for p in candidates if Path(p).is_file()), "")
    if not icd_path:
        return False, "no Turnip/Vulkan ICD found"

    if shutil.which("vulkaninfo"):
        try:
            env = os.environ.copy()
            env.setdefault("VK_ICD_FILENAMES", icd_path)
            out = subprocess.check_output(["vulkaninfo", "--summary"], env=env, text=True, stderr=subprocess.DEVNULL, timeout=4)
            low = out.lower()
            if "lavapipe" in low and not any(k in low for k in ("turnip", "freedreno")):
                return False, "vulkaninfo reports lavapipe only"
            return True, f"icd:{icd_path}"
        except Exception:
            pass
    return True, f"icd:{icd_path}"


def _configure_yurios_zink_backend(dpi_cfg: dict | None = None) -> str:
    """Configure Zink (gl_backend: 'zink') with safe fallback to EGL/Mesa or software."""
    import os
    from pathlib import Path

    cfg = dpi_cfg if isinstance(dpi_cfg, dict) else {}
    backend = str(cfg.get("gl_backend", os.environ.get("YURIUI_GL_BACKEND", "auto")) or "auto").strip().lower()
    if backend != "zink":
        return backend

    if os.environ.get("LIBGL_ALWAYS_SOFTWARE", "").strip() == "1":
        os.environ.setdefault("MESA_LOADER_DRIVER_OVERRIDE", "llvmpipe")
        return "software"

    ok, reason = _yurios_check_vulkan_turnip()
    if not ok:
        os.environ.setdefault("QT_XCB_GL_INTEGRATION", "xcb_egl")
        os.environ.setdefault("MESA_LOADER_DRIVER_OVERRIDE", "msm")
        return f"egl_fallback ({reason})"

    if not os.environ.get("VK_ICD_FILENAMES"):
        for cand in ("/etc/vulkan/icd.d/freedreno_icd.aarch64.json", "/opt/turnip/freedreno_icd.json"):
            if Path(cand).is_file():
                os.environ["VK_ICD_FILENAMES"] = cand
                break

    os.environ["MESA_LOADER_DRIVER_OVERRIDE"] = "zink"
    os.environ.setdefault("GALLIUM_DRIVER", "zink")
    os.environ.setdefault("QT_XCB_GL_INTEGRATION", "xcb_egl")
    os.environ.setdefault("QT_OPENGL", "desktop")
    return f"zink ({reason})"

def _configure_yurios_gpu_env():
    """Configure non-intrusive OpenGL/EGL/Vulkan hints for YuriOS without forcing software fallback."""
    import os
    from pathlib import Path
    if os.environ.get("LIBGL_ALWAYS_SOFTWARE", "").strip() == "1":
        return
    if os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        os.environ.setdefault("QT_XCB_GL_INTEGRATION", "xcb_egl")
    drm_root = Path("/sys/class/drm")
    has_render = Path("/dev/dri/renderD128").exists()
    has_msm = has_render and drm_root.is_dir() and any(
        "msm" in p.read_text(encoding="utf-8", errors="ignore").lower()
        for p in drm_root.glob("card*-*/device/uevent")
    )
    has_adreno_fw = Path("/lib/firmware/qcom/a630_sqe.fw").is_file()
    if has_msm or has_adreno_fw:
        os.environ.setdefault("MESA_LOADER_DRIVER_OVERRIDE", "msm")
        os.environ.setdefault("GALLIUM_DRIVER", "freedreno")
        os.environ.setdefault("DRI_PRIME", "0")
        os.environ.setdefault("TU_DEBUG", "noconform")
    turnip_icd = Path("/opt/turnip/freedreno_icd.json")
    if turnip_icd.is_file():
        os.environ.setdefault("VK_ICD_FILENAMES", str(turnip_icd))
        ld_path = os.environ.get("LD_LIBRARY_PATH", "")
        if "/opt/turnip" not in ld_path.split(":"):
            os.environ["LD_LIBRARY_PATH"] = "/opt/turnip" + (f":{ld_path}" if ld_path else "")
    os.environ.setdefault("QT_OPENGL", "desktop")
    flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
    for fl in (
        "--ignore-gpu-blocklist",
        "--enable-gpu-rasterization",
        "--enable-zero-copy",
        "--enable-oop-rasterization",
        "--use-gl=angle",
        "--use-angle=gles-egl",
        "--enable-features=Vulkan",
    ):
        if fl not in flags:
            flags = (flags + " " + fl).strip()
    if flags:
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = flags


def _read_yurios_battery():
    """Return (percent_or_None, charging_bool) from Linux sysfs / power_supply."""
    from pathlib import Path
    ps_root = Path("/sys/class/power_supply")
    if not ps_root.is_dir():
        return None, False
    try:
        entries = sorted(ps_root.iterdir(), key=lambda p: (0 if p.name.lower().startswith("bat") else 1, p.name))
        for bat in entries:
            if not bat.is_dir():
                continue
            btype = ""
            t_file = bat / "type"
            if t_file.is_file():
                btype = t_file.read_text(encoding="utf-8", errors="ignore").strip().lower()
            if btype and btype != "battery" and not bat.name.lower().startswith("bat"):
                continue
            pct = None
            cap_file = bat / "capacity"
            if cap_file.is_file():
                try:
                    pct = max(0, min(100, int(float(cap_file.read_text(encoding="utf-8", errors="ignore").strip()))))
                except Exception:
                    pct = None
            if pct is None:
                for cur_n, full_n in (("energy_now", "energy_full"), ("charge_now", "charge_full")):
                    cur_f, full_f = bat / cur_n, bat / full_n
                    if cur_f.is_file() and full_f.is_file():
                        try:
                            cur_v = float(cur_f.read_text(encoding="utf-8", errors="ignore").strip())
                            full_v = float(full_f.read_text(encoding="utf-8", errors="ignore").strip())
                            if full_v > 0:
                                pct = max(0, min(100, int(round(cur_v * 100.0 / full_v))))
                                break
                        except Exception:
                            pass
            if pct is None:
                continue
            status = ""
            st_file = bat / "status"
            if st_file.is_file():
                status = st_file.read_text(encoding="utf-8", errors="ignore").strip().lower()
            charging = status in ("charging", "full")
            return pct, charging
    except Exception:
        pass
    return None, False

def is_yurios_fullscreen() -> bool:
    if any(a in sys.argv[1:] for a in ("--windowed", "-w")):
        return False
    if any(a in sys.argv[1:] for a in ("--yurios", "--fullscreen", "-f")):
        return True
    if os.environ.get("YURIOS", "").strip().lower() in ("1", "true", "yes"):
        return True
    if os.environ.get("YURIUI_FULLSCREEN", "").strip().lower() in ("1", "true", "yes"):
        return True
    if os.path.exists("/etc/yurios-release"):
        return True
    if bool(load_dpi_config().get("fullscreen", False)):
        return True
    return False




import fcntl
import struct


def _probe_gamepad(fd: int, idx: int) -> tuple[bool, bool]:
    """Return (is_real_gamepad, is_xbox_layout)."""
    is_xbox = False
    try:
        sys_name_p = f"/sys/class/input/js{idx}/device/name"
        if os.path.exists(sys_name_p):
            dev_name = Path(sys_name_p).read_text(encoding="utf-8", errors="ignore").strip().lower()
            if any(bad in dev_name for bad in ("accelerometer", "lis3lv02dl", "gyro", "touchpad", "mouse", "keyboard")):
                return False, False
            if any(xb in dev_name for xb in ("xbox", "x-box", "microsoft", "xinput")):
                is_xbox = True
        buf = bytearray(1)
        fcntl.ioctl(fd, 0x80016A12, buf)
        if buf[0] < 4:
            return False, False
    except Exception:
        pass
    return True, is_xbox


class LinuxGamepadPoller(QObject):
    """Zero-dependency Linux /dev/input/js* multi-device poller + Right Stick mouse & L2/R2 click."""

    action = pyqtSignal(str)
    mouse_delta = pyqtSignal(float, float)
    status_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._fds = {}
        self._axes = {}
        self._is_xbox = {}
        self._trig_down = {}
        self._last_dir = ""
        self._last_dir_ms = 0.0
        self._scan_ms = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(16)
        self._scan_devices()

    def is_connected(self) -> bool:
        return bool(self._fds)

    def _scan_devices(self):
        had = bool(self._fds)
        for idx in range(8):
            path = f"/dev/input/js{idx}"
            if path in self._fds:
                continue
            if os.path.exists(path):
                try:
                    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
                    ok, is_xb = _probe_gamepad(fd, idx)
                    if not ok:
                        os.close(fd)
                        continue
                    self._fds[path] = fd
                    self._axes[path] = {}
                    self._is_xbox[path] = is_xb
                except Exception:
                    pass
        has_now = bool(self._fds)
        if has_now != had:
            self.status_changed.emit(has_now)

    def _close_path(self, path: str):
        fd = self._fds.pop(path, None)
        self._axes.pop(path, None)
        self._is_xbox.pop(path, None)
        if fd is not None:
            try:
                os.close(fd)
            except Exception:
                pass
        if not self._fds:
            self.status_changed.emit(False)

    def _emit_dir(self, d: str, now_ms: float):
        if not d:
            self._last_dir = ""
            return
        if d != self._last_dir or (now_ms - self._last_dir_ms) >= 180.0:
            self._last_dir = d
            self._last_dir_ms = now_ms
            self.action.emit(d)

    def _poll(self):
        now_ms = time.monotonic() * 1000.0
        if (now_ms - self._scan_ms) >= 1500.0:
            self._scan_ms = now_ms
            self._scan_devices()
        if not self._fds:
            return

        held_any = ""
        rmx, rmy = 0.0, 0.0
        for path in list(self._fds.keys()):
            fd = self._fds.get(path)
            if fd is None:
                continue
            axes = self._axes.setdefault(path, {})
            is_xb = self._is_xbox.get(path, False)
            rx_ax, ry_ax = (3, 4) if is_xb else (2, 3)

            while True:
                try:
                    raw = os.read(fd, 8)
                except BlockingIOError:
                    break
                except OSError:
                    self._close_path(path)
                    break
                if len(raw) < 8:
                    break
                _ts, val, ev_type, num = struct.unpack("IhBB", raw)
                base_type = ev_type & ~0x80
                is_init = bool(ev_type & 0x80)
                if base_type == 2:
                    if is_init:
                        continue
                    axes[num] = val
                    if is_xb and num in (2, 5):
                        tkey = f"{path}:{num}"
                        if val > 12000 and not self._trig_down.get(tkey, False):
                            self._trig_down[tkey] = True
                            self.action.emit("click")
                        elif val <= 8000:
                            self._trig_down[tkey] = False
                    if num in (0, 6) or (not is_xb and num == 4):
                        if val < -18000:
                            self._emit_dir("left", now_ms)
                        elif val > 18000:
                            self._emit_dir("right", now_ms)
                    elif num in (1, 7) or (not is_xb and num == 5):
                        if val < -18000:
                            self._emit_dir("up", now_ms)
                        elif val > 18000:
                            self._emit_dir("down", now_ms)
                elif base_type == 1 and not is_init and val == 1:
                    if num == 0:
                        self.action.emit("confirm")
                    elif num == 1:
                        self.action.emit("back")
                    elif num in (6, 7):
                        self.action.emit("click")
                    elif num in (8, 10, 12):
                        self.action.emit("home")
                    elif num == 13:
                        self._emit_dir("up", now_ms)
                    elif num == 14:
                        self._emit_dir("down", now_ms)
                    elif num == 15:
                        self._emit_dir("left", now_ms)
                    elif num == 16:
                        self._emit_dir("right", now_ms)

            ax = axes.get(6, 0) or (axes.get(4, 0) if not is_xb else 0) or axes.get(0, 0)
            ay = axes.get(7, 0) or (axes.get(5, 0) if not is_xb else 0) or axes.get(1, 0)
            if ax < -18000:
                held_any = "left"
            elif ax > 18000:
                held_any = "right"
            elif ay < -18000:
                held_any = "up"
            elif ay > 18000:
                held_any = "down"

            rx_v = axes.get(rx_ax, 0)
            ry_v = axes.get(ry_ax, 0)
            if abs(rx_v) > 4500:
                rmx += (rx_v / 32767.0) * 11.5
            if abs(ry_v) > 4500:
                rmy += (ry_v / 32767.0) * 11.5

        if held_any and (now_ms - self._last_dir_ms) >= 180.0:
            self._emit_dir(held_any, now_ms)
        elif not held_any:
            self._last_dir = ""

        if abs(rmx) > 0.1 or abs(rmy) > 0.1:
            self.mouse_delta.emit(rmx, rmy)

    def stop(self):
        self._timer.stop()
        for path in list(self._fds.keys()):
            self._close_path(path)


class _PadCursorOverlay(QWidget):
    """Virtual mouse pointer controlled by the gamepad Right Stick inside third-party apps."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(26, 26)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        poly = QPainterPath()
        poly.moveTo(3, 2)
        poly.lineTo(20, 13)
        poly.lineTo(12, 15)
        poly.lineTo(9, 23)
        poly.closeSubpath()
        p.setBrush(QColor(255, 255, 255, 240))
        p.setPen(QPen(QColor(24, 34, 62, 230), 1.8))
        p.drawPath(poly)
        p.end()


class _XmbColdBootOverlay(QWidget):
    """PS3-style Cold Boot startup splash: YuriUI - Imaginated Power."""

    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self._start_ms = time.monotonic() * 1000.0
        self._total_ms = 2700.0
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

    def _tick(self):
        elapsed = time.monotonic() * 1000.0 - self._start_ms
        self._phase += 0.036
        if elapsed >= self._total_ms:
            self._timer.stop()
            self.hide()
            self.finished.emit()
            return
        self.update()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 10 or h < 10:
            return
        elapsed = time.monotonic() * 1000.0 - self._start_ms
        t = max(0.0, min(1.0, elapsed / self._total_ms))

        if t < 0.14:
            g_alpha = t / 0.14
        elif t > 0.78:
            g_alpha = max(0.0, 1.0 - (t - 0.78) / 0.22)
        else:
            g_alpha = 1.0

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(g_alpha)

        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor(4, 10, 24))
        bg.setColorAt(0.5, QColor(12, 30, 68))
        bg.setColorAt(1.0, QColor(6, 14, 34))
        p.fillRect(0, 0, w, h, bg)

        for idx, (amp, freq, spd, al) in enumerate((
            (44, 0.0042, 1.2, 42),
            (30, 0.0062, -0.85, 30),
            (54, 0.0028, 0.65, 20),
        )):
            path = QPainterPath()
            cy = h * (0.54 + idx * 0.05)
            path.moveTo(0, h)
            for x in range(0, w + 24, 24):
                y = cy + math.sin(x * freq + self._phase * spd + idx * 1.1) * amp
                path.lineTo(x, y)
            path.lineTo(w, h)
            path.closeSubpath()
            p.fillPath(path, QColor(140, 195, 255, al))

        t_title = max(0.0, min(1.0, (t - 0.08) / 0.28))
        e_title = 1.0 - (1.0 - t_title) ** 3
        title_y = int(h * 0.36 + (1.0 - e_title) * 22)
        p.save()
        p.setOpacity(g_alpha * e_title)
        p.setPen(QColor(246, 250, 255))
        p.setFont(QFont("Sans", 38, QFont.Weight.Bold))
        p.drawText(QRect(0, title_y, w, 58), Qt.AlignmentFlag.AlignCenter, "YuriUI")
        p.restore()

        t_line = max(0.0, min(1.0, (t - 0.20) / 0.26))
        e_line = 1.0 - (1.0 - t_line) ** 3
        line_w = int(220 * e_line)
        if line_w > 2:
            p.save()
            p.setOpacity(g_alpha * e_line * 0.85)
            lg = QLinearGradient((w - line_w) // 2, 0, (w + line_w) // 2, 0)
            lg.setColorAt(0.0, QColor(80, 160, 255, 0))
            lg.setColorAt(0.5, QColor(160, 220, 255, 230))
            lg.setColorAt(1.0, QColor(80, 160, 255, 0))
            p.fillRect((w - line_w) // 2, title_y + 62, line_w, 2, lg)
            p.restore()

        t_sub = max(0.0, min(1.0, (t - 0.26) / 0.30))
        e_sub = 1.0 - (1.0 - t_sub) ** 3
        sub_y = title_y + 72 + int((1.0 - e_sub) * 14)
        p.save()
        p.setOpacity(g_alpha * e_sub)
        p.setPen(QColor(175, 218, 255))
        f_sub = QFont("Sans", 15, QFont.Weight.Medium)
        f_sub.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3.2)
        p.setFont(f_sub)
        p.drawText(QRect(0, sub_y, w, 34), Qt.AlignmentFlag.AlignCenter, "Imaginated Power")
        p.restore()
        p.end()

XMB_I18N = {
    "uk": {
        "installed_desc": "Встановлений застосунок",
        "builtin_desc": "Вбудований застосунок YuriUI",
        "store_title": "Магазин YuriStore",
        "store_sub": "Встановлення ігор та програм",
        "wallet_title": "Гаманець",
        "wallet_sub": "Баланс YP та транзакції",
        "games_store_title": "Магазин ігор (YuriStore)",
        "games_store_sub": "Завантажити сторонні ігри та програми",
        "cat_games": "Ігри",
        "cat_apps": "Застосунки",
        "cat_settings": "Налаштування",
        "open_hint": "Enter / A - Відкрити",
        "controls_hint": "Стрілки: Навігація   |   Enter / A: Відкрити   |   Esc / B: Назад у XMB   |   F10: Режим UI",
        "set_all": ("Усі налаштування", "Головне меню налаштувань"),
        "set_about": ("Про систему", "Версія YuriUI, залізо, статус"),
        "set_lang": ("Мова", "Вибір мови інтерфейсу"),
        "set_apps": ("Застосунки", "Керування встановленими програмами"),
        "set_home": ("Робочий стіл", "Шпалери та оформлення"),
        "set_disp": ("Дисплей і DPI", "Масштаб та прискорення GPU"),
        "set_cc": ("Центр керування", "Налаштування шторки"),
        "set_lock": ("Блокування", "PIN-код і екран блокування"),
        "set_ota": ("Оновлення OTA", "Перевірка та встановлення оновлень"),
        "set_quit": ("Вихід", "Закрити YuriUI"),
    },
    "en": {
        "installed_desc": "Installed app",
        "builtin_desc": "Built-in YuriUI app",
        "store_title": "YuriStore",
        "store_sub": "Install games and apps",
        "wallet_title": "Wallet",
        "wallet_sub": "YP balance and transactions",
        "games_store_title": "Game Store (YuriStore)",
        "games_store_sub": "Download third-party games and apps",
        "cat_games": "Games",
        "cat_apps": "Apps",
        "cat_settings": "Settings",
        "open_hint": "Enter / A - Open",
        "controls_hint": "Arrows: Navigate   |   Enter / A: Open   |   Esc / B: Back to XMB   |   F10: UI Mode",
        "set_all": ("All Settings", "Main settings menu"),
        "set_about": ("About System", "YuriUI version, hardware, status"),
        "set_lang": ("Language", "Interface language"),
        "set_apps": ("Applications", "Manage installed apps"),
        "set_home": ("Home Screen", "Wallpapers and appearance"),
        "set_disp": ("Display & DPI", "Scaling and GPU acceleration"),
        "set_cc": ("Control Center", "Control panel settings"),
        "set_lock": ("Lock Screen", "PIN code and lock screen"),
        "set_ota": ("OTA Updates", "Check and install updates"),
        "set_quit": ("Exit", "Close YuriUI"),
    },
}


class XmbConsoleView(QWidget):
    """PS3 CrossMediaBar (XMB) console interface for TrimUI Smart Pro S and handhelds."""

    def __init__(self, win: "YuriUIWindow", parent=None):
        super().__init__(parent)
        self.win = win
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.cat_idx = 0
        self.item_idx = 0
        self.cat_pos = 0.0
        self.item_pos = 0.0
        self.wave_phase = 0.0
        self.categories = []
        self.refresh_catalog()

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_tick)
        self._anim_timer.start(16)

    def set_paused(self, paused: bool):
        if paused:
            self._anim_timer.stop()
        elif not self._anim_timer.isActive():
            self._anim_timer.start(16)

    def _xt(self) -> dict:
        lang = str(self.win.state.get("lang", "en"))
        return XMB_I18N.get(lang, XMB_I18N["en"])

    def refresh_catalog(self):
        lang = str(self.win.state.get("lang", "en"))
        xt = self._xt()
        all_apps = list(self.win.state.get("apps", []))
        builtin_keys = {"browser", "notes", "calc", "clock", "files"}
        game_items = []
        apps_items = []

        for a in all_apps:
            aid = str(a.get("id", ""))
            name = self.win.display_app_name(a)
            descs = a.get("descs")
            app_desc = descs.get(lang) if isinstance(descs, dict) else None
            if not app_desc:
                app_desc = a.get("desc") or xt["installed_desc"]
            item = {
                "title": name,
                "sub": str(app_desc) if aid not in builtin_keys else xt["builtin_desc"],
                "app_info": a,
                "badge": "APP" if aid not in builtin_keys else aid[:3].upper(),
            }
            if aid in builtin_keys:
                apps_items.append(item)
            else:
                game_items.append(item)

        apps_items.append({"title": xt["store_title"], "sub": xt["store_sub"], "view": "store", "aid": "", "badge": "PKG"})
        apps_items.append({"title": xt["wallet_title"], "sub": xt["wallet_sub"], "view": "wallet", "aid": "", "badge": "YP"})

        if not game_items:
            game_items.append({
                "title": xt["games_store_title"],
                "sub": xt["games_store_sub"],
                "view": "store",
                "aid": "",
                "badge": "GET",
            })

        settings_items = [
            {"title": xt["set_all"][0], "sub": xt["set_all"][1], "settings_idx": 0, "badge": "SET"},
            {"title": xt["set_about"][0], "sub": xt["set_about"][1], "settings_idx": 1, "badge": "INF"},
            {"title": xt["set_lang"][0], "sub": xt["set_lang"][1], "settings_idx": 2, "badge": "LNG"},
            {"title": xt["set_apps"][0], "sub": xt["set_apps"][1], "settings_idx": 3, "badge": "APP"},
            {"title": xt["set_home"][0], "sub": xt["set_home"][1], "settings_idx": 4, "badge": "BG"},
            {"title": xt["set_disp"][0], "sub": xt["set_disp"][1], "settings_idx": 5, "badge": "DSP"},
            {"title": xt["set_cc"][0], "sub": xt["set_cc"][1], "settings_idx": 6, "badge": "CC"},
            {"title": xt["set_lock"][0], "sub": xt["set_lock"][1], "settings_idx": 7, "badge": "PIN"},
            {"title": xt["set_ota"][0], "sub": xt["set_ota"][1], "settings_idx": 8, "badge": "OTA"},
            {"title": xt["set_quit"][0], "sub": xt["set_quit"][1], "action": "quit", "badge": "PWR"},
        ]

        self.categories = [
            {"id": "games", "title": xt["cat_games"], "tag": "GAME", "items": game_items},
            {"id": "apps", "title": xt["cat_apps"], "tag": "APPS", "items": apps_items},
            {"id": "settings", "title": xt["cat_settings"], "tag": "CFG", "items": settings_items},
        ]
        self.cat_idx = max(0, min(self.cat_idx, len(self.categories) - 1))
        cur_items = self.categories[self.cat_idx]["items"]
        self.item_idx = max(0, min(self.item_idx, max(0, len(cur_items) - 1)))

    def move_cat(self, delta: int):
        if not self.categories:
            return
        nxt = max(0, min(len(self.categories) - 1, self.cat_idx + delta))
        if nxt != self.cat_idx:
            self.cat_idx = nxt
            self.item_idx = 0
            self.item_pos = 0.0

    def move_item(self, delta: int):
        if not self.categories:
            return
        items = self.categories[self.cat_idx]["items"]
        if not items:
            return
        self.item_idx = max(0, min(len(items) - 1, self.item_idx + delta))

    def activate_selected(self):
        if not self.categories:
            return
        items = self.categories[self.cat_idx]["items"]
        if not items:
            return
        it = items[self.item_idx]
        act = it.get("action", "")
        if act == "quit":
            self.win.close()
            return
        if "app_info" in it:
            self.win.launch_app(it["app_info"], None)
            return
        if "settings_idx" in it:
            self.win.animate_to_view("settings", None)
            s_idx = int(it["settings_idx"])
            QTimer.singleShot(25, lambda idx=s_idx: self.win._open_settings_page(idx) if hasattr(self.win, "_open_settings_page") else None)
            return
        vkey = it.get("view", "")
        aid = it.get("aid", "")
        if vkey:
            self.win.animate_to_view(vkey, None, app_id=aid)

    def _on_tick(self):
        if not self.isVisible():
            return
        self.wave_phase += 0.025
        self.cat_pos += (self.cat_idx - self.cat_pos) * 0.22
        self.item_pos += (self.item_idx - self.item_pos) * 0.24
        self.update()

    def wheelEvent(self, event):
        dy = event.angleDelta().y()
        if dy > 0:
            self.move_item(-1)
        elif dy < 0:
            self.move_item(1)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        px, py = event.position().x(), event.position().y()
        w, h = self.width(), self.height()
        cat_y = int(h * 0.24)
        base_x = int(w * 0.22)
        cat_step = max(120, int(w * 0.16))
        if abs(py - cat_y) < 42:
            for i in range(len(self.categories)):
                cx = base_x + (i - self.cat_pos) * cat_step
                if abs(px - cx) < 55:
                    if i == self.cat_idx:
                        self.activate_selected()
                    else:
                        self.cat_idx = i
                        self.item_idx = 0
                        self.item_pos = 0.0
                    return
        items = self.categories[self.cat_idx]["items"]
        item_step = 62
        for j in range(len(items)):
            iy = cat_y + 92 + (j - self.item_pos) * item_step
            if abs(py - iy) < 28 and abs(px - base_x) < 260:
                if j == self.item_idx:
                    self.activate_selected()
                else:
                    self.item_idx = j
                return

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 10 or h < 10:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # PS3 XMB deep gradient background
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor(8, 16, 36))
        bg.setColorAt(0.55, QColor(14, 34, 72))
        bg.setColorAt(1.0, QColor(10, 20, 46))
        p.fillRect(0, 0, w, h, bg)

        # Animated PS3-style flowing wave ribbons
        for layer_idx, (amp, freq, spd, alpha) in enumerate((
            (38, 0.0045, 1.0, 34),
            (26, 0.0062, -0.75, 24),
            (48, 0.0032, 0.55, 18),
        )):
            path = QPainterPath()
            cy = h * (0.58 + layer_idx * 0.06)
            path.moveTo(0, h)
            for x in range(0, w + 24, 24):
                y = cy + math.sin(x * freq + self.wave_phase * spd + layer_idx * 1.4) * amp
                path.lineTo(x, y)
            path.lineTo(w, h)
            path.closeSubpath()
            p.fillPath(path, QColor(135, 190, 255, alpha))

        # Top clock & console badge
        p.setPen(QColor(225, 238, 255, 210))
        p.setFont(QFont("Sans", 12, QFont.Weight.DemiBold))
        pad_tag = " · PAD" if (hasattr(self.win, "gamepad") and self.win.gamepad.is_connected()) else ""
        p.drawText(QRect(24, 14, 360, 28), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"YuriUI {YURIUI_VERSION} · XMB{pad_tag}")
        p.drawText(QRect(w - 220, 14, 196, 28), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, time.strftime("%H:%M"))

        cat_y = int(h * 0.24)
        base_x = int(w * 0.22)
        cat_step = max(120, int(w * 0.16))

        # Horizontal categories (CrossMediaBar)
        for i, cat in enumerate(self.categories):
            cx = base_x + (i - self.cat_pos) * cat_step
            dist = abs(i - self.cat_pos)
            active = (i == self.cat_idx)
            op = max(0.28, 1.0 - dist * 0.35)
            p.save()
            p.setOpacity(op)
            box_sz = 58 if active else 44
            bx = int(cx - box_sz / 2)
            by = int(cat_y - box_sz / 2)
            p.setBrush(QColor(68, 138, 255, 195 if active else 85))
            p.setPen(QPen(QColor(190, 224, 255, 220 if active else 80), 1.5))
            p.drawRoundedRect(QRectF(bx, by, box_sz, box_sz), 16, 16)
            p.setPen(QColor(255, 255, 255))
            p.setFont(QFont("Sans", 11 if active else 9, QFont.Weight.Bold))
            p.drawText(QRect(bx, by, box_sz, box_sz), Qt.AlignmentFlag.AlignCenter, cat["tag"])
            p.setFont(QFont("Sans", 12 if active else 10, QFont.Weight.Bold if active else QFont.Weight.Normal))
            p.drawText(QRect(int(cx - 75), by + box_sz + 6, 150, 24), Qt.AlignmentFlag.AlignCenter, cat["title"])
            p.restore()

        # Vertical items for active category
        items = self.categories[self.cat_idx]["items"]
        item_step = 62
        for j, it in enumerate(items):
            iy = cat_y + 98 + (j - self.item_pos) * item_step
            if iy < cat_y + 42 or iy > h - 46:
                continue
            dist = abs(j - self.item_pos)
            selected = (j == self.item_idx)
            op = max(0.22, 1.0 - dist * 0.22)
            p.save()
            p.setOpacity(op)
            if selected:
                p.setBrush(QColor(255, 255, 255, 34))
                p.setPen(QPen(QColor(150, 210, 255, 190), 1.4))
                p.drawRoundedRect(QRectF(base_x - 36, iy - 24, 340, 48), 14, 14)
            p.setBrush(QColor(44, 108, 220, 200 if selected else 110))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(QRectF(base_x - 24, iy - 16, 34, 34), 10, 10)
            p.setPen(QColor(255, 255, 255))
            p.setFont(QFont("Sans", 8, QFont.Weight.Bold))
            p.drawText(QRect(base_x - 24, int(iy - 16), 34, 34), Qt.AlignmentFlag.AlignCenter, it.get("badge", "APP"))
            p.setFont(QFont("Sans", 13 if selected else 11, QFont.Weight.Bold if selected else QFont.Weight.Normal))
            p.drawText(QRect(base_x + 22, int(iy - 18), 270, 36), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, it["title"])
            p.restore()

        # Right-side info card for selected item
        if items and w >= 640:
            sel = items[self.item_idx]
            card_x = int(w * 0.58)
            card_w = int(w * 0.36)
            card_y = int(h * 0.36)
            p.setBrush(QColor(16, 28, 56, 175))
            p.setPen(QPen(QColor(160, 205, 255, 70), 1.2))
            p.drawRoundedRect(QRectF(card_x, card_y, card_w, 146), 18, 18)
            p.setPen(QColor(255, 255, 255))
            p.setFont(QFont("Sans", 15, QFont.Weight.Bold))
            p.drawText(QRect(card_x + 18, card_y + 18, card_w - 36, 32), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, sel["title"])
            p.setPen(QColor(185, 210, 245))
            p.setFont(QFont("Sans", 11))
            p.drawText(QRect(card_x + 18, card_y + 56, card_w - 36, 48), Qt.TextFlag.TextWordWrap, sel.get("sub", ""))
            p.setPen(QColor(125, 215, 255))
            p.drawText(QRect(card_x + 18, card_y + 108, card_w - 36, 26), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._xt()["open_hint"])

        # Bottom controls hint bar
        p.setPen(QColor(210, 228, 255, 175))
        p.setFont(QFont("Sans", 10))
        p.drawText(
            QRect(24, h - 34, w - 48, 24),
            Qt.AlignmentFlag.AlignCenter,
            self._xt()["controls_hint"],
        )
        p.end()



class _V26UpgradeOverlay(QFrame):
    def __init__(self, parent_canvas, win):
        super().__init__(parent_canvas)
        self.win = win
        self.setGeometry(0, 0, win.W, win.H)
        self._apps = list(win.state.get("apps", []))
        self._idx = 0
        self._done = False
        self._running = False

        lang = str(win.state.get("lang", "en")).lower()
        if lang not in ("uk", "en"):
            lang = "en"
        self._t = {
            "uk": {
                "title": "Оновлення до YuriUI 26.0",
                "sub": "Виявлено програми зі старою структурою (4.x). Перевстановити їх у новий формат пакетів (Assests, Libs, runme.script, manifest.ini)?",
                "btn_start": "Перевстановити програми",
                "btn_later": "Пізніше",
                "btn_done": "Готово",
                "status_wait": "Готово до оновлення: {n} прогр.",
                "status_work": "Оновлення ({i}/{n}): {name}",
                "status_done": "Усі програми ({n}) оновлено під YuriUI 26.0!",
            },
            "en": {
                "title": "Upgrade to YuriUI 26.0",
                "sub": "Legacy apps from 4.x were detected. Reinstall them into the new package structure (Assests, Libs, runme.script, manifest.ini)?",
                "btn_start": "Reinstall Apps",
                "btn_later": "Later",
                "btn_done": "Done",
                "status_wait": "Ready to upgrade: {n} apps",
                "status_work": "Upgrading ({i}/{n}): {name}",
                "status_done": "All {n} apps upgraded for YuriUI 26.0!",
            },
        }[lang]

        dark = win.state.get("dark_theme", False)
        self.setStyleSheet("QFrame { background: rgba(8, 12, 22, 0.72); }")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame(self)
        card_w = min(460, max(290, win.W - 40))
        card.setFixedWidth(card_w)
        card_bg = "rgba(22, 28, 44, 0.92)" if dark else "rgba(244, 247, 255, 0.94)"
        fg = "#f3f6ff" if dark else "#151a28"
        sub_fg = "rgba(220, 230, 255, 0.78)" if dark else "rgba(25, 32, 52, 0.78)"
        border = "rgba(255, 255, 255, 0.24)" if dark else "rgba(255, 255, 255, 0.85)"
        card.setStyleSheet(
            f"QFrame {{ background: {card_bg}; border: 1.5px solid {border}; border-radius: 26px; color: {fg}; }}"
            f"QLabel {{ background: transparent; border: none; color: {fg}; }}"
        )

        cl = QVBoxLayout(card)
        cl.setContentsMargins(22, 22, 22, 20)
        cl.setSpacing(12)

        badge = QLabel("YURIUI 26.0 PACKAGE MIGRATION")
        badge.setStyleSheet("font-size: 10px; font-weight: bold; color: #38e2c7; letter-spacing: 1px;")
        cl.addWidget(badge)

        title = QLabel(self._t["title"])
        title.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        title.setWordWrap(True)
        cl.addWidget(title)

        sub = QLabel(self._t["sub"])
        sub.setWordWrap(True)
        sub.setStyleSheet(f"font-size: 12px; color: {sub_fg};")
        cl.addWidget(sub)

        from PyQt6.QtWidgets import QProgressBar, QPlainTextEdit
        self.pbar = QProgressBar(card)
        self.pbar.setRange(0, max(1, len(self._apps)))
        self.pbar.setValue(0)
        self.pbar.setFixedHeight(10)
        self.pbar.setTextVisible(False)
        self.pbar.setStyleSheet(
            "QProgressBar { background: rgba(128,140,170,0.22); border-radius: 5px; border: none; }"
            "QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); border-radius: 5px; }"
        )
        cl.addWidget(self.pbar)

        self.status_lbl = QLabel(self._t["status_wait"].format(n=len(self._apps)))
        self.status_lbl.setStyleSheet("font-size: 12px; font-weight: bold;")
        cl.addWidget(self.status_lbl)

        self.log_box = QPlainTextEdit(card)
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(115)
        log_bg = "rgba(8, 12, 22, 0.52)" if dark else "rgba(255, 255, 255, 0.72)"
        self.log_box.setStyleSheet(
            f"QPlainTextEdit {{ background: {log_bg}; border: 1px solid rgba(140,155,190,0.25); "
            f"border-radius: 14px; padding: 8px; font-size: 11px; color: {fg}; }}"
        )
        cl.addWidget(self.log_box)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.later_btn = QPushButton(self._t["btn_later"])
        self.later_btn.setFixedHeight(40)
        self.later_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.later_btn.setStyleSheet(
            "QPushButton { background: rgba(130,145,175,0.22); border: 1px solid rgba(255,255,255,0.20); "
            f"border-radius: 16px; padding: 0 16px; font-weight: bold; color: {fg}; }}"
        )
        self.later_btn.clicked.connect(self._close_overlay)

        self.start_btn = QPushButton(self._t["btn_start"])
        self.start_btn.setFixedHeight(40)
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); "
            "color: #ffffff; border: none; border-radius: 16px; padding: 0 18px; font-weight: bold; }"
        )
        self.start_btn.clicked.connect(self._on_action)

        btn_row.addWidget(self.later_btn)
        btn_row.addWidget(self.start_btn, 1)
        cl.addLayout(btn_row)
        outer.addWidget(card)

    def _on_action(self):
        if self._done:
            self._close_overlay()
            return
        if self._running:
            return
        self._running = True
        self.start_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self._idx = 0
        self._migrated = []
        QTimer.singleShot(60, self._step_next)

    def _step_next(self):
        if self._idx >= len(self._apps):
            self.win.state["apps"] = self._migrated
            self.win.state["apps_arch_v26_migrated"] = True
            self.win.state["last_yuriui_version"] = globals().get("YURIUI_VERSION", "26.0")
            save_state(self.win.state)
            self.win.refresh_apps_grid()
            self.pbar.setValue(max(1, len(self._apps)))
            self.status_lbl.setText(self._t["status_done"].format(n=len(self._apps)))
            self._done = True
            self._running = False
            self.start_btn.setText(self._t["btn_done"])
            self.start_btn.setEnabled(True)
            self.later_btn.hide()
            return

        app = dict(self._apps[self._idx])
        name = str(app.get("name", f"App {self._idx + 1}"))
        self.status_lbl.setText(self._t["status_work"].format(i=self._idx + 1, n=len(self._apps), name=name))
        try:
            new_app, msg = self.win._migrate_single_app_to_v26(app)
            self._migrated.append(new_app)
            self.log_box.appendPlainText(f"[OK] {name}: {msg}")
        except Exception as exc:
            self._migrated.append(app)
            self.log_box.appendPlainText(f"[WARN] {name}: {exc}")
        self._idx += 1
        self.pbar.setValue(self._idx)
        QTimer.singleShot(35, self._step_next)

    def _close_overlay(self):
        self.hide()
        self.deleteLater()


class YuriUIWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.state = load_state()
        self.dpi_cfg = load_dpi_config()
        self.setStyleSheet("""
            QScrollBar:vertical { background: transparent; width: 6px; margin: 4px 1px; }
            QScrollBar::handle:vertical { background: rgba(255,255,255,0.24); border-radius: 3px; min-height: 24px; }
            QScrollBar::handle:vertical:hover { background: rgba(56,226,199,0.75); }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; height: 0px; }
            QScrollBar:horizontal { background: transparent; height: 6px; margin: 1px 4px; }
            QScrollBar::handle:horizontal { background: rgba(255,255,255,0.24); border-radius: 3px; min-width: 24px; }
            QScrollBar::handle:horizontal:hover { background: rgba(56,226,199,0.75); }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal, QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: none; width: 0px; }
            QLineEdit, QPlainTextEdit { background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.22); border-radius: 14px; padding: 6px 12px; color: #f8fafc; selection-background-color: #38e2c7; selection-color: #071514; }
            QLineEdit:focus, QPlainTextEdit:focus { border: 1.5px solid rgba(56,226,199,0.85); background: rgba(255,255,255,0.14); }
            QListWidget { background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.16); border-radius: 16px; padding: 4px; outline: none; }
            QListWidget::item { padding: 8px 12px; border-radius: 10px; }
            QListWidget::item:selected { background: rgba(56,226,199,0.26); color: #ffffff; }
            QComboBox { background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.24); border-radius: 12px; padding: 5px 12px; color: #f8fafc; }
        """)
        self.setWindowTitle(f"YuriUI V{YURIUI_VERSION}")
        self.xmb_cli = any(a in sys.argv[1:] for a in ("--xmb", "--handheld"))
        self.pc_cli = any(a in sys.argv[1:] for a in ("--pc", "--desktop"))
        self.tablet_cli = any(a in sys.argv[1:] for a in ("--tablet",))
        if self.xmb_cli:
            init_mode = "xmb"
        elif self.pc_cli:
            init_mode = "pc"
        elif self.tablet_cli:
            init_mode = "tablet"
        elif self.dpi_cfg.get("xmb_mode", False) or self.state.get("xmb_mode", False):
            init_mode = "xmb"
        elif self.dpi_cfg.get("pc_mode", False) or self.state.get("pc_mode", False):
            init_mode = "pc"
        elif self.dpi_cfg.get("tablet_mode", False) or self.state.get("tablet_mode", False) or self.state.get("desktop_mode", False):
            init_mode = "tablet"
        else:
            init_mode = "mobile"
        self.ui_mode = init_mode
        self.xmb_mode = (init_mode == "xmb")
        self.pc_mode = (init_mode == "pc")
        self.tablet_mode = (init_mode == "tablet")
        self.desktop_mode = (self.pc_mode or self.tablet_mode)
        self.is_yurios = is_yurios_fullscreen()
        scr = QApplication.primaryScreen()
        if self.is_yurios:
            geom = scr.geometry() if scr else QRect(0, 0, 1280, 720)
            self.W = max(420, geom.width())
            self.H = max(480, geom.height())
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
            self.setFixedSize(self.W, self.H)
            self.move(geom.topLeft())
        elif self.xmb_mode or self.desktop_mode:
            avail = scr.availableGeometry() if scr else QRect(0, 0, 1280, 720)
            self.W = min(1280, max(720, avail.width() - 40))
            self.H = min(720, max(480, avail.height() - 60))
            self.setFixedSize(self.W, self.H)
        else:
            avail = scr.availableGeometry() if scr else QRect(0, 0, 1280, 800)
            self.H = min(740, max(560, avail.height() - 60))
            self.W = 420 if self.H <= 740 else 460
            self.setFixedSize(self.W, self.H)

        self.canvas = WallpaperCanvas(self)
        self.setCentralWidget(self.canvas)
        self.active_anims = []
        self.cc_open = False
        self.nc_open = False
        self.notifications = list(self.state.get('notifications_history', []))[:25]
        self.current_view = "home"
        self.closing_view = ""
        self.current_app_id = ""
        self.closing_app_id = ""
        self.drag_base_geo = None
        self.anim_token = 0
        self.active_icon_pm = None
        self.icon_overlay = QLabel(self.canvas)
        self.icon_overlay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.icon_overlay.setStyleSheet("background: rgba(24,24,28,0.92); border-radius: 22px;")
        self.icon_overlay_op = QGraphicsOpacityEffect(self.icon_overlay)
        self.icon_overlay.setGraphicsEffect(self.icon_overlay_op)
        self.icon_overlay.hide()
        self.workers = []
        self.last_store_items = []
        self.pending_ota_url = ""
        self.last_origin_rect = QRect(self.W // 2 - 40, self.H - 120, 80, 80)

        # Home View
        self.home_view = QWidget(self.canvas)
        self.home_view.setGeometry(0, 40, self.W, self.H - 68)
        self.build_home_view()

        # PS3 XMB Console View
        self.xmb_view = XmbConsoleView(self, self.canvas)
        self.xmb_view.setGeometry(0, 0, self.W, self.H)
        if self.xmb_mode:
            self.home_view.hide()
            self.xmb_view.show()
            self.xmb_view.setFocus()
        else:
            self.xmb_view.hide()

        self.pad_cursor = _PadCursorOverlay(self.canvas)
        self.pad_cursor_pos = QPoint(self.W // 2, self.H // 2)
        self.pad_cursor.move(self.pad_cursor_pos)

        self.gamepad = LinuxGamepadPoller(self)
        self.gamepad.action.connect(self._on_gamepad_action)
        self.gamepad.mouse_delta.connect(self._on_gamepad_mouse)

        # App Views with explicit solid/glass backgrounds so apps never lose background!
        self._built_views = set()
        self.app_lru = []
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.timeout.connect(lambda: save_state(self.state))

        self.wallet_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 30, 156))
        self.wallet_view.setObjectName("wallet_view")
        self.wallet_view.setGeometry(0, 0, self.W, self.H)
        self.wallet_view.hide()

        self.store_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 30, 156))
        self.store_view.setObjectName("store_view")
        self.store_view.setGeometry(0, 0, self.W, self.H)
        self.store_view.hide()

        self.settings_view = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(12, 16, 32, 178))
        self.settings_view.setObjectName("settings_view")
        self.settings_view.setGeometry(0, 0, self.W, self.H)
        self.settings_view.hide()

        self.app_view = QFrame(self.canvas)
        self.app_view.setGeometry(0, 0, self.W, self.H)
        self.app_view.hide()
        self.build_app_view()

        # Unified In-OS Modal Dialog Overlay (replaces all external QDialog / QMessageBox / QFileDialog)
        self.modal_overlay = QWidget(self.canvas)
        self.modal_overlay.setGeometry(0, 0, self.W, self.H)
        self.modal_overlay.setStyleSheet("background: rgba(6, 8, 16, 0.62);")
        self.modal_overlay.hide()
        self.modal_opacity = QGraphicsOpacityEffect(self.modal_overlay)
        self.modal_overlay.setGraphicsEffect(self.modal_opacity)
        self.modal_overlay.mousePressEvent = lambda e: self.close_system_modal()

        self.modal_card = QFrame(self.modal_overlay)
        self.modal_card.setStyleSheet(
            "background: rgba(22, 27, 42, 0.96); border-radius: 22px; "
            "border: 1px solid rgba(255, 255, 255, 0.22);"
        )
        self.modal_card.mousePressEvent = lambda e: e.accept()
        mc_lay = QVBoxLayout(self.modal_card)
        mc_lay.setContentsMargins(16, 14, 16, 14)
        mc_lay.setSpacing(10)

        m_top = QHBoxLayout()
        self.modal_title_lbl = QLabel("")
        self.modal_title_lbl.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        self.modal_title_lbl.setStyleSheet("color: #fff; background: transparent; border: none;")
        m_close = QPushButton("x")
        m_close.setFixedSize(26, 26)
        m_close.setCursor(Qt.CursorShape.PointingHandCursor)
        m_close.setStyleSheet("background: rgba(255,255,255,0.16); color: #fff; border-radius: 13px; font-weight: bold; border: none;")
        m_close.clicked.connect(self.close_system_modal)
        m_top.addWidget(self.modal_title_lbl, 1)
        m_top.addWidget(m_close)
        mc_lay.addLayout(m_top)

        self.modal_body = QWidget()
        self.modal_body.setStyleSheet("background: transparent; border: none;")
        self.modal_body_lay = QVBoxLayout(self.modal_body)
        self.modal_body_lay.setContentsMargins(0, 0, 0, 0)
        self.modal_body_lay.setSpacing(8)
        mc_lay.addWidget(self.modal_body)

        # Blurred Control Center Overlay (full screen blur + tiles animating from Battery Icon)
        self.cc_overlay = BlurredControlCenter(self.canvas)
        self.cc_overlay.setGeometry(0, 0, self.W, self.H)
        self.cc_overlay.hide()
        self.cc_opacity = QGraphicsOpacityEffect(self.cc_overlay)
        self.cc_overlay.setGraphicsEffect(self.cc_opacity)
        self.cc_overlay.mousePressEvent = lambda e: self.close_cc()
        self.build_control_center()

        # Blurred Recents Overlay (swipe up from Home or swipe & hold from App)
        self.recents_overlay = BlurredControlCenter(self.canvas)
        self.recents_overlay.setGeometry(0, 0, self.W, self.H)
        self.recents_overlay.hide()
        self.recents_opacity = QGraphicsOpacityEffect(self.recents_overlay)
        self.recents_overlay.setGraphicsEffect(self.recents_opacity)
        self.recents_overlay.mousePressEvent = lambda e: self.close_recents()
        self.build_recents_view()

        # Blurred Notification Center Overlay (pulls down from Clock)
        self.nc_overlay = BlurredControlCenter(self.canvas)
        self.nc_overlay.setGeometry(0, 0, self.W, self.H)
        self.nc_overlay.hide()
        self.nc_opacity = QGraphicsOpacityEffect(self.nc_overlay)
        self.nc_overlay.setGraphicsEffect(self.nc_opacity)
        self.nc_overlay.mousePressEvent = lambda e: self.close_nc()
        self.build_notification_center()

        # Status Bar (configurable DPI & padding via setup_dpi.py)
        sb_h = max(24, int(self.dpi_cfg.get("sb_height", 40)))
        sb_l = max(0, int(self.dpi_cfg.get("sb_pad_left", 18)))
        sb_t = max(0, int(self.dpi_cfg.get("sb_pad_top", 8)))
        sb_r = max(0, int(self.dpi_cfg.get("sb_pad_right", 18)))
        sb_b = max(0, int(self.dpi_cfg.get("sb_pad_bottom", 4)))
        clk_pt = max(8, int(self.dpi_cfg.get("clock_font_pt", 12)))
        bat_pt = max(7, int(self.dpi_cfg.get("bat_font_pt", 10)))
        self.status_bar = QFrame(self.canvas)
        self.status_bar.setStyleSheet("background: transparent;")
        self.status_bar.setGeometry(0, 0, self.W, sb_h)
        sb_lay = QHBoxLayout(self.status_bar)
        sb_lay.setContentsMargins(sb_l, sb_t, sb_r, sb_b)
        self.clock_lbl = QLabel("21:45", self.status_bar)
        self.clock_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clock_lbl.mousePressEvent = lambda _ev: (self.close_nc() if getattr(self, "nc_open", False) else self.open_nc())
        self.clock_lbl.setFont(QFont("Sans", clk_pt, QFont.Weight.Bold))

        self.bat_lbl = BatteryHandle(self.open_cc, self.close_cc, lambda: self.cc_open, self.status_bar)
        self.bat_lbl.setFont(QFont("Sans", bat_pt, QFont.Weight.Bold))
        self.bat_lbl.setStyleSheet("background: transparent; border: none;")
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
        self.view_anims = {}
        self.home_anim = None
        self.view_tokens = {}
        self.view_origins = {}
        self.hidden_origin_widgets = {}
        self.view_icons = {}
        self.icon_overlays = {}
        self.app_views = {}
        self.app_meta = {}
        self.app_previews = {}
        self.recents_open = False
        gp_h = max(20, int(self.dpi_cfg.get("gesture_bar_h", 38)))
        self.gesture_pill = GesturePill(self.on_pill_start, self.on_pill_move, self.on_pill_end, self.canvas)
        self.gesture_pill.setGeometry(0, self.H - gp_h, self.W, gp_h)

        # Windows-style Window Title Bar (PC Mode floating/maximized window)
        self.pc_open_views = []
        self.pc_win_maximized = False
        self.pc_win_geo = QRect(max(40, (self.W - min(960, self.W - 80)) // 2), max(18, (self.H - 46 - min(560, self.H - 96)) // 2), min(960, self.W - 80), min(560, self.H - 96))
        self._pc_drag_off = None

        self.pc_win_bar = QFrame(self.canvas)
        self.pc_win_bar.setGeometry(self.pc_win_geo.x(), self.pc_win_geo.y(), self.pc_win_geo.width(), 34)
        self.pc_win_bar.setStyleSheet(
            "background: #1d2332; "
            "border-top-left-radius: 10px; border-top-right-radius: 10px; "
            "border: 1px solid rgba(255, 255, 255, 0.16); border-bottom: 1px solid rgba(255, 255, 255, 0.08);"
        )
        pwb_lay = QHBoxLayout(self.pc_win_bar)
        pwb_lay.setContentsMargins(12, 3, 8, 3)
        pwb_lay.setSpacing(5)
        self.pc_win_title = QLabel("Window")
        self.pc_win_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.pc_win_title.setStyleSheet("color: #f1f5f9; font-size: 12px; font-weight: bold; background: transparent; border: none;")
        self.pc_btn_home = LiquidGlassButton("_", radius=11.0)
        self.pc_btn_home.setFixedSize(32, 26)
        self.pc_btn_home.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pc_btn_home.setFont(QFont("Sans", 10, QFont.Weight.Bold))
        self.pc_btn_home.clicked.connect(lambda: self._pc_minimize_active())
        self.pc_btn_recents = LiquidGlassButton("[]", radius=11.0)
        self.pc_btn_recents.setFixedSize(32, 26)
        self.pc_btn_recents.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pc_btn_recents.setFont(QFont("Sans", 9, QFont.Weight.Bold))
        self.pc_btn_recents.clicked.connect(lambda: self._pc_toggle_maximize())
        self.pc_btn_close = LiquidGlassButton("X", radius=11.0, accent="danger")
        self.pc_btn_close.setFixedSize(34, 26)
        self.pc_btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pc_btn_close.setFont(QFont("Sans", 10, QFont.Weight.Bold))
        self.pc_btn_close.clicked.connect(lambda: self._pc_close_active())
        pwb_lay.addWidget(self.pc_win_title, 1)
        pwb_lay.addWidget(self.pc_btn_home)
        pwb_lay.addWidget(self.pc_btn_recents)
        pwb_lay.addWidget(self.pc_btn_close)
        self.pc_win_bar.mousePressEvent = self._pc_bar_press
        self.pc_win_bar.mouseMoveEvent = self._pc_bar_move
        self.pc_win_bar.mouseReleaseEvent = self._pc_bar_release
        self.pc_win_bar.mouseDoubleClickEvent = lambda e: self._pc_toggle_maximize()
        self.pc_win_bar.hide()

        # Windows Bottom Taskbar (PC Mode, left-aligned)
        self.win_taskbar = LiquidGlassPanel(self.canvas, radius=0.0, tint_dark=(14, 20, 38, 118), top_only=True)
        self.win_taskbar.setGeometry(0, self.H - 46, self.W, 46)
        wtb_lay = QHBoxLayout(self.win_taskbar)
        wtb_lay.setContentsMargins(10, 4, 12, 4)
        wtb_lay.setSpacing(6)

        win_logo_pm = QPixmap(20, 20)
        win_logo_pm.fill(Qt.GlobalColor.transparent)
        wp = QPainter(win_logo_pm)
        wp.setRenderHint(QPainter.RenderHint.Antialiasing)
        wp.setPen(Qt.PenStyle.NoPen)
        wp.setBrush(QColor("#38bdf8"))
        wp.drawRoundedRect(1, 1, 8, 8, 1.5, 1.5)
        wp.drawRoundedRect(11, 1, 8, 8, 1.5, 1.5)
        wp.setBrush(QColor("#2563eb"))
        wp.drawRoundedRect(1, 11, 8, 8, 1.5, 1.5)
        wp.drawRoundedRect(11, 11, 8, 8, 1.5, 1.5)
        wp.end()

        self.win_start_btn = LiquidGlassButton("", radius=12.0)
        self.win_start_btn.setFixedSize(38, 36)
        self.win_start_btn.setIcon(QIcon(win_logo_pm))
        self.win_start_btn.setIconSize(QSize(20, 20))
        self.win_start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.win_start_btn.clicked.connect(self.toggle_win_start_menu)
        wtb_lay.addWidget(self.win_start_btn)

        self.win_tb_search = LiquidGlassButton("Search", radius=12.0)
        self.win_tb_files = LiquidGlassButton("Explorer", radius=12.0)
        self.win_tb_browser = LiquidGlassButton("Browser", radius=12.0)
        self.win_tb_store = LiquidGlassButton("Store", radius=12.0)
        self.win_tb_set = LiquidGlassButton("Settings", radius=12.0)
        for wb, act_fn in (
            (self.win_tb_search, lambda: (self.toggle_win_start_menu(), self.win_start_search.setFocus() if self.win_start_menu.isVisible() else None)),
            (self.win_tb_files, lambda: (self.win_start_menu.hide(), self._launch_app_by_key("files"))),
            (self.win_tb_browser, lambda: (self.win_start_menu.hide(), self._launch_app_by_key("browser"))),
            (self.win_tb_store, lambda: (self.win_start_menu.hide(), self.animate_to_view("store", self.win_tb_store))),
            (self.win_tb_set, lambda: (self.win_start_menu.hide(), self.animate_to_view("settings", self.win_tb_set))),
        ):
            wb.setFixedHeight(36)
            wb.setCursor(Qt.CursorShape.PointingHandCursor)
            wb.setFont(QFont("Sans", 10, QFont.Weight.DemiBold))
            wb.clicked.connect(act_fn)
            wtb_lay.addWidget(wb)

        self.win_tb_apps_host = QWidget()
        self.win_tb_apps_host.setStyleSheet("background: transparent;")
        self.win_tb_apps_lay = QHBoxLayout(self.win_tb_apps_host)
        self.win_tb_apps_lay.setContentsMargins(4, 0, 4, 0)
        self.win_tb_apps_lay.setSpacing(5)
        wtb_lay.addWidget(self.win_tb_apps_host)
        wtb_lay.addStretch()
        self.win_tray_cc = LiquidGlassButton("NET | VOL", radius=11.0)
        self.win_tray_cc.setFixedHeight(34)
        self.win_tray_cc.setCursor(Qt.CursorShape.PointingHandCursor)
        self.win_tray_cc.setFont(QFont("Sans", 9, QFont.Weight.DemiBold))
        self.win_tray_cc.clicked.connect(lambda: self.close_cc() if self.cc_open else self.open_cc())
        self.win_tray_clk = LiquidGlassButton("12:00", radius=11.0)
        self.win_tray_clk.setFixedHeight(36)
        self.win_tray_clk.setCursor(Qt.CursorShape.PointingHandCursor)
        self.win_tray_clk.setFont(QFont("Sans", 9, QFont.Weight.DemiBold))
        self.win_tray_clk.clicked.connect(lambda: self.close_nc() if self.nc_open else self.open_nc())
        wtb_lay.addWidget(self.win_tray_cc)
        wtb_lay.addWidget(self.win_tray_clk)
        self.win_taskbar.hide()

        # Windows 11 Start Menu Popup
        self.win_start_menu = LiquidGlassPanel(self.canvas, radius=24.0, tint_dark=(16, 22, 40, 148))
        self.win_start_menu.setGeometry(max(16, (self.W - 560) // 2), max(16, self.H - 496), min(560, self.W - 32), 440)
        wsm_lay = QVBoxLayout(self.win_start_menu)
        wsm_lay.setContentsMargins(20, 16, 20, 14)
        wsm_lay.setSpacing(12)
        self.win_start_search = QLineEdit()
        self.win_start_search.setFixedHeight(36)
        self.win_start_search.setPlaceholderText("Type here to search...")
        self.win_start_search.setStyleSheet("background: rgba(255,255,255,0.10); color: #f8fafc; border-radius: 18px; padding: 0 16px; border: 1px solid rgba(255,255,255,0.26); font-size: 12px;")
        self.win_start_search.textChanged.connect(lambda _: self._populate_win_start_menu())
        wsm_lay.addWidget(self.win_start_search)
        self.win_start_hdr = QLabel("Pinned")
        self.win_start_hdr.setStyleSheet("color: #e2e8f0; font-size: 12px; font-weight: bold; background: transparent; border: none;")
        wsm_lay.addWidget(self.win_start_hdr)
        wsm_sc = QScrollArea()
        wsm_sc.setWidgetResizable(True)
        wsm_sc.setFrameShape(QFrame.Shape.NoFrame)
        wsm_sc.setStyleSheet("background: transparent;")
        self.win_start_host = QWidget()
        self.win_start_host.setStyleSheet("background: transparent;")
        self.win_start_grid = QGridLayout(self.win_start_host)
        self.win_start_grid.setSpacing(8)
        wsm_sc.setWidget(self.win_start_host)
        wsm_lay.addWidget(wsm_sc, 1)
        wsm_foot = QHBoxLayout()
        wsm_foot.setSpacing(8)
        self.win_sm_user = QLabel("User")
        self.win_sm_user.setStyleSheet("color: #cbd5e1; font-size: 11px; font-weight: bold; background: transparent; border: none;")
        wsm_foot.addWidget(self.win_sm_user)
        wsm_foot.addStretch()
        self.win_sm_pwr = QPushButton("Shut down")
        self.win_sm_pwr.setFixedHeight(30)
        self.win_sm_pwr.setCursor(Qt.CursorShape.PointingHandCursor)
        self.win_sm_pwr.setStyleSheet("background: rgba(224,49,90,0.88); color: #fff; border-radius: 6px; padding: 0 12px; font-weight: 600; font-size: 11px; border: none;")
        self.win_sm_pwr.clicked.connect(lambda: self.close())
        wsm_foot.addWidget(self.win_sm_pwr)
        wsm_lay.addLayout(wsm_foot)
        self.win_start_menu.hide()

        # Android Tablet 3-button Navigation Bar (Tablet Mode)
        self.android_nav_bar = QFrame(self.canvas)
        self.android_nav_bar.setGeometry(0, self.H - 44, self.W, 44)
        self.android_nav_bar.setStyleSheet(
            "background: rgba(12, 16, 26, 0.88); "
            "border-top: 1px solid rgba(255, 255, 255, 0.12);"
        )
        anb_lay = QHBoxLayout(self.android_nav_bar)
        anb_lay.setContentsMargins(24, 5, 24, 5)
        anb_lay.setSpacing(36)
        anb_lay.addStretch()
        self.and_btn_back = QPushButton("< Back")
        self.and_btn_home = QPushButton("O Home")
        self.and_btn_rec = QPushButton("[] Recents")
        for ab, act_fn in (
            (self.and_btn_back, lambda: self.gesture_go_home()),
            (self.and_btn_home, lambda: self.gesture_go_home()),
            (self.and_btn_rec, lambda: self.open_recents()),
        ):
            ab.setFixedHeight(32)
            ab.setCursor(Qt.CursorShape.PointingHandCursor)
            ab.setStyleSheet("background: rgba(255,255,255,0.10); color: #e2e8f0; border-radius: 14px; padding: 0 22px; font-weight: bold; font-size: 11px; border: none;")
            ab.clicked.connect(act_fn)
            anb_lay.addWidget(ab)
        anb_lay.addStretch()
        self.android_nav_bar.hide()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

        self.setup_view = QFrame(self.canvas)
        self.setup_view.setGeometry(0, 0, self.W, self.H)
        self.build_setup_view()
        if self.state.get("setup_done", False):
            self.setup_view.hide()
        else:
            self.setup_view.show()
            self.setup_view.raise_()
            self.status_bar.raise_()
            self.gesture_pill.raise_()

        self.lock_open = False
        self._hidden_for_lock = []
        self.lock_overlay = LockScreenOverlay(self.unlock_screen, lambda: str(self.state.get("lock_pin", "")), self.tr, lambda op: self.lock_opacity.setOpacity(op), self.canvas)
        self.lock_overlay.setGeometry(0, 0, self.W, self.H)
        self.lock_opacity = QGraphicsOpacityEffect(self.lock_overlay)
        self.lock_opacity.setOpacity(1.0)
        self.lock_overlay.setGraphicsEffect(self.lock_opacity)
        self.lock_overlay.hide()
        self._last_resume_mono = time.monotonic()
        self._wake_timer = QTimer(self)
        self._wake_timer.setInterval(2000)
        self._wake_timer.timeout.connect(self._check_wake_lock)
        self._wake_timer.start()
        self._start_sleep_dbus_watcher()
        if bool(self.state.get("lock_screen_enabled", True)):
            QTimer.singleShot(150, self._lock_screen_now)
        QTimer.singleShot(200, lambda: self._sync_x11_cursor_visibility())

        self.pin_setup_overlay = PinSetupOverlay(self.tr, self._on_pin_saved, self.canvas)
        self.pin_setup_overlay.setGeometry(0, 0, self.W, self.H)
        self.pin_setup_overlay.hide()

        self.osk = OnScreenKeyboard(self.canvas)
        self.osk.setGeometry(6, self.H - 234, self.W - 12, 194)
        self.osk.hide()
        self._osk_saved_geos = {}
        self._osk_active = False
        self._osk_timer = QTimer(self)
        self._osk_timer.setInterval(180)
        self._osk_timer.timeout.connect(self._sync_osk_viewport_scale)
        self._osk_timer.start()

        self.vol_hud = VolumeHUD(self.canvas)
        self.vol_hud.setGeometry(self.W - 52, (self.H - 160) // 2, 40, 160)
        self.vol_hud.hide()
        self.vol_hide_timer = QTimer(self)
        self.vol_hide_timer.setSingleShot(True)
        self.vol_hide_timer.timeout.connect(self.vol_hud.hide)

        if self.pc_mode:
            self.status_bar.hide()
            self.gesture_pill.hide()
            self.home_widget.hide()
            self.dock_widget.hide()
            self.home_view.setGeometry(0, 10, self.W, max(200, self.H - 58))
            self.win_taskbar.show()
            self.win_taskbar.raise_()
            self.refresh_apps_grid()
        elif self.tablet_mode:
            self.gesture_pill.hide()
            self.home_view.setGeometry(0, 40, self.W, max(200, self.H - 84))
            self.android_nav_bar.show()
            self.android_nav_bar.raise_()
            self.refresh_apps_grid()
        if self.xmb_mode:
            self.status_bar.hide()
            self.gesture_pill.hide()
            self.cold_boot_overlay = _XmbColdBootOverlay(self.canvas)
            self.cold_boot_overlay.setGeometry(0, 0, self.W, self.H)
            self.cold_boot_overlay.show()
            self.cold_boot_overlay.raise_()

        self.dim_overlay = QFrame(self.canvas)
        self.dim_overlay.setGeometry(0, 0, self.W, self.H)
        self.dim_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.dim_overlay.hide()
        self.apply_brightness()

        QApplication.instance().installEventFilter(self)

        self._migrate_base_apps()
        saved_wp = str(self.state.get("custom_wallpaper", "") or "").strip()
        if saved_wp:
            self.canvas.set_custom_wallpaper(saved_wp)
        self.apply_theme()
        if hasattr(self, '_refresh_cc_styles'):
            self._refresh_cc_styles()
        self._apply_glass_mode()
        self.apply_language()
        self.refresh_wallet()
        QTimer.singleShot(900, self._check_anticheat_startup)
        self.refresh_apps_grid()
        self.refresh_wallet()

        QTimer.singleShot(600, self._maybe_show_v26_upgrade_modal)

    def tr(self, key: str, **kwargs) -> str:
        lang = self.state.get("lang", "en")
        table = I18N.get(lang, I18N["en"])
        txt = table.get(key, I18N["en"].get(key, key))
        return txt.format(**kwargs) if kwargs else txt

    def _migrate_base_apps(self):
        changed = False
        name_to_key = {
            "Заметки": "notes", "Нотатки": "notes", "Notes": "notes",
            "Калькулятор": "calc", "Calculator": "calc",
            "Браузер": "browser", "Browser": "browser",
            "Секундомер": "clock", "Часы": "clock", "Годинник": "clock", "Clock": "clock",
            "Файлы": "files", "Файли": "files", "Files": "files",
        }
        ICONS_DIR.mkdir(parents=True, exist_ok=True)
        for app in self.state.get("apps", []):
            bk = app.get("base_key") or name_to_key.get(app.get("name", ""))
            if bk and bk in BASE_APP_BY_KEY:
                bapp = BASE_APP_BY_KEY[bk]
                if app.get("base_key") != bk or app.get("html") != bapp["code"] or app.get("name") != bapp["name"]:
                    app["base_key"] = bk
                    app["name"] = bapp["name"]
                    app["type"] = "qt6"
                    app["html"] = bapp["code"]
                    ic_p = ICONS_DIR / f"base_{bk}.svg"
                    ic_p.write_text(bapp["icon"], encoding="utf-8")
                    app["icon"] = str(ic_p)
                    changed = True
        if changed:
            save_state(self.state)

    def display_app_name(self, app_info: dict) -> str:
        lang = self.state.get("lang", "en")
        bk = app_info.get("base_key")
        if bk and bk in BASE_APP_BY_KEY:
            return BASE_APP_BY_KEY[bk]["titles"].get(lang, app_info.get("name", ""))
        titles = app_info.get("titles")
        if isinstance(titles, dict) and lang in titles:
            return titles[lang]
        raw_name = str(app_info.get("name", "")).strip()
        sk = STORE_ALIAS_TO_KEY.get(raw_name.lower())
        if sk and sk in STORE_APP_I18N:
            return STORE_APP_I18N[sk]["titles"].get(lang, raw_name)
        return raw_name

    def display_store_item(self, item: dict) -> tuple:
        lang = self.state.get("lang", "en")
        raw_name = str(item.get("name", "")).strip()
        raw_desc = str(item.get("desc", "")).strip()
        sk = STORE_ALIAS_TO_KEY.get(raw_name.lower())
        if sk and sk in STORE_APP_I18N:
            entry = STORE_APP_I18N[sk]
            return entry["titles"].get(lang, raw_name), entry["descs"].get(lang, raw_desc)
        return raw_name, raw_desc

    def set_language(self, lang_code: str):
        if lang_code not in I18N:
            return
        self.state["lang"] = lang_code
        save_state(self.state)
        self.apply_language()

    def _schedule_save(self, delay_ms: int = 280):
        if hasattr(self, "_save_timer"):
            self._save_timer.start(delay_ms)
        else:
            save_state(self.state)

    def _ensure_view_built(self, view_name: str):
        if not hasattr(self, "_built_views"):
            self._built_views = set()
        if view_name in self._built_views:
            return
        if view_name == "wallet":
            self.build_wallet_view()
            self._built_views.add("wallet")
            self.apply_language()
            self.refresh_wallet()
            self.apply_theme()
        elif view_name == "runpy":
            self.build_runpy_view()
            self._built_views.add("runpy")
            self.apply_language()
            self.apply_theme()
        elif view_name == "store":
            self.build_store_view()
            self._built_views.add("store")
            self.apply_language()
            self.apply_theme()
        elif view_name == "settings":
            self.build_settings_view()
            self._built_views.add("settings")
            self._yuriui_hook_about_python_egg()
            self.apply_language()
            self._apply_glass_mode()
            self.apply_theme()

    def apply_language(self):
        lang = self.state.get("lang", "en")
        if hasattr(self, "xmb_view"):
            self.xmb_view.refresh_catalog()
            self.xmb_view.update()
        if hasattr(self, "win_tb_search"):
            self.win_tb_search.setText({"uk": "Пошук", "en": "Search"}.get(lang, "Search"))
            self.win_tb_files.setText({"uk": "Провідник", "en": "Explorer"}.get(lang, "Explorer"))
            self.win_tb_browser.setText({"uk": "Браузер", "en": "Browser"}.get(lang, "Browser"))
            self.win_tb_set.setText({"uk": "Параметри", "en": "Settings"}.get(lang, "Settings"))
            self.win_start_search.setPlaceholderText({"uk": "Пошук програм...", "en": "Type here to search..."}.get(lang, "Type here to search..."))
            self.win_start_hdr.setText({"uk": "Закріплено", "en": "Pinned"}.get(lang, "Pinned"))
            self.win_sm_pwr.setText({"uk": "Вимкнення", "en": "Shut down"}.get(lang, "Shut down"))
        if hasattr(self, "and_btn_back"):
            self.and_btn_back.setText({"uk": "< Назад", "en": "< Back"}.get(lang, "< Back"))
            self.and_btn_home.setText({"uk": "O Додому", "en": "O Home"}.get(lang, "O Home"))
            self.and_btn_rec.setText({"uk": "[] Недавні", "en": "[] Recents"}.get(lang, "[] Recents"))
        # Language buttons highlight (Settings + Setup)
        for code_k, btn in getattr(self, 'lang_btns_settings', {}).items():
            active = (code_k == lang)
            btn.setStyleSheet(
                "background: #4c66f5; color: #fff; border-radius: 14px; font-weight: bold;"
                if active else
                "background: rgba(255,255,255,0.14); border-radius: 14px; font-weight: bold;"
            )
        for code_k, btn in self.lang_btns_setup.items():
            active = (code_k == lang)
            btn.setStyleSheet(
                "background: #18bfa5; color: #071514; border-radius: 14px; font-weight: bold;"
                if active else
                "background: rgba(255,255,255,0.14); color: #fff; border-radius: 14px; font-weight: bold;"
            )

        theme_val = self.tr("theme_dark") if self.state.get("dark_theme", False) else self.tr("theme_light")
        # Settings Home & Subpages
        if "settings" in getattr(self, "_built_views", set()):
            self.set_home_hdr.setText(self.tr("set_title"))
            menu_keys = ["set_about", "set_langs", "set_apps", "set_home", "set_display", "set_cc", "set_lock"]
            for btn, k in zip(self.set_menu_btns, menu_keys):
                btn.setText(f"  {self.tr(k)}")
            alive_backs = []
            for b_back in self.set_back_btns:
                try:
                    b_back.setText(self.tr("set_back"))
                    alive_backs.append(b_back)
                except RuntimeError:
                    pass
            self.set_back_btns = alive_backs
            alive_hdrs = []
            for lbl, k in zip(self.set_sub_hdrs, menu_keys):
                try:
                    lbl.setText(self.tr(k))
                    alive_hdrs.append((lbl, k))
                except RuntimeError:
                    pass
            self.set_sub_hdrs = [x[0] for x in alive_hdrs]

            if hasattr(self, "about_plaque_hint"):
                self.about_plaque_hint.setText({"uk": "Натисніть для перевірки оновлень", "en": "Tap to check for updates"}.get(lang, "Tap to check for updates"))
            if hasattr(self, "ota_back_btn"):
                self.ota_back_btn.setText(self.tr("set_back"))
            if hasattr(self, "ota_hdr_lbl"):
                self.ota_hdr_lbl.setText({"uk": "Оновлення ПЗ", "en": "Software Update"}.get(lang, "Software Update"))
            self._refresh_ota_button()

            self.lang_title_lbl.setText(self.tr("lang_label"))
            self.btn_clock.setText(
                f"{self.tr('clock_prefix')}: " + (self.tr("clock_24") if self.state.get("clock_24h", True) else self.tr("clock_12"))
            )
            self.btn_theme.setText(f"{self.tr('theme_prefix')}: {theme_val}")
            self.btn_wp_pick.setText(self.tr("wp_pick"))
            self.btn_wp_reset.setText(self.tr("wp_reset"))
            self.btn_rerun_setup.setText(self.tr("rerun_setup"))

            lk_on = self.state.get("lock_screen_enabled", True)
            self.btn_lock_toggle.setText(self.tr("lock_toggle", val=self.tr("lock_on") if lk_on else self.tr("lock_off")))
            lk_center = self.state.get("lock_clock_style", "center") == "center"
            self.btn_lock_style.setText(self.tr("lock_style", val=self.tr("lock_center") if lk_center else self.tr("lock_top")))
            self.pin_title_lbl.setText(self.tr("pin_title"))
            osk_on = self.state.get("osk_enabled", True)
            self.btn_osk_toggle.setText(self.tr("kbd_toggle", val=self.tr("lock_on") if osk_on else self.tr("lock_off")))
            self.btn_pin_save.setText(self.tr("pin_set"))
            self.btn_pin_clear.setText(self.tr("pin_clear"))

        # Setup Wizard
        self.setup_hdr_lbl.setText(self.tr("setup_welcome"))
        self.setup_desc_lbl.setText(self.tr("setup_desc"))
        self.setup_theme_btn.setText(self.tr("setup_theme", theme=theme_val))
        self.setup_finish_btn.setText(self.tr("setup_finish"))

        # Store
        if "store" in getattr(self, "_built_views", set()):
            self.store_refresh_btn.setText(self.tr("store_refresh"))
            if self.last_store_items:
                self._render_store_list()
            else:
                self.store_status_lbl.setText(self.tr("store_official"))

        # Wallet & Control Center & Settings Apps
        self.refresh_wallet()
        self.refresh_apps_grid()
        self.refresh_settings_apps()
        self.cc_btn_wifi.setToolTip(self.tr("cc_wifi"))
        self.cc_btn_bt.setToolTip(self.tr("cc_bt"))
        if hasattr(self, "cc_bright_sld"):
            self.cc_bright_sld.setToolTip(self.tr("cc_bright"))
        if hasattr(self, "cc_vol_sld"):
            self.cc_vol_sld.setToolTip(self.tr("cc_vol"))
        self.cc_btn_theme.setToolTip(self.tr("cc_theme"))
        self.cc_btn_dnd.setToolTip(self.tr("cc_dnd"))
        self.cc_btn_store.setToolTip(self.tr("cc_store"))
        self.cc_btn_lock.setToolTip(self.tr("cc_lock"))
        self.cc_btn_wallet.setToolTip(f"{self.tr('cc_wallet')} ({self.state.get('balance', 0)} YP)")
        self.cc_btn_settings.setToolTip(self.tr("cc_settings"))
        self.nc_title_lbl.setText(self.tr("nc_title"))
        self.nc_clear_btn.setText(self.tr("nc_clear"))
        self.rec_title_lbl.setText(self.tr("rec_title"))
        self.rec_clear_btn.setText(self.tr("rec_clear"))
        self.refresh_apps_grid()
        self.refresh_settings_apps()
        if self.recents_open:
            gc.collect()
        self.refresh_recents()
        if self.last_store_items:
            self._render_store_list()
        if self.nc_open:
            self.refresh_notification_center()

    def build_home_view(self):
        lay = QVBoxLayout(self.home_view)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(6)

        self.home_widget = QFrame()
        self.home_widget.setFixedHeight(32)
        self.home_widget.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 14px; border: 1px solid rgba(255,255,255,0.22);")
        hw_lay = QHBoxLayout(self.home_widget)
        hw_lay.setContentsMargins(12, 0, 12, 0)
        self.home_widget_lbl = QLabel(time.strftime("%a, %d.%m  |  %H:%M"))
        self.home_widget_lbl.setStyleSheet("color: #fff; font-size: 12px; font-weight: bold; background: transparent; border: none;")
        self.home_widget_bal = QLabel(f"{self.state.get('balance', 0)} YP")
        self.home_widget_bal.setStyleSheet("color: #38e2c7; font-size: 12px; font-weight: bold; background: transparent; border: none;")
        hw_lay.addWidget(self.home_widget_lbl)
        hw_lay.addStretch()
        hw_lay.addWidget(self.home_widget_bal)
        lay.addWidget(self.home_widget)

        self.apps_pager = LauncherPager(on_page_changed=self._update_page_dots)
        lay.addWidget(self.apps_pager, 1)

        self.page_dots_host = QWidget()
        self.page_dots_host.setFixedHeight(18)
        self.page_dots_host.setStyleSheet("background: transparent;")
        self.page_dots_lay = QHBoxLayout(self.page_dots_host)
        self.page_dots_lay.setContentsMargins(0, 2, 0, 2)
        self.page_dots_lay.setSpacing(6)
        self.page_dots_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.page_dots_host)

        dock = BlurredDock(self.canvas)
        self.dock_widget = dock
        dock.setFixedHeight(84)
        dock.setStyleSheet("background: transparent;")
        d_lay = QHBoxLayout(dock)
        d_lay.setContentsMargins(24, 10, 24, 10)
        d_lay.setSpacing(18)

        b_set = QPushButton()
        b_wal = QPushButton()
        b_store = QPushButton()
        self.dock_set_btn = b_set
        self.dock_wal_btn = b_wal
        self.dock_store_btn = b_store
        ICONS_DIR.mkdir(parents=True, exist_ok=True)
        for b, dkey in ((b_set, "settings"), (b_wal, "wallet"), (b_store, "store")):
            b.setFixedSize(58, 58)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            sp_d = b.sizePolicy()
            sp_d.setRetainSizeWhenHidden(True)
            b.setSizePolicy(sp_d)
            b.setStyleSheet("background: transparent; border: none; padding: 0;")
            ic_p = ICONS_DIR / f"dock_{dkey}.svg"
            ic_p.write_text(DOCK_APP_SVGS[dkey], encoding="utf-8")
            b.setIcon(QIcon(str(ic_p)))
            b.setIconSize(QSize(56, 56))
            b.pressed.connect(lambda btn=b: btn.setIconSize(QSize(48, 48)))
            b.released.connect(lambda btn=b: btn.setIconSize(QSize(56, 56)))

        b_set.clicked.connect(lambda: self.animate_to_view("settings", b_set))
        b_wal.clicked.connect(lambda: self.animate_to_view("wallet", b_wal))
        b_store.clicked.connect(lambda: self.animate_to_view("store", b_store))

        d_lay.addWidget(b_set)
        d_lay.addWidget(b_wal)
        d_lay.addWidget(b_store)
        b_runpy = QPushButton()
        b_runpy.setToolTip('RunPy - Python Scripts')
        b_runpy.setFixedSize(58, 58)
        b_runpy.setCursor(Qt.CursorShape.PointingHandCursor)
        try:
            b_runpy.setIcon(self._cc_svg_icon('terminal', '#38bdf8', 26))
            b_runpy.setIconSize(QSize(26, 26))
        except Exception:
            b_runpy.setText('Py')
        b_runpy.setStyleSheet(
            'QPushButton { background: rgba(15,23,42,0.78); '
            'border: 1px solid rgba(56,189,248,0.45); border-radius: 16px; }'
            'QPushButton:hover { background: rgba(30,41,59,0.95); border-color: #7dd3fc; }'
        )
        b_runpy.clicked.connect(lambda: self.animate_to_view('runpy', b_runpy))
        d_lay.addWidget(b_runpy)
        self.dock_b_runpy = b_runpy
        dock.setFixedWidth(min(400, self.W - 20))
        lay.addWidget(dock, 0, Qt.AlignmentFlag.AlignHCenter)

    def _yurios_import_py_to_store(self):
        def _ask_app_name(default_name):
            try:
                from PyQt6.QtWidgets import QInputDialog, QLineEdit
                name, ok = QInputDialog.getText(
                    self, 'App Name', 'How should this app be named?',
                    QLineEdit.EchoMode.Normal, default_name
                )
                if not ok:
                    return None
                cleaned = ' '.join(str(name or '').strip().split())
                return cleaned or default_name
            except Exception:
                return default_name
        """Import a .py (console/Tkinter/PyQt6) script on-device and register it as a YuriStore app."""
        try:
            from pathlib import Path
            from PyQt6.QtWidgets import QFileDialog, QMessageBox
            path, _ = QFileDialog.getOpenFileName(self, "Select Python App", "", "Python Files (*.py)", options=QFileDialog.Option.DontUseNativeDialog)
            if not path:
                return
            src_path = Path(path)
            app_slug = src_path.stem.lower().replace(" ", "_")
            store_dir = Path(globals().get("DATA_DIR") or globals().get("BASE_DIR") or Path.home() / ".local/share/yuriui") / "installed_py_apps"
            store_dir.mkdir(parents=True, exist_ok=True)
            dst_script = store_dir / f"{app_slug}.py"
            dst_script.write_text(src_path.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
            apps = self.state.setdefault("installed_py_apps", {})
            apps[app_slug] = {"name": src_path.stem, "script": str(dst_script)}
            self._schedule_save()
            QMessageBox.information(self, "YuriStore", f"Added {src_path.stem} (.py) to YuriStore.")
        except Exception as e:
            try:
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "YuriStore", f"Failed to import .py: {e}")
            except Exception:
                pass

    def build_store_view(self):
        lay = QVBoxLayout(self.store_view)
        lay.setContentsMargins(18, 48, 18, 42)
        lay.setSpacing(12)

        top = QHBoxLayout()
        hdr = QLabel("YuriStore")
        hdr.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        refresh_btn = LiquidGlassButton("Refresh", radius=18.0, accent="blue")
        self.store_refresh_btn = refresh_btn
        refresh_btn.setFixedHeight(38)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setFont(QFont("Sans", 11, QFont.Weight.Bold))
        refresh_btn.clicked.connect(self.fetch_github_store)
        top.addWidget(hdr)
        top.addStretch()
        sideload_btn = QPushButton("+ .ypkg")
        self.store_sideload_btn = sideload_btn
        sideload_btn.setFixedHeight(38)
        sideload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        sideload_btn.setStyleSheet(
            "background: rgba(56, 226, 199, 0.22); color: #38e2c7; "
            "border: 1.5px solid #38e2c7; border-radius: 14px; padding: 0 12px; font-weight: bold;"
        )
        sideload_btn.clicked.connect(self._sideload_ypkg_dialog)
        top.addWidget(sideload_btn)
        lay.addLayout(top)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(8)
        self.store_status_lbl = QLabel("Official YuriStore Catalog")
        self.store_status_lbl.setWordWrap(True)
        self.store_status_lbl.setStyleSheet("font-size: 12px; color: rgba(226,232,240,0.85); background: transparent;")
        self.store_bal_lbl = QLabel(f"YP: {int(self.state.get('balance', 0))}")
        self.store_bal_lbl.setStyleSheet(
            "background: rgba(245, 159, 0, 0.22); color: #fcd34d; "
            "border: 1px solid rgba(251, 191, 36, 0.45); border-radius: 11px; "
            "padding: 3px 10px; font-size: 11px; font-weight: bold;"
        )
        meta_row.addWidget(self.store_status_lbl, 1)
        meta_row.addWidget(self.store_bal_lbl)
        lay.addLayout(meta_row)

        self.store_filter_mode = "all"
        self.store_search_in = QLineEdit()
        self.store_search_in.setPlaceholderText("Search YuriStore apps...")
        self.store_search_in.setClearButtonEnabled(True)
        self.store_search_in.setFixedHeight(36)
        self.store_search_in.setStyleSheet(
            "QLineEdit { background: rgba(15, 20, 34, 0.72); color: #f8fafc; "
            "border: 1px solid rgba(255,255,255,0.16); border-radius: 12px; padding: 0 12px; font-size: 12px; }"
            "QLineEdit:focus { border: 1px solid #38e2c7; }"
        )
        self.store_search_in.textChanged.connect(lambda _t: self._render_store_list())
        lay.addWidget(self.store_search_in)

        f_row = QHBoxLayout()
        f_row.setSpacing(6)
        self.store_filter_btns = {}
        for fkey, flbl in (("all", "All"), ("free", "Free"), ("paid", "Paid YP"), ("installed", "Installed")):
            fb = QPushButton(flbl)
            fb.setFixedHeight(30)
            fb.setCursor(Qt.CursorShape.PointingHandCursor)
            fb.clicked.connect(lambda _, k=fkey: self._set_store_filter(k))
            f_row.addWidget(fb, 1)
            self.store_filter_btns[fkey] = fb
        lay.addLayout(f_row)
        self._refresh_store_filter_btns()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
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
        cache_f = DATA_DIR / "store_cache.json"
        if cache_f.exists() and not self.last_store_items:
            try:
                cached = json.loads(cache_f.read_text(encoding="utf-8"))
                if isinstance(cached, list) and cached:
                    self.last_store_items = cached
                    self._render_store_list()
            except Exception:
                pass
        self.store_status_lbl.setText(self.tr("store_loading"))
        worker = GitHubCatalogWorker(STORE_GITHUB_REPO)
        worker.finished_catalog.connect(self.on_store_catalog_loaded)
        self.workers.append(worker)
        worker.finished.connect(lambda: self.workers.remove(worker) if worker in self.workers else None)
        worker.start()

    def on_store_catalog_loaded(self, items: list, err: str):
        if items:
            self.last_store_items = items
            try:
                (DATA_DIR / "store_cache.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
        elif not self.last_store_items:
            self.last_store_items = []
        self._render_store_list(err)

    def _store_item_price(self, item: dict) -> int:
        raw = item.get("price_yp", item.get("price", None))
        val = 0
        try:
            if raw is not None and str(raw).strip() != "":
                val = max(0, int(raw))
        except Exception:
            val = 0
        if val <= 0:
            key = f"{item.get('package_id', '')} {item.get('name', '')}".strip().lower()
            if "saiko" in key and "sutoka" in key:
                return 550 if "lite" in key else 1770
        return val

    def _current_device_key(self) -> str:
        ui_m = getattr(self, "ui_mode", "mobile")
        if ui_m == "xmb":
            return "handheld"
        if ui_m in ("pc", "tablet", "mobile"):
            return ui_m
        if getattr(self, "tablet_mode", False):
            return "tablet"
        if getattr(self, "pc_mode", False):
            return "pc"
        return "mobile"

    def _parse_supported_devices(self, raw) -> list:
        if not raw:
            return ["tablet", "pc", "mobile", "handheld"]
        txt = str(raw).strip().strip('"').strip("'").lower()
        parts = [x.strip() for x in txt.replace(";", ",").split(",") if x.strip()]
        norm = []
        for x in parts:
            if x in ("xmb", "console", "trimui"):
                x = "handheld"
            if x in ("desktop", "laptop"):
                x = "pc"
            if x in ("phone", "android"):
                x = "mobile"
            if x and x not in norm:
                norm.append(x)
        return norm or ["tablet", "pc", "mobile", "handheld"]

    def _is_device_supported(self, raw) -> bool:
        return self._current_device_key() in self._parse_supported_devices(raw)

    def _store_item_key(self, item: dict) -> str:
        return str(item.get("package_id") or item.get("name") or "").strip().lower()

    def _is_store_app_owned(self, item: dict, is_inst: bool) -> bool:
        if is_inst:
            return True
        if self._store_item_price(item) <= 0:
            return True
        purchased = {str(x).strip().lower() for x in self.state.get("purchased_apps", [])}
        k1 = self._store_item_key(item)
        k2 = str(item.get("name") or "").strip().lower()
        return (k1 in purchased) or (k2 in purchased)

    def _set_store_filter(self, mode: str):
        self.store_filter_mode = str(mode or "all").lower()
        self._refresh_store_filter_btns()
        self._render_store_list()

    def _refresh_store_filter_btns(self):
        cur = getattr(self, "store_filter_mode", "all")
        on_css = (
            "background: #4c66f5; color: #ffffff; border-radius: 10px; "
            "font-weight: bold; font-size: 11px; border: 1px solid rgba(255,255,255,0.32);"
        )
        off_css = (
            "background: rgba(255,255,255,0.10); color: #cbd5e1; border-radius: 10px; "
            "font-weight: bold; font-size: 11px; border: 1px solid rgba(255,255,255,0.12);"
        )
        for k, b in getattr(self, "store_filter_btns", {}).items():
            b.setStyleSheet(on_css if k == cur else off_css)

    def _confirm_buy_store_app(self, item: dict):
        name = str(item.get("name", "App"))
        price = self._store_item_price(item)
        bal = int(self.state.get("balance", 0))
        remote_ver = str(item.get("version", "")).strip()
        can_buy = bal >= price

        def build(body):
            lbl_info = QLabel(f"Purchase {name} for {price} YP?")
            lbl_info.setWordWrap(True)
            lbl_info.setStyleSheet("font-size: 14px; font-weight: bold; background: transparent;")
            body.addWidget(lbl_info)

            lbl_bal = QLabel(f"Your balance: {bal} YP   |   After purchase: {bal - price} YP")
            lbl_bal.setWordWrap(True)
            lbl_bal.setStyleSheet(
                "font-size: 12px; background: transparent; color: #a7f3d0;"
                if can_buy else
                "font-size: 12px; background: transparent; color: #fca5a5;"
            )
            body.addWidget(lbl_bal)

            if not can_buy:
                lbl_err = QLabel("Not enough YP balance to buy this app.")
                lbl_err.setWordWrap(True)
                lbl_err.setStyleSheet("font-size: 11px; color: #f87171; background: transparent;")
                body.addWidget(lbl_err)

            row = QHBoxLayout()
            row.setSpacing(8)
            btn_cancel = QPushButton("Cancel")
            btn_cancel.setFixedHeight(40)
            btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_cancel.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 12px; font-weight: bold;")
            btn_cancel.clicked.connect(self.close_system_modal)

            btn_buy = QPushButton(f"Buy • {price} YP")
            btn_buy.setFixedHeight(40)
            btn_buy.setEnabled(can_buy)
            btn_buy.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_buy.setStyleSheet(
                "background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #f59e0b, stop:1 #f97316); "
                "color: #0b0f19; border-radius: 12px; font-weight: bold;"
                if can_buy else
                "background: rgba(255,255,255,0.08); color: rgba(255,255,255,0.35); border-radius: 12px; font-weight: bold;"
            )

            def do_buy():
                cur_bal = int(self.state.get("balance", 0))
                if cur_bal < price:
                    self.show_toast("YuriStore", "Not enough YP!")
                    return
                self.record_wallet_tx(-price, f"YuriStore: {name}")
                purchased = list(self.state.get("purchased_apps", []))
                key = self._store_item_key(item)
                if key and key not in purchased:
                    purchased.append(key)
                if name.lower() not in [str(x).lower() for x in purchased]:
                    purchased.append(name.lower())
                self.state["purchased_apps"] = purchased
                save_state(self.state)
                self.close_system_modal()
                self.show_toast("YuriStore", f"Purchased {name} (-{price} YP)")
                self._render_store_list()
                self.install_from_github(item["url"], name, remote_ver)

            btn_buy.clicked.connect(do_buy)
            row.addWidget(btn_cancel, 1)
            row.addWidget(btn_buy, 1)
            body.addLayout(row)

        self.show_system_modal("Confirm Purchase", build)

    def _render_store_list(self, err: str = ""):
        if 'store' not in getattr(self, '_built_views', set()):
            return
        if hasattr(self, "store_bal_lbl"):
            self.store_bal_lbl.setText(f"YP: {int(self.state.get('balance', 0))}")
        while self.store_list_layout.count():
            it = self.store_list_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        if err:
            self.store_status_lbl.setText(err)
            return

        all_items = [it for it in self.last_store_items if it.get("name") not in BASE_APP_NAMES]
        installed_map = {a["name"]: a for a in self.state.get("apps", [])}
        q = self.store_search_in.text().strip().lower() if hasattr(self, "store_search_in") else ""
        fmode = getattr(self, "store_filter_mode", "all")

        items = []
        for it in all_items:
            is_inst = it["name"] in installed_map
            price = self._store_item_price(it)
            if fmode == "free" and price > 0:
                continue
            if fmode == "paid" and price <= 0:
                continue
            if fmode == "installed" and not is_inst:
                continue
            if q:
                loc_n, loc_d = self.display_store_item(it)
                hay = f"{it.get('name','')} {loc_n} {loc_d}".lower()
                if q not in hay:
                    continue
            items.append(it)

        self.store_status_lbl.setText(self.tr("store_count", n=len(items)))

        if not items:
            empty_lbl = QLabel("No matching apps found.")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setStyleSheet("color: rgba(226,232,240,0.60); font-size: 12px; padding: 24px; background: transparent;")
            self.store_list_layout.addWidget(empty_lbl)
            return

        for item in items:
            card = QFrame()
            is_inst = item["name"] in installed_map
            price = self._store_item_price(item)
            owned = self._is_store_app_owned(item, is_inst)
            border_col = "rgba(251, 191, 36, 0.35)" if (price > 0 and not owned) else "rgba(255, 255, 255, 0.12)"
            card.setStyleSheet(
                f"QFrame {{ background: rgba(15, 20, 34, 0.72); border: 1px solid {border_col}; border-radius: 18px; }}"
            )
            c_lay = QHBoxLayout(card)
            c_lay.setContentsMargins(14, 12, 14, 12)
            c_lay.setSpacing(10)

            info = QVBoxLayout()
            info.setSpacing(3)

            loc_name, loc_desc = self.display_store_item(item)
            title_row = QHBoxLayout()
            title_row.setSpacing(6)
            title_btn = QPushButton(loc_name)
            title_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            title_btn.setStyleSheet("text-align: left; background: transparent; border: none; color: #ffffff; font-size: 14px; font-weight: bold; padding: 0;")
            title_btn.clicked.connect(lambda _, it=item: self.show_store_details(it))
            title_row.addWidget(title_btn)

            remote_ver = str(item.get("version", "")).strip()
            if remote_ver:
                v_lbl = QLabel(f"v{remote_ver}")
                v_lbl.setStyleSheet("background: rgba(255,255,255,0.10); color: #cbd5e1; border-radius: 6px; padding: 1px 6px; font-size: 10px; border: none;")
                title_row.addWidget(v_lbl)

            if price > 0:
                p_lbl = QLabel("OWNED" if owned else f"{price} YP")
                p_lbl.setStyleSheet(
                    "background: rgba(16,185,129,0.22); color: #6ee7b7; border-radius: 6px; padding: 1px 6px; font-size: 10px; font-weight: bold; border: none;"
                    if owned else
                    "background: rgba(245,158,11,0.22); color: #fcd34d; border-radius: 6px; padding: 1px 6px; font-size: 10px; font-weight: bold; border: none;"
                )
                title_row.addWidget(p_lbl)
            sup_raw = item.get("supported_devices", "")
            if sup_raw:
                sup_list = self._parse_supported_devices(sup_raw)
                cur_dev = self._current_device_key()
                if cur_dev not in sup_list:
                    d_badge = QLabel(f"Not for {cur_dev}")
                    d_badge.setStyleSheet("background: rgba(244,63,94,0.22); color: #fda4af; border-radius: 6px; padding: 1px 6px; font-size: 10px; font-weight: bold; border: none;")
                    title_row.addWidget(d_badge)
                elif len(sup_list) < 4:
                    d_badge = QLabel("/".join(x.upper() for x in sup_list))
                    d_badge.setStyleSheet("background: rgba(56,189,248,0.18); color: #bae6fd; border-radius: 6px; padding: 1px 6px; font-size: 10px; border: none;")
                    title_row.addWidget(d_badge)
            title_row.addStretch()
            info.addLayout(title_row)

            sub_txt = (self.tr("store_installed_dot") if is_inst else "") + (loc_desc or self.tr("store_tap_details"))
            d_lbl = QLabel(sub_txt)
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet("font-size: 11px; color: rgba(226,232,240,0.75); border: none; background: transparent;")
            info.addWidget(d_lbl)

            inst_app = installed_map.get(item["name"]) if is_inst else None
            local_ver = str(inst_app.get("version", "")).strip() if inst_app else ""
            has_update = bool(is_inst and remote_ver and remote_ver != local_ver)
            if has_update:
                act_btn = QPushButton(self.tr("store_update"))
                act_btn.setStyleSheet("background: #f59f00; color: #071514; border-radius: 12px; padding: 0 14px; font-weight: bold; border: none;")
                act_btn.clicked.connect(lambda _, u=item["url"], n=item["name"], v=remote_ver: self.install_from_github(u, n, v))
            elif is_inst:
                act_btn = QPushButton(self.tr("store_open"))
                act_btn.setStyleSheet("background: #4c66f5; color: #fff; border-radius: 12px; padding: 0 14px; font-weight: bold; border: none;")
                act_btn.clicked.connect(lambda _, app_obj=inst_app: self.launch_app(app_obj, self.dock_store_btn))
            elif price > 0 and not owned:
                act_btn = QPushButton(f"Buy {price} YP")
                act_btn.setStyleSheet(
                    "background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #f59e0b, stop:1 #f97316); "
                    "color: #0b0f19; border-radius: 12px; padding: 0 14px; font-weight: bold; border: none;"
                )
                act_btn.clicked.connect(lambda _, it=item: self._confirm_buy_store_app(it))
            else:
                act_btn = QPushButton(self.tr("store_install"))
                act_btn.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 12px; padding: 0 14px; font-weight: bold; border: none;")
                act_btn.clicked.connect(lambda _, u=item["url"], n=item["name"], v=remote_ver: self.install_from_github(u, n, v))
            act_btn.setFixedHeight(38)
            act_btn.setCursor(Qt.CursorShape.PointingHandCursor)

            c_lay.addLayout(info, 1)
            c_lay.addWidget(act_btn)
            self.store_list_layout.addWidget(card)

    def _clear_system_modal_body(self):
        def _clear_layout(lay):
            while lay.count():
                it = lay.takeAt(0)
                w = it.widget()
                sub = it.layout()
                if w is not None:
                    w.setParent(None)
                    w.hide()
                    w.deleteLater()
                elif sub is not None:
                    _clear_layout(sub)
        _clear_layout(self.modal_body_lay)


    def _sync_osk_viewport_scale(self):
        if not hasattr(self, "osk"):
            return
        vis = bool(self.osk.isVisible())
        if vis == getattr(self, "_osk_active", False):
            if vis:
                self.osk.raise_()
            return
        self._osk_active = vis
        targets = []
        for v in (getattr(self, "store_view", None), getattr(self, "wallet_view", None), getattr(self, "settings_view", None), getattr(self, "app_view", None)):
            if v is not None:
                targets.append(v)
        for av in getattr(self, "app_views", {}).values():
            if av is not None:
                targets.append(av)

        if vis:
            kbd_h = max(170, self.osk.height() + 12)
            avail_h = max(180, self.H - kbd_h - 44)
            scale = max(0.55, min(1.0, avail_h / max(1, self.H)))
            for w in targets:
                if id(w) not in self._osk_saved_geos:
                    self._osk_saved_geos[id(w)] = (w.geometry(), w.property("styleSheet"))
                g, _ = self._osk_saved_geos[id(w)]
                new_h = max(180, int(g.height() * scale))
                w.setGeometry(g.x(), 40, g.width(), new_h)
                wv = getattr(w, "_yuri_webview", None)
                if wv is not None and wv.isVisible():
                    try:
                        wv.setZoomFactor(scale)
                    except Exception:
                        pass
            if hasattr(self, "modal_card") and self.modal_overlay.isVisible():
                self.modal_card.move(self.modal_card.x(), max(8, 44))
            self.osk.raise_()
        else:
            for w in targets:
                saved = self._osk_saved_geos.pop(id(w), None)
                if saved is not None:
                    g, _ = saved
                    w.setGeometry(g)
                    wv = getattr(w, "_yuri_webview", None)
                    if wv is not None:
                        try:
                            wv.setZoomFactor(1.0)
                        except Exception:
                            pass

    def close_system_modal(self):
        if hasattr(self, "osk"):
            self.osk.hide()
        cur_anim = getattr(self, "_modal_anim", None)
        if cur_anim is not None:
            try:
                cur_anim.stop()
            except Exception:
                pass
            self._modal_anim = None
        if not self.modal_overlay.isVisible():
            self._clear_system_modal_body()
            return
        anim = QPropertyAnimation(self.modal_opacity, b"opacity", self)
        self._modal_anim = anim
        anim.setDuration(140)
        anim.setStartValue(self.modal_opacity.opacity())
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        def done():
            if getattr(self, "_modal_anim", None) is anim:
                self._modal_anim = None
            self.modal_overlay.hide()
            self._clear_system_modal_body()
            if anim in self.active_anims:
                self.active_anims.remove(anim)
        self.active_anims.append(anim)
        anim.finished.connect(done)
        anim.start()

    def show_system_modal(self, title: str, builder_fn):
        while self.modal_body_lay.count():
            it = self.modal_body_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                while it.layout().count():
                    sub = it.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()
        self.modal_title_lbl.setText(title)
        builder_fn(self.modal_body_lay)

        mw = min(350, self.W - 36)
        self.modal_card.setFixedWidth(mw)
        self.modal_card.adjustSize()
        mh = min(self.H - 120, max(160, self.modal_card.sizeHint().height()))
        self.modal_card.setFixedHeight(mh)
        tx = (self.W - mw) // 2
        ty = max(54, (self.H - mh) // 2 - 20)

        self.modal_opacity.setOpacity(0.0)
        self.modal_overlay.show()
        self.modal_overlay.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

        self.modal_card.setGeometry(tx, ty + 28, mw, mh)
        a_op = QPropertyAnimation(self.modal_opacity, b"opacity", self)
        a_op.setDuration(220)
        a_op.setStartValue(0.0)
        a_op.setEndValue(1.0)
        a_op.setEasingCurve(QEasingCurve.Type.OutCubic)
        a_pos = QPropertyAnimation(self.modal_card, b"pos", self)
        a_pos.setDuration(280)
        a_pos.setStartValue(QPoint(tx, ty + 28))
        a_pos.setEndValue(QPoint(tx, ty))
        sc = QEasingCurve(QEasingCurve.Type.OutBack)
        sc.setOvershoot(0.35)
        a_pos.setEasingCurve(sc)
        self.active_anims.extend([a_op, a_pos])
        a_op.finished.connect(lambda: self.active_anims.remove(a_op) if a_op in self.active_anims else None)
        a_pos.finished.connect(lambda: self.active_anims.remove(a_pos) if a_pos in self.active_anims else None)
        a_op.start()
        a_pos.start()

    def show_store_details(self, item: dict):
        installed_map = {a["name"]: a for a in self.state.get("apps", [])}
        is_inst = item["name"] in installed_map
        loc_name, loc_desc = self.display_store_item(item)
        def build(lay):
            st_lbl = QLabel(self.tr("store_status_inst") if is_inst else self.tr("store_status_not"))
            st_lbl.setStyleSheet("color: #38e2c7; font-size: 12px; font-weight: bold;")
            d_lbl = QLabel(loc_desc or self.tr("store_no_desc"))
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet("color: #f3f6ff; font-size: 13px;")
            u_lbl = QLabel(self.tr("store_pkg", url=item.get("url", "")))
            u_lbl.setWordWrap(True)
            u_lbl.setStyleSheet("color: #9aa8cc; font-size: 10px;")
            lay.addWidget(st_lbl)
            lay.addWidget(d_lbl)
            lay.addWidget(u_lbl)
            row = QHBoxLayout()
            if is_inst:
                b_open = QPushButton(self.tr("store_open"))
                b_open.setFixedHeight(38)
                b_open.setStyleSheet("background:#4c66f5;color:#fff;border-radius:12px;font-weight:bold;")
                b_open.clicked.connect(lambda: (self.close_system_modal(), self.launch_app(installed_map[item["name"]], self.dock_store_btn)))
                b_re = QPushButton(self.tr("store_reinstall"))
                b_re.setFixedHeight(38)
                b_re.setStyleSheet("background:rgba(255,255,255,0.16);color:#fff;border-radius:12px;font-weight:bold;")
                b_re.clicked.connect(lambda: (self.close_system_modal(), self.install_from_github(item["url"], item["name"], str(item.get("version", "")))))
                row.addWidget(b_open, 1)
                row.addWidget(b_re, 1)
            else:
                b_inst = QPushButton(self.tr("store_install"))
                b_inst.setFixedHeight(38)
                b_inst.setStyleSheet("background:#18bfa5;color:#071514;border-radius:12px;font-weight:bold;")
                b_inst.clicked.connect(lambda: (self.close_system_modal(), self.install_from_github(item["url"], item["name"], str(item.get("version", "")))))
                row.addWidget(b_inst, 1)
            lay.addLayout(row)
        self.show_system_modal(loc_name, build)

    def install_from_github(self, url: str, name: str, version: str = ""):
        self._pending_pkg_version = version
        self.show_toast("YuriStore", self.tr("store_downloading", name=name))
        worker = GitHubDownloadWorker(url, name)
        worker.finished_download.connect(self.on_github_downloaded)
        self.workers.append(worker)
        worker.finished.connect(lambda: self.workers.remove(worker) if worker in self.workers else None)
        worker.start()

    def on_github_downloaded(self, tmp_path: str, name: str, err: str):
        if err or not tmp_path:
            self.show_toast("YuriStore", self.tr("store_dl_err", name=name, err=err))
            return
        self._install_ypkg_file(tmp_path, fallback_name=name)
        if self.last_store_items:
            self._render_store_list()
        try:
            os.remove(tmp_path)
        except Exception:
            pass

    def build_wallet_view(self):
        lay = QVBoxLayout(self.wallet_view)
        lay.setContentsMargins(18, 48, 18, 42)
        lay.setSpacing(10)

        self.wallet_card_lbl = QLabel()
        cw = self.W - 64
        self.wallet_card_lbl.setFixedSize(cw, int(cw * 210 / 400))
        self.wallet_card_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.wallet_card_lbl, 0, Qt.AlignmentFlag.AlignCenter)

        nav = QHBoxLayout()
        btn_prev = LiquidGlassButton("<", radius=14.0)
        btn_next = LiquidGlassButton(">", radius=14.0)
        self.skin_name_lbl = QLabel("Genshin Impact")
        self.skin_name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.skin_name_lbl.setFont(QFont("Sans", 11, QFont.Weight.Bold))
        for b in (btn_prev, btn_next):
            b.setFixedSize(38, 32)
            b.setFont(QFont("Sans", 12, QFont.Weight.Bold))
        btn_prev.clicked.connect(lambda: self.switch_wallet_skin(-1))
        btn_next.clicked.connect(lambda: self.switch_wallet_skin(1))
        nav.addWidget(btn_prev)
        nav.addWidget(self.skin_name_lbl, 1)
        nav.addWidget(btn_next)
        lay.addLayout(nav)

        bal_row = QHBoxLayout()
        self.wallet_bal_lbl = QLabel("Your Balance : 576 YP")
        self.wallet_bal_lbl.setFont(QFont("Sans", 16, QFont.Weight.Bold))
        self.wallet_id_lbl = QLabel(f"ID: {self.state.get('wallet_id', '000 000')}")
        self.wallet_id_lbl.setStyleSheet("font-size: 11px; opacity: 0.8; background: transparent;")
        self.wallet_copy_btn = LiquidGlassButton(self.tr("wal_copy"), radius=14.0)
        self.wallet_copy_btn.setFixedHeight(30)
        self.wallet_copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.wallet_copy_btn.setFont(QFont("Sans", 10, QFont.Weight.Bold))
        self.wallet_copy_btn.clicked.connect(self.copy_wallet_id)
        bal_col = QVBoxLayout()
        bal_col.setSpacing(2)
        bal_col.addWidget(self.wallet_bal_lbl)
        bal_col.addWidget(self.wallet_id_lbl)
        bal_row.addLayout(bal_col, 1)
        bal_row.addWidget(self.wallet_copy_btn)
        lay.addLayout(bal_row)

        acts = QHBoxLayout()
        acts.setSpacing(8)
        self.wal_btn_topup = QPushButton(self.tr("wal_topup"))
        self.wal_btn_send = QPushButton(self.tr("wal_send"))
        self.wal_btn_promo = QPushButton(self.tr("wal_promo"))
        self.wal_btn_daily = QPushButton(self.tr("wal_daily"))
        self.wal_btn_topup.hide()
        for b, bg in (
            (self.wal_btn_send, "#4c66f5"),
            (self.wal_btn_promo, "#18bfa5"),
            (self.wal_btn_daily, "rgba(255,255,255,0.20)"),
        ):
            b.setFixedHeight(36)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            fg = "#071514" if bg == "#18bfa5" else "#fff"
            b.setStyleSheet(f"background: {bg}; color: {fg}; border-radius: 12px; font-weight: bold; font-size: 11px;")
            acts.addWidget(b, 1)
        self.wal_btn_topup.clicked.connect(self.wallet_topup_dialog)
        self.wal_btn_send.clicked.connect(self.wallet_transfer_dialog)
        self.wal_btn_promo.clicked.connect(self.wallet_promo_dialog)
        self.wal_btn_daily.clicked.connect(self.wallet_claim_daily)
        lay.addLayout(acts)

        self.wal_hist_hdr = QLabel(self.tr("wal_hist"))
        self.wal_hist_hdr.setFont(QFont("Sans", 12, QFont.Weight.Bold))
        lay.addWidget(self.wal_hist_hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        host = QWidget()
        host.setStyleSheet("background: transparent;")
        self.wal_hist_lay = QVBoxLayout(host)
        self.wal_hist_lay.setContentsMargins(0, 0, 0, 0)
        self.wal_hist_lay.setSpacing(6)
        self.wal_hist_lay.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(host)
        lay.addWidget(scroll, 1)

    def copy_wallet_id(self):
        wid = str(self.state.get("wallet_id", "000 000"))
        cb = QApplication.clipboard()
        if cb:
            cb.setText(wid)
        self.show_toast("YuriPay", self.tr("wal_copied"))

    def trigger_anticheat(self, reason_key: str = "ac_r_tx"):
        self.state["balance"] = 0
        self.state["anticheat_reason"] = ""
        self.state["wallet_history"] = [{
            "time": time.strftime("%d.%m %H:%M"),
            "delta": 0,
            "title": "Anti-Cheat: Balance Reset (0 YP)",
        }]
        save_state(self.state)
        self.refresh_wallet()
        msg = self.tr("ac_msg", reason=self.tr(reason_key))
        self.show_toast(self.tr("ac_title"), msg)
        def _build_ac(lay):
            lbl = QLabel(msg)
            lbl.setWordWrap(True)
            lbl.setStyleSheet('color: #ff6b8b; font-size: 13px; font-weight: bold;')
            b_ok = QPushButton('OK')
            b_ok.setFixedHeight(38)
            b_ok.setStyleSheet('background: #e0315a; color: #fff; border-radius: 12px; font-weight: bold;')
            b_ok.clicked.connect(self.close_system_modal)
            lay.addWidget(lbl)
            lay.addWidget(b_ok)
        self.show_system_modal(self.tr('ac_title'), _build_ac)

    def _check_anticheat_startup(self):
        rk = str(self.state.get("anticheat_reason", "")).strip()
        if rk:
            self.state["anticheat_reason"] = ""
            save_state(self.state)
            msg = self.tr("ac_msg", reason=self.tr(rk))
            self.show_toast(self.tr("ac_title"), msg)
            def _build_ac(lay):
                lbl = QLabel(msg)
                lbl.setWordWrap(True)
                lbl.setStyleSheet('color: #ff6b8b; font-size: 13px; font-weight: bold;')
                b_ok = QPushButton('OK')
                b_ok.setFixedHeight(38)
                b_ok.setStyleSheet('background: #e0315a; color: #fff; border-radius: 12px; font-weight: bold;')
                b_ok.clicked.connect(self.close_system_modal)
                lay.addWidget(lbl)
                lay.addWidget(b_ok)
            self.show_system_modal(self.tr('ac_title'), _build_ac)

    def record_wallet_tx(self, delta: int, title: str):
        if int(delta) > MAX_VALID_TX_DELTA or _scan_fake_records():
            reason_key = "ac_r_tx" if int(delta) > MAX_VALID_TX_DELTA else "ac_r_rec"
            self.trigger_anticheat(reason_key)
            return
        self.state["balance"] = max(0, int(self.state.get("balance", 0)) + int(delta))
        hist = self.state.setdefault("wallet_history", [])
        hist.insert(0, {
            "time": time.strftime("%d.%m %H:%M"),
            "delta": int(delta),
            "title": str(title),
        })
        if len(hist) > 60:
            del hist[60:]
        save_state(self.state)
        self.refresh_wallet()

    def wallet_topup_dialog(self):
        self.show_toast("YuriPay", self.tr("wal_promo"))

    def wallet_transfer_dialog(self):
        def build(lay):
            to_in = QLineEdit()
            to_in.setPlaceholderText(self.tr("wal_enter_to"))
            amt_in = QLineEdit("50")
            amt_in.setPlaceholderText(self.tr("wal_enter_amt"))
            note_in = QLineEdit()
            note_in.setPlaceholderText(self.tr("wal_enter_note"))
            for inp in (to_in, amt_in, note_in):
                inp.setFixedHeight(36)
                inp.setStyleSheet("background:rgba(255,255,255,0.12);color:#fff;border-radius:10px;padding:0 10px;")
            lay.addWidget(to_in)
            lay.addWidget(amt_in)
            lay.addWidget(note_in)
            row = QHBoxLayout()
            b_ok = QPushButton(self.tr("wal_ok"))
            b_no = QPushButton(self.tr("wal_cancel"))
            b_ok.setFixedHeight(38)
            b_no.setFixedHeight(38)
            b_ok.setStyleSheet("background:#4c66f5;color:#fff;border-radius:12px;font-weight:bold;")
            b_no.setStyleSheet("background:rgba(255,255,255,0.14);color:#fff;border-radius:12px;font-weight:bold;")
            b_no.clicked.connect(self.close_system_modal)
            def do_send():
                target = to_in.text().strip() or "000 000"
                try:
                    v = int(float(amt_in.text().strip()))
                except Exception:
                    v = 0
                if v <= 0:
                    self.show_toast("YuriPay", self.tr("wal_bad_amt"))
                    return
                if v > int(self.state.get("balance", 0)):
                    self.show_toast("YuriPay", self.tr("wal_no_funds"))
                    return
                note = note_in.text().strip()
                label = f"-> {target}" + (f" ({note})" if note else "")
                self.record_wallet_tx(-v, label)
                self.show_toast("YuriPay", self.tr("wal_sent_ok", amt=v, to=target))
                self.close_system_modal()
            b_ok.clicked.connect(do_send)
            row.addWidget(b_no, 1)
            row.addWidget(b_ok, 1)
            lay.addLayout(row)
        self.show_system_modal(self.tr("wal_send"), build)

    def wallet_promo_dialog(self):
        promos = {"YURIUI": 100, "VIP": 250, "BONUS": 50}
        def build(lay):
            p_in = QLineEdit()
            p_in.setPlaceholderText(self.tr("wal_enter_promo"))
            p_in.setFixedHeight(38)
            p_in.setStyleSheet("background:rgba(255,255,255,0.12);color:#fff;border-radius:10px;padding:0 10px;")
            lay.addWidget(p_in)
            row = QHBoxLayout()
            b_ok = QPushButton(self.tr("wal_ok"))
            b_no = QPushButton(self.tr("wal_cancel"))
            b_ok.setFixedHeight(38)
            b_no.setFixedHeight(38)
            b_ok.setStyleSheet("background:#18bfa5;color:#071514;border-radius:12px;font-weight:bold;")
            b_no.setStyleSheet("background:rgba(255,255,255,0.14);color:#fff;border-radius:12px;font-weight:bold;")
            b_no.clicked.connect(self.close_system_modal)
            def do_promo():
                code_txt = p_in.text().strip().upper()
                if code_txt not in promos:
                    self.show_toast("YuriPay", self.tr("wal_promo_bad"))
                    return
                used = self.state.setdefault("used_promos", [])
                if code_txt in used:
                    self.show_toast("YuriPay", self.tr("wal_promo_used"))
                    return
                amt = promos[code_txt]
                used.append(code_txt)
                self.record_wallet_tx(amt, f"Promo: {code_txt}")
                self.show_toast("YuriPay", self.tr("wal_promo_ok", code=code_txt, amt=amt))
                self.close_system_modal()
            b_ok.clicked.connect(do_promo)
            row.addWidget(b_no, 1)
            row.addWidget(b_ok, 1)
            lay.addLayout(row)
        self.show_system_modal(self.tr("wal_promo"), build)

    def wallet_claim_daily(self):
        today = time.strftime("%Y-%m-%d")
        if self.state.get("daily_bonus_date") == today:
            self.show_toast("YuriPay", self.tr("wal_daily_wait"))
            return
        self.state["daily_bonus_date"] = today
        self.record_wallet_tx(25, self.tr("wal_daily"))
        self.show_toast("YuriPay", self.tr("wal_daily_ok"))

    def switch_wallet_skin(self, delta: int):
        idx = int(self.state.get("wallet_skin", 0))
        idx = (idx + delta) % len(WALLET_SKINS)
        self.state["wallet_skin"] = idx
        save_state(self.state)
        self.refresh_wallet()

    def _make_settings_icon(self, key: str) -> QIcon:
        svgs = {
            "set_about": ('#0ea5e9', '<circle cx="12" cy="12" r="9" fill="none" stroke="#fff" stroke-width="2"/><line x1="12" y1="11" x2="12" y2="16" stroke="#fff" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="7.5" r="1.2" fill="#fff"/>'),
            "set_langs": ('#14b8a6', '<circle cx="12" cy="12" r="9" fill="none" stroke="#fff" stroke-width="2"/><ellipse cx="12" cy="12" rx="4" ry="9" fill="none" stroke="#fff" stroke-width="1.6"/><line x1="3" y1="12" x2="21" y2="12" stroke="#fff" stroke-width="1.6"/>'),
            "set_apps": ('#6366f1', '<rect x="4" y="4" width="6.5" height="6.5" rx="1.8" fill="#fff"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.8" fill="#fff"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.8" fill="#fff"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.8" fill="#fff"/>'),
            "set_home": ('#f59e0b', '<path d="M4 11L12 4l8 7v8a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19z" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>'),
            "set_display": ('#ec4899', '<circle cx="12" cy="12" r="4.2" fill="#fff"/><line x1="12" y1="3" x2="12" y2="5.5" stroke="#fff" stroke-width="2" stroke-linecap="round"/><line x1="12" y1="18.5" x2="12" y2="21" stroke="#fff" stroke-width="2" stroke-linecap="round"/><line x1="3" y1="12" x2="5.5" y2="12" stroke="#fff" stroke-width="2" stroke-linecap="round"/><line x1="18.5" y1="12" x2="21" y2="12" stroke="#fff" stroke-width="2" stroke-linecap="round"/>'),
            "set_cc": ('#10b981', '<line x1="4" y1="8" x2="20" y2="8" stroke="#fff" stroke-width="2" stroke-linecap="round"/><circle cx="9" cy="8" r="2.5" fill="#fff"/><line x1="4" y1="16" x2="20" y2="16" stroke="#fff" stroke-width="2" stroke-linecap="round"/><circle cx="15" cy="16" r="2.5" fill="#fff"/>'),
            "set_lock": ('#f43f5e', '<rect x="5" y="11" width="14" height="9" rx="2.5" fill="none" stroke="#fff" stroke-width="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3" fill="none" stroke="#fff" stroke-width="2"/>'),
        }
        col, body = svgs.get(key, ('#4c66f5', '<circle cx="12" cy="12" r="6" fill="#fff"/>'))
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="24" height="24" rx="7" fill="{col}"/>{body}</svg>'
        pm = QPixmap(28, 28)
        pm.fill(Qt.GlobalColor.transparent)
        r = QSvgRenderer(svg.encode("utf-8"))
        p = QPainter(pm)
        r.render(p)
        p.end()
        return QIcon(pm)

    def _make_settings_subpage(self, title_key: str):
        page = QWidget()
        p_lay = QVBoxLayout(page)
        p_lay.setContentsMargins(0, 0, 0, 0)
        p_lay.setSpacing(12)

        top = QHBoxLayout()
        b_back = QPushButton(self.tr("set_back"))
        b_back.setFixedHeight(36)
        b_back.setCursor(Qt.CursorShape.PointingHandCursor)
        b_back.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 12px; padding: 0 12px; font-weight: bold;")
        b_back.clicked.connect(lambda: self._slide_settings_to(0))
        hdr = QLabel(self.tr(title_key))
        hdr.setFont(QFont("Sans", 17, QFont.Weight.Bold))
        top.addWidget(b_back)
        top.addSpacing(8)
        top.addWidget(hdr, 1)
        p_lay.addLayout(top)

        self.set_back_btns.append(b_back)
        self.set_sub_hdrs.append(hdr)
        return page, p_lay

    def build_settings_view(self):
        self.settings_view.setAutoFillBackground(True)
        self.settings_view.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.settings_view.setStyleSheet("background-color: #141824;")
        self.settings_aurora_bg = _IridescentAboutBg(self.settings_view)
        self.settings_aurora_bg.setGeometry(0, 0, self.W, self.H)
        self.settings_aurora_bg.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.settings_aurora_bg.set_dark(self.state.get("dark_theme", False))
        self.settings_aurora_bg.lower()
        self.settings_aurora_bg.hide()
        lay = QVBoxLayout(self.settings_view)
        lay.setContentsMargins(18, 48, 18, 42)
        lay.setSpacing(10)

        self.settings_stack = QStackedWidget()
        self.settings_stack.setStyleSheet("QStackedWidget { background: transparent; border: none; }")
        self.settings_stack.layout().setStackingMode(QStackedLayout.StackingMode.StackAll)
        self._set_slide_grp = None
        self._set_slide_token = 0
        self.set_back_btns = []
        self.set_sub_hdrs = []

        # === Screen 1: Settings Home Menu ===
        home_page = QWidget()
        h_lay = QVBoxLayout(home_page)
        h_lay.setContentsMargins(0, 0, 0, 0)
        h_lay.setSpacing(12)

        sh_row = QHBoxLayout()
        self.set_home_back_btn = LiquidGlassButton("<", radius=18.0)
        self.set_home_back_btn.setFixedSize(40, 36)
        self.set_home_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_home_back_btn.setFont(QFont("Sans", 13, QFont.Weight.Bold))
        self.set_home_back_btn.clicked.connect(lambda: self.animate_to_view("home", self.set_home_back_btn))
        self.set_home_hdr = QLabel("Settings")
        self.set_home_hdr.setFont(QFont("Sans", 22, QFont.Weight.Bold))
        sh_row.addWidget(self.set_home_back_btn)
        sh_row.addWidget(self.set_home_hdr, 1)
        h_lay.addLayout(sh_row)
        h_lay.addSpacing(4)

        self.set_menu_btns = []
        menu_items = [
            (1, "set_about"),
            (2, "set_langs"),
            (3, "set_apps"),
            (4, "set_home"),
            (5, "set_display"),
            (6, "set_cc"),
            (7, "set_lock"),
        ]
        if bool(getattr(self, "is_yurios", False)):
            menu_items.append((9, "YuriOS"))
        for idx, key in menu_items:
            row_btn = QPushButton(f"  {key}")
            row_btn.setIcon(self._make_settings_icon(key))
            row_btn.setIconSize(QSize(28, 28))
            row_btn.setFixedHeight(58)
            row_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            row_btn.setStyleSheet(
                "QPushButton { text-align: left; padding: 0 18px; font-size: 15px; font-weight: 600;"
                "background: rgba(255,255,255,0.12); border-radius: 20px; border: 1px solid rgba(255,255,255,0.22); }"
                "QPushButton:hover { background: rgba(255,255,255,0.20); border: 1px solid rgba(56,226,199,0.65); }"
            )
            row_btn.clicked.connect(lambda _, i=idx: self._open_settings_page(i))
            h_lay.addWidget(row_btn)
            self.set_menu_btns.append(row_btn)
        h_lay.addStretch()
        self.settings_stack.addWidget(home_page)

        # === Page 1: About (150x100 YuriUI Plaque -> Page 8 OTA + 5 Spec Cards) ===
        p_about, ab_lay = self._make_settings_subpage("set_about")
        p_about.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        ab_lay.addSpacing(6)

        self.about_yuri_plaque = QPushButton()
        self.about_yuri_plaque.setFixedHeight(128)
        self.about_yuri_plaque.setCursor(Qt.CursorShape.PointingHandCursor)
        self.about_yuri_plaque.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(76, 102, 245, 0.92), stop:1 rgba(56, 226, 199, 0.86));"
            "border: 1px solid rgba(255,255,255,0.34); border-radius: 26px; }"
            "QPushButton:hover { border: 2px solid #ffffff; }"
        )
        pl_lay = QVBoxLayout(self.about_yuri_plaque)
        pl_lay.setContentsMargins(16, 14, 16, 14)
        pl_lay.setSpacing(4)
        pl_title = QLabel("YuriUI")
        pl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pl_title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        pl_title.setStyleSheet("font-size: 36px; font-weight: bold; color: #ffffff; background: transparent; letter-spacing: 1px;")
        pl_ver = QLabel(f"v{YURIUI_VERSION}")
        pl_ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pl_ver.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        pl_ver.setStyleSheet("font-size: 12px; font-weight: bold; color: #ffffff; background: rgba(0,0,0,0.22); border-radius: 9px; padding: 2px 12px;")
        self.about_plaque_hint = QLabel("Tap to check for updates")
        self.about_plaque_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.about_plaque_hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.about_plaque_hint.setStyleSheet("font-size: 11px; color: rgba(255,255,255,0.88); background: transparent;")
        pl_lay.addStretch()
        pl_lay.addWidget(pl_title)
        pl_lay.addWidget(pl_ver, 0, Qt.AlignmentFlag.AlignHCenter)
        pl_lay.addWidget(self.about_plaque_hint)
        pl_lay.addStretch()
        self.about_yuri_plaque.clicked.connect(self._open_ota_subpage)
        ab_lay.addWidget(self.about_yuri_plaque)
        ab_lay.addSpacing(6)

        specs = get_system_specs(BASE_DIR)
        _rend_backend, _rend_reason = _detect_yuriui_rendering_info()
        spec_rows = [
            ("Rendering :", _rend_backend),
            ("Render Source :", _rend_reason),
            ("Python Version :", specs["python"]),
            ("YuriUI Version :", specs["yuriui"]),
            ("Kernel Version :", specs["kernel"]),
            ("RAM :", specs["ram"]),
            ("Disk Capacity :", specs["disk"]),
        ]
        for s_lbl, s_val in spec_rows:
            card = QFrame()
            card.setFixedHeight(46)
            card.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 15px;")
            c_lay = QHBoxLayout(card)
            c_lay.setContentsMargins(14, 0, 14, 0)
            k_w = QLabel(s_lbl)
            k_w.setStyleSheet("font-size: 13px; font-weight: bold; opacity: 0.85; background: transparent;")
            v_w = QLabel(s_val)
            v_w.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            v_w.setStyleSheet("font-size: 13px; font-weight: bold; background: transparent;")
            c_lay.addWidget(k_w)
            c_lay.addWidget(v_w, 1)
            ab_lay.addWidget(card)
        ab_lay.addStretch()
        self.settings_stack.addWidget(p_about)

        # === Page 2: Languages ===
        p_lang, lg_lay = self._make_settings_subpage("set_langs")
        self.lang_title_lbl = QLabel("System Language")
        self.lang_title_lbl.setStyleSheet("font-size: 13px; font-weight: bold; background: transparent;")
        lg_lay.addWidget(self.lang_title_lbl)

        self.lang_btns_settings = {}
        for l_code, l_name in SUPPORTED_LANGS:
            lb = QPushButton(l_name)
            lb.setFixedHeight(50)
            lb.setCursor(Qt.CursorShape.PointingHandCursor)
            lb.clicked.connect(lambda _, lc=l_code: self.set_language(lc))
            lg_lay.addWidget(lb)
            self.lang_btns_settings[l_code] = lb

        lg_lay.addSpacing(8)
        btn_rerun_setup = QPushButton("Run Setup (Base Pack)")
        self.btn_rerun_setup = btn_rerun_setup
        btn_rerun_setup.setFixedHeight(48)
        btn_rerun_setup.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_rerun_setup.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 18px; font-weight: bold;")
        btn_rerun_setup.clicked.connect(self.open_setup_wizard)
        lg_lay.addWidget(btn_rerun_setup)
        lg_lay.addStretch()
        self.settings_stack.addWidget(p_lang)

        # === Page 3: Apps ===
        p_apps, a_lay = self._make_settings_subpage("set_apps")
        scroll_set = QScrollArea()
        scroll_set.setWidgetResizable(True)
        scroll_set.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_set.setFrameShape(QFrame.Shape.NoFrame)
        scroll_set.setStyleSheet("background: transparent;")
        set_apps_widget = QWidget()
        set_apps_widget.setStyleSheet("background: transparent;")
        self.settings_apps_box = QVBoxLayout(set_apps_widget)
        self.settings_apps_box.setSpacing(8)
        self.settings_apps_box.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll_set.setWidget(set_apps_widget)
        a_lay.addWidget(scroll_set, 1)
        self.settings_stack.addWidget(p_apps)

        # === Page 4: Home Screen ===
        p_home, hs_lay = self._make_settings_subpage("set_home")

        l_isz = QLabel("Icon Size")
        l_isz.setStyleSheet("font-size: 13px; font-weight: bold; opacity: 0.85; background: transparent;")
        hs_lay.addWidget(l_isz)
        r_isz = QHBoxLayout()
        r_isz.setSpacing(6)
        self.hs_icon_btns = {}
        for val, lbl in ((0.5, "50%"), (1.0, "100%"), (1.5, "150%")):
            b = QPushButton(lbl)
            b.setFixedHeight(44)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, v=val: self.set_icon_scale(v))
            r_isz.addWidget(b, 1)
            self.hs_icon_btns[val] = b
        hs_lay.addLayout(r_isz)

        l_spd_row = QHBoxLayout()
        l_spd = QLabel("Animation Speed")
        l_spd.setStyleSheet("font-size: 13px; font-weight: bold; opacity: 0.85; background: transparent; padding-top: 6px;")
        cur_spd_init = max(0.5, min(5.0, float(self.state.get("anim_speed", 1.0))))
        self.hs_speed_lbl = QLabel(f"{cur_spd_init:.1f}x")
        self.hs_speed_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #38e2c7; background: transparent; padding-top: 6px;")
        l_spd_row.addWidget(l_spd)
        l_spd_row.addStretch()
        l_spd_row.addWidget(self.hs_speed_lbl)
        hs_lay.addLayout(l_spd_row)

        self.hs_speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.hs_speed_slider.setRange(5, 50)
        self.hs_speed_slider.setSingleStep(1)
        self.hs_speed_slider.setPageStep(5)
        self.hs_speed_slider.setValue(int(round(cur_spd_init * 10)))
        self.hs_speed_slider.setFixedHeight(32)
        self.hs_speed_slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hs_speed_slider.setStyleSheet(
            "QSlider::groove:horizontal { height: 8px; border-radius: 4px; background: rgba(255,255,255,0.16); }"
            "QSlider::sub-page:horizontal { height: 8px; border-radius: 4px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); }"
            "QSlider::handle:horizontal { width: 20px; height: 20px; margin: -6px 0; border-radius: 10px; background: #ffffff; border: 2px solid #38e2c7; }"
        )
        self.hs_speed_slider.valueChanged.connect(lambda v: self.set_anim_speed(round(v / 10.0, 1)))
        hs_lay.addWidget(self.hs_speed_slider)
        self.hs_speed_btns = {}

        l_grid = QLabel("App Rows")
        l_grid.setStyleSheet("font-size: 13px; font-weight: bold; opacity: 0.85; background: transparent; padding-top: 6px;")
        hs_lay.addWidget(l_grid)
        r_grid = QHBoxLayout()
        r_grid.setSpacing(6)
        self.hs_grid_btns = {}
        for val, lbl in (("4x5", "4X5"), ("4x6", "4X6"), ("5x6", "5X6")):
            b = QPushButton(lbl)
            b.setFixedHeight(44)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, v=val: self.set_app_grid(v))
            r_grid.addWidget(b, 1)
            self.hs_grid_btns[val] = b
        hs_lay.addLayout(r_grid)

        btn_anim_custom = QPushButton("Animation Customizer")
        btn_anim_custom.setFixedHeight(48)
        btn_anim_custom.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_anim_custom.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); color: #ffffff; border-radius: 16px; font-weight: bold;")
        btn_anim_custom.clicked.connect(lambda: _yuriui_open_anim_customizer(self))
        self.btn_anim_custom = btn_anim_custom
        hs_lay.addSpacing(8)
        hs_lay.addWidget(btn_anim_custom)

        hs_lay.addStretch()
        self.settings_stack.addWidget(p_home)
        self._refresh_home_settings_btns()
        self.canvas._blur_cache = None
        self.canvas.update()
        self._refresh_ui_mode_btns()
        self._sync_x11_cursor_visibility()

        # === Page 5: Display (Wallpaper, Theme, Glass Style) ===
        p_disp, disp_lay = self._make_settings_subpage("set_display")
        self.btn_wp_pick = QPushButton(self.tr("wp_pick"))
        self.btn_wp_pick.setFixedHeight(44)
        self.btn_wp_pick.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_wp_pick.setStyleSheet("background: #4c66f5; color: #fff; border-radius: 14px; font-weight: bold;")
        self.btn_wp_pick.clicked.connect(self.pick_wallpaper)
        self.btn_wp_reset = QPushButton(self.tr("wp_reset"))
        self.btn_wp_reset.setFixedHeight(42)
        self.btn_wp_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_wp_reset.setStyleSheet("background: rgba(255,255,255,0.14); border-radius: 14px; font-weight: bold;")
        self.btn_wp_reset.clicked.connect(self.reset_wallpaper)
        disp_lay.addWidget(self.btn_wp_pick)
        disp_lay.addWidget(self.btn_wp_reset)

        self.btn_theme = QPushButton("")
        self.btn_theme.setFixedHeight(52)
        self.btn_theme.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_theme.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 18px; font-weight: bold;")
        self.btn_theme.clicked.connect(self.toggle_theme)
        disp_lay.addWidget(self.btn_theme)

        glass_lbl = QLabel("Glass Style")
        glass_lbl.setStyleSheet("font-size: 13px; font-weight: bold; opacity: 0.85; background: transparent; padding-top: 6px;")
        disp_lay.addWidget(glass_lbl)

        glass_row = QHBoxLayout()
        glass_row.setSpacing(6)
        self.glass_mode_btns = {}
        for gm_key, gm_label in (("liquid", "Liquid Glass"), ("frozen", "Frozen Glass"), ("soft", "Soft Glass")):
            gb = QPushButton(gm_label)
            gb.setFixedHeight(44)
            gb.setCursor(Qt.CursorShape.PointingHandCursor)
            gb.clicked.connect(lambda _, m=gm_key: self.set_glass_mode(m))
            glass_row.addWidget(gb, 1)
            self.glass_mode_btns[gm_key] = gb
        disp_lay.addLayout(glass_row)
        disp_lay.addStretch()
        self.settings_stack.addWidget(p_disp)

        # === Page 5: Control Center ===
        p_cc, cc_lay = self._make_settings_subpage("set_cc")
        self.btn_clock = QPushButton("")
        self.btn_clock.setFixedHeight(52)
        self.btn_clock.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clock.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 18px; font-weight: bold;")
        self.btn_clock.clicked.connect(self.toggle_clock)
        cc_lay.addWidget(self.btn_clock)

        for lbl_txt, fn in (("Wi-Fi", self.toggle_wifi), ("Bluetooth", self.toggle_bt), ("Do Not Disturb", self.toggle_dnd)):
            qb = QPushButton(lbl_txt)
            qb.setFixedHeight(48)
            qb.setCursor(Qt.CursorShape.PointingHandCursor)
            qb.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 16px; font-weight: bold;")
            qb.clicked.connect(fn)
            cc_lay.addWidget(qb)

        b_open_cc = QPushButton("Open Control Center")
        b_open_cc.setFixedHeight(48)
        b_open_cc.setCursor(Qt.CursorShape.PointingHandCursor)
        b_open_cc.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 16px; font-weight: bold;")
        b_open_cc.clicked.connect(self.open_cc)
        cc_lay.addWidget(b_open_cc)
        cc_lay.addStretch()
        self.settings_stack.addWidget(p_cc)

        # === Page 5: Lock Screen ===
        p_lock, lk_lay = self._make_settings_subpage("set_lock")
        self.btn_lock_toggle = QPushButton("")
        self.btn_lock_toggle.setFixedHeight(50)
        self.btn_lock_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_lock_toggle.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 18px; font-weight: bold;")
        self.btn_lock_toggle.clicked.connect(self.toggle_lock_screen)
        lk_lay.addWidget(self.btn_lock_toggle)

        self.btn_lock_style = QPushButton("")
        self.btn_lock_style.setFixedHeight(50)
        self.btn_lock_style.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_lock_style.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 18px; font-weight: bold;")
        self.btn_lock_style.clicked.connect(self.toggle_lock_style)
        lk_lay.addWidget(self.btn_lock_style)

        self.btn_osk_toggle = QPushButton("")
        self.btn_osk_toggle.setFixedHeight(50)
        self.btn_osk_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_osk_toggle.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 18px; font-weight: bold;")
        self.btn_osk_toggle.clicked.connect(self.toggle_osk)
        lk_lay.addWidget(self.btn_osk_toggle)

        lk_lay.addSpacing(8)
        self.pin_title_lbl = QLabel("PIN")
        self.pin_title_lbl.setStyleSheet("font-size: 13px; font-weight: bold; background: transparent;")
        lk_lay.addWidget(self.pin_title_lbl)

        pin_row = QHBoxLayout()
        self.btn_pin_save = QPushButton("")
        self.btn_pin_save.setFixedHeight(48)
        self.btn_pin_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pin_save.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 16px; font-weight: bold;")
        self.btn_pin_save.clicked.connect(self.open_pin_setup_dialog)

        self.btn_pin_clear = QPushButton("")
        self.btn_pin_clear.setFixedHeight(48)
        self.btn_pin_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pin_clear.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 16px; font-weight: bold;")
        self.btn_pin_clear.clicked.connect(self.clear_lock_pin)

        pin_row.addWidget(self.btn_pin_save)
        pin_row.addWidget(self.btn_pin_clear)
        lk_lay.addLayout(pin_row)

        lk_lay.addStretch()
        self.settings_stack.addWidget(p_lock)

        # === Page 8: Stylish Software Update Page ===
        p_ota = QWidget()
        ota_lay = QVBoxLayout(p_ota)
        ota_lay.setContentsMargins(0, 0, 0, 0)
        ota_lay.setSpacing(12)

        ota_top = QHBoxLayout()
        self.ota_back_btn = QPushButton("<")
        self.ota_back_btn.setFixedHeight(34)
        self.ota_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ota_back_btn.setStyleSheet("QPushButton { background: rgba(255,255,255,0.14); color: #f8fafc; border-radius: 17px; padding: 0 16px; font-weight: 600; border: 1px solid rgba(255,255,255,0.28); } QPushButton:hover { background: rgba(255,255,255,0.24); border: 1px solid rgba(56,226,199,0.65); }")
        self.ota_back_btn.clicked.connect(lambda: self._open_settings_page(1))
        self.ota_hdr_lbl = QLabel("YuriUI Updates")
        self.ota_hdr_lbl.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        ota_top.addWidget(self.ota_back_btn)
        ota_top.addSpacing(8)
        ota_top.addWidget(self.ota_hdr_lbl)
        ota_top.addStretch()
        ota_lay.addLayout(ota_top)

        ota_card = QFrame()
        ota_card.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(76, 102, 245, 0.24), stop:1 rgba(20, 26, 42, 0.72));"
            "border: 1px solid rgba(56, 226, 199, 0.34); border-radius: 24px; }"
        )
        oc_lay = QVBoxLayout(ota_card)
        oc_lay.setContentsMargins(18, 22, 18, 22)
        oc_lay.setSpacing(12)

        ota_badge = QLabel("YURI UI OS")
        ota_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ota_badge.setFixedHeight(28)
        ota_badge.setStyleSheet("background: rgba(56, 226, 199, 0.20); color: #38e2c7; border: 1px solid rgba(56, 226, 199, 0.45); border-radius: 14px; font-size: 11px; font-weight: bold; padding: 0 14px;")
        oc_lay.addWidget(ota_badge, 0, Qt.AlignmentFlag.AlignHCenter)

        ota_ver_lbl = QLabel(f"YuriUI v{YURIUI_VERSION}")
        ota_ver_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ota_ver_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff; background: transparent; border: none;")
        oc_lay.addWidget(ota_ver_lbl)

        self.ota_status_lbl = QLabel("")
        self.ota_status_lbl.setWordWrap(True)
        self.ota_status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ota_status_lbl.setStyleSheet("font-size: 13px; color: #e2e8f0; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12); border-radius: 16px; padding: 14px;")
        oc_lay.addWidget(self.ota_status_lbl, 1)

        ota_lay.addWidget(ota_card, 1)

        self.btn_ota_action = QPushButton("Check for Updates")
        self.btn_ota_action.setFixedHeight(54)
        self.btn_ota_action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ota_action.clicked.connect(self._on_ota_action_clicked)
        ota_lay.addWidget(self.btn_ota_action)

        self.settings_stack.addWidget(p_ota)

        lay.addWidget(self.settings_stack, 1)

        try:
            p_yo, yo_lay = self._make_settings_subpage("YuriOS")
            yo_w = QWidget()
            yo_v = QVBoxLayout(yo_w)
            yo_v.setSpacing(8)
            self.yo_wifi_sub = QLabel("Enabled" if self.state.get("wifi_on", True) else "Disabled")
            self.yo_bt_sub = QLabel("Enabled" if self.state.get("bt_on", False) else "Disabled")
            self.yo_bat_sub = QLabel("Syncing...")
            b_wifi = QPushButton("Toggle Wi-Fi")
            b_wifi.clicked.connect(lambda: (self.toggle_wifi(), self._refresh_yurios_settings()))
            b_bt = QPushButton("Toggle Bluetooth")
            b_bt.clicked.connect(lambda: (self.toggle_bt(), self._refresh_yurios_settings()))
            b_sync = QPushButton("Sync Battery")
            b_sync.clicked.connect(self._refresh_yurios_settings)
            b_scan = QPushButton("Scan Wi-Fi")
            b_scan.clicked.connect(self._yurios_scan_and_show_wifi)
            self.yo_wifi_list = QListWidget()
            self.yo_wifi_list.setFixedHeight(130)
            self.yo_wifi_pass = QLineEdit()
            self.yo_wifi_pass.setEchoMode(QLineEdit.EchoMode.Password)
            self.yo_wifi_pass.setPlaceholderText("Wi-Fi password (optional)")
            b_conn = QPushButton("Connect")
            b_conn.clicked.connect(self._yurios_connect_selected_wifi)
            for w in (self.yo_wifi_sub, b_wifi, b_scan, self.yo_wifi_list, self.yo_wifi_pass, b_conn, self.yo_bt_sub, b_bt, self.yo_bat_sub, b_sync):
                yo_v.addWidget(w)
            yo_v.addStretch()
            yo_lay.addWidget(yo_w, 1)
            while self.settings_stack.count() < 9:
                self.settings_stack.addWidget(QWidget())
            self.settings_stack.addWidget(p_yo)
        except Exception:
            pass
    def _open_ota_subpage(self):
        self._open_settings_page(8)
        self.check_ota_update()


    def _lock_screen_now(self):
        try:
            if not bool(self.state.get("lock_screen_enabled", True)):
                return
            if hasattr(self, "lock_overlay"):
                self.lock_overlay.setGeometry(0, 0, self.W, self.H)
                if hasattr(self, "lock_opacity") and self.lock_overlay.graphicsEffect() is not self.lock_opacity:
                    self.lock_overlay.setGraphicsEffect(self.lock_opacity)
            if not getattr(self, "lock_open", False):
                self.lock_screen()
            elif hasattr(self, "lock_overlay"):
                self._hide_views_for_lock()
                if hasattr(self, "lock_opacity"):
                    self.lock_opacity.setOpacity(1.0)
                self.lock_overlay.show()
                self.lock_overlay.raise_()
        except Exception:
            pass

    def _start_sleep_dbus_watcher(self):
        try:
            import subprocess, threading
            if not Path("/usr/bin/gdbus").exists() and not Path("/bin/gdbus").exists():
                return
            def _watch():
                try:
                    proc = subprocess.Popen(
                        [
                            "gdbus", "monitor", "--system",
                            "--dest", "org.freedesktop.login1",
                            "--object-path", "/org/freedesktop/login1",
                        ],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        text=True,
                    )
                    if not proc.stdout:
                        return
                    for line in proc.stdout:
                        if "PrepareForSleep" in line:
                            low = line.lower()
                            if "true" in low or "false" in low:
                                QTimer.singleShot(0, self._lock_screen_now)
                except Exception:
                    pass
            threading.Thread(target=_watch, daemon=True).start()
        except Exception:
            pass

    def _check_wake_lock(self):
        try:
            now = time.monotonic()
            prev = getattr(self, "_last_resume_mono", now)
            self._last_resume_mono = now
            if (now - prev) > 12.0:
                self._lock_screen_now()
        except Exception:
            pass

    def _refresh_yurios_settings(self):
        try:
            if hasattr(self, "yo_wifi_sub"):
                ifaces = _yurios_wifi_interfaces()
                blocked = _yurios_wifi_rfkill_blocked()
                base = "Enabled" if self.state.get("wifi_on", True) else "Disabled"
                if ifaces:
                    iface_txt = ", ".join(f"{n}:{s}" for n, s in ifaces)
                    base = f"{base} ({iface_txt})"
                if blocked:
                    base = f"{base} [rfkill]"
                self.yo_wifi_sub.setText(base)
            if hasattr(self, "yo_bt_sub"):
                bt_diag, _ = _yurios_bt_status()
                bt_base = "Enabled" if self.state.get("bt_on", False) else "Disabled"
                self.yo_bt_sub.setText(f"{bt_base} ({bt_diag})")
            if bool(getattr(self, "is_yurios", False)):
                pct, chg = _read_yurios_battery()
                if pct is not None:
                    self.state["battery"] = pct
                    self.state["battery_charging"] = chg
                    bat_lbl = getattr(self, "bat_lbl", None)
                    if bat_lbl is not None:
                        try:
                            if hasattr(bat_lbl, "set_battery_state"):
                                bat_lbl.set_battery_state(pct, chg)
                            else:
                                bat_lbl.setText(f"{pct}%{'+' if chg else ''}")
                        except Exception:
                            pass
                    if hasattr(self, "yo_bat_sub"):
                        self.yo_bat_sub.setText(f"{pct}% (Charging)" if chg else f"{pct}% (Discharging)")
                    for attr in ("bat_lbl", "battery_lbl", "lbl_bat"):
                        sb = getattr(self, "status_bar", None)
                        lbl = getattr(sb, attr, None) if sb is not None else None
                        if lbl is not None:
                            try:
                                lbl.setText(f"{pct}%{'+' if chg else ''}")
                            except Exception:
                                pass
                    if hasattr(self, "status_bar") and hasattr(self.status_bar, "set_battery"):
                        try:
                            self.status_bar.set_battery(pct, chg)
                        except Exception:
                            pass
        except Exception:
            pass

    def _yurios_scan_and_show_wifi(self):
        nets = _yurios_wifi_scan()
        if not hasattr(self, "yo_wifi_list"):
            return
        self.yo_wifi_list.clear()
        if not nets:
            self.yo_wifi_list.addItem("No networks found (or nmcli unavailable)")
            return
        for ssid, sig, sec in nets:
            sec_t = sec if sec else "OPEN"
            self.yo_wifi_list.addItem(f"{ssid}  [{sig}% · {sec_t}]")

    def _yurios_connect_selected_wifi(self):
        if not hasattr(self, "yo_wifi_list"):
            return
        item = self.yo_wifi_list.currentItem()
        if not item:
            self.show_toast("Wi-Fi", "Select a network first")
            return
        raw_txt = item.text()
        ssid = raw_txt.split("  [", 1)[0].strip()
        pwd = self.yo_wifi_pass.text() if hasattr(self, "yo_wifi_pass") else ""
        ok, msg = _yurios_wifi_connect(ssid, pwd)
        self.show_toast("Wi-Fi", f"Connected to {ssid}" if ok else (msg or "Connection failed"))

    def _open_settings_page(self, idx: int):
        if idx == 3:
            self.refresh_settings_apps()
        elif idx == 9:
            self._refresh_yurios_settings()
            if idx >= self.settings_stack.count():
                self.show_toast("YuriOS", "YuriOS Settings tab is not available in this build")
                return
        self._slide_settings_to(idx)

    def _slide_settings_to(self, target_idx: int):
        cur_idx = self.settings_stack.currentIndex()
        if cur_idx == target_idx:
            return
        self._set_slide_token += 1
        token = self._set_slide_token
        if self._set_slide_grp is not None:
            try:
                self._set_slide_grp.stop()
            except Exception:
                pass
            self._set_slide_grp = None

        if hasattr(self, "settings_aurora_bg") and target_idx == 1:
            self.settings_aurora_bg.hide()
            self.settings_aurora_bg.lower()
        cur_w = self.settings_stack.widget(cur_idx)
        nxt_w = self.settings_stack.widget(target_idx)
        w = self.settings_stack.width() or (self.W - 36)
        h = self.settings_stack.height() or (self.H - 90)
        direction = 1 if target_idx > cur_idx else -1

        for i in range(self.settings_stack.count()):
            wi = self.settings_stack.widget(i)
            wi.setGraphicsEffect(None)
            wi.move(0, 0)
            if wi not in (cur_w, nxt_w):
                wi.hide()

        cur_op = QGraphicsOpacityEffect(cur_w)
        cur_op.setOpacity(1.0)
        cur_w.setGraphicsEffect(cur_op)
        cur_w.setGeometry(0, 0, w, h)
        cur_w.show()

        nxt_op = QGraphicsOpacityEffect(nxt_w)
        nxt_op.setOpacity(0.0)
        nxt_w.setGraphicsEffect(nxt_op)
        nxt_w.setGeometry(direction * w, 0, w, h)
        nxt_w.show()
        nxt_w.raise_()

        grp = QParallelAnimationGroup(self)

        a_out_pos = QPropertyAnimation(cur_w, b"pos", grp)
        a_out_pos.setDuration(280)
        a_out_pos.setStartValue(QPoint(0, 0))
        a_out_pos.setEndValue(QPoint(-direction * int(w * 0.45), 0))
        a_out_pos.setEasingCurve(QEasingCurve.Type.OutExpo)

        a_out_op = QPropertyAnimation(cur_op, b"opacity", grp)
        a_out_op.setDuration(220)
        a_out_op.setStartValue(1.0)
        a_out_op.setEndValue(0.0)
        a_out_op.setEasingCurve(QEasingCurve.Type.OutQuad)

        a_in_pos = QPropertyAnimation(nxt_w, b"pos", grp)
        a_in_pos.setDuration(280)
        a_in_pos.setStartValue(QPoint(direction * w, 0))
        a_in_pos.setEndValue(QPoint(0, 0))
        a_in_pos.setEasingCurve(QEasingCurve.Type.OutExpo)

        a_in_op = QPropertyAnimation(nxt_op, b"opacity", grp)
        a_in_op.setDuration(260)
        a_in_op.setStartValue(0.0)
        a_in_op.setEndValue(1.0)
        a_in_op.setEasingCurve(QEasingCurve.Type.OutQuad)

        grp.addAnimation(a_out_pos)
        grp.addAnimation(a_out_op)
        grp.addAnimation(a_in_pos)
        grp.addAnimation(a_in_op)

        def done():
            if self._set_slide_token != token:
                return
            self._set_slide_grp = None
            cur_w.setGraphicsEffect(None)
            nxt_w.setGraphicsEffect(None)
            cur_w.hide()
            cur_w.move(0, 0)
            nxt_w.move(0, 0)
            self.settings_stack.setCurrentIndex(target_idx)
            nxt_w.show()
            if hasattr(self, "settings_aurora_bg") and target_idx != 1:
                self.settings_aurora_bg.hide()

        self._set_slide_grp = grp
        grp.finished.connect(done)
        grp.start()

    def _refresh_ota_button(self):
        if 'settings' not in getattr(self, '_built_views', set()):
            return
        if self.pending_ota_url:
            self.btn_ota_action.setText(self.tr("ota_btn_update"))
            self.btn_ota_action.setStyleSheet(
                "background: #18bfa5; color: #071514; border-radius: 20px; font-weight: bold; font-size: 15px;"
            )
        else:
            self.btn_ota_action.setText(self.tr("ota_btn_check"))
            self.btn_ota_action.setStyleSheet(
                "background: #4c66f5; color: #fff; border-radius: 20px; font-weight: bold; font-size: 15px;"
            )

    def _on_ota_action_clicked(self):
        if self.pending_ota_url:
            self.install_ota_update()
        else:
            self.check_ota_update()

    def open_pin_setup_dialog(self):
        self.pin_setup_overlay.open_sheet()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

    def _on_pin_saved(self, val: str):
        self.state["lock_pin"] = val
        save_state(self.state)
        self.show_toast("Lock Screen", self.tr("pin_saved"))

    def clear_lock_pin(self):
        self.state["lock_pin"] = ""
        save_state(self.state)
        self.show_toast("Lock Screen", self.tr("pin_removed"))

    def toggle_osk(self):
        self.state["osk_enabled"] = not self.state.get("osk_enabled", True)
        save_state(self.state)
        if not self.state["osk_enabled"]:
            self.osk.hide()
        self.apply_language()

    def toggle_lock_screen(self):
        self.state["lock_screen_enabled"] = not self.state.get("lock_screen_enabled", True)
        save_state(self.state)
        self.apply_language()

    def toggle_lock_style(self):
        cur = self.state.get("lock_clock_style", "center")
        self.state["lock_clock_style"] = "top" if cur == "center" else "center"
        save_state(self.state)
        self.apply_language()

    def build_setup_view(self):
        self.setup_view.setStyleSheet(
            "QFrame#SetupRoot { background: rgba(12, 16, 28, 0.86); color: #f3f6ff; }"
            "QLabel { background: transparent; color: #f3f6ff; }"
        )
        self.setup_view.setObjectName("SetupRoot")
        outer = QVBoxLayout(self.setup_view)
        outer.setContentsMargins(20, 48, 20, 46)
        outer.setSpacing(14)

        card = QFrame()
        card.setStyleSheet(
            "QFrame { background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.20); border-radius: 26px; }"
        )
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 20, 18, 18)
        cl.setSpacing(12)

        badge = QLabel("YURI UI V4")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedHeight(26)
        badge.setStyleSheet("background: rgba(56, 226, 199, 0.18); color: #38e2c7; border: 1px solid rgba(56, 226, 199, 0.45); border-radius: 13px; font-size: 11px; font-weight: bold; padding: 0 12px;")
        cl.addWidget(badge, 0, Qt.AlignmentFlag.AlignHCenter)

        self.setup_stack = QStackedWidget()
        self.setup_stack.setStyleSheet("background: transparent; border: none;")
        cl.addWidget(self.setup_stack, 1)

        # Step 0: Welcome
        p0 = QWidget(); p0.setStyleSheet("background: transparent;")
        l0 = QVBoxLayout(p0); l0.setSpacing(12)
        hdr = QLabel("Welcome to YuriUI")
        hdr.setFont(QFont("Sans", 20, QFont.Weight.Bold))
        hdr.setWordWrap(True)
        hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setup_hdr_lbl = hdr

        desc = QLabel("")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet("color: #b6c2e2; font-size: 13px;")
        self.setup_desc_lbl = desc

        l0.addStretch()
        l0.addWidget(hdr)
        l0.addWidget(desc)
        for pill_txt in ("Liquid Glass UI + 60 FPS", "YuriStore + YFS Sandbox", "QEMU + Native Apps"):
            pl = QLabel(pill_txt)
            pl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pl.setFixedHeight(34)
            pl.setStyleSheet("background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.16); border-radius: 14px; color: #e2e8f0; font-size: 12px; font-weight: bold;")
            l0.addWidget(pl)
        l0.addStretch()
        self.setup_stack.addWidget(p0)

        # Step 1: Language & Theme
        p1 = QWidget(); p1.setStyleSheet("background: transparent;")
        l1 = QVBoxLayout(p1); l1.setSpacing(12)
        self.setup_s1_lbl = QLabel("Language & Theme")
        self.setup_s1_lbl.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        self.setup_s1_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l1.addStretch()
        l1.addWidget(self.setup_s1_lbl)

        s_lang_row = QHBoxLayout()
        s_lang_row.setSpacing(8)
        self.lang_btns_setup = {}
        for l_code, l_name in SUPPORTED_LANGS:
            sb = QPushButton(l_name)
            sb.setFixedHeight(42)
            sb.setCursor(Qt.CursorShape.PointingHandCursor)
            sb.clicked.connect(lambda _, lc=l_code: self.set_language(lc))
            s_lang_row.addWidget(sb)
            self.lang_btns_setup[l_code] = sb
        l1.addLayout(s_lang_row)

        btn_theme = QPushButton("")
        btn_theme.setFixedHeight(48)
        btn_theme.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_theme.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 16px; font-weight: bold; border: 1px solid rgba(255,255,255,0.22);")
        btn_theme.clicked.connect(self.toggle_theme)
        self.setup_theme_btn = btn_theme
        l1.addWidget(btn_theme)
        l1.addStretch()
        self.setup_stack.addWidget(p1)

        # Step 2: Glass Style & Wallpaper
        p2 = QWidget(); p2.setStyleSheet("background: transparent;")
        l2 = QVBoxLayout(p2); l2.setSpacing(10)
        self.setup_s2_lbl = QLabel("Glass & Wallpaper")
        self.setup_s2_lbl.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        self.setup_s2_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l2.addWidget(self.setup_s2_lbl)

        gm_row = QHBoxLayout()
        gm_row.setSpacing(6)
        for gm_key, gm_name in (("liquid", "Liquid"), ("frozen", "Frozen"), ("soft", "Soft")):
            gb = QPushButton(gm_name)
            gb.setFixedHeight(36)
            gb.setCursor(Qt.CursorShape.PointingHandCursor)
            gb.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 12px; font-weight: bold; border: 1px solid rgba(255,255,255,0.20);")
            gb.clicked.connect(lambda _, m=gm_key: self.set_glass_mode(m))
            gm_row.addWidget(gb)
        l2.addLayout(gm_row)

        wp_grid = QGridLayout()
        wp_grid.setSpacing(8)
        builtin_dir = BASE_DIR / "wallpapers"
        wps = sorted([p for p in builtin_dir.iterdir() if p.is_file()])[:6] if builtin_dir.exists() else []
        def _pick_setup_wp(ps: str):
            self.state["custom_wallpaper"] = ps
            save_state(self.state)
            self.canvas.set_custom_wallpaper(ps)

        for idx, fp in enumerate(wps):
            wb = QPushButton()
            wb.setFixedSize(92, 112)
            wb.setCursor(Qt.CursorShape.PointingHandCursor)
            wb.setStyleSheet("background: rgba(255,255,255,0.08); border-radius: 12px; border: 1px solid rgba(255,255,255,0.20);")
            tl = QLabel(wb)
            tl.setGeometry(4, 4, 84, 104)
            pm = QPixmap(str(fp))
            if not pm.isNull():
                tl.setPixmap(pm.scaled(84, 104, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
            wb.clicked.connect(lambda _, ps=str(fp): _pick_setup_wp(ps))
            wp_grid.addWidget(wb, idx // 3, idx % 3, Qt.AlignmentFlag.AlignCenter)
        l2.addLayout(wp_grid)

        btn_def_wp = QPushButton("Default Star Wallpaper")
        btn_def_wp.setFixedHeight(34)
        btn_def_wp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_def_wp.setStyleSheet("background: rgba(255,255,255,0.12); color: #cbd5e1; border-radius: 12px; font-weight: bold;")
        btn_def_wp.clicked.connect(lambda: _pick_setup_wp(""))
        l2.addWidget(btn_def_wp)
        self.setup_stack.addWidget(p2)

        # Step 3: Security PIN & Finish
        p3 = QWidget(); p3.setStyleSheet("background: transparent;")
        l3 = QVBoxLayout(p3); l3.setSpacing(12)
        self.setup_s3_lbl = QLabel("PIN Code (optional)")
        self.setup_s3_lbl.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        self.setup_s3_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setup_pin_in = QLineEdit()
        self.setup_pin_in.setPlaceholderText("4-6 digits (optional)")
        self.setup_pin_in.setMaxLength(6)
        self.setup_pin_in.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setup_pin_in.setFixedHeight(44)
        self.setup_pin_in.setEchoMode(QLineEdit.EchoMode.Password)
        self.setup_pin_in.setStyleSheet("background: rgba(255,255,255,0.12); color: #fff; border-radius: 14px; font-size: 16px; border: 1px solid rgba(255,255,255,0.22);")

        btn_finish = QPushButton("")
        btn_finish.setFixedHeight(52)
        btn_finish.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_finish.setStyleSheet("background: #18bfa5; color: #071514; border-radius: 18px; font-weight: bold; font-size: 15px;")
        btn_finish.clicked.connect(self._finish_setup_wizard)
        self.setup_finish_btn = btn_finish

        l3.addStretch()
        l3.addWidget(self.setup_s3_lbl)
        l3.addWidget(self.setup_pin_in)
        l3.addSpacing(8)
        l3.addWidget(btn_finish)
        l3.addStretch()
        self.setup_stack.addWidget(p3)

        # Navigation & Dots
        nav = QHBoxLayout()
        self.setup_prev_btn = QPushButton("<")
        self.setup_prev_btn.setFixedSize(44, 38)
        self.setup_prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setup_prev_btn.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 14px; font-weight: bold;")
        self.setup_prev_btn.clicked.connect(lambda: self._setup_go(-1))

        self.setup_dots = []
        dots_row = QHBoxLayout()
        dots_row.setSpacing(6)
        for _ in range(4):
            d = QLabel()
            d.setFixedSize(18, 6)
            dots_row.addWidget(d)
            self.setup_dots.append(d)

        self.setup_next_btn = QPushButton(">")
        self.setup_next_btn.setFixedSize(44, 38)
        self.setup_next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setup_next_btn.setStyleSheet("background: #4c66f5; color: #fff; border-radius: 14px; font-weight: bold;")
        self.setup_next_btn.clicked.connect(lambda: self._setup_go(1))

        nav.addWidget(self.setup_prev_btn)
        nav.addStretch()
        nav.addLayout(dots_row)
        nav.addStretch()
        nav.addWidget(self.setup_next_btn)
        cl.addLayout(nav)

        outer.addWidget(card, 1)
        self._setup_update_nav()

    def _setup_go(self, delta: int):
        idx = max(0, min(3, self.setup_stack.currentIndex() + delta))
        self.setup_stack.setCurrentIndex(idx)
        self._setup_update_nav()

    def _setup_update_nav(self):
        idx = self.setup_stack.currentIndex()
        self.setup_prev_btn.setEnabled(idx > 0)
        self.setup_next_btn.setVisible(idx < 3)
        for i, d in enumerate(self.setup_dots):
            if i == idx:
                d.setFixedSize(26, 6)
                d.setStyleSheet("background: #38e2c7; border-radius: 3px; border: none;")
            else:
                d.setFixedSize(10, 6)
                d.setStyleSheet("background: rgba(255,255,255,0.28); border-radius: 3px; border: none;")

    def _finish_setup_wizard(self):
        pin = self.setup_pin_in.text().strip()
        if pin.isdigit() and 4 <= len(pin) <= 6:
            self.state["lock_pin"] = pin
        self.run_base_setup()

    def open_setup_wizard(self):
        self.setup_stack.setCurrentIndex(0)
        self._setup_update_nav()
        self.setup_view.show()
        self.setup_view.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

    def run_base_setup(self):
        ICONS_DIR.mkdir(parents=True, exist_ok=True)
        existing_names = {a["name"] for a in self.state.get("apps", [])}
        added = 0
        existing_keys = {a.get("base_key") for a in self.state.get("apps", []) if a.get("base_key")}
        for idx, bapp in enumerate(BASE_SYSTEM_APPS):
            if bapp["key"] in existing_keys or bapp["name"] in existing_names:
                continue
            app_id = f"base_{idx}_{int(time.time() * 1000)}"
            icon_path = ICONS_DIR / f"base_{bapp['key']}.svg"
            icon_path.write_text(bapp["icon"], encoding="utf-8")
            self.state["apps"].append({
                "id": app_id,
                "base_key": bapp["key"],
                "name": bapp["name"],
                "icon": str(icon_path),
                "type": "qt6",
                "html": bapp["code"],
            })
            added += 1
        self.state["setup_done"] = True
        save_state(self.state)
        self.refresh_apps_grid()
        self.setup_view.hide()
        self.show_toast("Setup", self.tr("setup_done_added", n=added) if added else self.tr("setup_done_exists"))

    def build_app_view(self):
        self.app_layout = QVBoxLayout(self.app_view)
        self.app_layout.setContentsMargins(0, 0, 0, 0)
        self.native_widget = None
        self.webview = None

    def build_recents_view(self):
        self.rec_panel = QFrame(self.recents_overlay)
        self.rec_panel.setGeometry(12, 44, self.W - 24, self.H - 86)
        self.rec_panel.setStyleSheet("background: transparent; border: none;")
        lay = QVBoxLayout(self.rec_panel)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(10)

        top = QHBoxLayout()
        self.rec_title_lbl = QLabel("Recents")
        self.rec_title_lbl.setFont(QFont("Sans", 18, QFont.Weight.Bold))
        self.rec_title_lbl.setStyleSheet("color: #fff; background: transparent;")
        self.rec_clear_btn = QPushButton("Clear All")
        self.rec_clear_btn.setFixedHeight(34)
        self.rec_clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rec_clear_btn.setStyleSheet("background: rgba(224,49,90,0.88); color: #fff; border-radius: 17px; padding: 0 14px; font-weight: bold; border: 1px solid rgba(255,255,255,0.22);")
        self.rec_clear_btn.clicked.connect(self.clear_all_recents)
        top.addWidget(self.rec_title_lbl)
        top.addStretch()
        top.addWidget(self.rec_clear_btn)
        lay.addLayout(top)

        self.rec_stack = _RecentsStackView(
            self._open_from_recents,
            self.kill_app_instance,
            lambda: self.tr("rec_empty"),
            self.rec_panel,
        )
        lay.addWidget(self.rec_stack, 1)

    def _is_app_bg_active(self, container) -> bool:
        nw = getattr(container, "_yuri_native_widget", None)
        if nw is not None:
            fn = getattr(nw, "is_background_active", None)
            if callable(fn):
                try:
                    return bool(fn())
                except Exception:
                    pass
            # Generic fallback check for audio/recording/timer attributes
            if getattr(nw, "sw_run", False) or getattr(nw, "tmr_run", False) or getattr(nw, "recording", False):
                return True
            pl = getattr(nw, "player", None)
            if pl is not None:
                try:
                    return int(pl.playbackState().value) == 1
                except Exception:
                    pass
        return False

    def refresh_recents(self):
        keys = list(self.app_views.keys())
        self.rec_title_lbl.setText(f"{self.tr('rec_title')} ({len(keys)})" if keys else self.tr("rec_title"))
        cards = []
        for vkey in reversed(keys):
            container = self.app_views.get(vkey)
            meta = self.app_meta.get(vkey, {})
            if container is None:
                continue
            app_info = meta.get("info", {"name": vkey})
            ic_path = app_info.get("icon", "")
            ic_pm = QIcon(ic_path).pixmap(48, 48) if (ic_path and os.path.exists(ic_path)) else QPixmap()
            cards.append({
                "vkey": vkey,
                "title": self.display_app_name(app_info),
                "icon_pm": ic_pm,
                "snap_pm": self.app_previews.get(vkey),
                "is_bg": self._is_app_bg_active(container),
                "info": app_info,
                "btn": meta.get("btn"),
            })
        if hasattr(self, "rec_stack"):
            self.rec_stack.set_cards(cards)

    def _open_from_recents(self, vkey: str, app_info: dict, source_widget):
        self.close_recents()
        self.animate_to_view(vkey, source_widget, app_id=str(app_info.get("id", "")))

    def kill_app_instance(self, vkey: str):
        self._stop_view_anim(vkey)
        ow = self.hidden_origin_widgets.pop(vkey, None)
        if ow is not None:
            try:
                ow.setGraphicsEffect(None)
            except RuntimeError:
                pass
        self._hide_icon_overlay(vkey)
        if hasattr(self, 'app_lru') and vkey in self.app_lru:
            self.app_lru.remove(vkey)
        container = self.app_views.pop(vkey, None)
        self.app_meta.pop(vkey, None)
        self.app_previews.pop(vkey, None)
        if container is not None:
            wv = getattr(container, "_yuri_webview", None)
            if wv is not None:
                try:
                    wv.setHtml("")
                    pg = wv.page()
                    if pg is not None:
                        pg.deleteLater()
                    wv.deleteLater()
                except Exception:
                    pass
            nw = getattr(container, "_yuri_native_widget", None)
            if nw is not None:
                web_attr = getattr(nw, "web", None)
                if web_attr is not None:
                    try:
                        web_attr.setHtml("")
                        pg = web_attr.page()
                        if pg is not None:
                            pg.deleteLater()
                        web_attr.deleteLater()
                    except Exception:
                        pass
                for attr in ("player", "recorder", "timer"):
                    obj = getattr(nw, attr, None)
                    if obj is not None:
                        try:
                            obj.stop()
                        except Exception:
                            pass
            container.hide()
            container.deleteLater()
        if self.current_view == vkey:
            self.current_view = "home"
        if self.recents_open:
            self.refresh_recents()

    def clear_all_recents(self):
        for vk in list(self.app_views.keys()):
            self.kill_app_instance(vk)
        self.close_recents()

    def open_recents(self):
        if self.recents_open:
            return
        if self.cc_open:
            self.close_cc()
        if self.nc_open:
            self.close_nc()
        self.recents_open = True
        self.refresh_recents()
        self.recents_overlay.hide()
        snap = self.canvas.grab()
        self.recents_overlay.set_blur_snapshot(snap)

        self.recents_opacity.setOpacity(0.0)
        self.recents_overlay.show()
        self.recents_overlay.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

        anim = QPropertyAnimation(self.recents_opacity, b"opacity", self)
        anim.setDuration(260)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutExpo)
        a_slide = QPropertyAnimation(self.rec_panel, b"pos", self)
        a_slide.setDuration(300)
        a_slide.setStartValue(QPoint(12, 104))
        a_slide.setEndValue(QPoint(12, 44))
        sc = QEasingCurve(QEasingCurve.Type.OutBack)
        sc.setOvershoot(0.35)
        a_slide.setEasingCurve(sc)
        self.active_anims.extend([anim, a_slide])
        anim.finished.connect(lambda: self.active_anims.remove(anim) if anim in self.active_anims else None)
        a_slide.finished.connect(lambda: self.active_anims.remove(a_slide) if a_slide in self.active_anims else None)
        anim.start()
        a_slide.start()

    def close_recents(self):
        if not self.recents_open:
            return
        self.recents_open = False
        anim = QPropertyAnimation(self.recents_opacity, b"opacity", self)
        anim.setDuration(220)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        def done():
            if not self.recents_open:
                self.recents_overlay.hide()
                self.recents_overlay.bg_pixmap = None
            if anim in self.active_anims:
                self.active_anims.remove(anim)
        self.active_anims.append(anim)
        anim.finished.connect(done)
        anim.start()

    def build_notification_center(self):
        self.nc_panel = QFrame(self.nc_overlay)
        self.nc_panel.setStyleSheet("background: transparent; border: none;")
        p_lay = QVBoxLayout(self.nc_panel)
        p_lay.setContentsMargins(10, 12, 10, 10)
        p_lay.setSpacing(12)

        top = QHBoxLayout()
        self.nc_title_lbl = QLabel("Notifications")
        self.nc_title_lbl.setFont(QFont("Sans", 16, QFont.Weight.Bold))
        self.nc_title_lbl.setStyleSheet("color: #fff; background: transparent;")
        self.nc_clear_btn = QPushButton("Clear")
        self.nc_clear_btn.setFixedHeight(32)
        self.nc_clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nc_clear_btn.setStyleSheet("background: rgba(255,255,255,0.20); color: #fff; border-radius: 14px; padding: 0 14px; font-weight: bold; border: 1px solid rgba(255,255,255,0.25);")
        self.nc_clear_btn.clicked.connect(self.clear_notifications)
        top.addWidget(self.nc_title_lbl)
        top.addStretch()
        top.addWidget(self.nc_clear_btn)
        p_lay.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll.viewport().setAutoFillBackground(False)
        scroll.viewport().setStyleSheet("background: transparent;")
        list_w = QWidget()
        list_w.setAutoFillBackground(False)
        list_w.setStyleSheet("background: transparent;")
        self.nc_list_lay = QVBoxLayout(list_w)
        self.nc_list_lay.setContentsMargins(0, 0, 0, 0)
        self.nc_list_lay.setSpacing(8)
        self.nc_list_lay.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(list_w)
        p_lay.addWidget(scroll, 1)

        self.nc_target_rect = QRect(12, 46, self.W - 24, self.H - 96)
        self.nc_panel.setGeometry(self.nc_target_rect)

    def dismiss_notification(self, idx: int):
        if 0 <= idx < len(self.notifications):
            self.notifications.pop(idx)
            self.state["notifications_history"] = self.notifications
            save_state(self.state)
            self.refresh_notification_center()

    def clear_notifications(self):
        self.notifications.clear()
        self.state['notifications_history'] = []
        save_state(self.state)
        self.refresh_notification_center()

    def refresh_notification_center(self):
        while self.nc_list_lay.count():
            it = self.nc_list_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not self.notifications:
            empty = QLabel(self.tr("nc_empty"))
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: rgba(255,255,255,0.72); font-size: 13px; padding: 28px 0; background: transparent;")
            self.nc_list_lay.addWidget(empty)
            return
        gm = self.state.get("glass_mode", "liquid")
        for idx, item in enumerate(self.notifications):
            card = GlassCardFrame(glass_mode=gm, radius=20.0)
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(12, 10, 12, 10)
            c_lay.setSpacing(4)
            hdr = QHBoxLayout()
            s_lbl = QLabel(item["sender"])
            s_lbl.setStyleSheet("color: #38e2c7; font-size: 12px; font-weight: bold; background: transparent; border: none;")
            t_lbl = QLabel(item["time"])
            t_lbl.setStyleSheet("color: rgba(255,255,255,0.62); font-size: 11px; background: transparent; border: none;")
            b_x = QPushButton("x")
            b_x.setFixedSize(20, 20)
            b_x.setCursor(Qt.CursorShape.PointingHandCursor)
            b_x.setStyleSheet("background: rgba(255,255,255,0.14); color: #fff; border-radius: 10px; font-size: 11px; font-weight: bold; border: none;")
            b_x.clicked.connect(lambda _, ni=idx: self.dismiss_notification(ni))
            hdr.addWidget(s_lbl)
            hdr.addStretch()
            hdr.addWidget(t_lbl)
            hdr.addWidget(b_x)
            b_lbl = QLabel(item["text"])
            b_lbl.setWordWrap(True)
            b_lbl.setStyleSheet("color: #f3f6ff; font-size: 12px; background: transparent; border: none;")
            c_lay.addLayout(hdr)
            c_lay.addWidget(b_lbl)
            self.nc_list_lay.addWidget(card)

    def _clock_origin_rect(self) -> QRect:
        pos = self.clock_lbl.mapTo(self.canvas, QPoint(0, 0))
        return QRect(pos.x(), pos.y(), max(40, self.clock_lbl.width()), max(24, self.clock_lbl.height()))

    def open_nc(self):
        if self.nc_open:
            return
        if self.cc_open:
            self.close_cc()
        self.nc_open = True
        self.refresh_notification_center()
        self.nc_overlay.hide()
        snap = self.canvas.grab()
        self.nc_overlay.set_blur_snapshot(snap)

        self.nc_overlay.show()
        self.nc_overlay.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

        tr = self.nc_target_rect
        start_rect = QRect(tr.x(), -40, tr.width(), tr.height())
        self.nc_panel.setGeometry(start_rect)
        grp = QParallelAnimationGroup(self)

        fade = QPropertyAnimation(self.nc_opacity, b"opacity")
        fade.setDuration(self._anim_dur(210))
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        grp.addAnimation(fade)

        anim = QPropertyAnimation(self.nc_panel, b"geometry")
        anim.setDuration(380)
        anim.setStartValue(start_rect)
        anim.setEndValue(tr)
        nc_curve = QEasingCurve(QEasingCurve.Type.OutBack)
        nc_curve.setOvershoot(0.28)
        anim.setEasingCurve(nc_curve)
        grp.addAnimation(anim)

        self.active_anims.append(grp)
        grp.finished.connect(lambda: self.active_anims.remove(grp) if grp in self.active_anims else None)
        grp.start()

    def close_nc(self):
        if not self.nc_open:
            return
        self.nc_open = False
        tr = self.nc_target_rect
        end_rect = QRect(tr.x(), -60, tr.width(), tr.height())
        grp = QParallelAnimationGroup(self)

        fade = QPropertyAnimation(self.nc_opacity, b"opacity")
        fade.setDuration(230)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        grp.addAnimation(fade)

        anim = QPropertyAnimation(self.nc_panel, b"geometry")
        anim.setDuration(250)
        anim.setStartValue(self.nc_panel.geometry())
        anim.setEndValue(end_rect)
        anim.setEasingCurve(QEasingCurve.Type.OutQuint)
        grp.addAnimation(anim)

        def done():
            if not self.nc_open:
                self.nc_overlay.hide()
                self.nc_overlay.bg_pixmap = None
            if grp in self.active_anims:
                self.active_anims.remove(grp)

        self.active_anims.append(grp)
        grp.finished.connect(done)
        grp.start()

    CC_SVGS = {
        "wifi": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><circle cx="12" cy="19.5" r="1.1" fill="currentColor" stroke="none"/></svg>',
        "bt": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg>',
        "bright": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
        "vol": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
        "theme": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
        "dnd": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M13.73 21a2 2 0 0 1-3.46 0"/><path d="M18.63 13A17.89 17.89 0 0 1 18 8"/><path d="M6.26 6.26A5.86 5.86 0 0 0 6 8c0 7-3 9-3 9h14"/><path d="M18 8a6 6 0 0 0-9.33-5"/><line x1="2" y1="2" x2="22" y2="22"/></svg>',
        "store": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>',
        "lock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
        "wallet": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/><path d="M18 12a2 2 0 0 0 0 4h4v-4Z"/></svg>',
        "settings": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
        "recents": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="7" width="13" height="13" rx="3"/><path d="M4 15V6a2 2 0 0 1 2-2h9"/></svg>',
    }

    def _cc_svg_pixmap(self, key: str, color: str = "#ffffff", size: int = 26) -> QPixmap:
        svg_txt = self.CC_SVGS[key].replace("currentColor", color)
        renderer = QSvgRenderer(svg_txt.encode("utf-8"))
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(p)
        p.end()
        return pm

    def _cc_svg_icon(self, key: str, color: str = "#ffffff", size: int = 26) -> QIcon:
        return QIcon(self._cc_svg_pixmap(key, color, size))

    def _make_cc_capsule_slider(self, svg_key: str, tip: str, init_val: int, min_v: int, max_v: int, fill_hex: str, on_change):
        host = self
        class _CapsuleSlider(QWidget):
            def __init__(self, parent):
                super().__init__(parent)
                self._val = max(min_v, min(max_v, int(init_val)))
                self._dragging = False
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setToolTip(tip)

            def value(self) -> int:
                return self._val

            def setValue(self, v: int):
                nv = max(min_v, min(max_v, int(v)))
                if nv != self._val:
                    self._val = nv
                    self.update()

            def _update_from_x(self, x: float):
                w = max(1, self.width())
                ratio = max(0.0, min(1.0, x / float(w)))
                nv = int(round(min_v + ratio * (max_v - min_v)))
                if nv != self._val:
                    self._val = nv
                    self.update()
                    on_change(nv)

            def mousePressEvent(self, e):
                if e.button() == Qt.MouseButton.LeftButton:
                    self._dragging = True
                    self._update_from_x(e.position().x())
                    e.accept()

            def mouseMoveEvent(self, e):
                if self._dragging:
                    self._update_from_x(e.position().x())
                    e.accept()

            def mouseReleaseEvent(self, e):
                self._dragging = False
                e.accept()

            def paintEvent(self, e):
                w, h = self.width(), self.height()
                if w < 8 or h < 8:
                    return
                gm = host.state.get("glass_mode", "liquid")
                p = QPainter(self)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                r = min(22.0, h / 2.0)
                rect_f = QRectF(0.8, 0.8, w - 1.6, h - 1.6)
                path = QPainterPath()
                path.addRoundedRect(rect_f, r, r)
                p.save()
                p.setClipPath(path)

                # Track background by glass mode
                if gm == "liquid":
                    p.fillRect(0, 0, w, h, QColor(255, 255, 255, 44))
                elif gm == "frozen":
                    p.fillRect(0, 0, w, h, QColor(200, 228, 255, 52))
                else:
                    p.fillRect(0, 0, w, h, QColor(255, 255, 255, 38))

                # Fill bar with luminous gradient
                span = max(1, max_v - min_v)
                ratio = (self._val - min_v) / float(span)
                fill_w = max(0, int(round(w * ratio)))
                if fill_w > 0:
                    fg = QLinearGradient(0, 0, fill_w, 0)
                    if gm == "liquid":
                        fg.setColorAt(0.0, QColor(235, 248, 255, 230))
                        fg.setColorAt(0.82, QColor(255, 255, 255, 245))
                        fg.setColorAt(1.0, QColor(140, 245, 230, 255))
                    elif gm == "frozen":
                        fg.setColorAt(0.0, QColor(215, 236, 255, 225))
                        fg.setColorAt(1.0, QColor(245, 250, 255, 240))
                    else:
                        fg.setColorAt(0.0, QColor(255, 255, 255, 210))
                        fg.setColorAt(1.0, QColor(255, 255, 255, 225))
                    p.fillRect(0, 0, fill_w, h, fg)

                # Top specular highlight across capsule
                hl_alpha = 95 if gm == "liquid" else (58 if gm == "frozen" else 28)
                hl = QLinearGradient(0, 0, 0, h * 0.55)
                hl.setColorAt(0.0, QColor(255, 255, 255, hl_alpha))
                hl.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.fillRect(0, 0, w, int(h * 0.55), hl)

                # Icon inside left edge (auto-contrast)
                if w >= 52 and h >= 28:
                    ic_size = min(24, max(16, h - 22))
                    ic_x = 16
                    ic_y = (h - ic_size) // 2
                    ic_color = "#101624" if fill_w > ic_x + ic_size // 2 else "#ffffff"
                    pm = host._cc_svg_pixmap(svg_key, ic_color, ic_size)
                    p.drawPixmap(ic_x, ic_y, pm)

                p.restore()
                if gm == "liquid":
                    p.setPen(QPen(QColor(150, 235, 255, 65), 2.8))
                    p.drawPath(path)
                    p.setPen(QPen(QColor(255, 255, 255, 135), 1.2))
                    p.drawPath(path)
                elif gm == "frozen":
                    p.setPen(QPen(QColor(210, 238, 255, 130), 1.2))
                    p.drawPath(path)
                else:
                    p.setPen(QPen(QColor(255, 255, 255, 68), 1.0))
                    p.drawPath(path)
                p.end()

        return _CapsuleSlider(self.cc_overlay)

    def build_control_center(self):
        self.cc_tiles = []
        pad = 22
        gap = 12
        full_w = self.W - 2 * pad
        half_w = (full_w - gap) // 2
        q_w = (full_w - 3 * gap) // 4

        def _prep_icon_btn(btn: QPushButton, tip: str, icon_sz: int):
            btn.setText("")
            btn.setToolTip(tip)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            btn.pressed.connect(lambda b=btn, s=icon_sz: b.setIconSize(QSize(max(16, s - 4), max(16, s - 4))))
            btn.released.connect(lambda b=btn, s=icon_sz: b.setIconSize(QSize(s, s)))

        # Row 1: Wi-Fi & Bluetooth (pure icon pills)
        self.cc_btn_wifi = GlassTileButton("", self.cc_overlay, radius=22.0)
        self.cc_btn_bt = GlassTileButton("", self.cc_overlay, radius=22.0)
        _prep_icon_btn(self.cc_btn_wifi, "Wi-Fi", 28)
        _prep_icon_btn(self.cc_btn_bt, "Bluetooth", 28)
        self.cc_btn_wifi.clicked.connect(self.toggle_wifi)
        self.cc_btn_bt.clicked.connect(self.toggle_bt)
        self.cc_tiles.append((self.cc_btn_wifi, QRect(pad, 72, half_w, 64)))
        self.cc_tiles.append((self.cc_btn_bt, QRect(pad + half_w + gap, 72, half_w, 64)))

        # Row 2 & 3: Capsule Brightness & Volume Sliders (no text, inline SVG icons)
        b_val = int(self.state.get("brightness", 100))
        v_val = int(self.state.get("volume", 70))
        self.cc_bright_sld = self._make_cc_capsule_slider("bright", "Brightness", b_val, 25, 100, "#ffffff", self.set_brightness_val)
        self.cc_vol_sld = self._make_cc_capsule_slider("vol", "Volume", v_val, 0, 100, "#ffffff", self.set_volume_val)
        self.cc_tiles.append((self.cc_bright_sld, QRect(pad, 148, full_w, 56)))
        self.cc_tiles.append((self.cc_vol_sld, QRect(pad, 216, full_w, 56)))

        # Row 4: 4 Quick Actions (Theme, DND, Store, Lock) - pure icon squircles
        self.cc_btn_theme = GlassTileButton("", self.cc_overlay, radius=22.0)
        self.cc_btn_dnd = GlassTileButton("", self.cc_overlay, radius=22.0)
        self.cc_btn_store = GlassTileButton("", self.cc_overlay, radius=22.0)
        self.cc_btn_lock = GlassTileButton("", self.cc_overlay, radius=22.0)
        _prep_icon_btn(self.cc_btn_theme, "Theme", 25)
        _prep_icon_btn(self.cc_btn_dnd, "Do Not Disturb", 25)
        _prep_icon_btn(self.cc_btn_store, "YuriStore", 25)
        _prep_icon_btn(self.cc_btn_lock, "Lock", 25)
        self.cc_btn_theme.clicked.connect(self.toggle_theme)
        self.cc_btn_dnd.clicked.connect(self.toggle_dnd)
        self.cc_btn_store.clicked.connect(lambda: self.animate_to_view("store", self.cc_btn_store, from_cc=True, close_widget=self.dock_store_btn))
        self.cc_btn_lock.clicked.connect(self.lock_screen)
        for idx, b in enumerate((self.cc_btn_theme, self.cc_btn_dnd, self.cc_btn_store, self.cc_btn_lock)):
            self.cc_tiles.append((b, QRect(pad + idx * (q_w + gap), 284, q_w, 66)))

        # Row 5: Wallet & Settings shortcuts (pure icon pills)
        self.cc_btn_wallet = GlassTileButton("", self.cc_overlay, radius=22.0)
        self.cc_btn_settings = GlassTileButton("", self.cc_overlay, radius=22.0)
        _prep_icon_btn(self.cc_btn_wallet, "YuriPay", 26)
        _prep_icon_btn(self.cc_btn_settings, "Settings", 26)
        self.cc_btn_wallet.clicked.connect(lambda: self.animate_to_view("wallet", self.cc_btn_wallet, from_cc=True, close_widget=self.dock_wal_btn))
        self.cc_btn_settings.clicked.connect(lambda: self.animate_to_view("settings", self.cc_btn_settings, from_cc=True, close_widget=self.dock_set_btn))
        self.cc_tiles.append((self.cc_btn_wallet, QRect(pad, 362, half_w, 64)))
        self.cc_tiles.append((self.cc_btn_settings, QRect(pad + half_w + gap, 362, half_w, 64)))

        # Row 6: Quick Recents Pill (pure icon, no text)
        self.cc_bg_card = GlassTileButton("", self.cc_overlay, radius=20.0)
        _prep_icon_btn(self.cc_bg_card, "Recents", 24)
        self.cc_bg_card.clicked.connect(self.open_recents)
        self.cc_tiles.append((self.cc_bg_card, QRect(pad, 438, full_w, 54)))

        self._refresh_cc_styles()

    def _glass_tile_styles(self):
        gm = self.state.get("glass_mode", "liquid")
        if gm == "liquid":
            on_css = (
                "background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
                "stop:0 rgba(154,178,255,0.98), stop:0.16 rgba(92,118,248,0.92), stop:0.65 rgba(70,94,235,0.90), stop:1 rgba(50,74,215,0.95));"
                "border-radius: 22px; border: 1px solid rgba(255,255,255,0.34);"
            )
            teal_css = (
                "background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
                "stop:0 rgba(138,252,235,0.98), stop:0.16 rgba(38,205,178,0.92), stop:0.65 rgba(22,180,155,0.90), stop:1 rgba(14,150,130,0.95));"
                "border-radius: 22px; border: 1px solid rgba(255,255,255,0.34);"
            )
            off_css = (
                "background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
                "stop:0 rgba(255,255,255,0.34), stop:0.16 rgba(255,255,255,0.16), stop:0.70 rgba(255,255,255,0.09), stop:1 rgba(255,255,255,0.18));"
                "border-radius: 22px; border: 1px solid rgba(255,255,255,0.28);"
            )
        elif gm == "frozen":
            on_css = (
                "background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
                "stop:0 rgba(96,126,255,0.90), stop:1 rgba(64,88,218,0.88));"
                "border-radius: 22px; border: 1px solid rgba(215,238,255,0.34);"
            )
            teal_css = (
                "background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
                "stop:0 rgba(48,215,190,0.90), stop:1 rgba(18,165,142,0.88));"
                "border-radius: 22px; border: 1px solid rgba(215,238,255,0.34);"
            )
            off_css = (
                "background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
                "stop:0 rgba(215,236,255,0.30), stop:1 rgba(180,214,255,0.16));"
                "border-radius: 22px; border: 1px solid rgba(215,238,255,0.30);"
            )
        else:
            on_css = "background: rgba(76,102,245,0.84); border-radius: 22px; border: 1px solid rgba(255,255,255,0.28);"
            teal_css = "background: rgba(24,191,165,0.84); border-radius: 22px; border: 1px solid rgba(255,255,255,0.30);"
            off_css = "background: rgba(255,255,255,0.18); border-radius: 22px; border: 1px solid rgba(255,255,255,0.20);"
        return on_css, teal_css, off_css

    def set_glass_mode(self, mode: str):
        if mode not in ("liquid", "frozen", "soft"):
            mode = "liquid"
        self.state["glass_mode"] = mode
        save_state(self.state)
        self._apply_glass_mode()

    def _apply_glass_mode(self):
        gm = self.state.get("glass_mode", "liquid")
        if hasattr(self, "dock_widget") and hasattr(self.dock_widget, "set_glass_mode"):
            self.dock_widget.set_glass_mode(gm)
        if hasattr(self, "cc_overlay") and hasattr(self.cc_overlay, "set_glass_mode"):
            self.cc_overlay.set_glass_mode(gm)
        if hasattr(self, "nc_overlay") and hasattr(self.nc_overlay, "set_glass_mode"):
            self.nc_overlay.set_glass_mode(gm)
        if hasattr(self, "toast_banner"):
            if gm == "liquid":
                self.toast_banner.setStyleSheet(
                    "background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
                    "stop:0 rgba(255,255,255,0.32), stop:0.25 rgba(26,34,54,0.84), stop:1 rgba(16,20,34,0.90));"
                    "color: #ffffff; border-radius: 22px; padding: 8px 16px;"
                    "font-size: 13px; font-weight: bold; border: 1px solid rgba(150,235,255,0.36);"
                )
            elif gm == "frozen":
                self.toast_banner.setStyleSheet(
                    "background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
                    "stop:0 rgba(200,228,255,0.34), stop:1 rgba(20,32,56,0.88));"
                    "color: #ffffff; border-radius: 22px; padding: 8px 16px;"
                    "font-size: 13px; font-weight: bold; border: 1px solid rgba(210,236,255,0.32);"
                )
            else:
                self.toast_banner.setStyleSheet(
                    "background: rgba(24,28,42,0.84); color: #ffffff; border-radius: 22px; padding: 8px 16px;"
                    "font-size: 13px; font-weight: bold; border: 1px solid rgba(255,255,255,0.22);"
                )
        if hasattr(self, "nc_clear_btn"):
            if gm == "liquid":
                self.nc_clear_btn.setStyleSheet(
                    "background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(255,255,255,0.34), stop:1 rgba(255,255,255,0.14));"
                    "color: #fff; border-radius: 14px; padding: 0 14px; font-weight: bold; border: 1px solid rgba(255,255,255,0.30);"
                )
            elif gm == "frozen":
                self.nc_clear_btn.setStyleSheet(
                    "background: rgba(210,234,255,0.24); color: #fff; border-radius: 14px; padding: 0 14px; font-weight: bold; border: 1px solid rgba(210,236,255,0.30);"
                )
            else:
                self.nc_clear_btn.setStyleSheet(
                    "background: rgba(255,255,255,0.18); color: #fff; border-radius: 14px; padding: 0 14px; font-weight: bold; border: 1px solid rgba(255,255,255,0.22);"
                )
        if hasattr(self, "glass_mode_btns"):
            for k, btn in self.glass_mode_btns.items():
                if k == gm:
                    btn.setStyleSheet(
                        "background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #5e78ff, stop:1 #425ae8);"
                        "color: #ffffff; border-radius: 14px; font-weight: bold; font-size: 12px; border: 1px solid rgba(255,255,255,0.36);"
                    )
                else:
                    btn.setStyleSheet(
                        "background: rgba(255,255,255,0.14); color: #e2e8f0; border-radius: 14px; font-weight: bold; font-size: 12px; border: 1px solid rgba(255,255,255,0.18);"
                    )
        if hasattr(self, "cc_btn_wifi"):
            self._refresh_cc_styles()
        if hasattr(self, "cc_bright_sld"):
            self.cc_bright_sld.update()
        if hasattr(self, "cc_vol_sld"):
            self.cc_vol_sld.update()
        if getattr(self, "nc_open", False):
            self.refresh_notification_center()

    def _refresh_cc_styles(self):
        gm = self.state.get("glass_mode", "liquid")

        wifi_on = self.state.get("wifi_on", True)
        bt_on = self.state.get("bt_on", False)
        dark_on = self.state.get("dark_theme", False)
        dnd_on = self.state.get("dnd_on", False)

        self.cc_btn_wifi.set_glass_style(gm, "on" if wifi_on else "off")
        self.cc_btn_wifi.setIcon(self._cc_svg_icon("wifi", "#ffffff", 28))

        self.cc_btn_bt.set_glass_style(gm, "on" if bt_on else "off")
        self.cc_btn_bt.setIcon(self._cc_svg_icon("bt", "#ffffff", 28))

        self.cc_btn_theme.set_glass_style(gm, "on" if dark_on else "off")
        self.cc_btn_theme.setIcon(self._cc_svg_icon("theme", "#ffffff", 25))

        self.cc_btn_dnd.set_glass_style(gm, "teal" if dnd_on else "off")
        self.cc_btn_dnd.setIcon(self._cc_svg_icon("dnd", "#071514" if dnd_on else "#ffffff", 25))

        self.cc_btn_store.set_glass_style(gm, "off")
        self.cc_btn_store.setIcon(self._cc_svg_icon("store", "#ffffff", 25))

        self.cc_btn_lock.set_glass_style(gm, "off")
        self.cc_btn_lock.setIcon(self._cc_svg_icon("lock", "#ffffff", 25))

        self.cc_btn_wallet.set_glass_style(gm, "off")
        self.cc_btn_wallet.setIcon(self._cc_svg_icon("wallet", "#ffffff", 26))

        self.cc_btn_settings.set_glass_style(gm, "off")
        self.cc_btn_settings.setIcon(self._cc_svg_icon("settings", "#ffffff", 26))

        if hasattr(self, "cc_bg_card"):
            app_views_map = getattr(self, "app_views", {})
            has_bg = any(self._is_app_bg_active(cont) for cont in app_views_map.values())
            if has_bg:
                self.cc_bg_card.set_glass_style(gm, "recents_on")
                self.cc_bg_card.setIcon(self._cc_svg_icon("recents", "#38e2c7", 24))
            else:
                self.cc_bg_card.set_glass_style(gm, "recents_off")
                self.cc_bg_card.setIcon(self._cc_svg_icon("recents", "#ffffff", 24))

    def toggle_wifi(self):
        nxt = not self.state.get("wifi_on", True)
        self.state["wifi_on"] = nxt
        save_state(self.state)
        self._refresh_cc_styles()
        if shutil.which("nmcli"):
            try:
                subprocess.Popen(["nmcli", "radio", "wifi", "on" if nxt else "off"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        _yurios_wifi_set_link(nxt)

    def toggle_bt(self):
        nxt = not self.state.get("bt_on", False)
        self.state["bt_on"] = nxt
        save_state(self.state)
        self._refresh_cc_styles()
        try:
            if nxt and shutil.which("rfkill"):
                subprocess.Popen(["rfkill", "unblock", "bluetooth"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if shutil.which("systemctl"):
                subprocess.Popen(["systemctl", "start" if nxt else "stop", "bluetooth.service"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if shutil.which("bluetoothctl"):
                res = subprocess.run(["bluetoothctl", "power", "on" if nxt else "off"],
                                     capture_output=True, text=True, timeout=6)
                if res.returncode != 0:
                    _yurios_net_log(f"BT_POWER_FAIL nxt={nxt}: {(res.stderr or res.stdout).strip()}")
            else:
                _yurios_net_log(f"BT_POWER_WARN nxt={nxt}: bluetoothctl not available")
        except Exception as e:
            _yurios_net_log(f"BT_POWER_ERR nxt={nxt}: {e}")

    def toggle_dnd(self):
        self.state["dnd_on"] = not self.state.get("dnd_on", False)
        save_state(self.state)
        self._refresh_cc_styles()

    def set_brightness_val(self, val: int):
        self.state["brightness"] = int(val)
        self._schedule_save()
        self.apply_brightness()

    def apply_brightness(self):
        b = max(25, min(100, int(self.state.get("brightness", 100))))
        if b >= 98:
            self.dim_overlay.hide()
        else:
            alpha = int((100 - b) * 2.1)
            self.dim_overlay.setStyleSheet(f"background: rgba(0, 0, 0, {alpha});")
            self.dim_overlay.show()
            self.dim_overlay.raise_()

    def set_volume_val(self, val: int):
        self.state["volume"] = max(0, min(100, int(val)))
        self._schedule_save()

    def _battery_origin_rect(self) -> QRect:
        pos = self.bat_lbl.mapTo(self.canvas, QPoint(0, 0))
        return QRect(pos.x(), pos.y(), self.bat_lbl.width(), self.bat_lbl.height())

    def open_cc(self):
        if self.cc_open:
            return
        if self.nc_open:
            self.close_nc()
        if hasattr(self, 'osk'):
            self.osk.hide()
        self.cc_open = True
        self._refresh_cc_styles()
        # Capture screen frame for blur before showing Control Center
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
        fade.setDuration(self._anim_dur(250))
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCirc)
        grp.addAnimation(fade)

        for tidx, (btn, target_rect) in enumerate(self.cc_tiles):
            btn.setGeometry(origin)
            a = QPropertyAnimation(btn, b"geometry")
            a.setDuration(self._anim_dur(250 + tidx * 18))
            a.setStartValue(origin)
            a.setEndValue(target_rect)
            cc_curve = QEasingCurve(QEasingCurve.Type.OutBack)
            cc_curve.setOvershoot(0.42)
            a.setEasingCurve(cc_curve)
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
        fade.setDuration(self._anim_dur(210))
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCirc)
        grp.addAnimation(fade)

        for tidx, (btn, _) in enumerate(self.cc_tiles):
            a = QPropertyAnimation(btn, b"geometry")
            a.setDuration(self._anim_dur(180 + tidx * 12))
            a.setStartValue(btn.geometry())
            a.setEndValue(origin)
            a.setEasingCurve(QEasingCurve.Type.OutQuint)
            grp.addAnimation(a)

        def done():
            if not self.cc_open:
                self.cc_overlay.hide()
                self.cc_overlay.bg_pixmap = None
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

    def _widget_for_key(self, key: str):
        if key.startswith("app:"):
            return self.app_views.get(key)
        return {
            "home": self.home_view,
            "wallet": self.wallet_view,
            "store": self.store_view,
            "runpy": getattr(self, "runpy_view", None),
            "settings": self.settings_view,
            "app": self.app_view,
        }.get(key)

    def _active_target_widget(self):
        return self._widget_for_key(self.current_view)

    def _get_icon_overlay(self, view_name: str):
        if view_name not in self.icon_overlays:
            lbl = QLabel(self.canvas)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            lbl.setStyleSheet("background: transparent; border: none;")
            op = QGraphicsOpacityEffect(lbl)
            lbl.setGraphicsEffect(op)
            lbl.hide()
            self.icon_overlays[view_name] = (lbl, op)
        return self.icon_overlays[view_name]

    def _hide_icon_overlay(self, view_name: str | None = None):
        if view_name is None:
            for lbl, _ in self.icon_overlays.values():
                lbl.hide()
            self.icon_overlay.hide()
        else:
            if view_name in self.icon_overlays:
                self.icon_overlays[view_name][0].hide()

    def _set_icon_from_widget(self, view_name: str, w: QWidget | None):
        if isinstance(w, QPushButton) and not w.icon().isNull():
            self.view_icons[view_name] = w.icon().pixmap(128, 128)
        else:
            self.view_icons[view_name] = None

    def _sync_icon_overlay(self, view_name: str, rect: QRect):
        pm = self.view_icons.get(view_name)
        lbl, op = self._get_icon_overlay(view_name)
        if pm is None or pm.isNull():
            lbl.hide()
            return
        origin = self.view_origins.get(view_name, self.last_origin_rect)
        ow = max(1, origin.width())
        denom = max(1, self.W - ow)
        t = max(0.0, min(1.0, (rect.width() - ow) / denom))
        if t >= 0.48:
            lbl.hide()
            return
        alpha = max(0.0, min(1.0, 1.0 - t / 0.48))
        side = max(36, min(rect.width(), rect.height()))
        ix = rect.center().x() - side // 2
        iy = rect.center().y() - side // 2
        lbl.setGeometry(ix, iy, side, side)
        lbl.setScaledContents(True)
        if getattr(lbl, "_last_pm_id", None) != id(pm):
            lbl.setPixmap(pm)
            lbl._last_pm_id = id(pm)
        op.setOpacity(alpha)
        if not lbl.isVisible():
            lbl.show()
            lbl.raise_()
            self.status_bar.raise_()
            self.gesture_pill.raise_()

    def _anim_dur(self, base_ms: int) -> int:
        try:
            spd = float(self.state.get("anim_speed", 1.0))
        except Exception:
            spd = 1.0
        mult = max(0.5, min(5.0, spd))
        return max(55, int(round(base_ms * mult)))

    def _refresh_home_settings_btns(self):
        on_css = "background: #4c66f5; color: #ffffff; border-radius: 14px; font-weight: bold; font-size: 12px; border: 1px solid rgba(255,255,255,0.36);"
        off_css = "background: rgba(255,255,255,0.14); color: #e2e8f0; border-radius: 14px; font-weight: bold; font-size: 12px; border: 1px solid rgba(255,255,255,0.18);"
        cur_sc = float(self.state.get("icon_scale", 1.0))
        for val, btn in getattr(self, "hs_icon_btns", {}).items():
            btn.setStyleSheet(on_css if abs(cur_sc - val) < 0.05 else off_css)
        try:
            cur_sp = max(0.5, min(5.0, float(self.state.get("anim_speed", 1.0))))
        except Exception:
            cur_sp = 1.0
        if hasattr(self, "hs_speed_lbl"):
            self.hs_speed_lbl.setText(f"{cur_sp:.1f}x")
        if hasattr(self, "hs_speed_slider"):
            self.hs_speed_slider.blockSignals(True)
            self.hs_speed_slider.setValue(int(round(cur_sp * 10)))
            self.hs_speed_slider.blockSignals(False)
        cur_gr = str(self.state.get("app_grid", "4x5")).lower()
        for val, btn in getattr(self, "hs_grid_btns", {}).items():
            btn.setStyleSheet(on_css if cur_gr == val else off_css)

    def set_icon_scale(self, scale: float):
        self.state["icon_scale"] = float(scale)
        save_state(self.state)
        self._refresh_home_settings_btns()
        self.refresh_apps_grid()

    def apply_animation_config(self, new_cfg: dict):
        if not isinstance(new_cfg, dict):
            return
        ANIMATION_CONFIG.update(new_cfg)
        for k, v in new_cfg.items():
            if k in ("cubic_ratioParam", "cubic_allParam"):
                if isinstance(v, (list, tuple)) and len(v) == 4:
                    HYPEROS_ANIM_CONFIG[k] = tuple(float(x) for x in v)
                elif isinstance(v, str) and "cubic-bezier(" in v:
                    nums = re.findall(r"-?\d+(?:\.\d+)?", v)
                    if len(nums) == 4:
                        HYPEROS_ANIM_CONFIG[k] = tuple(float(x) for x in nums)
            elif k in HYPEROS_ANIM_CONFIG:
                HYPEROS_ANIM_CONFIG[k] = v
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            (DATA_DIR / "animation_config.json").write_text(
                json.dumps(ANIMATION_CONFIG, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        except Exception:
            pass

    def set_anim_speed(self, speed: float):
        try:
            spd = max(0.5, min(5.0, round(float(speed), 1)))
        except Exception:
            spd = 1.0
        self.state["anim_speed"] = spd
        if hasattr(self, "hs_speed_lbl"):
            self.hs_speed_lbl.setText(f"{spd:.1f}x")
        self._schedule_save(200)

    def set_app_grid(self, grid_key: str):
        self.state["app_grid"] = str(grid_key).lower()
        save_state(self.state)
        self._refresh_home_settings_btns()
        self.refresh_apps_grid()

    def _stop_view_anim(self, view_name: str | None = None):
        targets = [view_name] if view_name else list(self.view_anims.keys())
        for vn in targets:
            self.view_tokens[vn] = self.view_tokens.get(vn, 0) + 1
            a = self.view_anims.pop(vn, None)
            if a is not None:
                try:
                    a.valueChanged.disconnect()
                except Exception:
                    pass
                try:
                    a.finished.disconnect()
                except Exception:
                    pass
                try:
                    a.stop()
                except Exception:
                    pass

    def _get_snap_card(self, view_name: str) -> _AnimSnapCard:
        if not hasattr(self, "snap_cards"):
            self.snap_cards = {}
        card = self.snap_cards.get(view_name)
        if card is None:
            card = _AnimSnapCard(self.canvas)
            card.hide()
            self.snap_cards[view_name] = card
        return card

    def _anim_speed_mult(self) -> float:
        try:
            spd = float(self.state.get("anim_speed", 1.0))
        except Exception:
            spd = 1.0
        return max(0.5, min(5.0, spd))

    def _sync_snap_card(self, view_name: str, rect: QRect):
        card = self._get_snap_card(view_name)
        origin = self.view_origins.get(view_name, self.last_origin_rect)
        ow = max(1, origin.width())
        denom = max(1, self.W - ow)
        t = max(0.0, min(1.0, (rect.width() - ow) / denom))
        spd = self._anim_speed_mult()
        rx1, ry1, rx2, ry2 = HYPEROS_ANIM_CONFIG["cubic_ratioParam"]
        ratio_curve = _make_bezier_curve(rx1, ry1, rx2, ry2)
        if card.anim_start_ms > 0.0:
            elapsed_ms = max(0.0, time.monotonic() * 1000.0 - card.anim_start_ms)
            total_ms = max(80.0, float(getattr(card, "anim_dur_ms", 400.0)))
            elapsed_sec = elapsed_ms / 1000.0
            if card.is_closing:
                # OriginOS_web showing icon timing during close
                dly = max(0.0, float(HYPEROS_ANIM_CONFIG.get("delayShowingIconAppTmp", 0.05))) * spd
                dur = max(0.05, float(HYPEROS_ANIM_CONFIG.get("timeShowingIconAppTmp", 0.3))) * spd
                if elapsed_sec <= dly:
                    u = 0.0
                else:
                    u = max(0.0, min(1.0, (elapsed_sec - dly) / dur))
                card.icon_alpha = u * u * (3.0 - 2.0 * u)
                ratio_val = max(0.0, min(1.0, ratio_curve.valueForProgress(t)))
            else:
                # OriginOS_web: aspect-ratio timeline runs at 0.9x opening duration
                ratio_dur_ms = max(60.0, total_ms * 0.9)
                rt = max(0.0, min(1.0, elapsed_ms / ratio_dur_ms))
                ratio_val = max(0.0, min(1.0, ratio_curve.valueForProgress(rt)))
                # OriginOS_web hiding icon timing during open
                dly = max(0.0, float(HYPEROS_ANIM_CONFIG.get("delayHidingIconAppTmp", 0.0))) * spd
                dur = max(0.05, float(HYPEROS_ANIM_CONFIG.get("timeHidingIconAppTmp", 0.3))) * spd
                if elapsed_sec <= dly:
                    u = 1.0
                else:
                    u = max(0.0, min(1.0, 1.0 - (elapsed_sec - dly) / dur))
                card.icon_alpha = u * u * (3.0 - 2.0 * u)
        else:
            ratio_val = max(0.0, min(1.0, ratio_curve.valueForProgress(t)))
            fade_span = 0.45 if not card.is_closing else 0.55
            card.icon_alpha = max(0.0, min(1.0, 1.0 - t / fade_span)) if t < fade_span else 0.0
        card.icon_rot = 0.0
        card.icon_fixed_side = max(32, int(min(ow, origin.height()) * 0.82))
        card.radius = max(0.0, 22.0 * (1.0 - ratio_val))
        card.update()

    def _animate_home_depth(self, opening: bool, dur_ms: int):
        """OriginOS_web home & wallpaper scale/depth transition."""
        if not hasattr(self, "home_view") or self.home_view is None:
            return
        if self.home_anim is not None:
            try:
                self.home_anim.stop()
            except Exception:
                pass
            self.home_anim = None
        self.home_view.setGraphicsEffect(None)
        if opening:
            sc_app = max(0.75, min(1.0, float(HYPEROS_ANIM_CONFIG.get("valScaleApp", 90)) / 100.0))
            wp_sc = max(1.0, min(1.5, float(HYPEROS_ANIM_CONFIG.get("valScaleWallpaper", 128)) / 100.0))
            # Subtle depth inset proportional to OriginOS valScaleApp + wallpaper zoom cue
            inset_x = int(round(self.W * (1.0 - sc_app) * 0.35))
            inset_y = int(round((self.H - 68) * (1.0 - sc_app) * 0.35))
            target_geo = QRect(inset_x, 40 + inset_y + int(round((wp_sc - 1.0) * 18)), self.W - 2 * inset_x, max(120, self.H - 68 - 2 * inset_y))
            curve = _make_bezier_curve(0.23, 0.55, 0.54, 0.97)
        else:
            target_geo = QRect(0, 40, self.W, self.H - 68)
            curve = _make_bezier_curve(0.13, 0.21, 0.45, 0.95)
        a_h_geo = QPropertyAnimation(self.home_view, b"geometry", self)
        a_h_geo.setDuration(max(80, int(dur_ms)))
        a_h_geo.setStartValue(self.home_view.geometry())
        a_h_geo.setEndValue(target_geo)
        a_h_geo.setEasingCurve(curve)
        self.home_anim = a_h_geo
        a_h_geo.start()

    def _set_nav_bar_height(self, opened: bool):
        """OriginOS_web gesture bar height shift: 40px when app is open, 30px on home."""
        if not hasattr(self, "gesture_pill") or self.gesture_pill is None:
            return
        base_h = max(20, int(self.dpi_cfg.get("gesture_bar_h", 38)))
        target_h = max(base_h, 40) if opened else min(base_h, 30)
        self.gesture_pill.setGeometry(0, self.H - target_h, self.W, target_h)

    def _pause_bg_timers(self, container):
        nw = getattr(container, "_yuri_native_widget", None)
        if nw is None or self._is_app_bg_active(container):
            return
        paused = []
        for t in nw.findChildren(QTimer):
            try:
                if t.isActive():
                    paused.append((t, t.interval()))
                    t.stop()
            except Exception:
                pass
        if paused:
            nw._yuri_paused_timers = paused

    def _resume_bg_timers(self, container):
        nw = getattr(container, "_yuri_native_widget", None)
        if nw is None:
            return
        for t, iv in getattr(nw, "_yuri_paused_timers", []):
            try:
                t.start(iv)
            except Exception:
                pass
        nw._yuri_paused_timers = []

    def _touch_app_lru(self, vkey: str):
        if not vkey.startswith("app:"):
            return
        if vkey in self.app_lru:
            self.app_lru.remove(vkey)
        self.app_lru.append(vkey)
        while len(self.app_lru) > 3:
            oldest = self.app_lru.pop(0)
            if oldest != vkey and oldest in self.app_views:
                self.kill_app_instance(oldest)

    def _cancel_opening_to_origin(self, prev_vn: str):
        if not prev_vn or prev_vn == "home":
            return
        card = self._get_snap_card(prev_vn)
        if prev_vn not in self.view_anims and not card.isVisible():
            return
        cur_geo = card.geometry() if card.isVisible() else QRect(0, 0, self.W, self.H)
        self._stop_view_anim(prev_vn)
        token = self.view_tokens.get(prev_vn, 0)
        prev_w = self._widget_for_key(prev_vn)
        if prev_w is not None:
            self._pause_bg_timers(prev_w)
            prev_w.hide()
        origin = self.view_origins.get(prev_vn, self.last_origin_rect)
        card.is_closing = True
        card.anim_start_ms = time.monotonic() * 1000.0
        cancel_dur = self._anim_dur(int(max(0.18, float(HYPEROS_ANIM_CONFIG.get("time_allTmp", 0.47))) * 1000))
        card.anim_dur_ms = float(cancel_dur)
        card.setGeometry(cur_geo)
        card.show()

        c_tf, c_sc = _originos_close_curves(HYPEROS_ANIM_CONFIG)
        c_anim = QVariantAnimation(self)
        c_anim.setDuration(cancel_dur)
        c_anim.setStartValue(0.0)
        c_anim.setEndValue(1.0)
        sx, sy, sw, sh = cur_geo.x(), cur_geo.y(), cur_geo.width(), cur_geo.height()
        scx, scy = sx + sw / 2.0, sy + sh / 2.0
        ex, ey, ew, eh = origin.x(), origin.y(), origin.width(), origin.height()
        ecx, ecy = ex + ew / 2.0, ey + eh / 2.0

        def on_cancel_step(val):
            t = max(0.0, min(1.0, float(val)))
            pt = c_tf.valueForProgress(t)
            ps = c_sc.valueForProgress(t)
            nw = max(12, int(round(sw + (ew - sw) * ps)))
            nh = max(12, int(round(sh + (eh - sh) * ps)))
            ncx = scx + (ecx - scx) * pt
            ncy = scy + (ecy - scy) * pt
            geo = QRect(int(round(ncx - nw / 2.0)), int(round(ncy - nh / 2.0)), nw, nh)
            card.setGeometry(geo)
            self._sync_snap_card(prev_vn, geo)

        c_anim.valueChanged.connect(on_cancel_step)

        def on_cancel_done():
            if self.view_tokens.get(prev_vn, 0) != token:
                return
            card.hide()
            card.app_pm = QPixmap()
            card.icon_pm = QPixmap()
            self._hide_icon_overlay(prev_vn)
            ow = self.hidden_origin_widgets.pop(prev_vn, None)
            if ow is not None:
                try:
                    ow.setGraphicsEffect(None)
                except RuntimeError:
                    pass
            if self.view_anims.get(prev_vn) is c_anim:
                self.view_anims.pop(prev_vn, None)

        c_anim.finished.connect(on_cancel_done)
        self.view_anims[prev_vn] = c_anim
        c_anim.start()
        QTimer.singleShot(cancel_dur + 80, on_cancel_done)

    def _yuriui_open_py_stdin_runner(self, script_path):
        try:
            import sys, os, re, threading, queue, io, runpy
            from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit, QPushButton, QLabel
            from PyQt6.QtCore import QTimer
            if not script_path or not os.path.isfile(script_path):
                return
            canvas = getattr(self, 'canvas_view', None) or getattr(self, 'runpy_view', None) or self
            card = getattr(self, '_runpy_canvas_card', None)
            if card is None:
                card = QFrame(canvas)
                card.setObjectName('RunPyCanvasCard')
                card.setStyleSheet(
                    'QFrame#RunPyCanvasCard { background: rgba(2,6,23,0.96); border: 1.5px solid #38bdf8; border-radius: 16px; }'
                )
                clay = QVBoxLayout(card)
                clay.setContentsMargins(14, 12, 14, 12)
                clay.setSpacing(8)
                top = QHBoxLayout()
                lbl = QLabel('RunPy Canvas')
                lbl.setStyleSheet('color: #38bdf8; font-weight: 700; font-size: 14px;')
                stop_btn = QPushButton('Stop')
                close_btn = QPushButton('Close')
                for b in (stop_btn, close_btn):
                    b.setStyleSheet('QPushButton { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 8px; padding: 5px 12px; }')
                top.addWidget(lbl)
                top.addStretch(1)
                top.addWidget(stop_btn)
                top.addWidget(close_btn)
                clay.addLayout(top)
                term = QTextEdit(card)
                term.setReadOnly(True)
                term.setStyleSheet('QTextEdit { background: #0f172a; color: #e2e8f0; font-family: monospace; font-size: 13px; border: 1px solid #334155; border-radius: 10px; padding: 8px; }')
                clay.addWidget(term, 1)
                prompt_lbl = QLabel('Ready')
                prompt_lbl.setStyleSheet('color: #94a3b8; font-size: 12px;')
                clay.addWidget(prompt_lbl)
                row = QHBoxLayout()
                inp = QLineEdit(card)
                inp.setPlaceholderText('Enter value for input() and press Enter...')
                inp.setStyleSheet('QLineEdit { background: #1e293b; color: #f8fafc; border: 1px solid #38bdf8; border-radius: 8px; padding: 8px 10px; font-family: monospace; }')
                send_btn = QPushButton('Send')
                send_btn.setStyleSheet('QPushButton { background: #0284c7; color: #ffffff; border-radius: 8px; padding: 8px 16px; font-weight: 700; }')
                row.addWidget(inp, 1)
                row.addWidget(send_btn)
                clay.addLayout(row)
                if canvas.layout() is not None and canvas is not self:
                    canvas.layout().addWidget(card, 1)
                else:
                    w = max(460, self.width() - 80)
                    h = max(320, self.height() - 140)
                    card.setGeometry(40, 70, w, h)
                self._runpy_canvas_card = card
                self._runpy_term = term
                self._runpy_lbl = lbl
                self._runpy_prompt_lbl = prompt_lbl
                self._runpy_inp = inp
                self._runpy_send_btn = send_btn
                self._runpy_stop_btn = stop_btn
                def _close_canvas_card():
                    card.hide()
                    for w_it in getattr(self, '_runpy_hidden_menu', None) or []:
                        try:
                            w_it.show()
                        except Exception:
                            pass
                    self._runpy_hidden_menu = []
                close_btn.clicked.connect(_close_canvas_card)
            card = self._runpy_canvas_card
            term = self._runpy_term
            lbl = self._runpy_lbl
            prompt_lbl = self._runpy_prompt_lbl
            inp = self._runpy_inp
            send_btn = self._runpy_send_btn
            stop_btn = self._runpy_stop_btn
            if canvas is self:
                card.setGeometry(40, 70, max(460, self.width() - 80), max(320, self.height() - 140))
            runpy_host = getattr(self, 'runpy_view', None)
            hidden_menu = []
            if runpy_host is not None and runpy_host.layout() is not None:
                lay_obj = runpy_host.layout()
                for i in range(lay_obj.count()):
                    it = lay_obj.itemAt(i)
                    w_it = it.widget() if it is not None else None
                    if w_it is not None and w_it is not card and w_it.isVisible():
                        w_it.hide()
                        hidden_menu.append(w_it)
            self._runpy_hidden_menu = hidden_menu
            lbl.setText(f'RunPy Canvas -- {os.path.basename(script_path)}')
            prompt_lbl.setText('Running...')
            term.clear()
            inp.setEnabled(True)
            send_btn.setEnabled(True)
            card.show()
            card.raise_()
            ansi_re = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')
            out_q = queue.Queue()
            state = {'rc': None, 'done': False, 'waiting': False, 'value': None}
            ev = threading.Event()
            def _append(txt):
                if txt:
                    clean = ansi_re.sub('', txt)
                    cur = term.textCursor()
                    cur.movePosition(cur.MoveOperation.End)
                    cur.insertText(clean)
                    term.setTextCursor(cur)
                    term.ensureCursorVisible()
            def _ui_input(prompt=''):
                p = str(prompt or '')
                if p:
                    out_q.put(p)
                ev.clear()
                state['value'] = None
                state['waiting'] = True
                while not ev.wait(0.1):
                    if state['done']:
                        raise EOFError()
                state['waiting'] = False
                val = state['value']
                if val is None:
                    raise EOFError()
                return str(val)
            def _send_line():
                if state['done'] or not state['waiting']:
                    return
                line = inp.text()
                inp.clear()
                _append(line + '\n')
                state['value'] = line
                ev.set()
            def _stop_proc():
                state['done'] = True
                ev.set()
            for sig in (send_btn.clicked, inp.returnPressed, stop_btn.clicked):
                try:
                    sig.disconnect()
                except Exception:
                    pass
            send_btn.clicked.connect(_send_line)
            inp.returnPressed.connect(_send_line)
            stop_btn.clicked.connect(_stop_proc)
            class _UiStream(io.TextIOBase):
                def write(self, s):
                    if s:
                        out_q.put(str(s))
                    return len(s)
                def flush(self):
                    pass
            def _worker():
                import builtins
                stream = _UiStream()
                orig_out, orig_err, orig_in = sys.stdout, sys.stderr, builtins.input
                orig_argv = list(sys.argv)
                rc = 0
                try:
                    sys.stdout = stream
                    sys.stderr = stream
                    builtins.input = _ui_input
                    sys.argv = [script_path]
                    runpy.run_path(script_path, run_name='__main__')
                except SystemExit as se:
                    rc = se.code if isinstance(se.code, int) else 0
                except Exception:
                    import traceback
                    stream.write(traceback.format_exc())
                    rc = 1
                finally:
                    sys.stdout, sys.stderr, builtins.input, sys.argv = orig_out, orig_err, orig_in, orig_argv
                    state['rc'] = rc
                    state['done'] = True
                    ev.set()
                    out_q.put(None)
            threading.Thread(target=_worker, daemon=True).start()
            timer = getattr(self, '_runpy_timer', None)
            if timer is not None:
                try:
                    timer.stop()
                except Exception:
                    pass
            timer = QTimer(self)
            self._runpy_timer = timer
            def _poll():
                buf = []
                finished = False
                while not out_q.empty():
                    item = out_q.get_nowait()
                    if item is None:
                        finished = True
                        break
                    buf.append(item)
                if buf:
                    _append(''.join(buf))
                if state['waiting']:
                    prompt_lbl.setText('Waiting for input()...')
                if finished:
                    timer.stop()
                    inp.setEnabled(False)
                    send_btn.setEnabled(False)
                    prompt_lbl.setText(f'Exited ({state["rc"]})')
                    _append(f'\n[Process exited with code {state["rc"]}]\n')
            timer.timeout.connect(_poll)
            timer.start(25)
            inp.setFocus()
        except Exception as e:
            if hasattr(self, 'show_toast'):
                self.show_toast('RunPy', f'Runner failed: {e}')

    def _yuriui_collect_py_scripts(self):
        import glob, json
        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = []
        seen = set()
        meta_path = os.path.join(base_dir, 'yuriui_data', 'py_apps', 'apps.json')
        if os.path.isfile(meta_path):
            try:
                with open(meta_path, 'r', encoding='utf-8') as mf:
                    meta = json.load(mf)
                if isinstance(meta, list):
                    for it in meta:
                        if isinstance(it, dict) and it.get('path') and os.path.isfile(it['path']):
                            rp = os.path.abspath(it['path'])
                            if rp not in seen:
                                seen.add(rp)
                                candidates.append((str(it.get('name') or os.path.basename(rp)), rp))
            except Exception:
                pass
        for it in (getattr(self, 'installed_py_apps', None) or []):
            if isinstance(it, dict) and it.get('path') and os.path.isfile(it['path']):
                rp = os.path.abspath(it['path'])
                if rp not in seen:
                    seen.add(rp)
                    candidates.append((str(it.get('name') or os.path.basename(rp)), rp))
        for pattern in ('yuriui_data/py_apps/*.py', 'yuriui_data/YFS/**/*.py', 'apps/**/*.py'):
            for p in glob.glob(os.path.join(base_dir, pattern), recursive=True):
                rp = os.path.abspath(p)
                if rp not in seen:
                    seen.add(rp)
                    candidates.append((os.path.basename(rp), rp))
        return candidates

    def refresh_runpy_view(self):
        lst = getattr(self, 'runpy_list', None)
        if lst is None:
            return
        from PyQt6.QtWidgets import QListWidgetItem
        lst.clear()
        for label, rp in self._yuriui_collect_py_scripts():
            item = QListWidgetItem(f'{label}  --  {os.path.basename(rp)}')
            item.setData(Qt.ItemDataRole.UserRole, rp)
            lst.addItem(item)
        if lst.count() > 0:
            lst.setCurrentRow(0)

    def build_runpy_view(self):
        if getattr(self, 'runpy_view', None) is not None:
            self.refresh_runpy_view()
            return
        from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QPushButton, QLineEdit
        w = QWidget(self)
        w.setStyleSheet('QWidget { background: #0f172a; color: #e2e8f0; }')
        lay = QVBoxLayout(w)
        top_inset = max(52, int(getattr(self, 'status_bar_height', 0) or 0) + 14)
        bot_inset = max(48, int(getattr(self, 'gesture_bar_height', 0) or 0) + 16)
        lay.setContentsMargins(20, top_inset, 20, bot_inset)
        lay.setSpacing(12)
        hdr = QHBoxLayout()
        title = QLabel('RunPy')
        title.setStyleSheet('font-size: 22px; font-weight: 700; color: #38bdf8;')
        back_btn = QPushButton('Home')
        back_btn.setStyleSheet('QPushButton { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 8px; padding: 6px 12px; }')
        back_btn.clicked.connect(lambda: self.animate_to_view('home', back_btn))
        hdr.addWidget(title)
        hdr.addStretch(1)
        hdr.addWidget(back_btn)
        lay.addLayout(hdr)
        lay.addWidget(QLabel('Installed Python Scripts (Store / py_apps):'))
        lst = QListWidget(w)
        lst.setStyleSheet('QListWidget { background: #020617; color: #f8fafc; border: 1px solid #334155; border-radius: 10px; padding: 8px; }')
        lay.addWidget(lst, 1)
        self.runpy_list = lst
        name_inp = QLineEdit(w)
        name_inp.setPlaceholderText('App name (optional, defaults to script name)...')
        name_inp.setStyleSheet('QLineEdit { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 8px; padding: 7px 10px; }')
        lay.addWidget(name_inp)
        self._runpy_name_inp = name_inp
        picker_box = QWidget(w)
        picker_box.setStyleSheet('QWidget { background: #020617; border: 1px solid #38bdf8; border-radius: 10px; padding: 10px; }')
        picker_lay = QVBoxLayout(picker_box)
        picker_lbl = QLabel('Select .py from YFS (yuriui_data/YFS):')
        picker_lbl.setStyleSheet('color: #7dd3fc; font-weight: 600;')
        picker_lay.addWidget(picker_lbl)
        picker_lst = QListWidget(picker_box)
        picker_lst.setMaximumHeight(160)
        picker_lay.addWidget(picker_lst)
        picker_row = QHBoxLayout()
        pick_ok_btn = QPushButton('Install Selected')
        pick_cancel_btn = QPushButton('Cancel')
        for pb in (pick_ok_btn, pick_cancel_btn):
            pb.setStyleSheet('QPushButton { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 6px; padding: 6px 12px; }')
        picker_row.addWidget(pick_ok_btn)
        picker_row.addWidget(pick_cancel_btn)
        picker_row.addStretch(1)
        picker_lay.addLayout(picker_row)
        picker_box.hide()
        lay.addWidget(picker_box)
        def _finish_import_yfs(src_path):
            if not src_path or not os.path.isfile(src_path):
                return
            import json, shutil
            default_name = os.path.splitext(os.path.basename(src_path))[0] or 'PythonApp'
            raw_name = name_inp.text() if name_inp is not None else default_name
            clean_name = ' '.join(str(raw_name or '').strip().split()) or default_name
            safe_slug = ''.join(ch if ch.isalnum() or ch in ('_', '-') else '_' for ch in clean_name).strip('_') or 'py_app'
            base_dir = os.path.dirname(os.path.abspath(__file__))
            apps_dir = os.path.join(base_dir, 'yuriui_data', 'py_apps')
            os.makedirs(apps_dir, exist_ok=True)
            dst_path = os.path.join(apps_dir, f'{safe_slug}.py')
            shutil.copy2(src_path, dst_path)
            meta_path = os.path.join(apps_dir, 'apps.json')
            apps_list = list(getattr(self, 'installed_py_apps', None) or [])
            if os.path.isfile(meta_path):
                try:
                    with open(meta_path, 'r', encoding='utf-8') as mf:
                        loaded = json.load(mf)
                    if isinstance(loaded, list):
                        apps_list = loaded
                except Exception:
                    pass
            entry = {'name': clean_name, 'slug': safe_slug, 'path': dst_path, 'source': src_path}
            apps_list = [x for x in apps_list if not (isinstance(x, dict) and (x.get('slug') == safe_slug or x.get('name') == clean_name))]
            apps_list.append(entry)
            self.installed_py_apps = apps_list
            try:
                with open(meta_path, 'w', encoding='utf-8') as mf:
                    json.dump(apps_list, mf, ensure_ascii=False, indent=2)
            except Exception:
                pass
            picker_box.hide()
            self.refresh_runpy_view()
            if hasattr(self, 'show_toast'):
                self.show_toast('RunPy', f'Installed: {clean_name}')
        def _do_import():
            import glob
            from PyQt6.QtWidgets import QListWidgetItem
            if picker_box.isVisible():
                picker_box.hide()
                return
            base_dir = os.path.dirname(os.path.abspath(__file__))
            yfs_root = os.path.join(base_dir, 'yuriui_data', 'YFS')
            picker_lst.clear()
            found = sorted(glob.glob(os.path.join(yfs_root, '**', '*.py'), recursive=True)) if os.path.isdir(yfs_root) else []
            for p in found:
                rel = os.path.relpath(p, yfs_root)
                it = QListWidgetItem(rel)
                it.setData(Qt.ItemDataRole.UserRole, p)
                picker_lst.addItem(it)
            if picker_lst.count() > 0:
                picker_lst.setCurrentRow(0)
            picker_box.show()
        def _pick_confirm():
            cur = picker_lst.currentItem()
            if cur:
                _finish_import_yfs(cur.data(Qt.ItemDataRole.UserRole))
        pick_ok_btn.clicked.connect(_pick_confirm)
        picker_lst.itemDoubleClicked.connect(lambda _i: _pick_confirm())
        pick_cancel_btn.clicked.connect(picker_box.hide)
        btns = QHBoxLayout()
        run_btn = QPushButton('Run (stdin)')
        imp_btn = QPushButton('+.py')
        ref_btn = QPushButton('Refresh')
        del_btn = QPushButton('Delete')
        for b in (run_btn, imp_btn, ref_btn):
            b.setStyleSheet('QPushButton { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 8px; padding: 8px 14px; }')
        del_btn.setStyleSheet('QPushButton { background: #450a0a; color: #fecaca; border: 1px solid #dc2626; border-radius: 8px; padding: 8px 14px; }')
        def _do_run():
            cur = lst.currentItem()
            if not cur:
                return
            sp = cur.data(Qt.ItemDataRole.UserRole)
            if hasattr(self, '_yuriui_open_py_stdin_runner'):
                self._yuriui_open_py_stdin_runner(sp)
        def _do_delete():
            cur = lst.currentItem()
            if not cur:
                return
            sp = os.path.abspath(str(cur.data(Qt.ItemDataRole.UserRole) or ''))
            if not sp:
                return
            base_dir = os.path.dirname(os.path.abspath(__file__))
            apps_dir = os.path.join(base_dir, 'yuriui_data', 'py_apps')
            meta_path = os.path.join(apps_dir, 'apps.json')
            import json
            apps_list = list(getattr(self, 'installed_py_apps', None) or [])
            if os.path.isfile(meta_path):
                try:
                    with open(meta_path, 'r', encoding='utf-8') as mf:
                        loaded = json.load(mf)
                    if isinstance(loaded, list):
                        apps_list = loaded
                except Exception:
                    pass
            apps_list = [x for x in apps_list if not (isinstance(x, dict) and os.path.abspath(str(x.get('path') or '')) == sp)]
            self.installed_py_apps = apps_list
            try:
                os.makedirs(apps_dir, exist_ok=True)
                with open(meta_path, 'w', encoding='utf-8') as mf:
                    json.dump(apps_list, mf, ensure_ascii=False, indent=2)
            except Exception:
                pass
            if os.path.abspath(apps_dir) in os.path.dirname(sp) and os.path.isfile(sp):
                try:
                    os.remove(sp)
                except Exception:
                    pass
            self.refresh_runpy_view()
            if hasattr(self, 'show_toast'):
                self.show_toast('RunPy', f'Deleted: {os.path.basename(sp)}')
        run_btn.clicked.connect(_do_run)
        lst.itemDoubleClicked.connect(lambda _i: _do_run())
        imp_btn.clicked.connect(_do_import)
        ref_btn.clicked.connect(self.refresh_runpy_view)
        del_btn.clicked.connect(_do_delete)
        btns.addWidget(run_btn)
        btns.addWidget(imp_btn)
        btns.addWidget(ref_btn)
        btns.addWidget(del_btn)
        btns.addStretch(1)
        lay.addLayout(btns)
        self.runpy_view = w
        stack = getattr(self, 'stack', None) or getattr(self, 'view_stack', None)
        if stack is not None and hasattr(stack, 'addWidget'):
            stack.addWidget(w)
        self.refresh_runpy_view()

    def _yuriui_hook_about_python_egg(self):
        try:
            from PyQt6.QtWidgets import QLabel, QFrame
            root = getattr(self, 'settings_view', None)
            if root is None:
                return
            for lbl in root.findChildren(QLabel):
                txt = (lbl.text() or '').strip()
                if 'Python Version' in txt:
                    self._yuriui_bind_python_egg_taps(lbl)
                    parent = lbl.parentWidget()
                    if isinstance(parent, QFrame):
                        self._yuriui_bind_python_egg_taps(parent)
        except Exception:
            pass

    def _yuriui_bind_python_egg_taps(self, widget):
        try:
            from PyQt6.QtCore import QEvent
            if widget is None:
                return
            widget.setCursor(Qt.CursorShape.PointingHandCursor)
            def _ev(obj, ev):
                if ev.type() == QEvent.Type.MouseButtonRelease:
                    self._yuriui_trigger_easter_egg()
                return False
            if not getattr(widget, '_yuriui_egg_hooked', False):
                widget._yuriui_egg_hooked = True
                widget.installEventFilter(widget)
                widget.eventFilter = _ev
        except Exception:
            pass

    def _yuriui_trigger_easter_egg(self):
        try:
            self._yuriui_py_egg_taps = int(getattr(self, '_yuriui_py_egg_taps', 0) or 0) + 1
            if self._yuriui_py_egg_taps < 3:
                return
            self._yuriui_py_egg_taps = 0
            self._yuriui_open_bad_apple_egg()
        except Exception:
            pass

    def _yuriui_open_bad_apple_egg(self):
        try:
            import os
            from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
            from PyQt6.QtCore import Qt, QUrl
            base_dir = os.path.dirname(os.path.abspath(__file__))
            vid_path = os.path.join(base_dir, 'data', '5d1s5v.mp4')
            top_pad = max(52, int(getattr(self, 'status_bar_height', 0) or 0) + 12)
            bot_pad = max(48, int(getattr(self, 'gesture_bar_height', 0) or 0) + 14)
            card = getattr(self, '_bad_apple_card', None)
            if card is None:
                card = QFrame(self)
                card.setObjectName('BadAppleEggCard')
                card.setStyleSheet(
                    'QFrame#BadAppleEggCard { background: #050505; border: 2px solid #e2e8f0; border-radius: 16px; }'
                )
                lay = QVBoxLayout(card)
                lay.setContentsMargins(12, 10, 12, 10)
                lay.setSpacing(8)
                hdr = QHBoxLayout()
                title = QLabel('Bad Apple // 5d1s5v.mp4')
                title.setStyleSheet('color: #f8fafc; font-weight: 700; font-size: 14px;')
                close_btn = QPushButton('Close')
                close_btn.setStyleSheet('QPushButton { background: #1e293b; color: #f8fafc; border: 1px solid #64748b; border-radius: 8px; padding: 5px 12px; }')
                hdr.addWidget(title)
                hdr.addStretch(1)
                hdr.addWidget(close_btn)
                lay.addLayout(hdr)
                player_ok = False
                try:
                    from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
                    from PyQt6.QtMultimediaWidgets import QVideoWidget
                    vw = QVideoWidget(card)
                    vw.setStyleSheet('background: #000000; border-radius: 10px;')
                    lay.addWidget(vw, 1)
                    audio = QAudioOutput(card)
                    player = QMediaPlayer(card)
                    player.setAudioOutput(audio)
                    player.setVideoOutput(vw)
                    self._bad_apple_player = player
                    self._bad_apple_audio = audio
                    player_ok = True
                except Exception:
                    player_ok = False
                status_lbl = QLabel('')
                status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                status_lbl.setStyleSheet('color: #cbd5e1; font-family: monospace; font-size: 12px;')
                lay.addWidget(status_lbl)
                def _close_egg():
                    p = getattr(self, '_bad_apple_player', None)
                    if p is not None:
                        try:
                            p.stop()
                        except Exception:
                            pass
                    card.hide()
                close_btn.clicked.connect(_close_egg)
                self._bad_apple_card = card
                self._bad_apple_status = status_lbl
                self._bad_apple_player_ok = player_ok
            w = max(360, self.width() - 48)
            h = max(240, self.height() - top_pad - bot_pad)
            card.setGeometry(24, top_pad, w, h)
            card.show()
            card.raise_()
            if not os.path.isfile(vid_path):
                self._bad_apple_status.setText(f'Put Bad Apple video at: {vid_path}')
                return
            if getattr(self, '_bad_apple_player_ok', False):
                self._bad_apple_status.setText('Playing data/5d1s5v.mp4')
                p = self._bad_apple_player
                p.setSource(QUrl.fromLocalFile(vid_path))
                p.play()
            else:
                self._bad_apple_status.setText(f'QtMultimedia unavailable; file ready: {vid_path}')
        except Exception as e:
            if hasattr(self, 'show_toast'):
                self.show_toast('Bad Apple', f'Egg error: {e}')

    def _yuriui_open_runpy_launcher(self):
        try:
            import glob, json
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton
            base_dir = os.path.dirname(os.path.abspath(__file__))
            candidates = []
            seen = set()
            meta_path = os.path.join(base_dir, 'yuriui_data', 'py_apps', 'apps.json')
            if os.path.isfile(meta_path):
                try:
                    with open(meta_path, 'r', encoding='utf-8') as mf:
                        meta = json.load(mf)
                    if isinstance(meta, list):
                        for it in meta:
                            if isinstance(it, dict) and it.get('path') and os.path.isfile(it['path']):
                                rp = os.path.abspath(it['path'])
                                if rp not in seen:
                                    seen.add(rp)
                                    candidates.append((str(it.get('name') or os.path.basename(rp)), rp))
                except Exception:
                    pass
            for it in (getattr(self, 'installed_py_apps', None) or []):
                if isinstance(it, dict) and it.get('path') and os.path.isfile(it['path']):
                    rp = os.path.abspath(it['path'])
                    if rp not in seen:
                        seen.add(rp)
                        candidates.append((str(it.get('name') or os.path.basename(rp)), rp))
            for pattern in ('yuriui_data/py_apps/*.py', 'yuriui_data/YFS/**/*.py', 'apps/**/*.py'):
                for p in glob.glob(os.path.join(base_dir, pattern), recursive=True):
                    rp = os.path.abspath(p)
                    if rp not in seen:
                        seen.add(rp)
                        candidates.append((os.path.basename(rp), rp))
            dlg = QDialog(self)
            dlg.setWindowTitle('RunPy')
            dlg.resize(460, 360)
            dlg.setStyleSheet('QDialog { background: #0f172a; color: #e2e8f0; }')
            lay = QVBoxLayout(dlg)
            lay.addWidget(QLabel('Installed Python Scripts (Store / py_apps):'))
            lst = QListWidget(dlg)
            lst.setStyleSheet('QListWidget { background: #020617; color: #f8fafc; border: 1px solid #334155; border-radius: 8px; padding: 6px; }')
            for label, rp in candidates:
                item = QListWidgetItem(f'{label}  --  {os.path.basename(rp)}')
                item.setData(Qt.ItemDataRole.UserRole, rp)
                lst.addItem(item)
            if lst.count() > 0:
                lst.setCurrentRow(0)
            lay.addWidget(lst)
            btns = QHBoxLayout()
            run_btn = QPushButton('Run (stdin)')
            imp_btn = QPushButton('+.py')
            cls_btn = QPushButton('Close')
            for b in (run_btn, imp_btn, cls_btn):
                b.setStyleSheet('QPushButton { background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 8px; padding: 8px 14px; }')
            def _do_run():
                cur = lst.currentItem()
                if not cur:
                    return
                script_path = cur.data(Qt.ItemDataRole.UserRole)
                dlg.accept()
                if hasattr(self, '_yuriui_open_py_stdin_runner'):
                    self._yuriui_open_py_stdin_runner(script_path)
            def _do_import():
                dlg.close()
                if hasattr(self, '_yurios_import_py_to_store'):
                    self._yurios_import_py_to_store()
            run_btn.clicked.connect(_do_run)
            lst.itemDoubleClicked.connect(lambda _i: _do_run())
            imp_btn.clicked.connect(_do_import)
            cls_btn.clicked.connect(dlg.reject)
            btns.addWidget(run_btn)
            btns.addWidget(imp_btn)
            btns.addStretch(1)
            btns.addWidget(cls_btn)
            lay.addLayout(btns)
            dlg.exec()
        except Exception as e:
            if hasattr(self, 'show_toast'):
                self.show_toast(f'RunPy error: {e}')

    def _yuriui_remaster_app_anim(self, view_widget, origin_rect=None, opening: bool = True):
        """Remastered open/close animation inspired by 1000127338.mp4: smooth geometry + opacity without effect churn."""
        try:
            if view_widget is None:
                return
            spec = _yuriui_origin_anim_spec(open_mode=opening)
            dur = int(spec.get("duration_ms", 340 if opening else 300))
            eff = view_widget.graphicsEffect()
            if not isinstance(eff, QGraphicsOpacityEffect):
                eff = QGraphicsOpacityEffect(view_widget)
                view_widget.setGraphicsEffect(eff)
            end_rect = QRect(0, 0, max(1, int(getattr(self, "W", self.width() or 1))), max(1, int(getattr(self, "H", self.height() or 1))))
            start_rect = origin_rect if isinstance(origin_rect, QRect) and origin_rect.isValid() else QRect(
                end_rect.width() // 2 - 48,
                end_rect.height() // 2 - 48,
                96,
                96,
            )
            if opening:
                view_widget.setGeometry(start_rect)
                eff.setOpacity(0.35)
                view_widget.show()
                view_widget.raise_()
                a_geo = QPropertyAnimation(view_widget, b"geometry", self)
                a_geo.setDuration(dur)
                a_geo.setStartValue(start_rect)
                a_geo.setEndValue(end_rect)
                a_geo.setEasingCurve(QEasingCurve.Type.OutCubic)
                a_op = QPropertyAnimation(eff, b"opacity", self)
                a_op.setDuration(max(120, int(dur * spec.get("icon_fade_end", 0.42) * 2.1)))
                a_op.setStartValue(0.35)
                a_op.setEndValue(1.0)
                a_op.setEasingCurve(QEasingCurve.Type.OutCubic)
                grp = QParallelAnimationGroup(self)
                grp.addAnimation(a_geo)
                grp.addAnimation(a_op)
                self.active_anims.append(grp)
                grp.finished.connect(lambda g=grp: (self.active_anims.remove(g) if g in self.active_anims else None, eff.setOpacity(1.0)))
                grp.start()
            else:
                a_geo = QPropertyAnimation(view_widget, b"geometry", self)
                a_geo.setDuration(dur)
                a_geo.setStartValue(view_widget.geometry())
                a_geo.setEndValue(start_rect)
                a_geo.setEasingCurve(QEasingCurve.Type.OutCubic)
                a_op = QPropertyAnimation(eff, b"opacity", self)
                a_op.setDuration(dur)
                a_op.setStartValue(1.0)
                a_op.setEndValue(0.0)
                a_op.setEasingCurve(QEasingCurve.Type.OutCubic)
                grp = QParallelAnimationGroup(self)
                grp.addAnimation(a_geo)
                grp.addAnimation(a_op)
                self.active_anims.append(grp)
                def _on_done(g=grp, w=view_widget):
                    if g in self.active_anims:
                        self.active_anims.remove(g)
                    w.hide()
                grp.finished.connect(_on_done)
                grp.start()
        except Exception:
            try:
                if opening:
                    view_widget.show()
                    view_widget.raise_()
                else:
                    view_widget.hide()
            except Exception:
                pass

    def animate_to_view(self, view_name: str, source_widget: QWidget | None = None, app_id: str = "", from_cc: bool = False, close_widget: QWidget | None = None):
        self._ensure_view_built(view_name)
        if not from_cc:
            if self.cc_open:
                self.close_cc()
            if self.nc_open:
                self.close_nc()
        target = self._widget_for_key(view_name)
        if target is None:
            return
        prev_vn = self.current_view
        if prev_vn and prev_vn not in ("home", view_name):
            self._cancel_opening_to_origin(prev_vn)
        card = self._get_snap_card(view_name)
        catching = bool(
            (self.current_view == view_name or view_name in self.view_anims)
            and (target.isVisible() or card.isVisible())
        )

        self._stop_view_anim(view_name)
        token = self.view_tokens.get(view_name, 0)

        views = {
            "home": self.home_view,
            "wallet": self.wallet_view,
            "store": self.store_view,
            "runpy": getattr(self, "runpy_view", None),
            "settings": self.settings_view,
        }
        views.update(self.app_views)
        target.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)

        for k, v in list(views.items()):
            if k not in (view_name, "home") and k not in self.view_anims:
                if v is not None:
                    v.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
                if v is not None:
                    v.hide()

        if view_name == "settings" and not catching:
            self._yuriui_hook_about_python_egg()
            for i in range(self.settings_stack.count()):
                wi = self.settings_stack.widget(i)
                wi.setGraphicsEffect(None)
                wi.move(0, 0)
                wi.setVisible(i == 0)
            self.settings_stack.setCurrentIndex(0)
            if hasattr(self, "settings_aurora_bg"):
                self.settings_aurora_bg.hide()
            QTimer.singleShot(10, self.refresh_settings_apps)
        if not catching and view_name == "store":
            if self.last_store_items:
                QTimer.singleShot(10, self._render_store_list)
            else:
                QTimer.singleShot(10, self.fetch_github_store)

        if catching:
            start_geo = card.geometry() if card.isVisible() else target.geometry()
            ow = self.hidden_origin_widgets.get(view_name)
            if ow is not None:
                try:
                    eff = ow.graphicsEffect()
                    if isinstance(eff, QGraphicsOpacityEffect):
                        eff.setOpacity(0.0)
                    else:
                        op_eff = QGraphicsOpacityEffect(ow)
                        op_eff.setOpacity(0.0)
                        ow.setGraphicsEffect(op_eff)
                except RuntimeError:
                    pass
        else:
            start_geo = self._source_rect_for_widget(source_widget)
            close_rect = self._source_rect_for_widget(close_widget) if close_widget is not None else start_geo
            self.last_origin_rect = close_rect
            self.view_origins[view_name] = close_rect
            origin_w = close_widget if close_widget is not None else source_widget
            self._set_icon_from_widget(view_name, origin_w)
            if origin_w is not None and origin_w in (self.dock_set_btn, self.dock_wal_btn, self.dock_store_btn) or (origin_w is not None and origin_w.parent() is not None and not from_cc):
                try:
                    op_eff = QGraphicsOpacityEffect(origin_w)
                    op_eff.setOpacity(0.0)
                    origin_w.setGraphicsEffect(op_eff)
                    self.hidden_origin_widgets[view_name] = origin_w
                except RuntimeError:
                    pass

        if self.closing_view == view_name:
            self.closing_view = ""
            self.closing_app_id = ""
        self.current_view = view_name
        if view_name == "app":
            self.current_app_id = app_id
        end_geo = self._view_end_geo()

        if getattr(self, "pc_mode", False) and not getattr(self, "xmb_mode", False) and hasattr(self, "pc_win_bar"):
            title_map = {"settings": self.tr("set_title"), "store": "YuriStore", "wallet": self.tr("wallet_title")}
            v_title = title_map.get(view_name, "")
            if not v_title and view_name.startswith("app:"):
                aid_key = view_name[4:]
                for a in self.state.get("apps", []):
                    if str(a.get("id", "")) == aid_key:
                        v_title = self.display_app_name(a)
                        break
            self.pc_win_title.setText(v_title or "YuriUI")
            self.pc_win_bar.show()
            self.pc_win_bar.raise_()
            if hasattr(self, "win_taskbar"):
                self.win_taskbar.show()
                self.win_taskbar.raise_()
        if getattr(self, "pc_mode", False) and not getattr(self, "xmb_mode", False):
            if hasattr(self, "win_start_menu"):
                self.win_start_menu.hide()
            for ov_name in ("settings", "store", "wallet"):
                if ov_name != view_name:
                    ov_w = getattr(self, f"{ov_name}_view", None)
                    if ov_w is not None:
                        ov_w.hide()
            for av_k, av_w in getattr(self, "app_views", {}).items():
                if av_k != view_name:
                    av_w.hide()
            self.home_view.show()
            self.status_bar.hide()
            self.gesture_pill.hide()
            if view_name not in self.pc_open_views:
                self.pc_open_views.append(view_name)
            wg = self._pc_active_win_rect()
            self.pc_win_bar.setGeometry(wg.x(), wg.y(), wg.width(), 34)
            target.setGeometry(end_geo)
            target.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
            self._resume_bg_timers(target)
            self._touch_app_lru(view_name)
            target.show()
            target.raise_()
            v_title, _ = self._pc_view_meta(view_name)
            self.pc_win_title.setText(v_title)
            self.pc_win_bar.show()
            self.pc_win_bar.raise_()
            if hasattr(self, "win_taskbar"):
                self._refresh_win_taskbar_apps()
                self.win_taskbar.show()
                self.win_taskbar.raise_()
            if target.layout():
                target.layout().setSizeConstraint(target.layout().SizeConstraint.SetDefaultConstraint)
                target.layout().activate()
            wv = getattr(target, "_yuri_webview", None)
            if wv is not None and wv.isVisible():
                wv.setGeometry(0, 0, target.width(), target.height())
                wv.update()
            return
        if getattr(self, "pc_mode", False) and not getattr(self, "xmb_mode", False):
            self._pc_minimize_active()
            return
        if getattr(self, "xmb_mode", False):
            if hasattr(self, "xmb_view"):
                self.xmb_view.set_paused(True)
                self.xmb_view.hide()
            self.home_view.hide()
            self.status_bar.hide()
            self.gesture_pill.hide()
            target.setGeometry(end_geo)
            target.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
            self._resume_bg_timers(target)
            self._touch_app_lru(view_name)
            target.show()
            target.raise_()
            if hasattr(self, "pad_cursor") and self.gamepad.is_connected():
                self.pad_cursor.show()
                self.pad_cursor.raise_()
            if target.layout():
                target.layout().setSizeConstraint(target.layout().SizeConstraint.SetDefaultConstraint)
                target.layout().activate()
            wv = getattr(target, "_yuri_webview", None)
            if wv is not None and wv.isVisible():
                wv.setGeometry(0, 0, target.width(), target.height())
                wv.update()
            return

        # Reuse cached preview on resume when available; grab offscreen only if missing
        cached_pm = self.app_previews.get(view_name) if view_name.startswith("app:") else None
        if cached_pm is not None and not cached_pm.isNull():
            card.app_pm = cached_pm
        elif card.app_pm.isNull() or not catching:
            target.setGeometry(end_geo)
            target.ensurePolished()
            if target.layout():
                target.layout().activate()
            try:
                card.app_pm = target.grab()
                if view_name.startswith("app:") and not card.app_pm.isNull():
                    self.app_previews[view_name] = card.app_pm
            except Exception:
                card.app_pm = QPixmap()
        pm_ic = self.view_icons.get(view_name)
        card.icon_pm = pm_ic if (pm_ic is not None and not pm_ic.isNull()) else QPixmap()

        target.hide()
        card.is_closing = False
        card.anim_start_ms = time.monotonic() * 1000.0
        card.setGeometry(start_geo)
        self._sync_snap_card(view_name, start_geo)
        card.show()
        card.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()
        self.toast_banner.raise_()

        dist_ratio = min(1.0, max(0.32, abs(end_geo.height() - start_geo.height()) / max(1, end_geo.height())))
        base_open_ms = int(max(0.18, float(HYPEROS_ANIM_CONFIG.get("time_allTmp", 0.47))) * 1000)
        open_dur = self._anim_dur(max(220, int((base_open_ms * 0.88 if catching else base_open_ms) * dist_ratio)))
        card.anim_dur_ms = float(open_dur)
        self._set_nav_bar_height(view_name != "home")

        if view_name != "home" and self.home_view.isVisible():
            self._animate_home_depth(True, open_dur)

        anim = QPropertyAnimation(card, b"geometry", self)
        anim.setDuration(open_dur)
        anim.setEasingCurve(_make_bezier_curve(*HYPEROS_ANIM_CONFIG["cubic_allParam"]))
        anim.setStartValue(start_geo)
        anim.setEndValue(end_geo)

        def on_open_done():
            if self.view_tokens.get(view_name, 0) != token:
                return
            if from_cc and self.cc_open:
                self.cc_open = False
                self.cc_overlay.hide()
            card.hide()
            card.app_pm = QPixmap()
            card.icon_pm = QPixmap()
            self._hide_icon_overlay(view_name)
            target.setGeometry(end_geo)
            target.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
            self._resume_bg_timers(target)
            self._touch_app_lru(view_name)
            if getattr(self, "xmb_mode", False) and hasattr(self, "xmb_view"):
                self.xmb_view.set_paused(True)
                self.xmb_view.hide()
            target.show()
            target.raise_()
            if getattr(self, "xmb_mode", False):
                self.status_bar.hide()
                self.gesture_pill.hide()
                if hasattr(self, "pad_cursor") and self.gamepad.is_connected():
                    self.pad_cursor.show()
                    self.pad_cursor.raise_()
            else:
                if getattr(self, "pc_mode", False):
                    if hasattr(self, "pc_win_bar"):
                        self.pc_win_bar.show()
                        self.pc_win_bar.raise_()
                    if hasattr(self, "win_taskbar"):
                        self.win_taskbar.show()
                        self.win_taskbar.raise_()
                elif getattr(self, "tablet_mode", False):
                    self.status_bar.raise_()
                    if hasattr(self, "android_nav_bar"):
                        self.android_nav_bar.show()
                        self.android_nav_bar.raise_()
                else:
                    self.status_bar.raise_()
                    self.gesture_pill.raise_()
            if target.layout():
                target.layout().setSizeConstraint(target.layout().SizeConstraint.SetDefaultConstraint)
                target.layout().activate()
            wv = getattr(target, "_yuri_webview", None)
            if wv is not None and wv.isVisible():
                wv.setGeometry(0, 0, target.width(), target.height())
                wv.update()
            if self.view_anims.get(view_name) is anim:
                self.view_anims.pop(view_name, None)

        anim.valueChanged.connect(lambda val, vn=view_name: self._sync_snap_card(vn, val))
        anim.finished.connect(on_open_done)
        self.view_anims[view_name] = anim
        anim.start()
        QTimer.singleShot(open_dur + 220, on_open_done)
        try:
            QTimer.singleShot(0, self._yuriui_pin_gesture_bar)
            QTimer.singleShot(260, self._yuriui_pin_gesture_bar)
        except Exception:
            pass

    def on_pill_start(self):
        if self.cc_open or self.nc_open or self.current_view == "home":
            self.drag_base_geo = None
            self._drag_widget = None
            return
        vn = self.current_view
        self._stop_view_anim(vn)
        if self.home_anim is not None:
            try:
                self.home_anim.stop()
            except Exception:
                pass
            self.home_anim = None
        cur = self._active_target_widget()
        card = self._get_snap_card(vn)
        if card.isVisible():
            self._drag_widget = card
            self.drag_base_geo = card.geometry()
            if cur is not None:
                cur.hide()
        else:
            self._drag_widget = cur
            self.drag_base_geo = cur.geometry() if cur else None

    def on_pill_move(self, dx: float, dy: float):
        if self.cc_open or self.nc_open or self.current_view == "home":
            return
        w = getattr(self, "_drag_widget", None) or self._active_target_widget()
        if not w:
            return
        base = self.drag_base_geo or w.geometry()
        w.setMinimumSize(0, 0)
        if w.layout():
            w.layout().setSizeConstraint(w.layout().SizeConstraint.SetNoConstraint)
        max_drag = max(60.0, float(HYPEROS_ANIM_CONFIG.get("maxDragNavValue", 150)))
        sens = max(0.04, min(0.6, float(HYPEROS_ANIM_CONFIG.get("sensitivityNavBarValue", 0.15))))
        y_clamped = max(0.0, min(max_drag, float(dy)))
        # OriginOS_web updateTransform: scale = 1 - y / 250 (smoothly clamped)
        scale = max(0.46, min(1.0, 1.0 - y_clamped / 250.0))
        nw = max(64, int(round(base.width() * scale)))
        nh = max(84, int(round(base.height() * scale)))
        cx = int(round(base.center().x() + float(dx) * sens * 2.0))
        cy = int(round(base.center().y() - y_clamped * (0.45 + sens)))
        nx = max(-40, min(self.W - nw + 40, cx - nw // 2))
        ny = max(42, min(self.H - 90, cy - nh // 2))
        geo = QRect(nx, ny, nw, nh)
        w.setGeometry(geo)
        if isinstance(w, _AnimSnapCard):
            self._sync_snap_card(self.current_view, geo)

    def on_pill_end(self, dx: float, dy: float, vel_y: float = 0.0, hold_ms: float = 0.0):
        drag_w = getattr(self, "_drag_widget", None)
        self.drag_base_geo = None
        self._drag_widget = None
        if self.recents_open:
            self.close_recents()
            return
        if self.cc_open:
            self.close_cc()
            return
        if self.nc_open:
            self.close_nc()
            return
        if self.current_view == "home":
            if dy > 40:
                self.open_recents()
            return
        if dy > 55 and hold_ms >= 320 and vel_y < 180:
            self.gesture_go_home(overshoot=0.14)
            self.open_recents()
        elif dy > 40 or vel_y > 420 or (abs(dx) < 8 and abs(dy) <= 8):
            force = max(0.0, dy) + vel_y * 0.25
            bounce = min(0.45, 0.12 + (force / 10.0) * 0.004)
            self.gesture_go_home(overshoot=bounce, vel_y=vel_y)
        else:
            vn = self.current_view
            cur = self._active_target_widget()
            if not cur:
                return
            card = self._get_snap_card(vn)
            w = drag_w if (drag_w is not None and drag_w.isVisible()) else (card if card.isVisible() else cur)
            self._stop_view_anim(vn)
            token = self.view_tokens.get(vn, 0)
            end_geo = self._view_end_geo()
            anim = QPropertyAnimation(w, b"geometry", self)
            anim.setDuration(self._anim_dur(280))
            anim.setStartValue(w.geometry())
            anim.setEndValue(end_geo)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            if isinstance(w, _AnimSnapCard):
                anim.valueChanged.connect(lambda val, v=vn: self._sync_snap_card(v, val))

            def on_spring_done():
                if self.view_tokens.get(vn, 0) != token:
                    return
                if isinstance(w, _AnimSnapCard):
                    w.hide()
                    w.app_pm = QPixmap()
                    w.icon_pm = QPixmap()
                    self._hide_icon_overlay(vn)
                cur.setGeometry(end_geo)
                cur.show()
                cur.raise_()
                if getattr(self, "pc_mode", False):
                    if hasattr(self, "pc_win_bar"):
                        self.pc_win_bar.show()
                        self.pc_win_bar.raise_()
                    if hasattr(self, "win_taskbar"):
                        self.win_taskbar.show()
                        self.win_taskbar.raise_()
                elif getattr(self, "tablet_mode", False):
                    self.status_bar.raise_()
                    if hasattr(self, "android_nav_bar"):
                        self.android_nav_bar.show()
                        self.android_nav_bar.raise_()
                else:
                    self.status_bar.raise_()
                    self.gesture_pill.raise_()
                if cur.layout():
                    cur.layout().setSizeConstraint(cur.layout().SizeConstraint.SetDefaultConstraint)
                    cur.layout().activate()
                if self.view_anims.get(vn) is anim:
                    self.view_anims.pop(vn, None)

            anim.finished.connect(on_spring_done)
            self.view_anims[vn] = anim
            anim.start()

    def gesture_go_home(self, overshoot: float = 0.18, vel_y: float = 0.0):
        if getattr(self, "_yfs_picker_overlay", None) is not None:
            _yuriui_close_yfs_config_picker(self)
            return
        if getattr(self, "_anim_customizer_overlay", None) is not None:
            _yuriui_close_anim_customizer(self)
            return
        if self.cc_open:
            self.close_cc()
        if self.nc_open:
            self.close_nc()
            return
        if hasattr(self, 'osk'):
            self.osk.hide()
        if hasattr(self, "pc_win_bar"):
            self.pc_win_bar.hide()
        if self.current_view == "home":
            return
        vn = self.current_view
        cur = self._active_target_widget()
        if not cur:
            return
        if getattr(self, "xmb_mode", False):
            self._stop_view_anim(vn)
            cur.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
            self._pause_bg_timers(cur)
            cur.hide()
            self.closing_view = ""
            self.closing_app_id = ""
            self.current_view = "home"
            self.current_app_id = ""
            self.home_view.hide()
            self.status_bar.hide()
            self.gesture_pill.hide()
            if hasattr(self, "pad_cursor"):
                self.pad_cursor.hide()
            if hasattr(self, "xmb_view"):
                self.xmb_view.refresh_catalog()
                self.xmb_view.set_paused(False)
                self.xmb_view.show()
                self.xmb_view.raise_()
                self.xmb_view.setFocus()
            return
        card = self._get_snap_card(vn)
        was_card = card.isVisible()
        self._stop_view_anim(vn)
        token = self.view_tokens.get(vn, 0)

        self.closing_view = vn
        self.closing_app_id = self.current_app_id
        self.current_view = "home"
        self.current_app_id = ""

        cur_geo = card.geometry() if was_card else cur.geometry()
        if not was_card and cur.width() > 60 and cur.height() > 60:
            try:
                snap = cur.grab()
                card.app_pm = snap
                if vn.startswith("app:") and cur.width() > 120 and cur.height() > 120:
                    self.app_previews[vn] = snap
            except Exception:
                pass
        pm_ic = self.view_icons.get(vn)
        card.icon_pm = pm_ic if (pm_ic is not None and not pm_ic.isNull()) else QPixmap()

        cur.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self._pause_bg_timers(cur)
        cur.hide()

        origin = self.view_origins.get(vn, self.last_origin_rect)
        dist_ratio = min(1.0, max(0.28, (cur_geo.height() - origin.height()) / max(1, self.H - origin.height())))
        tf_dur = self._anim_dur(max(200, int(float(HYPEROS_ANIM_CONFIG.get("valTimeTransform", 0.75)) * 1000.0 * dist_ratio)))
        sc_dur = self._anim_dur(max(200, int(float(HYPEROS_ANIM_CONFIG.get("timeScale", 0.7)) * 1000.0 * dist_ratio)))
        close_dur = max(tf_dur, sc_dur)
        close_tf_curve, close_sc_curve = _originos_close_curves(HYPEROS_ANIM_CONFIG)

        anim = None

        def finish_close():
            if self.view_tokens.get(vn, 0) != token:
                return
            card.hide()
            card.app_pm = QPixmap()
            card.icon_pm = QPixmap()
            self._hide_icon_overlay(vn)
            ow = self.hidden_origin_widgets.pop(vn, None)
            if ow is not None:
                try:
                    ow.setGraphicsEffect(None)
                except RuntimeError:
                    pass
            if self.closing_view == vn:
                self.closing_view = ""
                self.closing_app_id = ""
            if self.current_view == "home":
                if getattr(self, "xmb_mode", False) and hasattr(self, "xmb_view"):
                    self.home_view.hide()
                    self.status_bar.hide()
                    self.gesture_pill.hide()
                    if hasattr(self, "pad_cursor"):
                        self.pad_cursor.hide()
                    self.xmb_view.refresh_catalog()
                    self.xmb_view.set_paused(False)
                    self.xmb_view.show()
                    self.xmb_view.setFocus()
                else:
                    self.home_view.setGeometry(0, 40, self.W, self.H - 68)
                    self.home_view.setGraphicsEffect(None)
                    self.home_view.show()
            if anim is not None and self.view_anims.get(vn) is anim:
                self.view_anims.pop(vn, None)

        near_origin = (
            abs(cur_geo.width() - origin.width()) <= 6
            and abs(cur_geo.height() - origin.height()) <= 6
            and abs(cur_geo.x() - origin.x()) <= 6
            and abs(cur_geo.y() - origin.y()) <= 6
        )
        if near_origin:
            finish_close()
            return

        self.home_view.show()
        self._set_nav_bar_height(False)
        self._animate_home_depth(False, close_dur)

        card.is_closing = True
        card.anim_start_ms = time.monotonic() * 1000.0
        card.anim_dur_ms = float(close_dur)
        card.setGeometry(cur_geo)
        self._sync_snap_card(vn, cur_geo)
        card.show()
        card.raise_()
        self.status_bar.raise_()
        self.gesture_pill.raise_()

        anim = QVariantAnimation(self)
        anim.setDuration(close_dur)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        sx, sy, sw, sh = cur_geo.x(), cur_geo.y(), cur_geo.width(), cur_geo.height()
        scx, scy = sx + sw / 2.0, sy + sh / 2.0
        ex, ey, ew, eh = origin.x(), origin.y(), origin.width(), origin.height()
        ecx, ecy = ex + ew / 2.0, ey + eh / 2.0

        def on_close_step(val):
            elapsed_ms = max(0.0, float(val) * close_dur)
            t_tf = max(0.0, min(1.0, elapsed_ms / max(1.0, float(tf_dur))))
            t_sc = max(0.0, min(1.0, elapsed_ms / max(1.0, float(sc_dur))))
            pt = close_tf_curve.valueForProgress(t_tf)
            ps = close_sc_curve.valueForProgress(t_sc)
            nw = max(12, int(round(sw + (ew - sw) * ps)))
            nh = max(12, int(round(sh + (eh - sh) * ps)))
            ncx = scx + (ecx - scx) * pt
            ncy = scy + (ecy - scy) * pt
            geo = QRect(int(round(ncx - nw / 2.0)), int(round(ncy - nh / 2.0)), nw, nh)
            card.setGeometry(geo)
            self._sync_snap_card(vn, geo)

        anim.valueChanged.connect(on_close_step)
        anim.finished.connect(finish_close)
        self.view_anims[vn] = anim
        anim.start()
        QTimer.singleShot(close_dur + 220, finish_close)

    def show_toast(self, sender: str, text: str):
        self.notifications.insert(0, {"sender": sender, "text": text, "time": time.strftime("%H:%M")})
        self.notifications = self.notifications[:25]
        self.state["notifications_history"] = self.notifications
        save_state(self.state)
        if getattr(self, "nc_open", False):
            self.refresh_notification_center()
        if self.nc_open:
            self.refresh_notification_center()
        if self.state.get("dnd_on", False):
            return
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

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.FocusIn):
            if isinstance(obj, (QLineEdit, QPlainTextEdit, QTextEdit)) and self.state.get("osk_enabled", True) and not getattr(self, "lock_open", False):
                self.osk.set_lang_mode(self.state.get("lang", "en"))
                self.osk.show()
                self.osk.raise_()
                self.gesture_pill.raise_()
        if event.type() == QEvent.Type.KeyPress:
            k = event.key()
            if k == Qt.Key.Key_VolumeUp:
                self.adjust_volume(10)
                return True
            if k == Qt.Key.Key_VolumeDown:
                self.adjust_volume(-10)
                return True
            if k == Qt.Key.Key_VolumeMute:
                cur = int(self.state.get("volume", 70))
                self.adjust_volume(-cur if cur > 0 else 70)
                return True
            if k == Qt.Key.Key_Escape:
                if not self.lock_open and self.state.get("lock_screen_enabled", True):
                    self.lock_screen()
                return True
            fw = QApplication.focusWidget()
            in_text = isinstance(fw, (QLineEdit, QPlainTextEdit, QTextEdit))
            if not in_text:
                if k in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
                    self.adjust_volume(10)
                    return True
                if k in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
                    self.adjust_volume(-10)
                    return True
                if k == Qt.Key.Key_X or event.text().lower() in ("x", "ч"):
                    if getattr(self, "lock_open", False):
                        return False
                    if getattr(self, "recents_open", False):
                        self.close_recents()
                        return True
                    if getattr(self, "cc_open", False):
                        self.close_cc()
                        return True
                    if getattr(self, "nc_open", False):
                        self.close_nc()
                        return True
                    if self.current_view != "home":
                        self.gesture_go_home()
                        return True
        return super().eventFilter(obj, event)

    def _yurios_apply_system_volume(self, vol: int):
        try:
            import shutil, subprocess
            vol = max(0, min(100, int(vol)))
            if shutil.which("wpctl"):
                subprocess.Popen(
                    ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                subprocess.Popen(
                    ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{vol / 100.0:.2f}"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                return
            if shutil.which("pactl"):
                subprocess.Popen(
                    ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                subprocess.Popen(
                    ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{vol}%"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                return
            if shutil.which("amixer"):
                subprocess.Popen(
                    ["amixer", "sset", "Master", f"{vol}%", "unmute"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
        except Exception:
            pass

    def adjust_volume(self, delta: int):
        vol = max(0, min(100, int(self.state.get("volume", 70)) + delta))
        self.state["volume"] = vol
        self._schedule_save()
        self._yurios_apply_system_volume(vol)
        self.vol_hud.show()
        self.vol_hud.raise_()
        self.vol_hud.set_volume(vol)
        if hasattr(self, 'cc_vol_sld'):
            self.cc_vol_sld.blockSignals(True)
            self.cc_vol_sld.setValue(vol)
            self.cc_vol_sld.blockSignals(False)
        self.vol_hide_timer.start(1600)

    def _hide_views_for_lock(self):
        candidates = [
            getattr(self, "home_view", None),
            getattr(self, "status_bar", None),
            getattr(self, "gesture_pill", None),
            getattr(self, "wallet_view", None),
            getattr(self, "store_view", None),
            getattr(self, "settings_view", None),
            getattr(self, "app_view", None),
            getattr(self, "recents_overlay", None),
            getattr(self, "pin_setup_overlay", None),
            getattr(self, "osk", None),
        ]
        if hasattr(self, "app_views") and isinstance(self.app_views, dict):
            candidates.extend(self.app_views.values())
        if not getattr(self, "_hidden_for_lock", None):
            self._hidden_for_lock = []
        for w in candidates:
            if w is not None and w is not getattr(self, "lock_overlay", None) and w.isVisible():
                if w not in self._hidden_for_lock:
                    self._hidden_for_lock.append(w)
                w.hide()

    def lock_screen(self):
        if self.lock_open:
            return
        self.lock_open = True
        if self.cc_open:
            self.close_cc()
        if self.nc_open:
            self.close_nc()

        # Hide everything except the wallpaper + star
        self._hide_views_for_lock()

        self.lock_overlay.set_clock_style(self.state.get("lock_clock_style", "center") == "center")
        self.lock_overlay.hint_lbl.setText(self.tr("lock_hint"))
        self.lock_overlay.notif_lbl.setText(self.tr("lock_notifs", n=len(self.notifications)))
        self.update_clock()

        self.lock_overlay.setGeometry(0, 0, self.W, self.H)
        if hasattr(self, "lock_opacity") and self.lock_overlay.graphicsEffect() is not self.lock_opacity:
            self.lock_overlay.setGraphicsEffect(self.lock_opacity)
        self.lock_overlay.reset_view()
        self.lock_opacity.setOpacity(0.0)
        self.lock_overlay.show()
        self.lock_overlay.raise_()
        if hasattr(self, "vol_hud") and self.vol_hud.isVisible():
            self.vol_hud.raise_()

        grp = QParallelAnimationGroup(self)
        a_op = QPropertyAnimation(self.lock_opacity, b"opacity", grp)
        a_op.setDuration(260)
        a_op.setStartValue(0.0)
        a_op.setEndValue(1.0)
        a_op.setEasingCurve(QEasingCurve.Type.OutCubic)

        a_star = QPropertyAnimation(self.canvas, b"starAngle", grp)
        a_star.setDuration(420)
        a_star.setStartValue(self.canvas.starAngle)
        a_star.setEndValue(-90.0)
        a_star.setEasingCurve(QEasingCurve.Type.OutExpo)

        grp.addAnimation(a_op)
        grp.addAnimation(a_star)
        self.active_anims.append(grp)
        grp.finished.connect(lambda: self.active_anims.remove(grp) if grp in self.active_anims else None)
        grp.start()

    def unlock_screen(self):
        if not self.lock_open:
            return
        self.lock_open = False

        # Restore UI views and run iOS 16-style launcher rise + fade-in
        to_restore = getattr(self, "_hidden_for_lock", [])
        if not to_restore:
            to_restore = [self.home_view, self.status_bar, self.gesture_pill]
        for w in to_restore:
            w.show()
        self.home_view.show()
        self.status_bar.show()
        self.gesture_pill.show()
        self.status_bar.raise_()
        self.gesture_pill.raise_()
        self.lock_overlay.raise_()

        home_op = self.home_view.graphicsEffect()
        if not isinstance(home_op, QGraphicsOpacityEffect):
            home_op = QGraphicsOpacityEffect(self.home_view)
            self.home_view.setGraphicsEffect(home_op)
        home_op.setOpacity(0.0)
        self.home_view.setGeometry(0, 86, self.W, self.H - 68)

        grp = QParallelAnimationGroup(self)

        # Lock screen finishes swiping all the way to the top, then hides
        a_lock_pos = QPropertyAnimation(self.lock_overlay, b"pos", grp)
        a_lock_pos.setDuration(300)
        a_lock_pos.setStartValue(self.lock_overlay.pos())
        a_lock_pos.setEndValue(QPoint(0, -self.H))
        a_lock_pos.setEasingCurve(QEasingCurve.Type.OutExpo)

        a_lock_op = QPropertyAnimation(self.lock_opacity, b"opacity", grp)
        a_lock_op.setDuration(260)
        a_lock_op.setStartValue(self.lock_opacity.opacity())
        a_lock_op.setEndValue(0.0)
        a_lock_op.setEasingCurve(QEasingCurve.Type.OutQuad)

        # Star rotates +90 degrees clockwise back to its original position (0.0)
        a_star = QPropertyAnimation(self.canvas, b"starAngle", grp)
        a_star.setDuration(520)
        a_star.setStartValue(self.canvas.starAngle)
        a_star.setEndValue(0.0)
        a_star.setEasingCurve(QEasingCurve.Type.OutExpo)

        # iOS 16 launcher unlock rise + fade in
        a_home_geo = QPropertyAnimation(self.home_view, b"geometry", grp)
        a_home_geo.setDuration(460)
        a_home_geo.setStartValue(QRect(0, 86, self.W, self.H - 68))
        a_home_geo.setEndValue(QRect(0, 40, self.W, self.H - 68))
        a_home_geo.setEasingCurve(QEasingCurve.Type.OutExpo)

        a_home_op = QPropertyAnimation(home_op, b"opacity", grp)
        a_home_op.setDuration(380)
        a_home_op.setStartValue(0.0)
        a_home_op.setEndValue(1.0)
        a_home_op.setEasingCurve(QEasingCurve.Type.OutQuad)

        grp.addAnimation(a_lock_pos)
        grp.addAnimation(a_lock_op)
        grp.addAnimation(a_star)
        grp.addAnimation(a_home_geo)
        grp.addAnimation(a_home_op)

        def done():
            if not self.lock_open:
                self.lock_overlay.hide()
                self.lock_overlay.move(0, 0)
            self.home_view.setGraphicsEffect(None)
            self.home_view.setGeometry(0, 40, self.W, self.H - 68)
            if grp in self.active_anims:
                self.active_anims.remove(grp)

        self.active_anims.append(grp)
        grp.finished.connect(done)
        grp.start()

    def update_clock(self):
        fmt = "%H:%M" if self.state.get("clock_24h", True) else "%I:%M %p"
        t_str = time.strftime(fmt)
        self.clock_lbl.setText(t_str)
        if hasattr(self, "win_tray_clk"):
            self.win_tray_clk.setText(f"{t_str}\n{time.strftime('%d.%m.%Y')}")
        if hasattr(self, "lock_overlay"):
            self.lock_overlay.clk_lbl.setText(t_str)
            self.lock_overlay.date_lbl.setText(time.strftime("%d.%m.%Y"))

    def check_ota_update(self):
        self._ensure_view_built("settings")
        if getattr(self, "_ota_checking", False):
            return
        self._ota_checking = True
        self.pending_ota_url = ""
        self._refresh_ota_button()
        self.btn_ota_action.setEnabled(False)
        self.ota_status_lbl.setText(self.tr("ota_checking"))
        w = OtaCheckWorker(OTA_GITHUB_REPO)
        w.finished_check.connect(self.on_ota_checked)
        self.workers.append(w)
        w.finished.connect(lambda: self.workers.remove(w) if w in self.workers else None)
        w.start()

    def on_ota_checked(self, data: dict, err: str):
        self._ota_checking = False
        self.btn_ota_action.setEnabled(True)
        if err:
            self.ota_status_lbl.setText(err)
            self._refresh_ota_button()
            return
        remote_ver = str(data.get("version", ""))
        changelog = str(data.get("changelog", ""))
        if parse_ver(remote_ver) > parse_ver(YURIUI_VERSION):
            self.pending_ota_url = str(data.get("download_url", ""))
            self.ota_status_lbl.setText(self.tr("ota_avail", ver=remote_ver, log=changelog))
            self._refresh_ota_button()
            self.show_toast("Updates", self.tr("ota_toast_avail", ver=remote_ver))
        else:
            self.pending_ota_url = ""
            self.ota_status_lbl.setText(self.tr("ota_uptodate", ver=YURIUI_VERSION))
            self._refresh_ota_button()

    def install_ota_update(self):
        if not self.pending_ota_url:
            return
        self.ota_status_lbl.setText(self.tr("ota_downloading"))
        self.btn_ota_action.setEnabled(False)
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
        self.btn_ota_action.setEnabled(True)
        if ok:
            self.show_toast("Updates", msg)
            QTimer.singleShot(1000, self._restart_app)

    def toggle_clock(self):
        self.state["clock_24h"] = not self.state.get("clock_24h", True)
        self.apply_language()
        save_state(self.state)
        self.update_clock()

    def pick_wallpaper(self):
        exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
        found = []
        builtin_dir = BASE_DIR / "wallpapers"
        for folder in (builtin_dir, DATA_DIR / "YFS" / "Pictures", Path.home() / "Pictures", Path.home() / "Downloads"):
            if folder.exists():
                for p in sorted(folder.iterdir()):
                    if p.is_file() and p.suffix.lower() in exts:
                        found.append(p)
        def build(lay):
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setFixedHeight(310)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            sc.setFrameShape(QFrame.Shape.NoFrame)
            sc.setStyleSheet("QScrollArea { background: transparent; border: none; }")
            sc.viewport().setAutoFillBackground(False)
            sc.viewport().setStyleSheet("background: transparent;")
            host = QWidget()
            host.setStyleSheet("background: transparent;")
            grid = QGridLayout(host)
            grid.setContentsMargins(2, 2, 2, 2)
            grid.setSpacing(8)
            cur_wp = str(self.state.get("custom_wallpaper", ""))

            def apply_wp(path_str: str):
                self.state["custom_wallpaper"] = path_str
                save_state(self.state)
                self.canvas.set_custom_wallpaper(path_str)
                self.show_toast("YuriUI", self.tr("wp_set_ok"))
                self.close_system_modal()

            if not found:
                em = QLabel("wallpapers/ | YFS/Pictures | ~/Pictures (empty)")
                em.setAlignment(Qt.AlignmentFlag.AlignCenter)
                em.setWordWrap(True)
                em.setStyleSheet("color: rgba(255,255,255,0.65); padding: 28px;")
                grid.addWidget(em, 0, 0)
            else:
                for idx, fp in enumerate(found[:40]):
                    is_cur = (str(fp) == cur_wp)
                    card = QFrame()
                    card.setStyleSheet(
                        f"background: rgba(255,255,255,0.10); border-radius: 14px;"
                        f"border: {'2px solid #38e2c7' if is_cur else '1px solid rgba(255,255,255,0.18)'};"
                    )
                    cl = QVBoxLayout(card)
                    cl.setContentsMargins(6, 6, 6, 6)
                    cl.setSpacing(4)
                    thumb = QLabel()
                    thumb.setFixedSize(118, 168)
                    thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    pm = QPixmap(str(fp))
                    if not pm.isNull():
                        thumb.setPixmap(pm.scaled(118, 168, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
                    thumb.setStyleSheet("border-radius: 10px; background: #111; border: none;")
                    nice = fp.stem.replace("_", " ").lstrip("0123456789 ")
                    btn = QPushButton(nice or fp.name)
                    btn.setFixedHeight(28)
                    btn.setCursor(Qt.CursorShape.PointingHandCursor)
                    btn.setStyleSheet(
                        "background: #18bfa5; color: #071514; border-radius: 8px; font-size: 11px; font-weight: bold; border: none;"
                        if is_cur else
                        "background: #4c66f5; color: #fff; border-radius: 8px; font-size: 11px; font-weight: bold; border: none;"
                    )
                    btn.clicked.connect(lambda _, ps=str(fp): apply_wp(ps))
                    cl.addWidget(thumb)
                    cl.addWidget(btn)
                    grid.addWidget(card, idx // 2, idx % 2)
            sc.setWidget(host)
            lay.addWidget(sc)
        self.show_system_modal(self.tr("wp_pick"), build)

    def reset_wallpaper(self):
        self.state["custom_wallpaper"] = ""
        save_state(self.state)
        self.canvas.set_custom_wallpaper("")
        self.show_toast("YuriUI", self.tr("wp_rst_ok"))

    def toggle_theme(self):
        self.state["dark_theme"] = not self.state.get("dark_theme", False)
        save_state(self.state)
        self.apply_language()
        self.apply_theme()

    def apply_theme(self):
        dark = self.state.get("dark_theme", False)
        self.canvas.set_dark(dark)
        if hasattr(self, 'home_view'):
            self.home_view.update()
        if hasattr(self, 'settings_aurora_bg'):
            self.settings_aurora_bg.set_dark(dark)
        fg = "#f3f6ff" if dark else "#1b1c20"
        panel_bg = "#141824" if dark else "#dfe4ef"
        for panel in (self.wallet_view, self.store_view, self.settings_view):
            panel.setAutoFillBackground(True)
            panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            panel.setStyleSheet(f"background-color: {panel_bg}; color: {fg};")
            panel.update()
        for av in [self.app_view] + list(self.app_views.values()):
            av.setStyleSheet(f"QFrame {{ background: {panel_bg}; color: {fg}; border-radius: 16px; }} QLabel {{ background: transparent; color: {fg}; }}")
        self.clock_lbl.setStyleSheet(f"color: {fg}; background: transparent;")
        if hasattr(self, "wallet_bal_lbl"):
            self.wallet_bal_lbl.setStyleSheet(f"color: {fg}; background: transparent;")
        if hasattr(self, "store_status_lbl"):
            self.store_status_lbl.setStyleSheet(f"color: {fg}; font-size: 12px; background: transparent;")

    def refresh_wallet(self):
        if 'wallet' not in getattr(self, '_built_views', set()):
            return
        self.wallet_bal_lbl.setText(self.tr("wallet_balance", bal=self.state["balance"]))
        if hasattr(self, 'home_widget_bal'):
            self.home_widget_bal.setText(f"{self.state['balance']} YP")
        self.wallet_id_lbl.setText(self.tr("wal_id", wid=self.state.get("wallet_id", "000 000")))
        self.wallet_copy_btn.setText(self.tr("wal_copy"))
        self.wal_btn_topup.setText(self.tr("wal_topup"))
        self.wal_btn_send.setText(self.tr("wal_send"))
        self.wal_btn_promo.setText(self.tr("wal_promo"))
        self.wal_btn_daily.setText(self.tr("wal_daily"))
        self.wal_hist_hdr.setText(self.tr("wal_hist"))

        idx = int(self.state.get("wallet_skin", 0)) % len(WALLET_SKINS)
        name, svg_code = WALLET_SKINS[idx]
        SKINS_DIR.mkdir(parents=True, exist_ok=True)
        svg_path = SKINS_DIR / f"skin_{idx}.svg"
        svg_path.write_text(svg_code, encoding="utf-8")
        cw = self.W - 64
        pm = QIcon(str(svg_path)).pixmap(cw, int(cw * 210 / 400))
        self.wallet_card_lbl.setPixmap(pm)
        self.skin_name_lbl.setText(f"{name} ({idx + 1}/{len(WALLET_SKINS)})")

        while self.wal_hist_lay.count():
            it = self.wal_hist_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        hist = self.state.get("wallet_history", [])
        if not hist:
            empty = QLabel(self.tr("wal_no_hist"))
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("opacity: 0.65; font-size: 12px; padding: 14px 0; background: transparent;")
            self.wal_hist_lay.addWidget(empty)
        else:
            for tx in hist[:25]:
                row_f = QFrame()
                row_f.setStyleSheet("background: rgba(255,255,255,0.12); border-radius: 12px;")
                rl = QHBoxLayout(row_f)
                rl.setContentsMargins(10, 7, 10, 7)
                t_col = QVBoxLayout()
                t_col.setSpacing(1)
                n_lbl = QLabel(str(tx.get("title", "")))
                n_lbl.setStyleSheet("font-size: 12px; font-weight: bold; background: transparent;")
                tm_lbl = QLabel(str(tx.get("time", "")))
                tm_lbl.setStyleSheet("font-size: 10px; opacity: 0.7; background: transparent;")
                t_col.addWidget(n_lbl)
                t_col.addWidget(tm_lbl)
                d = int(tx.get("delta", 0))
                sign = "+" if d >= 0 else ""
                clr = "#38e2c7" if d >= 0 else "#ff5c7c"
                a_lbl = QLabel(f"{sign}{d} YP")
                a_lbl.setStyleSheet(f"color: {clr}; font-size: 12px; font-weight: bold; background: transparent;")
                rl.addLayout(t_col, 1)
                rl.addWidget(a_lbl)
                self.wal_hist_lay.addWidget(row_f)

    @staticmethod
    def _parse_ypkg_manifest(text: str) -> dict:
        data = {}
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith(";"):
                continue
            sep = ":" if ":" in line else ("=" if "=" in line else None)
            if not sep:
                continue
            k, v = line.split(sep, 1)
            data[k.strip().lower()] = v.strip().strip('"').strip("'")
        return data

    @staticmethod
    def _ver_tuple(ver_str: str) -> tuple:
        parts = []
        for token in re.findall(r"\d+", str(ver_str)):
            parts.append(int(token))
        return tuple(parts) if parts else (0,)

    def _current_device_tag(self) -> str:
        if getattr(self, "pc_mode", False):
            return "pc"
        if getattr(self, "tablet_mode", False):
            return "tablet"
        if getattr(self, "xmb_mode", False):
            return "handheld"
        return "mobile"


    def _needs_v26_app_migration(self) -> bool:
        if self.state.get("apps_arch_v26_migrated"):
            return False
        apps = self.state.get("apps", [])
        if not apps:
            return False
        for a in apps:
            p = str(a.get("pkg_dir", "") or "")
            if not p or not Path(p).is_dir():
                return True
        return False

    def _maybe_show_v26_upgrade_modal(self):
        if getattr(self, "_v26_modal_shown", False):
            return
        if not self._needs_v26_app_migration():
            self.state["apps_arch_v26_migrated"] = True
            self.state["last_yuriui_version"] = globals().get("YURIUI_VERSION", "26.0")
            save_state(self.state)
            return
        self._v26_modal_shown = True
        ov = _V26UpgradeOverlay(self.canvas, self)
        ov.show()
        ov.raise_()

    def _migrate_single_app_to_v26(self, app: dict) -> tuple:
        app = dict(app)
        name = str(app.get("name", "App"))
        key = str(app.get("key", ""))
        cur_ver = str(globals().get("YURIUI_VERSION", "26.0"))

        sys_match = None
        for sa in BASE_SYSTEM_APPS:
            if (key and sa.get("key") == key) or sa.get("name") == name:
                sys_match = sa
                break
            titles = sa.get("titles", {})
            if isinstance(titles, dict) and name in titles.values():
                sys_match = sa
                break

        if sys_match is not None:
            app["key"] = sys_match.get("key", key)
            app["pkg_dir"] = sys_match.get("pkg_dir", "")
            app["assets_dir"] = sys_match.get("assets_dir", "")
            app["libs_dir"] = sys_match.get("libs_dir", "")
            app["bins_dir"] = sys_match.get("bins_dir", "")
            app["version"] = cur_ver
            if "code" in sys_match:
                app["type"] = "qt6"
                app["html"] = sys_match["code"]
            elif "html" in sys_match:
                app["type"] = "html"
                app["html"] = sys_match["html"]
            ic_val = str(sys_match.get("icon", "") or "")
            ic_path = str(sys_match.get("icon_path", "") or "")
            if ic_path and Path(ic_path).is_file():
                app["icon"] = ic_path
            elif ic_val:
                if ic_val.lstrip().startswith("<svg"):
                    ICONS_DIR.mkdir(parents=True, exist_ok=True)
                    out_ic = ICONS_DIR / f"sys_{app['key']}.svg"
                    out_ic.write_text(ic_val, encoding="utf-8")
                    app["icon"] = str(out_ic)
                elif Path(ic_val).is_file():
                    app["icon"] = ic_val
            return app, f"system_apps/{app['key']}"

        app_id = str(app.get("id") or f"app_{int(time.time() * 1000)}")
        pkg_root = BASE_DIR / "installed_apps" / app_id
        pkg_root.mkdir(parents=True, exist_ok=True)
        (pkg_root / "Assests").mkdir(exist_ok=True)
        (pkg_root / "Libs").mkdir(exist_ok=True)
        (pkg_root / "Bins").mkdir(exist_ok=True)
        if not (pkg_root / "Libs" / "__init__.py").exists():
            (pkg_root / "Libs" / "__init__.py").write_text("# App libs\n", encoding="utf-8")

        store_dir = BASE_DIR / "store_apps"
        matched_ypkg = None
        if store_dir.is_dir():
            slug = re.sub(r"[^a-z0-9]+", "", name.lower())
            for cand in sorted(store_dir.glob("*.ypkg")):
                if re.sub(r"[^a-z0-9]+", "", cand.stem.lower()) == slug:
                    matched_ypkg = cand
                    break
                try:
                    with open_ypkg_zip(cand, "r") as zf:
                        if "name.txt" in zf.namelist():
                            zname = zf.read("name.txt").decode("utf-8", errors="replace").strip()
                            if zname == name:
                                matched_ypkg = cand
                                break
                except Exception:
                    pass

        if matched_ypkg is not None:
            with open_ypkg_zip(matched_ypkg, "r") as zf:
                names = zf.namelist()
                for member in names:
                    if member.endswith("/"):
                        (pkg_root / member).mkdir(parents=True, exist_ok=True)
                        continue
                    rel = Path(member)
                    if rel.is_absolute() or ".." in rel.parts:
                        continue
                    dest = pkg_root / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(zf.read(member))
                    if member.startswith("Bins/"):
                        try:
                            os.chmod(dest, dest.stat().st_mode | 0o111)
                        except Exception:
                            pass
                if "runme.script" in names:
                    code_txt = zf.read("runme.script").decode("utf-8", errors="replace")
                    low = code_txt.lstrip().lower()
                    is_html = low.startswith("<!doctype") or low.startswith("<html") or (
                        low.startswith("<") and "class YuriApp" not in code_txt
                    )
                    app["type"] = "html" if is_html else "qt6"
                    app["html"] = code_txt
                if "manifest.ini" in names:
                    man = self._parse_ypkg_manifest(zf.read("manifest.ini").decode("utf-8", errors="replace"))
                    app["version"] = man.get("ver_of_app", app.get("version", "1.0"))
                    app["supported_devices"] = man.get("supported_devices", "tablet, pc, mobile, handheld")
                    app["supported_yuriui_versions"] = man.get("supported_yuriui_versioms", f"{cur_ver} ~ {cur_ver}")
            for ic_cand in ("Assests/icon.png", "Assests/icon.svg", "Assests/game_icon.svg", "icon.png", "icon.svg", "game_icon.svg"):
                ic_f = pkg_root / ic_cand
                if ic_f.is_file():
                    ICONS_DIR.mkdir(parents=True, exist_ok=True)
                    out_ic = ICONS_DIR / f"{app_id}{ic_f.suffix}"
                    shutil.copy2(ic_f, out_ic)
                    app["icon"] = str(out_ic)
                    break
            app["pkg_dir"] = str(pkg_root)
            app["assets_dir"] = str(pkg_root / "Assests")
            app["libs_dir"] = str(pkg_root / "Libs")
            app["bins_dir"] = str(pkg_root / "Bins")
            return app, f"store_apps/{matched_ypkg.name}"

        (pkg_root / "name.txt").write_text(name + "\n", encoding="utf-8")
        (pkg_root / "runme.script").write_text(str(app.get("html", "")), encoding="utf-8")
        ver_app = str(app.get("version") or "1.0")
        man_txt = (
            'supported_devices : "tablet, pc, mobile, handheld"\n'
            f"ver_of_app : {ver_app}\n"
            f"supported_yuriui_versioms : {cur_ver} ~ {cur_ver}\n"
        )
        (pkg_root / "manifest.ini").write_text(man_txt, encoding="utf-8")
        ic = str(app.get("icon", "") or "")
        if ic and Path(ic).is_file():
            shutil.copy2(ic, pkg_root / "Assests" / f"icon{Path(ic).suffix}")
        elif ic.lstrip().startswith("<svg"):
            (pkg_root / "Assests" / "icon.svg").write_text(ic, encoding="utf-8")

        app["pkg_dir"] = str(pkg_root)
        app["assets_dir"] = str(pkg_root / "Assests")
        app["libs_dir"] = str(pkg_root / "Libs")
        app["bins_dir"] = str(pkg_root / "Bins")
        app["version"] = ver_app
        app["supported_devices"] = "tablet, pc, mobile, handheld"
        app["supported_yuriui_versions"] = f"{cur_ver} ~ {cur_ver}"
        return app, f"installed_apps/{app_id}"

    def _sideload_ypkg_dialog(self):
        yfs_root = DATA_DIR / "YFS"
        yfs_root.mkdir(parents=True, exist_ok=True)
        for sub in ("Downloads", "Documents", "Pictures", "Music"):
            (yfs_root / sub).mkdir(exist_ok=True)

        pkgs = sorted(yfs_root.rglob("*.ypkg"), key=lambda p: p.stat().st_mtime, reverse=True)
        lang = str(self.state.get("lang", "en")).lower()
        title_txt = {
            "uk": "Встановлення .ypkg з YFS",
            "en": "Sideload .ypkg from YFS",
        }.get(lang, "Sideload .ypkg from YFS")

        def build(lay):
            hint = QLabel(f"YFS:/  ({len(pkgs)} .ypkg)")
            hint.setStyleSheet("font-size: 12px; opacity: 0.78; background: transparent;")
            lay.addWidget(hint)

            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.Shape.NoFrame)
            sc.setStyleSheet("background: transparent;")
            host = QWidget()
            host.setStyleSheet("background: transparent;")
            v = QVBoxLayout(host)
            v.setContentsMargins(2, 2, 2, 2)
            v.setSpacing(8)

            if not pkgs:
                empty_msg = {
                    "uk": "У YFS поки немає .ypkg файлів.\nПоклади пакет у YFS/Downloads або в корінь YFS.",
                    "en": "No .ypkg files found in YFS.\nPut a package into YFS/Downloads or YFS root.",
                }.get(lang, "No .ypkg files found in YFS.")
                em = QLabel(empty_msg)
                em.setWordWrap(True)
                em.setAlignment(Qt.AlignmentFlag.AlignCenter)
                em.setStyleSheet("padding: 24px 10px; opacity: 0.75; font-size: 12px; background: transparent;")
                v.addWidget(em)
            else:
                for p in pkgs:
                    rel = p.relative_to(yfs_root).as_posix()
                    pkg_name = p.stem
                    pkg_ver = ""
                    pkg_bytes = p.stat().st_size
                    is_enc = False
                    try:
                        with open(p, "rb") as _fh:
                            _head = _fh.read(8)
                        if _head == YPKG_ENC_MAGIC:
                            is_enc = True
                        elif pkg_bytes <= 5 * 1024 * 1024:
                            with zipfile.ZipFile(p, "r") as zf:
                                znames = zf.namelist()
                                if "name.txt" in znames:
                                    pkg_name = zf.read("name.txt").decode("utf-8", errors="replace").strip() or pkg_name
                                if "manifest.ini" in znames:
                                    man = self._parse_ypkg_manifest(zf.read("manifest.ini").decode("utf-8", errors="replace"))
                                    pkg_ver = man.get("ver_of_app", man.get("ver", ""))
                    except Exception:
                        pass

                    size_kb = max(1, pkg_bytes // 1024)
                    size_txt = f"{pkg_bytes / (1024 * 1024):.1f} MB" if pkg_bytes >= 1024 * 1024 else f"{size_kb} KB"
                    enc_badge = "  [YPKGENC1]" if is_enc else ""
                    card = QFrame()
                    card.setStyleSheet(
                        "QFrame { background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.20); border-radius: 16px; }"
                    )
                    cl = QHBoxLayout(card)
                    cl.setContentsMargins(12, 10, 12, 10)
                    cl.setSpacing(10)

                    info_col = QVBoxLayout()
                    info_col.setSpacing(2)
                    ver_tag = f" v{pkg_ver}" if pkg_ver else ""
                    t_lbl = QLabel(f"{pkg_name}{ver_tag}")
                    t_lbl.setStyleSheet("font-size: 13px; font-weight: bold; background: transparent; border: none;")
                    sub_lbl = QLabel(f"YFS:/{rel}  ({size_txt}){enc_badge}")
                    sub_lbl.setStyleSheet("font-size: 11px; opacity: 0.72; background: transparent; border: none;")
                    info_col.addWidget(t_lbl)
                    info_col.addWidget(sub_lbl)

                    inst_btn = QPushButton("Встановити" if lang == "uk" else "Install")
                    inst_btn.setFixedHeight(34)
                    inst_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                    inst_btn.setStyleSheet(
                        "QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); "
                        "color: #fff; border: none; border-radius: 12px; padding: 0 14px; font-weight: bold; }"
                    )
                    def _do_install(_, path_str=str(p), pname=pkg_name, vstr=pkg_ver):
                        self._pending_pkg_version = vstr
                        self.show_ypkg_installer_dialog(path_str, fallback_name=pname)
                    inst_btn.clicked.connect(_do_install)

                    cl.addLayout(info_col, 1)
                    cl.addWidget(inst_btn)
                    v.addWidget(card)

            v.addStretch()
            sc.setWidget(host)
            lay.addWidget(sc, 1)

        self.show_system_modal(title_txt, build)

    def show_ypkg_installer_dialog(self, path: str, fallback_name: str = ""):
        pkg_path = Path(str(path))
        if not pkg_path.is_file():
            self.show_toast("Package Installer", "Package file not found")
            return

        try:
            sz = pkg_path.stat().st_size
        except Exception:
            sz = 0
        size_txt = f"{sz / (1024 * 1024):.1f} MB" if sz >= 1024 * 1024 else f"{max(1, sz // 1024)} KB"

        is_enc = False
        try:
            with open(pkg_path, "rb") as f:
                is_enc = (f.read(8) == YPKG_ENC_MAGIC)
        except Exception:
            pass

        pkg_name = fallback_name or pkg_path.stem
        pkg_ver = getattr(self, "_pending_pkg_version", "") or ""
        pkg_id = ""
        supported_dev_raw = ""
        icon_bytes = None
        icon_ext = ""

        # Fast metadata peek only for unencrypted small ZIPs (never block UI on huge YPKGENC1)
        if not is_enc and sz < 5 * 1024 * 1024:
            try:
                with zipfile.ZipFile(pkg_path, "r") as zf:
                    names = zf.namelist()
                    if "name.txt" in names:
                        pkg_name = zf.read("name.txt").decode("utf-8", errors="replace").strip() or pkg_name
                    if "manifest.ini" in names:
                        man = self._parse_ypkg_manifest(zf.read("manifest.ini").decode("utf-8", errors="replace"))
                        pkg_name = man.get("name", pkg_name) or pkg_name
                        pkg_ver = man.get("version", pkg_ver) or pkg_ver
                        pkg_id = man.get("package_id", "") or ""
                        supported_dev_raw = man.get("supported_devices", "") or ""
                    for ic_cand in ("icon.png", "icon.jpg", "icon.jpeg", "icon.webp", "icon.svg"):
                        if ic_cand in names:
                            icon_bytes = zf.read(ic_cand)
                            icon_ext = Path(ic_cand).suffix.lower()
                            break
            except Exception:
                pass

        installed_map = {str(a.get("name", "")).strip().lower(): a for a in self.state.get("apps", [])}
        is_update = (pkg_name.strip().lower() in installed_map)
        dev_ok = self._is_device_supported(supported_dev_raw) if supported_dev_raw else True
        cur_dev = self._current_device_key().upper()

        def build(body):
            hdr = QHBoxLayout()
            hdr.setSpacing(14)

            icon_lbl = QLabel()
            icon_lbl.setFixedSize(58, 58)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_lbl.setStyleSheet(
                "background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #4c66f5, stop:1 #38e2c7); "
                "border-radius: 16px; color: #ffffff; font-size: 20px; font-weight: bold; border: none;"
            )
            pm_loaded = False
            if icon_bytes and icon_ext in (".png", ".jpg", ".jpeg", ".webp"):
                pm = QPixmap()
                if pm.loadFromData(icon_bytes):
                    icon_lbl.setPixmap(pm.scaled(46, 46, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                    pm_loaded = True
            if not pm_loaded:
                icon_lbl.setText("PKG")

            info_col = QVBoxLayout()
            info_col.setSpacing(3)
            name_lbl = QLabel(pkg_name)
            name_lbl.setWordWrap(True)
            name_lbl.setStyleSheet("font-size: 16px; font-weight: bold; background: transparent; border: none;")
            meta_parts = [pkg_path.name, size_txt]
            if pkg_ver:
                meta_parts.insert(1, f"v{pkg_ver}")
            meta_lbl = QLabel(" · ".join(meta_parts))
            meta_lbl.setWordWrap(True)
            meta_lbl.setStyleSheet("font-size: 11px; color: #cbd5e1; background: transparent; border: none;")
            info_col.addWidget(name_lbl)
            info_col.addWidget(meta_lbl)
            if pkg_id:
                id_lbl = QLabel(f"Package: {pkg_id}")
                id_lbl.setStyleSheet("font-size: 10px; color: #94a3b8; background: transparent; border: none;")
                info_col.addWidget(id_lbl)

            hdr.addWidget(icon_lbl)
            hdr.addLayout(info_col, 1)
            body.addLayout(hdr)

            badges = QHBoxLayout()
            badges.setSpacing(6)
            if is_enc:
                enc_b = QLabel("YPKGENC1")
                enc_b.setStyleSheet("background: rgba(245,158,11,0.22); color: #fcd34d; border: 1px solid rgba(245,158,11,0.45); border-radius: 8px; padding: 3px 8px; font-size: 10px; font-weight: bold;")
                badges.addWidget(enc_b)
            compat_txt = f"Compatible · {cur_dev}" if dev_ok else f"Not listed for {cur_dev}"
            compat_bg = "rgba(16,185,129,0.20)" if dev_ok else "rgba(239,68,68,0.22)"
            compat_fg = "#6ee7b7" if dev_ok else "#fca5a5"
            compat_bd = "rgba(16,185,129,0.45)" if dev_ok else "rgba(239,68,68,0.45)"
            compat_b = QLabel(compat_txt)
            compat_b.setStyleSheet(f"background: {compat_bg}; color: {compat_fg}; border: 1px solid {compat_bd}; border-radius: 8px; padding: 3px 8px; font-size: 10px; font-weight: bold;")
            badges.addWidget(compat_b)
            badges.addStretch()
            body.addLayout(badges)

            prompt_txt = "Do you want to update this application?" if is_update else "Do you want to install this application?"
            prompt_lbl = QLabel(prompt_txt)
            prompt_lbl.setWordWrap(True)
            prompt_lbl.setStyleSheet("font-size: 13px; color: #f1f5f9; padding: 8px 0 4px 0; background: transparent; border: none;")
            body.addWidget(prompt_lbl)

            status_lbl = QLabel("")
            status_lbl.setStyleSheet("font-size: 11px; color: #93c5fd; background: transparent; border: none;")
            status_lbl.hide()
            body.addWidget(status_lbl)

            btn_row = QHBoxLayout()
            btn_row.setSpacing(10)
            b_cancel = QPushButton("Cancel")
            b_cancel.setFixedHeight(40)
            b_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            b_cancel.setStyleSheet(
                "QPushButton { background: rgba(255,255,255,0.12); color: #f8fafc; border-radius: 14px; font-weight: bold; font-size: 13px; border: 1px solid rgba(255,255,255,0.18); }"
                "QPushButton:hover { background: rgba(255,255,255,0.20); }"
            )
            b_cancel.clicked.connect(self.close_system_modal)

            b_install = QPushButton("Update" if is_update else "Install")
            b_install.setFixedHeight(40)
            b_install.setCursor(Qt.CursorShape.PointingHandCursor)
            b_install.setStyleSheet(
                "QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #18bfa5); color: #ffffff; border-radius: 14px; font-weight: bold; font-size: 13px; border: none; }"
            )

            def _run_install():
                b_cancel.setEnabled(False)
                b_install.setEnabled(False)
                b_install.setText("Installing...")
                status_lbl.setText("Unpacking package into YuriUI...")
                status_lbl.show()
                QApplication.processEvents()
                try:
                    self._pending_pkg_version = pkg_ver
                    self._install_ypkg_file(str(pkg_path), fallback_name=pkg_name)
                finally:
                    self.close_system_modal()

            b_install.clicked.connect(_run_install)
            btn_row.addWidget(b_cancel, 1)
            btn_row.addWidget(b_install, 1)
            body.addLayout(btn_row)

        self.show_system_modal("Package Installer", build)

    def _install_ypkg_file(self, path: str, fallback_name=""):
        try:
            with open_ypkg_zip(path, "r") as zf:
                names = zf.namelist()
                manifest = {}
                if "manifest.ini" in names:
                    man_txt = zf.read("manifest.ini").decode("utf-8", errors="replace")
                    manifest = self._parse_ypkg_manifest(man_txt)

                cur_ver = self._ver_tuple(globals().get("YURIUI_VERSION", "26.0"))
                ver_range = manifest.get("supported_yuriui_versioms", manifest.get("supported_yuriui_versions", ""))
                if ver_range and "~" in ver_range:
                    min_s, max_s = [x.strip() for x in ver_range.split("~", 1)]
                    if min_s and cur_ver < self._ver_tuple(min_s):
                        self.show_toast("YuriStore", f"Requires YuriUI {min_s}+ (current {YURIUI_VERSION})")
                        return

                code = ""
                app_type = "html"
                if "runme.script" in names:
                    code = zf.read("runme.script").decode("utf-8", errors="replace")
                    low = code.lstrip().lower()
                    is_html = low.startswith("<!doctype") or low.startswith("<html") or (
                        low.startswith("<") and "class YuriApp" not in code
                    )
                    app_type = "html" if is_html else "qt6"
                else:
                    for cand in ("app.py", "code.ycide", "index.html", "game.html"):
                        if cand in names:
                            code = zf.read(cand).decode("utf-8", errors="replace")
                            app_type = "qt6" if cand == "app.py" else "html"
                            break

                if not code.strip():
                    self.show_toast("YuriStore", self.tr("store_no_code"))
                    return

                app_name = fallback_name or Path(path).stem
                if "name.txt" in names:
                    app_name = zf.read("name.txt").decode("utf-8", errors="replace").strip() or app_name

                app_id = f"app_{int(time.time() * 1000)}_{len(self.state['apps'])}"
                pkg_root = BASE_DIR / "installed_apps" / app_id
                pkg_root.mkdir(parents=True, exist_ok=True)
                (pkg_root / "Assests").mkdir(exist_ok=True)
                (pkg_root / "Libs").mkdir(exist_ok=True)
                (pkg_root / "Bins").mkdir(exist_ok=True)

                for member in names:
                    if member.endswith("/"):
                        (pkg_root / member).mkdir(parents=True, exist_ok=True)
                        continue
                    rel = Path(member)
                    if rel.is_absolute() or ".." in rel.parts:
                        continue
                    dest = pkg_root / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(zf.read(member))
                    if member.startswith("Bins/"):
                        try:
                            os.chmod(dest, dest.stat().st_mode | 0o111)
                        except Exception:
                            pass

                icon_path = ""
                icon_candidates = [
                    "Assests/icon.png",
                    "Assests/icon.svg",
                    "Assests/game_icon.svg",
                    "icon.png",
                    "icon.svg",
                    "game_icon.svg",
                ]
                for n in names:
                    if n.startswith("Assests/") and n.lower().endswith((".png", ".svg", ".jpg", ".webp")) and n not in icon_candidates:
                        icon_candidates.append(n)
                for ic in icon_candidates:
                    if ic in names:
                        out_ic = ICONS_DIR / f"{app_id}{Path(ic).suffix}"
                        out_ic.write_bytes(zf.read(ic))
                        icon_path = str(out_ic)
                        break

                app_ver = manifest.get("ver_of_app", manifest.get("ver", getattr(self, "_pending_pkg_version", "")))
                sup_devs = manifest.get("supported_devices", "tablet, pc, mobile, handheld")
                if not self._is_device_supported(sup_devs):
                    cur_dk = self._current_device_key()
                    self.show_toast("YuriStore", f"Warning: built for {sup_devs} (current: {cur_dk})")

            self.state["apps"] = [a for a in self.state["apps"] if a["name"] != app_name]
            self.state["apps"].append({
                "id": app_id,
                "name": app_name,
                "icon": icon_path,
                "type": app_type,
                "html": code,
                "version": app_ver,
                "pkg_dir": str(pkg_root),
                "assets_dir": str(pkg_root / "Assests"),
                "libs_dir": str(pkg_root / "Libs"),
                "bins_dir": str(pkg_root / "Bins"),
                "supported_devices": sup_devs,
                "supported_yuriui_versions": ver_range,
            })
            save_state(self.state)
            self.refresh_apps_grid()
            self.show_toast("YuriStore", self.tr("store_installed_toast", name=app_name))
        except Exception as exc:
            self.show_toast("YuriStore", self.tr("store_err_toast", err=exc))
    def _update_page_dots(self, cur_idx: int, total_pages: int):
        while self.page_dots_lay.count():
            it = self.page_dots_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for i in range(max(1, total_pages)):
            dot = QPushButton()
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            if i == cur_idx:
                dot.setFixedSize(20, 6)
                dot.setStyleSheet("background: rgba(255,255,255,0.95); border-radius: 3px; border: none;")
            else:
                dot.setFixedSize(6, 6)
                dot.setStyleSheet("background: rgba(255,255,255,0.40); border-radius: 3px; border: none;")
            dot.clicked.connect(lambda _, pi=i: self.apps_pager.go_to_page(pi, animate=True))
            self.page_dots_lay.addWidget(dot)

    def refresh_apps_grid(self):
        apps = self.state.get("apps", [])
        is_pc = getattr(self, "pc_mode", False) and self.W >= 700
        is_tab = getattr(self, "tablet_mode", False) and self.W >= 700
        is_desk = is_pc or is_tab
        if is_pc:
            rows = max(5, (self.H - 86) // 78)
            cols = 10
        elif is_tab:
            cols = 7 if self.W >= 1040 else 6
            rows = 3
        else:
            grid_key = str(self.state.get("app_grid", "4x5")).lower()
            cols, rows = (4, 6) if grid_key == "4x6" else ((5, 6) if grid_key == "5x6" else (4, 5))
        per_page = cols * rows
        total_pages = max(1, (len(apps) + per_page - 1) // per_page)
        compact = (not is_desk) and (self.H < 680 or rows >= 6)
        icon_scale = float(self.state.get("icon_scale", 1.0))
        base_bsz = 38 if is_pc else (66 if is_tab else (50 if compact else 62))
        box_w = 78 if is_pc else max(62, (self.W - (64 if is_tab else 28)) // cols)
        avail_h = max(320, self.H - (86 if is_pc else 220))
        box_h = max(64, avail_h // rows)
        max_icon_for_cell = max(24, min(box_w - 10, box_h - 24))
        bsz = max(24, min(max_icon_for_cell, int(round(base_bsz * icon_scale))))
        pages = []

        for p_idx in range(total_pages):
            page_w = QWidget()
            page_w.setStyleSheet("background: transparent;")
            grid = QGridLayout(page_w)
            grid.setContentsMargins(8, 4, 8, 4)
            grid.setHorizontalSpacing(4 if cols >= 5 else 6)
            grid.setVerticalSpacing(2 if rows >= 6 else (4 if compact else 6))
            grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            if is_pc:
                grid.setHorizontalSpacing(4)
                grid.setVerticalSpacing(4)
                grid.setColumnStretch(cols, 1)
            else:
                for col in range(cols):
                    grid.setColumnStretch(col, 1)

            chunk = apps[p_idx * per_page : (p_idx + 1) * per_page]
            for local_idx, app_info in enumerate(chunk):
                if is_pc:
                    r_pos = local_idx % rows
                    c_pos = local_idx // rows
                else:
                    r_pos = local_idx // cols
                    c_pos = local_idx % cols
                box = QWidget()
                box.setFixedSize(box_w, box_h)
                box.setStyleSheet("background: transparent;")
                lay = QVBoxLayout(box)
                lay.setContentsMargins(1, 1, 1, 1)
                lay.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
                lay.setSpacing(4 if rows >= 6 else (7 if compact else 9))

                btn = QPushButton()
                btn.setFixedSize(bsz, bsz)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                sp_ret = btn.sizePolicy()
                sp_ret.setRetainSizeWhenHidden(True)
                btn.setSizePolicy(sp_ret)
                ic = app_info.get("icon", "")
                if ic and os.path.exists(ic):
                    btn.setStyleSheet("background: transparent; border: none; padding: 0;")
                    btn.setIcon(QIcon(ic))
                    isz = bsz
                    btn.setIconSize(QSize(isz, isz))
                else:
                    btn.setStyleSheet("background: rgba(24,24,28,0.88); border-radius: 16px; border: 2px solid rgba(255,255,255,0.22); color: #fff; font-weight: bold;")
                    isz = max(14, bsz - 10)
                    btn.setText(app_info["name"][:2].upper())
                btn.pressed.connect(lambda b=btn, s=isz: b.setIconSize(QSize(max(12, s - 6), max(12, s - 6))))
                btn.released.connect(lambda b=btn, s=isz: b.setIconSize(QSize(s, s)))
                btn.clicked.connect(lambda _, a=app_info, b=btn: self.launch_app(a, b))

                lbl = QLabel(self.display_app_name(app_info))
                lbl.setWordWrap(True)
                lbl.setFixedWidth(box_w - 4)
                lbl.setFixedHeight(18 if rows >= 6 else (20 if compact else 24))
                lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
                f_pt = "10px" if cols >= 5 else "11px"
                lbl.setStyleSheet(f"color: #fff; font-size: {f_pt}; font-weight: bold; background: transparent;")
                lay.addWidget(btn, 0, Qt.AlignmentFlag.AlignHCenter)
                lay.addWidget(lbl, 0, Qt.AlignmentFlag.AlignHCenter)
                grid.addWidget(box, local_idx // cols, local_idx % cols, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
            pages.append(page_w)

        self.apps_pager.set_pages(pages)

    def refresh_settings_apps(self):
        if 'settings' not in getattr(self, '_built_views', set()):
            return
        while self.settings_apps_box.count():
            it = self.settings_apps_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for app_info in self.state.get("apps", []):
            row = QFrame()
            row.setStyleSheet("background: rgba(255,255,255,0.16); border-radius: 16px;")
            r_lay = QHBoxLayout(row)
            r_lay.addWidget(QLabel(self.display_app_name(app_info)))
            r_lay.addStretch()
            del_b = QPushButton(self.tr("app_delete"))
            del_b.clicked.connect(lambda _, aid=app_info["id"]: self.delete_app(aid))
            r_lay.addWidget(del_b)
            self.settings_apps_box.addWidget(row)

    def delete_app(self, app_id: str):
        self.kill_app_instance(f"app:{app_id}")
        self.state["apps"] = [a for a in self.state.get("apps", []) if a["id"] != app_id]
        save_state(self.state)
        self.refresh_apps_grid()
        self.refresh_settings_apps()
        if self.last_store_items:
            self._render_store_list()

    def _clear_native_widget(self):
        if self.native_widget is not None:
            self.app_layout.removeWidget(self.native_widget)
            self.native_widget.deleteLater()
            self.native_widget = None

    def launch_app(self, app_info: dict, source_widget: QWidget | None = None):
        aid = str(app_info.get("id", app_info.get("name", "0")))
        vkey = f"app:{aid}"

        # If this exact app is already running in background (or mid-close), resume it with state preserved!
        existing = self.app_views.get(vkey)
        if existing is not None:
            self.app_meta[vkey] = {"info": app_info, "btn": source_widget}
            self.animate_to_view(vkey, source_widget, app_id=aid)
            return

        dark = self.state.get("dark_theme", False)
        fg = "#f3f6ff" if dark else "#1b1c20"
        panel_bg = "#141824" if dark else "#dfe4ef"

        container = QFrame(self.canvas)
        container.setGeometry(0, 0, self.W, self.H)
        container.setStyleSheet(f"QFrame {{ background: {panel_bg}; color: {fg}; border-radius: 16px; }} QLabel {{ background: transparent; color: {fg}; }}")
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 0, 0, 0) if (getattr(self, 'xmb_mode', False) or getattr(self, 'pc_mode', False) or getattr(self, 'tablet_mode', False)) else c_lay.setContentsMargins(0, 42, 0, 40)
        container.hide()

        code_txt = app_info.get("html", "")
        is_qt6 = app_info.get("type") == "qt6" or "class YuriApp" in code_txt
        pkg_dir_str = str(app_info.get("pkg_dir", "") or "")
        if not pkg_dir_str and app_info.get("key"):
            cand_sys = BASE_DIR / "system_apps" / str(app_info["key"])
            if cand_sys.is_dir():
                pkg_dir_str = str(cand_sys)
        assets_dir_str = str(app_info.get("assets_dir") or (Path(pkg_dir_str) / "Assests" if pkg_dir_str else ""))
        libs_dir_str = str(app_info.get("libs_dir") or (Path(pkg_dir_str) / "Libs" if pkg_dir_str else ""))
        bins_dir_str = str(app_info.get("bins_dir") or (Path(pkg_dir_str) / "Bins" if pkg_dir_str else ""))

        if is_qt6:
            runme_file = (Path(pkg_dir_str) / "runme.script") if pkg_dir_str else (BASE_DIR / "main.py")
            if libs_dir_str and Path(libs_dir_str).is_dir() and libs_dir_str not in sys.path:
                sys.path.insert(0, libs_dir_str)
            ns = {
                "__file__": str(runme_file if runme_file.is_file() else (BASE_DIR / "main.py")),
                "APP_DIR": pkg_dir_str,
                "ASSETS_DIR": assets_dir_str,
                "LIBS_DIR": libs_dir_str,
                "BINS_DIR": bins_dir_str,
            }
            try:
                exec(compile(code_txt, app_info["name"], "exec"), ns)
                cls = ns.get("YuriApp")
                if cls:
                    api_obj = YuriNativeAPI(self)
                    api_obj.app_dir = pkg_dir_str
                    api_obj.assets_dir = assets_dir_str
                    api_obj.libs_dir = libs_dir_str
                    api_obj.bins_dir = bins_dir_str
                    api_obj.get_assets_dir = lambda _d=assets_dir_str: _d
                    api_obj.get_libs_dir = lambda _d=libs_dir_str: _d
                    api_obj.get_bins_dir = lambda _d=bins_dir_str: _d
                    nw = cls(api_obj, container)
                    container._yuri_native_widget = nw
                    c_lay.addWidget(nw)
                    self.app_views[vkey] = container
                    self.app_meta[vkey] = {"info": app_info, "btn": source_widget}
                    self.animate_to_view(vkey, source_widget, app_id=aid)
                    return
            except Exception as exc:
                container.deleteLater()
                self.show_toast("YuriUI", self.tr("qt6_err", err=exc))
                return

        if QWebEngineView is None or QWebChannel is None:
            container.deleteLater()
            self.show_toast("YuriUI", "Install PyQt6-WebEngine for HTML apps")
            return
        wv = QWebEngineView(container)
        try:
            from PyQt6.QtWebEngineCore import QWebEnginePage as _QWEPage, QWebEngineSettings as _QWESettings
            _ws = wv.settings()
            for _an in (
                "WebGLEnabled",
                "Accelerated2dCanvasEnabled",
                "FullScreenSupportEnabled",
                "LocalContentCanAccessFileUrls",
                "LocalContentCanAccessRemoteUrls",
                "JavascriptEnabled",
                "JavascriptCanAccessClipboard",
                "AllowRunningInsecureContent",
            ):
                _attr = getattr(_QWESettings.WebAttribute, _an, None)
                if _attr is not None:
                    _ws.setAttribute(_attr, True)
            if hasattr(_QWESettings.WebAttribute, "PlaybackRequiresUserGesture"):
                _ws.setAttribute(_QWESettings.WebAttribute.PlaybackRequiresUserGesture, False)
            _pg = wv.page()
            def _yuri_perm(_origin, _feat, _p=_pg):
                _p.setFeaturePermission(_origin, _feat, _QWEPage.PermissionPolicy.PermissionGrantedByUser)
            _pg.featurePermissionRequested.connect(_yuri_perm)
            def _yuri_fs(_req):
                _req.accept()
                if _req.toggleOn():
                    self.showFullScreen()
                else:
                    self.showNormal()
            _pg.fullScreenRequested.connect(_yuri_fs)
        except Exception:
            pass
        ch = QWebChannel(wv.page())
        br = YuriBridge(self)
        ch.registerObject("yuriBridge", br)
        wv.page().setWebChannel(ch)
        container._yuri_webview = wv
        container._yuri_channel = ch
        container._yuri_bridge = br
        c_lay.addWidget(wv)
        ui_m = getattr(self, "ui_mode", "mobile")
        has_pad = bool(hasattr(self, "gamepad") and self.gamepad.is_connected())
        _yuri_dev = "handheld" if ui_m == "xmb" else (ui_m if ui_m in ("pc", "tablet", "mobile") else "mobile")
        mode_js = (
            f"window.YURI_UI_MODE={json.dumps(ui_m)};"
            f"window.YURI_DEVICE={json.dumps(_yuri_dev)};"
            f"window.YURI_IS_PC={json.dumps(ui_m == 'pc')};"
            f"window.YURI_IS_TABLET={json.dumps(ui_m == 'tablet')};"
            f"window.YURI_IS_CONSOLE={json.dumps(ui_m == 'xmb')};"
            f"window.YURI_HAS_GAMEPAD={json.dumps(has_pad)};"
            "document.documentElement.dataset.yuriMode=window.YURI_UI_MODE;"
        )
        inject = f"<script>{mode_js}{BRIDGE_PRELOAD_JS}</script>"
        html = code_txt.replace("<head>", "<head>" + inject, 1) if "<head>" in code_txt else (inject + code_txt)
        if pkg_dir_str and Path(pkg_dir_str).is_dir():
            wv.setHtml(html, QUrl.fromLocalFile(str(Path(pkg_dir_str).resolve()) + "/"))
        else:
            wv.setHtml(html)
        self.app_views[vkey] = container
        self.app_meta[vkey] = {"info": app_info, "btn": source_widget}
        self.animate_to_view(vkey, source_widget, app_id=aid)

    def _resolve_pad_target(self, gpos: QPoint):
        target = QApplication.widgetAt(gpos)
        if target is None:
            return None
        fp = target.focusProxy()
        if fp is not None and fp.isVisible():
            return fp
        return target

    def _on_gamepad_mouse(self, dx: float, dy: float):
        if self.current_view == "home" or not hasattr(self, "pad_cursor"):
            return
        cur = self._active_target_widget()
        nw = getattr(cur, "_yuri_native_widget", None) if cur else None
        if nw is not None and hasattr(nw, "on_gamepad_look"):
            try:
                if nw.on_gamepad_look(dx, dy):
                    return
            except Exception:
                pass
        nx = max(0, min(self.W - 8, int(self.pad_cursor_pos.x() + dx)))
        ny = max(0, min(self.H - 8, int(self.pad_cursor_pos.y() + dy)))
        self.pad_cursor_pos = QPoint(nx, ny)
        self.pad_cursor.move(nx, ny)
        if not self.pad_cursor.isVisible():
            self.pad_cursor.show()
        self.pad_cursor.raise_()
        gpos = self.canvas.mapToGlobal(self.pad_cursor_pos)
        target = self._resolve_pad_target(gpos)
        if target is not None:
            lpos = target.mapFromGlobal(gpos)
            try:
                ev_mv = QMouseEvent(
                    QEvent.Type.MouseMove,
                    QPointF(lpos),
                    QPointF(gpos),
                    Qt.MouseButton.NoButton,
                    Qt.MouseButton.NoButton,
                    Qt.KeyboardModifier.NoModifier,
                )
                QApplication.postEvent(target, ev_mv)
            except Exception:
                pass

    def _dispatch_pad_click(self):
        if self.current_view == "home" or not hasattr(self, "pad_cursor"):
            return
        gpos = self.canvas.mapToGlobal(self.pad_cursor_pos)
        raw_target = QApplication.widgetAt(gpos)
        if raw_target is None:
            return
        # Direct click for any Qt button / custom button ancestor
        w = raw_target
        while w is not None and w is not self.canvas:
            if isinstance(w, QAbstractButton):
                try:
                    w.click()
                    return
                except Exception:
                    break
            w = w.parentWidget()
        target = self._resolve_pad_target(gpos) or raw_target
        lpos = target.mapFromGlobal(gpos)
        try:
            target.setFocus()
            ev_down = QMouseEvent(
                QEvent.Type.MouseButtonPress,
                QPointF(lpos),
                QPointF(gpos),
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            ev_up = QMouseEvent(
                QEvent.Type.MouseButtonRelease,
                QPointF(lpos),
                QPointF(gpos),
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
            )
            QApplication.sendEvent(target, ev_down)
            QApplication.sendEvent(target, ev_up)
        except Exception:
            pass

    def _on_gamepad_action(self, act: str):
        if getattr(self, "xmb_mode", False):
            if getattr(self, "_xmb_menu_overlay", None) is not None:
                if act in ("back", "menu", "start", "guide", "home"):
                    self._close_xmb_menu()
                elif act == "up":
                    self._xmb_menu_move(-1)
                elif act == "down":
                    self._xmb_menu_move(1)
                elif act in ("confirm", "click"):
                    self._xmb_menu_activate()
                return
            if act in ("menu", "start", "guide"):
                self._toggle_xmb_menu()
                return
        if act == "home":
            if self.xmb_mode and self.current_view != "home":
                self.gesture_go_home()
            else:
                self.toggle_xmb_mode()
            return
        if self.current_view != "home":
            if act == "back":
                self.gesture_go_home()
                return
            cur = self._active_target_widget()
            nw = getattr(cur, "_yuri_native_widget", None) if cur else None
            if nw is not None and hasattr(nw, "on_gamepad_action"):
                try:
                    if nw.on_gamepad_action(act):
                        return
                except Exception:
                    pass
            if act in ("confirm", "click"):
                self._dispatch_pad_click()
            elif act in ("up", "down", "left", "right"):
                cur = self._active_target_widget()
                wv = getattr(cur, "_yuri_webview", None) if cur else None
                tgt = (wv.focusProxy() or wv) if wv is not None else (getattr(cur, "_yuri_native_widget", None) or cur)
                kmap = {
                    "up": (Qt.Key.Key_W, "w"),
                    "down": (Qt.Key.Key_S, "s"),
                    "left": (Qt.Key.Key_A, "a"),
                    "right": (Qt.Key.Key_D, "d"),
                }
                if tgt is not None and act in kmap:
                    qk, ch = kmap[act]
                    try:
                        QApplication.sendEvent(tgt, QKeyEvent(QEvent.Type.KeyPress, qk, Qt.KeyboardModifier.NoModifier, ch))
                        QApplication.sendEvent(tgt, QKeyEvent(QEvent.Type.KeyRelease, qk, Qt.KeyboardModifier.NoModifier, ch))
                    except Exception:
                        pass
            return
        if not self.xmb_mode:
            return
        if act == "left":
            self.xmb_view.move_cat(-1)
        elif act == "right":
            self.xmb_view.move_cat(1)
        elif act == "up":
            self.xmb_view.move_item(-1)
        elif act == "down":
            self.xmb_view.move_item(1)
        elif act == "confirm":
            self.xmb_view.activate_selected()

    def _pc_active_win_rect(self) -> QRect:
        if getattr(self, "pc_win_maximized", False):
            return QRect(0, 0, self.W, max(240, self.H - 46))
        g = getattr(self, "pc_win_geo", None)
        if g is None or g.width() < 320 or g.height() < 240:
            ww = min(960, max(540, self.W - 80))
            wh = min(560, max(380, self.H - 96))
            g = QRect((self.W - ww) // 2, max(16, (self.H - 46 - wh) // 2), ww, wh)
            self.pc_win_geo = g
        return g

    def _view_end_geo(self) -> QRect:
        if getattr(self, "pc_mode", False) and not getattr(self, "xmb_mode", False):
            wg = self._pc_active_win_rect()
            return QRect(wg.x(), wg.y() + 34, wg.width(), max(200, wg.height() - 34))
        if getattr(self, "tablet_mode", False) and not getattr(self, "xmb_mode", False):
            return QRect(0, 40, self.W, max(200, self.H - 40 - 44))
        return QRect(0, 0, self.W, self.H)

    def _pc_view_meta(self, vn: str):
        title_map = {
            "settings": self.tr("set_title"),
            "store": "YuriStore",
            "runpy": "RunPy",
            "wallet": self.tr("wallet_title"),
        }
        icon_map = {
            "settings": str(ICONS_DIR / "dock_settings.svg"),
            "store": str(ICONS_DIR / "dock_store.svg"),
            "wallet": str(ICONS_DIR / "dock_wallet.svg"),
        }
        if vn in title_map:
            return title_map[vn], icon_map.get(vn, "")
        if vn.startswith("app:"):
            aid_key = vn[4:]
            for a in self.state.get("apps", []):
                if str(a.get("id", "")) == aid_key:
                    return self.display_app_name(a), str(a.get("icon", ""))
        return vn or "App", ""

    def _refresh_win_taskbar_apps(self):
        if not hasattr(self, "win_tb_apps_lay"):
            return
        while self.win_tb_apps_lay.count():
            it = self.win_tb_apps_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        open_vs = list(getattr(self, "pc_open_views", []))
        if not open_vs:
            return
        avail_w = max(180, self.W - 520)
        compact = (len(open_vs) * 145) > avail_w
        for vn in open_vs:
            title, ic_path = self._pc_view_meta(vn)
            is_cur = (vn == self.current_view)
            btn = QPushButton("" if compact else title)
            btn.setToolTip(title)
            if compact:
                btn.setFixedSize(36, 36)
            else:
                btn.setFixedHeight(36)
                btn.setMaximumWidth(148)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if ic_path and os.path.exists(ic_path):
                btn.setIcon(QIcon(ic_path))
                btn.setIconSize(QSize(18, 18))
            elif compact:
                btn.setText(title[:2].upper())
            bg = "rgba(255,255,255,0.18)" if is_cur else "rgba(255,255,255,0.07)"
            bdr = "border-bottom: 2px solid #60a5fa;" if is_cur else "border-bottom: 2px solid rgba(255,255,255,0.28);"
            pad = "padding: 0;" if compact else "padding: 0 10px;"
            btn.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: #f8fafc; border-radius: 6px; {pad} "
                f"font-weight: 600; font-size: 11px; border: none; {bdr} }}"
                f"QPushButton:hover {{ background: rgba(255,255,255,0.22); }}"
            )
            btn.clicked.connect(lambda _, v=vn: self._pc_taskbar_toggle_view(v))
            self.win_tb_apps_lay.addWidget(btn)

    def _pc_taskbar_toggle_view(self, vn: str):
        if hasattr(self, "win_start_menu"):
            self.win_start_menu.hide()
        if vn == self.current_view:
            self._pc_minimize_active()
            return
        if vn.startswith("app:"):
            aid = vn[4:]
            for a in self.state.get("apps", []):
                if str(a.get("id", "")) == aid:
                    self.launch_app(a, None)
                    return
        else:
            self.animate_to_view(vn, None)

    def _pc_minimize_active(self):
        if self.current_view == "home":
            return
        cur = self._active_target_widget()
        if cur:
            self._pause_bg_timers(cur)
            cur.hide()
        self.current_view = "home"
        self.current_app_id = ""
        self.pc_win_bar.hide()
        self.home_view.show()
        self.win_taskbar.show()
        self.win_taskbar.raise_()
        self._refresh_win_taskbar_apps()

    def _pc_close_active(self):
        vn = self.current_view
        if vn == "home":
            return
        if vn in getattr(self, "pc_open_views", []):
            self.pc_open_views.remove(vn)
        if vn.startswith("app:"):
            self.kill_app_instance(vn)
        else:
            cur = self._active_target_widget()
            if cur:
                cur.hide()
        self.current_view = "home"
        self.current_app_id = ""
        self.pc_win_bar.hide()
        self.home_view.show()
        self.win_taskbar.show()
        self.win_taskbar.raise_()
        self._refresh_win_taskbar_apps()

    def _pc_toggle_maximize(self):
        if not getattr(self, "pc_mode", False) or self.current_view == "home":
            return
        self.pc_win_maximized = not getattr(self, "pc_win_maximized", False)
        wg = self._pc_active_win_rect()
        self.pc_win_bar.setGeometry(wg.x(), wg.y(), wg.width(), 34)
        cur = self._active_target_widget()
        if cur:
            cgeo = self._view_end_geo()
            cur.setGeometry(cgeo)
            wv = getattr(cur, "_yuri_webview", None)
            if wv is not None and wv.isVisible():
                wv.setGeometry(0, 0, cur.width(), cur.height())
        self.pc_win_bar.raise_()
        self.win_taskbar.raise_()

    def _pc_bar_press(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not getattr(self, "pc_win_maximized", False):
            self._pc_drag_off = event.globalPosition().toPoint() - self.pc_win_bar.pos()

    def _pc_bar_move(self, event):
        if getattr(self, "_pc_drag_off", None) is None or getattr(self, "pc_win_maximized", False):
            return
        np = event.globalPosition().toPoint() - self._pc_drag_off
        wg = self._pc_active_win_rect()
        nx = max(0, min(self.W - wg.width(), np.x()))
        ny = max(0, min(self.H - 46 - wg.height(), np.y()))
        self.pc_win_geo = QRect(nx, ny, wg.width(), wg.height())
        self.pc_win_bar.move(nx, ny)
        cur = self._active_target_widget()
        if cur:
            cur.move(nx, ny + 34)
        self.pc_win_bar.raise_()
        self.win_taskbar.raise_()

    def _pc_bar_release(self, event):
        self._pc_drag_off = None

    def _launch_app_by_key(self, key_id: str):
        for a in self.state.get("apps", []):
            if str(a.get("id", "")).lower() == key_id.lower():
                self.launch_app(a, None)
                return

    def _populate_win_start_menu(self):
        if not hasattr(self, "win_start_grid"):
            return
        while self.win_start_grid.count():
            it = self.win_start_grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        q = self.win_start_search.text().strip().lower() if hasattr(self, "win_start_search") else ""
        slot = 0
        if not q or "store" in q or "yuristore" in q or "магазин" in q:
            st_btn = QPushButton("YuriStore")
            st_btn.setFixedHeight(46)
            st_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            st_btn.setStyleSheet("QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(76,102,245,0.65), stop:1 rgba(56,226,199,0.55)); color: #f8fafc; border-radius: 6px; padding: 0 10px; font-weight: 700; font-size: 11px; text-align: left; border: 1px solid rgba(255,255,255,0.22); } QPushButton:hover { background: rgba(76,102,245,0.85); }")
            st_btn.clicked.connect(lambda: (self.win_start_menu.hide(), self.animate_to_view("store", self.win_tb_store)))
            self.win_start_grid.addWidget(st_btn, 0, 0)
            slot = 1
        apps = [a for a in self.state.get("apps", []) if not q or q in self.display_app_name(a).lower()]
        for idx, a in enumerate(apps, start=slot):
            name = self.display_app_name(a)
            btn = QPushButton(name)
            btn.setFixedHeight(46)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            ic = a.get("icon", "")
            if ic and os.path.exists(ic):
                btn.setIcon(QIcon(ic))
                btn.setIconSize(QSize(24, 24))
            btn.setStyleSheet("QPushButton { background: rgba(255,255,255,0.06); color: #f8fafc; border-radius: 6px; padding: 0 10px; font-weight: 600; font-size: 11px; text-align: left; border: none; } QPushButton:hover { background: rgba(255,255,255,0.16); }")
            btn.clicked.connect(lambda _, app_obj=a: (self.win_start_menu.hide(), self.launch_app(app_obj, None)))
            self.win_start_grid.addWidget(btn, idx // 3, idx % 3)

    def toggle_win_start_menu(self):
        if not hasattr(self, "win_start_menu"):
            return
        if self.win_start_menu.isVisible():
            self.win_start_menu.hide()
            return
        self._populate_win_start_menu()
        sw = min(560, self.W - 32)
        sh = min(440, self.H - 80)
        self.win_start_menu.setGeometry(10, max(16, self.H - 46 - sh - 8), sw, sh)
        self.win_start_menu.show()
        self.win_start_menu.raise_()
        self.win_taskbar.raise_()

    def _refresh_ui_mode_btns(self):
        btns = getattr(self, "hs_uimode_btns", {})
        if not btns:
            return
        cur = getattr(self, "ui_mode", "mobile")
        for k, b in btns.items():
            act = (k == cur)
            b.setStyleSheet(
                "background: #4c66f5; color: #fff; border-radius: 14px; font-weight: bold;"
                if act else
                "background: rgba(255,255,255,0.14); border-radius: 14px; font-weight: bold;"
            )

    def _yurios_layout_control_center(self):
        w = max(1, int(getattr(self, "W", self.width() or 1)))
        h = max(1, int(getattr(self, "H", self.height() or 1)))
        mode = str(getattr(self, "ui_mode", "mobile") or "mobile").lower()
        top_pad = 44
        avail_h = max(240, h - top_pad - 16)
        if mode in ("pc", "desktop", "tablet") or w >= 900:
            panel_w = min(420, max(320, int(w * 0.34)))
            panel_h = min(avail_h, max(420, int(h * 0.78)))
            x = max(12, w - panel_w - 16)
            y = top_pad
        else:
            panel_w = min(w - 24, 460)
            panel_h = min(avail_h, max(380, int(h * 0.82)))
            x = max(12, (w - panel_w) // 2)
            y = top_pad
        cc = getattr(self, "cc_panel", None) or getattr(self, "control_center", None)
        if cc is not None:
            try:
                cc.setGeometry(x, y, panel_w, panel_h)
            except Exception:
                pass
        # Keep status_bar and clock_lbl above overlays so notification handle always works
        try:
            if hasattr(self, "status_bar") and self.status_bar.isVisible():
                self.status_bar.raise_()
            if hasattr(self, "clock_lbl"):
                self.clock_lbl.raise_()
        except Exception:
            pass

    def _apply_shell_geometry(self):
        self._yurios_layout_control_center()
        scr = QApplication.primaryScreen()
        if self.is_yurios:
            geom = scr.geometry() if scr else QRect(0, 0, 1280, 720)
            self.W = max(420, geom.width())
            self.H = max(480, geom.height())
        elif self.xmb_mode or self.desktop_mode:
            avail = scr.availableGeometry() if scr else QRect(0, 0, 1280, 720)
            self.W = min(1280, max(720, avail.width() - 40))
            self.H = min(720, max(480, avail.height() - 60))
            self.setFixedSize(self.W, self.H)
        else:
            avail = scr.availableGeometry() if scr else QRect(0, 0, 1280, 800)
            self.H = min(740, max(560, avail.height() - 60))
            self.W = 420 if self.H <= 740 else 460
            self.setFixedSize(self.W, self.H)

        self.canvas.setGeometry(0, 0, self.W, self.H)
        if self.pc_mode:
            self.home_view.setGeometry(0, 10, self.W, max(200, self.H - 58))
        elif self.tablet_mode:
            self.home_view.setGeometry(0, 40, self.W, max(200, self.H - 84))
        else:
            self.home_view.setGeometry(0, 40, self.W, max(200, self.H - 68))
        self.xmb_view.setGeometry(0, 0, self.W, self.H)
        end_geo = self._view_end_geo()
        for v in (self.wallet_view, self.store_view, self.settings_view, self.app_view):
            v.setGeometry(end_geo)
        for av in getattr(self, "app_views", {}).values():
            av.setGeometry(end_geo)
        for ov in (self.modal_overlay, self.cc_overlay, self.recents_overlay, self.nc_overlay, self.setup_view, self.lock_overlay, self.pin_setup_overlay):
            ov.setGeometry(0, 0, self.W, self.H)
        if hasattr(self, "rec_panel"):
            self.rec_panel.setGeometry(12, 44, self.W - 24, self.H - 86)
        sb_h = max(24, int(self.dpi_cfg.get("sb_height", 40)))
        self.status_bar.setGeometry(0, 0, self.W, sb_h)
        gp_h = max(20, int(self.dpi_cfg.get("gesture_bar_h", 38)))
        self.gesture_pill.setGeometry(0, self.H - gp_h, self.W, gp_h)
        self.pc_win_bar.setGeometry(0, 0, self.W, 38)
        self.win_taskbar.setGeometry(0, self.H - 46, self.W, 46)
        self.android_nav_bar.setGeometry(0, self.H - 44, self.W, 44)
        self.osk.setGeometry(6, self.H - 234, self.W - 12, 194)
        self.vol_hud.setGeometry(self.W - 52, (self.H - 160) // 2, 40, 160)
        if hasattr(self, "dock_widget"):
            self.dock_widget.setVisible(not self.pc_mode)
            self.dock_widget.setFixedWidth(min(400, self.W - 20))
        if hasattr(self, "home_widget"):
            self.home_widget.setVisible(not self.pc_mode)
        self.refresh_apps_grid()

    def _sync_x11_cursor_visibility(self, mode: str | None = None):
        try:
            import os, shutil, subprocess
            is_yurios = bool(getattr(self, "is_yurios", False))
            cur_mode = (mode or getattr(self, "ui_mode", "mobile") or "mobile").lower()
            if cur_mode == "desktop":
                cur_mode = "pc"
            hide_cursor = is_yurios and (cur_mode in ("mobile", "tablet", "xmb"))

            # Qt-level cursor control
            if hide_cursor:
                QApplication.setOverrideCursor(Qt.CursorShape.BlankCursor)
                self._qt_cursor_hidden = True
                self.setCursor(Qt.CursorShape.BlankCursor)
                if hasattr(self, "canvas"):
                    self.canvas.setCursor(Qt.CursorShape.BlankCursor)
            else:
                while getattr(self, "_qt_cursor_hidden", False) and QApplication.overrideCursor() is not None:
                    QApplication.restoreOverrideCursor()
                    if QApplication.overrideCursor() is None:
                        break
                self._qt_cursor_hidden = False
                self.unsetCursor()
                if hasattr(self, "canvas"):
                    self.canvas.unsetCursor()

            # X11 root cursor control when running under X11 (DISPLAY set, no Wayland)
            display = os.environ.get("DISPLAY", "")
            wayland = os.environ.get("WAYLAND_DISPLAY", "")
            if display and not wayland:
                if hide_cursor:
                    if shutil.which("unclutter"):
                        subprocess.Popen(
                            ["unclutter", "-idle", "0", "-root"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        )
                    elif shutil.which("xsetroot"):
                        subprocess.Popen(
                            ["xsetroot", "-cursor_name", "none"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        )
                else:
                    if shutil.which("xsetroot"):
                        subprocess.Popen(
                            ["xsetroot", "-cursor_name", "left_ptr"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        )
        except Exception:
            pass

    def set_ui_mode(self, mode: str):
        mode = str(mode).lower()
        if mode == "desktop":
            mode = "pc"
        if mode not in ("mobile", "tablet", "pc", "xmb"):
            mode = "mobile"
        if self.current_view != "home":
            self.gesture_go_home()
        if hasattr(self, "win_start_menu"):
            self.win_start_menu.hide()
        self.ui_mode = mode
        self.xmb_mode = (mode == "xmb")
        self.pc_mode = (mode == "pc")
        self.tablet_mode = (mode == "tablet")
        self.desktop_mode = (self.pc_mode or self.tablet_mode)
        self.state["xmb_mode"] = self.xmb_mode
        self.state["pc_mode"] = self.pc_mode
        self.state["tablet_mode"] = self.tablet_mode
        self.state["desktop_mode"] = self.desktop_mode
        save_state(self.state)

        dark = bool(self.state.get("dark_theme", False))
        base_bg = "#141824" if dark else "#dfe4ef"
        for _v, _obj in (
            (getattr(self, "settings_view", None), "SettingsBaseView"),
            (getattr(self, "wallet_view", None), "WalletBaseView"),
            (getattr(self, "store_view", None), "StoreBaseView"),
        ):
            if _v is not None:
                _v.setObjectName(_obj)
                _v.setAutoFillBackground(True)
                _v.setStyleSheet(f"QFrame#{_obj} {{ background: {base_bg}; }}")

        self._apply_shell_geometry()
        if self.xmb_mode:
            self.home_view.hide()
            self.status_bar.hide()
            self.gesture_pill.hide()
            self.pc_win_bar.hide()
            self.win_taskbar.hide()
            self.android_nav_bar.hide()
            if self.cc_open:
                self.close_cc()
            if self.nc_open:
                self.close_nc()
            self.xmb_view.refresh_catalog()
            self.xmb_view.set_paused(False)
            self.xmb_view.show()
            self.xmb_view.raise_()
            self.xmb_view.setFocus()
        else:
            self.xmb_view.set_paused(True)
            self.xmb_view.hide()
            if hasattr(self, "pad_cursor"):
                self.pad_cursor.hide()
            self.pc_win_bar.hide()
            self.home_view.show()
            if self.pc_mode:
                self.status_bar.hide()
                self.gesture_pill.hide()
                self.android_nav_bar.hide()
                self.win_taskbar.show()
                self.win_taskbar.raise_()
            elif self.tablet_mode:
                self.win_taskbar.hide()
                self.gesture_pill.hide()
                self.status_bar.show()
                self.status_bar.raise_()
                self.android_nav_bar.show()
                self.android_nav_bar.raise_()
            else:
                self.win_taskbar.hide()
                self.android_nav_bar.hide()
                self.status_bar.show()
                self.status_bar.raise_()
                self.gesture_pill.show()
                self.gesture_pill.raise_()
        self._refresh_ui_mode_btns()

    def toggle_desktop_mode(self, enable: bool | None = None):
        target = (not getattr(self, "pc_mode", False)) if enable is None else bool(enable)
        self.set_ui_mode("pc" if target else "mobile")

    def toggle_tablet_mode(self, enable: bool | None = None):
        target = (not getattr(self, "tablet_mode", False)) if enable is None else bool(enable)
        self.set_ui_mode("tablet" if target else "mobile")

    def toggle_xmb_mode(self, enable: bool | None = None):
        target_mode = (not self.xmb_mode) if enable is None else bool(enable)
        self.set_ui_mode("xmb" if target_mode else "mobile")

    def _close_xmb_menu(self):
        ov = getattr(self, "_xmb_menu_overlay", None)
        if ov is not None:
            try:
                ov.hide()
                ov.deleteLater()
            except Exception:
                pass
            self._xmb_menu_overlay = None
        self._xmb_menu_buttons = []
        self._xmb_menu_idx = 0

    def _xmb_menu_move(self, delta: int):
        btns = getattr(self, "_xmb_menu_buttons", [])
        if not btns:
            return
        self._xmb_menu_idx = (getattr(self, "_xmb_menu_idx", 0) + delta) % len(btns)
        for i, b in enumerate(btns):
            sel = (i == self._xmb_menu_idx)
            b.setProperty("xmb_sel", sel)
            if sel:
                b.setStyleSheet(
                    "QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); "
                    "color: #ffffff; border: 1px solid rgba(255,255,255,0.45); border-radius: 14px; "
                    "padding: 10px 16px; text-align: left; font-size: 13px; font-weight: bold; }"
                )
            else:
                b.setStyleSheet(
                    "QPushButton { background: rgba(255,255,255,0.08); color: #e2e8f0; "
                    "border: 1px solid rgba(255,255,255,0.14); border-radius: 14px; "
                    "padding: 10px 16px; text-align: left; font-size: 13px; font-weight: 500; }"
                    "QPushButton:hover { background: rgba(255,255,255,0.16); color: #ffffff; }"
                )

    def _xmb_menu_activate(self):
        btns = getattr(self, "_xmb_menu_buttons", [])
        if not btns:
            return
        idx = getattr(self, "_xmb_menu_idx", 0) % len(btns)
        btns[idx].click()

    def _toggle_xmb_menu(self):
        if getattr(self, "_xmb_menu_overlay", None) is not None:
            self._close_xmb_menu()
            return
        parent_w = getattr(self, "canvas", self)
        ov = QFrame(parent_w)
        ov.setGeometry(0, 0, parent_w.width(), parent_w.height())
        ov.setStyleSheet("QFrame { background: rgba(6, 10, 18, 0.72); border: none; }")

        root_lay = QVBoxLayout(ov)
        root_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame(ov)
        card.setFixedWidth(min(360, max(260, parent_w.width() - 48)))
        card.setStyleSheet(
            "QFrame { background: rgba(16, 22, 36, 0.96); "
            "border: 1px solid rgba(255,255,255,0.20); border-radius: 22px; }"
        )
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)

        hdr = QLabel("YuriUI Menu")
        hdr.setStyleSheet("color: #ffffff; font-size: 18px; font-weight: bold; background: transparent; border: none;")
        lay.addWidget(hdr)

        btns = []
        vkey = self.current_view
        has_game = (vkey != "home")
        if has_game:
            meta = self.app_meta.get(vkey, {})
            g_info = meta.get("info", {})
            g_btn = meta.get("btn", None)
            g_name = str(g_info.get("name") or vkey)

            cat_lbl = QLabel(f"Current Game  -  {g_name}")
            cat_lbl.setStyleSheet("color: #38e2c7; font-size: 11px; font-weight: bold; letter-spacing: 0.6px; background: transparent; border: none; padding-top: 4px;")
            lay.addWidget(cat_lbl)

            def _do_close(_=False):
                self._close_xmb_menu()
                self.gesture_go_home()

            def _do_fully_close(_=False, _vk=vkey):
                self._close_xmb_menu()
                try:
                    self.kill_app_instance(_vk)
                except Exception:
                    self.gesture_go_home()

            def _do_restart(_=False, _vk=vkey, _info=dict(g_info), _src=g_btn):
                self._close_xmb_menu()
                try:
                    self.kill_app_instance(_vk)
                except Exception:
                    pass
                QTimer.singleShot(80, lambda: self.launch_app(_info, _src))

            for label, cb in (
                ("Close", _do_close),
                ("Fully close", _do_fully_close),
                ("Restart", _do_restart),
            ):
                b = QPushButton(label)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(cb)
                lay.addWidget(b)
                btns.append(b)

        sys_lbl = QLabel("System")
        sys_lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: bold; letter-spacing: 0.6px; background: transparent; border: none; padding-top: 6px;")
        lay.addWidget(sys_lbl)

        b_resume = QPushButton("Resume" if has_game else "Close Menu")
        b_resume.setCursor(Qt.CursorShape.PointingHandCursor)
        b_resume.clicked.connect(lambda _=False: self._close_xmb_menu())
        lay.addWidget(b_resume)
        btns.append(b_resume)

        root_lay.addWidget(card)
        ov.show()
        ov.raise_()
        self._xmb_menu_overlay = ov
        self._xmb_menu_buttons = btns
        self._xmb_menu_idx = 0
        self._xmb_menu_move(0)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_F10:
            self.toggle_xmb_mode()
            event.accept()
            return
        if key == Qt.Key.Key_F11:
            self.toggle_desktop_mode()
            event.accept()
            return
        if key == Qt.Key.Key_F12:
            self.toggle_tablet_mode()
            event.accept()
            return
        if getattr(self, "xmb_mode", False):
            if getattr(self, "_xmb_menu_overlay", None) is not None:
                if key in (Qt.Key.Key_Escape, Qt.Key.Key_Backspace, Qt.Key.Key_Menu, Qt.Key.Key_F1):
                    self._close_xmb_menu()
                    event.accept()
                    return
                if key in (Qt.Key.Key_Up, Qt.Key.Key_W):
                    self._xmb_menu_move(-1)
                    event.accept()
                    return
                if key in (Qt.Key.Key_Down, Qt.Key.Key_S):
                    self._xmb_menu_move(1)
                    event.accept()
                    return
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_Z):
                    self._xmb_menu_activate()
                    event.accept()
                    return
                event.accept()
                return
            if key in (Qt.Key.Key_Menu, Qt.Key.Key_F1) or (self.current_view == "home" and key == Qt.Key.Key_M):
                self._toggle_xmb_menu()
                event.accept()
                return
            if self.current_view != "home":
                if key in (Qt.Key.Key_Escape, Qt.Key.Key_Backspace):
                    self.gesture_go_home()
                    event.accept()
                    return
            else:
                if key in (Qt.Key.Key_Left, Qt.Key.Key_A):
                    self.xmb_view.move_cat(-1)
                    event.accept()
                    return
                if key in (Qt.Key.Key_Right, Qt.Key.Key_D):
                    self.xmb_view.move_cat(1)
                    event.accept()
                    return
                if key in (Qt.Key.Key_Up, Qt.Key.Key_W):
                    self.xmb_view.move_item(-1)
                    event.accept()
                    return
                if key in (Qt.Key.Key_Down, Qt.Key.Key_S):
                    self.xmb_view.move_item(1)
                    event.accept()
                    return
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_Z):
                    self.xmb_view.activate_selected()
                    event.accept()
                    return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        if hasattr(self, "gamepad"):
            try:
                self.gamepad.stop()
            except Exception:
                pass
        if hasattr(self, "_save_timer") and self._save_timer.isActive():
            self._save_timer.stop()
            save_state(self.state)
        for vk in list(self.app_views.keys()):
            try:
                self.kill_app_instance(vk)
            except Exception:
                pass
        for w in list(self.workers):
            try:
                w.quit()
                w.wait(350)
            except Exception:
                pass
        super().closeEvent(event)


def _yuriui_get_yfs_root() -> Path:
    yfs = (DATA_DIR / "YFS").resolve(strict=False)
    yfs.mkdir(parents=True, exist_ok=True)
    for sub in ("Documents", "Downloads", "Music", "Pictures", "System"):
        (yfs / sub).mkdir(exist_ok=True)
    return yfs


def _yuriui_is_inside_yfs(candidate: Path, yfs_root: Path) -> bool:
    try:
        resolved = candidate.resolve(strict=False)
        root_res = yfs_root.resolve(strict=False)
        return resolved == root_res or resolved.is_relative_to(root_res)
    except Exception:
        return False


def _yuriui_parse_anim_config_file(cfg_path: Path, yfs_root: Path) -> dict:
    if not _yuriui_is_inside_yfs(cfg_path, yfs_root) or not cfg_path.is_file():
        raise ValueError("Access denied: file is outside YFS")
    raw = cfg_path.read_text(encoding="utf-8", errors="ignore").strip()
    if not raw:
        raise ValueError("File is empty")
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and parsed:
            return parsed
    except Exception:
        pass
    result = {}
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("//") or s.startswith("#") or s in ("{", "}"):
            continue
        m = re.match(r'^["\']?([A-Za-z_][A-Za-z0-9_]*)["\']?\s*[:=]\s*(.+?)\s*,?\s*$', s)
        if not m:
            continue
        key = m.group(1)
        val_s = m.group(2).strip().rstrip(",").strip()
        if (val_s.startswith('"') and val_s.endswith('"')) or (val_s.startswith("'") and val_s.endswith("'")):
            result[key] = val_s[1:-1]
        elif val_s.lower() == "true":
            result[key] = True
        elif val_s.lower() == "false":
            result[key] = False
        else:
            try:
                num = float(val_s)
                result[key] = int(num) if num.is_integer() and "." not in val_s else num
            except Exception:
                result[key] = val_s
    if not result:
        raise ValueError("No valid animation parameters found")
    return result


def _yuriui_close_yfs_config_picker(window_obj):
    ov = getattr(window_obj, "_yfs_picker_overlay", None)
    if ov is not None:
        try:
            ov.hide()
            ov.deleteLater()
        except Exception:
            pass
        window_obj._yfs_picker_overlay = None


def _yuriui_open_yfs_config_picker(window_obj, on_selected):
    """Sandboxed YuriUI file explorer strictly restricted to DATA_DIR/YFS."""
    _yuriui_close_yfs_config_picker(window_obj)
    yfs_root = _yuriui_get_yfs_root()
    state = {"cur_dir": yfs_root, "selected_file": None}

    host = getattr(window_obj, "canvas", None) or window_obj
    hw = max(320, host.width())
    hh = max(400, host.height())
    top_pad = 40 if hasattr(window_obj, "status_bar") and window_obj.status_bar.isVisible() else 12
    bot_pad = 36 if hasattr(window_obj, "gesture_pill") and window_obj.gesture_pill.isVisible() else 12

    overlay = QFrame(host)
    overlay.setObjectName("YuriYFSPickerOverlay")
    overlay.setGeometry(0, top_pad, hw, max(240, hh - top_pad - bot_pad))
    overlay.setStyleSheet(
        "#YuriYFSPickerOverlay { background: rgba(11, 15, 26, 0.98); "
        "border-top-left-radius: 22px; border-top-right-radius: 22px; "
        "border: 1px solid rgba(56, 226, 199, 0.28); }"
    )
    lay = QVBoxLayout(overlay)
    lay.setContentsMargins(12, 10, 12, 12)
    lay.setSpacing(8)

    hdr = QHBoxLayout()
    hdr.setSpacing(6)
    btn_up = QPushButton("Up")
    btn_up.setFixedHeight(34)
    btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_up.setStyleSheet(
        "QPushButton { background: rgba(255,255,255,0.12); color: #f1f5f9; "
        "border-radius: 14px; padding: 0 12px; font-weight: bold; font-size: 12px; "
        "border: 1px solid rgba(255,255,255,0.18); }"
        "QPushButton:hover { background: rgba(255,255,255,0.22); }"
        "QPushButton:disabled { color: rgba(255,255,255,0.30); background: rgba(255,255,255,0.05); }"
    )
    path_lbl = QLabel("YFS")
    path_lbl.setStyleSheet("color: #38e2c7; font-size: 13px; font-weight: bold; background: transparent;")
    btn_x = QPushButton("X")
    btn_x.setFixedSize(34, 34)
    btn_x.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_x.setStyleSheet(
        "QPushButton { background: rgba(239,68,68,0.24); color: #fca5a5; "
        "border-radius: 17px; font-weight: bold; font-size: 12px; "
        "border: 1px solid rgba(248,113,113,0.35); }"
        "QPushButton:hover { background: rgba(239,68,68,0.42); color: #ffffff; }"
    )
    btn_x.clicked.connect(lambda: _yuriui_close_yfs_config_picker(window_obj))
    hdr.addWidget(btn_up)
    hdr.addWidget(path_lbl, 1)
    hdr.addWidget(btn_x)
    lay.addLayout(hdr)

    hint_lbl = QLabel("Protected YFS Explorer: choose a .json or .txt config from any folder inside YFS")
    hint_lbl.setWordWrap(True)
    hint_lbl.setStyleSheet("color: rgba(226,232,240,0.72); font-size: 11px; background: transparent;")
    lay.addWidget(hint_lbl)

    lst = QListWidget()
    lst.setStyleSheet(
        "QListWidget { background: rgba(255,255,255,0.05); color: #f8fafc; "
        "border-radius: 14px; border: 1px solid rgba(255,255,255,0.12); padding: 6px; font-size: 13px; }"
        "QListWidget::item { padding: 10px 12px; border-radius: 10px; margin: 2px 0; }"
        "QListWidget::item:selected { background: rgba(76,102,245,0.42); color: #ffffff; }"
        "QListWidget::item:hover { background: rgba(255,255,255,0.10); }"
    )
    lay.addWidget(lst, 1)

    ftr = QHBoxLayout()
    ftr.setSpacing(8)
    sel_lbl = QLabel("No file selected")
    sel_lbl.setStyleSheet("color: rgba(226,232,240,0.78); font-size: 12px; background: transparent;")
    btn_import = QPushButton("Import")
    btn_import.setFixedHeight(38)
    btn_import.setMinimumWidth(110)
    btn_import.setEnabled(False)
    btn_import.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_import.setStyleSheet(
        "QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7); "
        "color: #ffffff; border-radius: 14px; font-weight: bold; font-size: 13px; padding: 0 18px; }"
        "QPushButton:disabled { background: rgba(255,255,255,0.10); color: rgba(255,255,255,0.35); }"
    )
    ftr.addWidget(sel_lbl, 1)
    ftr.addWidget(btn_import)
    lay.addLayout(ftr)

    def _rel_label(p: Path) -> str:
        try:
            rel = p.resolve(strict=False).relative_to(yfs_root)
            parts = rel.parts
            return "YFS" if not parts else "YFS / " + " / ".join(parts)
        except Exception:
            return "YFS"

    def _populate():
        cur = state["cur_dir"]
        if not _yuriui_is_inside_yfs(cur, yfs_root):
            cur = yfs_root
            state["cur_dir"] = yfs_root
        path_lbl.setText(_rel_label(cur))
        btn_up.setEnabled(cur.resolve(strict=False) != yfs_root)
        lst.clear()
        state["selected_file"] = None
        sel_lbl.setText("No file selected")
        btn_import.setEnabled(False)

        dirs = []
        files = []
        try:
            for entry in cur.iterdir():
                if entry.name.startswith("."):
                    continue
                if not _yuriui_is_inside_yfs(entry, yfs_root):
                    continue
                if entry.is_dir():
                    dirs.append(entry)
                elif entry.is_file() and entry.suffix.lower() in (".json", ".txt"):
                    files.append(entry)
        except Exception:
            pass

        for d in sorted(dirs, key=lambda x: x.name.lower()):
            it = QListWidgetItem(f"[DIR]  {d.name}")
            it.setData(Qt.ItemDataRole.UserRole, ("dir", str(d)))
            lst.addItem(it)
        for f in sorted(files, key=lambda x: x.name.lower()):
            it = QListWidgetItem(f.name)
            it.setData(Qt.ItemDataRole.UserRole, ("file", str(f)))
            lst.addItem(it)
        if not dirs and not files:
            empty_it = QListWidgetItem("(No folders or .json/.txt files)")
            empty_it.setFlags(Qt.ItemFlag.NoItemFlags)
            lst.addItem(empty_it)

    def _go_up():
        cur = state["cur_dir"].resolve(strict=False)
        if cur == yfs_root:
            return
        parent = cur.parent
        state["cur_dir"] = parent if _yuriui_is_inside_yfs(parent, yfs_root) else yfs_root
        _populate()

    def _on_item_click(item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        kind, pstr = data
        p = Path(pstr)
        if not _yuriui_is_inside_yfs(p, yfs_root):
            return
        if kind == "file":
            state["selected_file"] = p
            sel_lbl.setText(p.name)
            btn_import.setEnabled(True)
        else:
            state["selected_file"] = None
            sel_lbl.setText("Open folder to browse")
            btn_import.setEnabled(False)

    def _on_item_double(item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        kind, pstr = data
        p = Path(pstr)
        if not _yuriui_is_inside_yfs(p, yfs_root):
            return
        if kind == "dir":
            state["cur_dir"] = p
            _populate()
        elif kind == "file":
            _confirm_import(p)

    def _confirm_import(target_path: Path | None = None):
        tp = target_path or state["selected_file"]
        if tp is None:
            return
        if not _yuriui_is_inside_yfs(tp, yfs_root):
            if hasattr(window_obj, "show_toast"):
                window_obj.show_toast("YFS Security", "Blocked path outside YFS")
            return
        try:
            cfg = _yuriui_parse_anim_config_file(tp, yfs_root)
        except Exception as e:
            if hasattr(window_obj, "show_toast"):
                window_obj.show_toast("YuriUI", f"Import error: {e}")
            return
        _yuriui_close_yfs_config_picker(window_obj)
        on_selected(tp, cfg)

    btn_up.clicked.connect(_go_up)
    lst.itemClicked.connect(_on_item_click)
    lst.itemDoubleClicked.connect(_on_item_double)
    btn_import.clicked.connect(lambda: _confirm_import())

    _populate()
    overlay.show()
    overlay.raise_()
    if hasattr(window_obj, "status_bar"):
        window_obj.status_bar.raise_()
    if hasattr(window_obj, "gesture_pill"):
        window_obj.gesture_pill.raise_()
    if hasattr(window_obj, "toast_banner"):
        window_obj.toast_banner.raise_()
    window_obj._yfs_picker_overlay = overlay


def _yuriui_close_anim_customizer(window_obj):
    _yuriui_close_yfs_config_picker(window_obj)
    ov = getattr(window_obj, "_anim_customizer_overlay", None)
    if ov is not None:
        try:
            ov.hide()
            ov.deleteLater()
        except Exception:
            pass
        window_obj._anim_customizer_overlay = None


def _yuriui_open_anim_customizer(window_obj):
    _yuriui_close_anim_customizer(window_obj)
    base_dir = Path(__file__).resolve().parent
    try:
        from system_apps.anim_studio.animation_customizer_window import AnimationCustomizerWindow, load_active_config
    except Exception:
        try:
            from animation_customizer_window import AnimationCustomizerWindow, load_active_config
        except Exception:
            AnimationCustomizerWindow = None
            load_active_config = None
    if AnimationCustomizerWindow is None:
        if hasattr(window_obj, "show_toast"):
            window_obj.show_toast("YuriUI", "Animation Customizer module not found")
        return
    init_cfg = getattr(window_obj, "anim_config", None)
    if init_cfg is None and load_active_config is not None:
        init_cfg = load_active_config(base_dir)

    host = getattr(window_obj, "canvas", None) or window_obj
    hw = max(320, host.width())
    hh = max(400, host.height())
    top_pad = 40 if hasattr(window_obj, "status_bar") and window_obj.status_bar.isVisible() else 12
    bot_pad = 36 if hasattr(window_obj, "gesture_pill") and window_obj.gesture_pill.isVisible() else 12

    overlay = QFrame(host)
    overlay.setObjectName("YuriAnimCustomizerOverlay")
    overlay.setGeometry(0, top_pad, hw, max(240, hh - top_pad - bot_pad))
    overlay.setStyleSheet(
        "#YuriAnimCustomizerOverlay { background: rgba(14, 18, 30, 0.96); "
        "border-top-left-radius: 22px; border-top-right-radius: 22px; "
        "border: 1px solid rgba(255, 255, 255, 0.16); }"
    )
    ov_lay = QVBoxLayout(overlay)
    ov_lay.setContentsMargins(10, 8, 10, 10)
    ov_lay.setSpacing(6)

    hdr = QHBoxLayout()
    hdr.setContentsMargins(4, 2, 4, 2)
    hdr.setSpacing(6)
    btn_back = QPushButton("Back")
    btn_back.setFixedHeight(34)
    btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_back.setStyleSheet(
        "QPushButton { background: rgba(255,255,255,0.12); color: #f1f5f9; "
        "border-radius: 14px; padding: 0 14px; font-weight: bold; font-size: 12px; "
        "border: 1px solid rgba(255,255,255,0.18); }"
        "QPushButton:hover { background: rgba(255,255,255,0.22); }"
    )
    btn_back.clicked.connect(lambda: _yuriui_close_anim_customizer(window_obj))
    title_lbl = QLabel("Animation Customizer")
    title_lbl.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: bold; background: transparent;")

    def _on_yfs_picked(tp: Path, new_cfg: dict):
        setattr(window_obj, "anim_config", new_cfg)
        if hasattr(window_obj, "apply_animation_config"):
            window_obj.apply_animation_config(new_cfg)
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            (DATA_DIR / "user_preset.json").write_text(
                json.dumps(new_cfg, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        except Exception:
            pass
        if hasattr(window_obj, "show_toast"):
            window_obj.show_toast("YuriUI", f"Imported: {tp.name}")
        _yuriui_open_anim_customizer(window_obj)

    btn_add_from = QPushButton("Add from...")
    btn_add_from.setFixedHeight(34)
    btn_add_from.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_add_from.setStyleSheet(
        "QPushButton { background: rgba(56,226,199,0.20); color: #5eead4; "
        "border-radius: 14px; padding: 0 14px; font-weight: bold; font-size: 12px; "
        "border: 1px solid rgba(56,226,199,0.40); }"
        "QPushButton:hover { background: rgba(56,226,199,0.34); color: #ffffff; }"
    )
    btn_add_from.clicked.connect(lambda: _yuriui_open_yfs_config_picker(window_obj, _on_yfs_picked))

    btn_close = QPushButton("X")
    btn_close.setFixedSize(34, 34)
    btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_close.setStyleSheet(
        "QPushButton { background: rgba(239,68,68,0.24); color: #fca5a5; "
        "border-radius: 17px; font-weight: bold; font-size: 12px; "
        "border: 1px solid rgba(248,113,113,0.35); }"
        "QPushButton:hover { background: rgba(239,68,68,0.42); color: #ffffff; }"
    )
    btn_close.clicked.connect(lambda: _yuriui_close_anim_customizer(window_obj))
    hdr.addWidget(btn_back)
    hdr.addWidget(title_lbl, 1)
    hdr.addWidget(btn_add_from)
    hdr.addWidget(btn_close)
    ov_lay.addLayout(hdr)

    dlg = AnimationCustomizerWindow(init_cfg, base_dir=base_dir, parent=overlay)
    dlg.setWindowFlags(Qt.WindowType.Widget)
    if hasattr(dlg, "setModal"):
        try:
            dlg.setModal(False)
        except Exception:
            pass
    if hasattr(dlg, "setSizeGripEnabled"):
        try:
            dlg.setSizeGripEnabled(False)
        except Exception:
            pass

    def _on_cfg(new_cfg):
        setattr(window_obj, "anim_config", new_cfg)
        if hasattr(window_obj, "apply_animation_config"):
            window_obj.apply_animation_config(new_cfg)
        if hasattr(window_obj, "show_toast"):
            window_obj.show_toast("YuriUI", "Animation settings applied")

    dlg.config_applied.connect(_on_cfg)
    if hasattr(dlg, "finished"):
        dlg.finished.connect(lambda _r=0: _yuriui_close_anim_customizer(window_obj))
    if hasattr(dlg, "rejected"):
        dlg.rejected.connect(lambda: _yuriui_close_anim_customizer(window_obj))
    if hasattr(dlg, "accepted"):
        dlg.accepted.connect(lambda: _yuriui_close_anim_customizer(window_obj))

    ov_lay.addWidget(dlg, 1)
    dlg.show()
    overlay.show()
    overlay.raise_()
    if hasattr(window_obj, "status_bar"):
        window_obj.status_bar.raise_()
    if hasattr(window_obj, "gesture_pill"):
        window_obj.gesture_pill.raise_()
    if hasattr(window_obj, "toast_banner"):
        window_obj.toast_banner.raise_()
    window_obj._anim_customizer_overlay = overlay

if __name__ == "__main__":
    try:
        _dpi_cfg = load_dpi_config() if callable(globals().get("load_dpi_config")) else {}
    except Exception:
        _dpi_cfg = {}
    _configure_yurios_zink_backend(_dpi_cfg)
    _configure_yurios_gpu_env()
    _dpi_cfg_path = get_dpi_config_path()
    if not os.path.exists(_dpi_cfg_path) and not any(a in sys.argv[1:] for a in ("--no-dpi-setup", "--xmb", "--handheld", "--pc", "--tablet", "--desktop")):
        _setup_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup_dpi.py")
        sys.stderr.write(f"[YuriUI] Missing {_dpi_cfg_path}. Launching display setup utility...\n")
        sys.stderr.flush()
        if not os.path.exists(_setup_script):
            for _br in ("master", "main"):
                try:
                    _req = urllib.request.Request(
                        f"https://raw.githubusercontent.com/{OTA_GITHUB_REPO}/{_br}/setup_dpi.py?t={int(time.time())}",
                        headers={"User-Agent": "YuriUI-OTA/3.2", "Cache-Control": "no-cache"},
                    )
                    with urllib.request.urlopen(_req, timeout=15) as _resp:
                        _data = _resp.read()
                    if _data:
                        Path(_setup_script).write_bytes(_data)
                        break
                except Exception:
                    pass
        if os.path.exists(_setup_script):
            subprocess.Popen(
                [sys.executable, _setup_script],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                start_new_session=True,
            )
        sys.exit(1)
    _dpi_cfg = load_dpi_config()
    _cli_dpi = None
    for _idx, _arg in enumerate(sys.argv[1:]):
        if _arg.startswith("--dpi="):
            _cli_dpi = _arg.split("=", 1)[1]
        elif _arg == "--dpi" and (_idx + 2) < len(sys.argv):
            _cli_dpi = sys.argv[_idx + 2]
    _scale_val = float(_cli_dpi) if _cli_dpi else float(_dpi_cfg.get("dpi_scale", 1.0))
    if "QT_SCALE_FACTOR" not in os.environ and abs(_scale_val - 1.0) > 0.01:
        os.environ["QT_SCALE_FACTOR"] = f"{max(0.5, min(3.0, _scale_val)):.3f}".rstrip("0").rstrip(".")
    configure_hardware_acceleration(_dpi_cfg)
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    win = YuriUIWindow()
    if win.is_yurios:
        win.showFullScreen()
    else:
        win.show()
    sys.exit(app.exec())
