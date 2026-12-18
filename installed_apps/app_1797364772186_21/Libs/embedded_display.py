"""Virtual SDL/Xvfb display + ffmpeg x11grab frame streamer + xdotool input bridge
so Wine renders directly inside a YuriUI QWidget and receives input only via YuriUI.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QTransform
from PyQt6.QtWidgets import QLabel


def check_embed_deps() -> list[str]:
    missing = []
    for bin_name, pkg in (("Xvfb", "xorg-server-xvfb"), ("ffmpeg", "ffmpeg"), ("xdotool", "xdotool")):
        if not shutil.which(bin_name):
            missing.append(pkg)
    return missing


def find_free_display(start: int = 91, end: int = 99) -> int:
    for d in range(start, end + 1):
        if not Path(f"/tmp/.X{d}-lock").exists():
            return d
    return 95


class FrameGrabberThread(QThread):
    frame_ready = pyqtSignal(QImage)

    def __init__(self, display_num: int, w: int, h: int, fps: int = 30):
        super().__init__()
        self.display_num = display_num
        self.w = w
        self.h = h
        self.fps = fps
        self._stop = False
        self._proc = None

    def run(self):
        frame_bytes = self.w * self.h * 3
        cmd = [
            "ffmpeg",
            "-loglevel", "quiet",
            "-f", "x11grab",
            "-framerate", str(self.fps),
            "-video_size", f"{self.w}x{self.h}",
            "-i", f":{self.display_num}",
            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "pipe:1",
        ]
        env = os.environ.copy()
        env["DISPLAY"] = f":{self.display_num}"
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
        try:
            while not self._stop and self._proc.stdout is not None:
                raw = self._proc.stdout.read(frame_bytes)
                if len(raw) < frame_bytes:
                    break
                img = QImage(raw, self.w, self.h, self.w * 3, QImage.Format.Format_RGB888).copy()
                self.frame_ready.emit(img)
        finally:
            self.stop_grab()

    def stop_grab(self):
        self._stop = True
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()


class EmbeddedWineScreen(QLabel):
    """Displays live Xvfb frames and forwards mouse/keyboard strictly from YuriUI."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.display_num = 95
        self.virt_w = 800
        self.virt_h = 450
        self._active = False
        self.rotate_90 = False
        self._last_move = 0.0
        self._xdotool = shutil.which("xdotool")

    def set_stream_params(self, display_num: int, w: int, h: int, active: bool, rotate_90: bool = False):
        self.display_num = display_num
        self.virt_w = w
        self.virt_h = h
        self._active = active
        self.rotate_90 = bool(rotate_90)

    def on_frame(self, img: QImage):
        if self.width() > 10 and self.height() > 10:
            pm = QPixmap.fromImage(img)
            if self.rotate_90:
                pm = pm.transformed(QTransform().rotate(90), Qt.TransformationMode.FastTransformation)
            pm = pm.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            self.setPixmap(pm)

    def _run_xdo(self, args: list[str]):
        if not self._active or not self._xdotool:
            return
        env = os.environ.copy()
        env["DISPLAY"] = f":{self.display_num}"
        threading.Thread(
            target=lambda: subprocess.run(
                [self._xdotool, *args],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ),
            daemon=True,
        ).start()

    def _map_pos(self, pos) -> tuple[int, int]:
        pm = self.pixmap()
        if pm is None or pm.isNull():
            rx = pos.x() / max(1, self.width())
            ry = pos.y() / max(1, self.height())
        else:
            ox = (self.width() - pm.width()) * 0.5
            oy = (self.height() - pm.height()) * 0.5
            rx = (pos.x() - ox) / max(1, pm.width())
            ry = (pos.y() - oy) / max(1, pm.height())
        if self.rotate_90:
            vx = max(0, min(self.virt_w - 1, int(ry * self.virt_w)))
            vy = max(0, min(self.virt_h - 1, int((1.0 - rx) * self.virt_h)))
        else:
            vx = max(0, min(self.virt_w - 1, int(rx * self.virt_w)))
            vy = max(0, min(self.virt_h - 1, int(ry * self.virt_h)))
        return vx, vy

    def mouseMoveEvent(self, event):
        now = time.monotonic()
        if now - self._last_move < 0.025:
            return
        self._last_move = now
        vx, vy = self._map_pos(event.position())
        self._run_xdo(["mousemove", str(vx), str(vy)])

    def mousePressEvent(self, event):
        self.setFocus()
        vx, vy = self._map_pos(event.position())
        btn = "1" if event.button() == Qt.MouseButton.LeftButton else ("3" if event.button() == Qt.MouseButton.RightButton else "2")
        self._run_xdo(["mousemove", str(vx), str(vy), "mousedown", btn])

    def mouseReleaseEvent(self, event):
        btn = "1" if event.button() == Qt.MouseButton.LeftButton else ("3" if event.button() == Qt.MouseButton.RightButton else "2")
        self._run_xdo(["mouseup", btn])

    def _qt_key_to_x11(self, event) -> str:
        k = event.key()
        special = {
            Qt.Key.Key_Escape: "Escape",
            Qt.Key.Key_Return: "Return",
            Qt.Key.Key_Enter: "Return",
            Qt.Key.Key_Space: "space",
            Qt.Key.Key_Shift: "Shift_L",
            Qt.Key.Key_Control: "Control_L",
            Qt.Key.Key_Tab: "Tab",
            Qt.Key.Key_Up: "Up",
            Qt.Key.Key_Down: "Down",
            Qt.Key.Key_Left: "Left",
            Qt.Key.Key_Right: "Right",
        }
        if k in special:
            return special[k]
        txt = event.text()
        if txt and len(txt) == 1 and txt.isalnum():
            return txt.lower()
        return ""

    def keyPressEvent(self, event):
        if event.isAutoRepeat():
            return
        xk = self._qt_key_to_x11(event)
        if xk:
            self._run_xdo(["keydown", xk])

    def keyReleaseEvent(self, event):
        if event.isAutoRepeat():
            return
        xk = self._qt_key_to_x11(event)
        if xk:
            self._run_xdo(["keyup", xk])
