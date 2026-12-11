import json
import os
import re
import subprocess
import sys
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QMainWindow, QPushButton, QScrollArea, QSlider,
    QSpinBox, QVBoxLayout, QWidget,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "dpi_config.json")
MAIN_PATH = os.path.join(BASE_DIR, "main.py")

DEFAULT_CFG = {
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

PRESETS = [
    ("1280 x 800 (YuriOS / Steam Deck)", 1280, 800),
    ("1366 x 768 (Laptop HD)", 1366, 768),
    ("1920 x 1080 (Full HD)", 1920, 1080),
    ("2560 x 1440 (2K QHD)", 2560, 1440),
    ("2560 x 1600 (2K 16:10)", 2560, 1600),
    ("3840 x 2160 (4K UHD)", 3840, 2160),
    ("1220 x 2712 (POCO X7 Pro)", 1220, 2712),
    ("420 x 740 (YuriUI Phone Window)", 420, 740),
    ("1080 x 1920 (Portrait FHD)", 1080, 1920),
]

GL_BACKENDS = [
    ("Auto (Termux VirGL / Native GPU)", "auto"),
    ("VirGL Pipe (Termux virgl_test_server)", "virpipe"),
    ("OpenGL ES / ANGLE (Termux-X11 EGL)", "gles"),
    ("Software (llvmpipe fallback)", "software"),
]


def save_and_patch(cfg: dict) -> bool:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.write("\n")

    if os.path.exists(MAIN_PATH):
        with open(MAIN_PATH, "r", encoding="utf-8") as f:
            src = f.read()
        pattern = re.compile(
            r"# --- DPI_CONFIG_DEFAULTS_START ---.*?# --- DPI_CONFIG_DEFAULTS_END ---",
            re.DOTALL,
        )
        replacement = (
            "# --- DPI_CONFIG_DEFAULTS_START ---\n"
            f"DEFAULT_DPI_CONFIG = {json.dumps(cfg, indent=4).replace('true', 'True').replace('false', 'False')}\n"
            "# --- DPI_CONFIG_DEFAULTS_END ---"
        )
        if pattern.search(src):
            new_src = pattern.sub(lambda _m: replacement, src, count=1)
            with open(MAIN_PATH, "w", encoding="utf-8") as f:
                f.write(new_src)
            return True
    return False


class SimulatedScreenPreview(QWidget):
    """Визуальный симулятор экрана с DPI-масштабированием и сеткой отступов статус-бара."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cfg = dict(DEFAULT_CFG)
        self.show_guides = True
        self.setMinimumSize(460, 480)

    def set_config(self, cfg: dict, show_guides: bool = True):
        self.cfg = dict(cfg)
        self.show_guides = show_guides
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#0b0f1a"))

        phys_w = max(320, int(self.cfg.get("target_width", 1280)))
        phys_h = max(320, int(self.cfg.get("target_height", 800)))
        dpi = max(0.5, float(self.cfg.get("dpi_scale", 1.0)))
        fullscreen = bool(self.cfg.get("fullscreen", False))

        margin = 24
        avail_w = max(120, w - margin * 2)
        avail_h = max(120, h - margin * 2 - 44)
        fit_scale = min(avail_w / phys_w, avail_h / phys_h)
        disp_w = phys_w * fit_scale
        disp_h = phys_h * fit_scale
        dx = (w - disp_w) / 2.0
        dy = (h - 44 - disp_h) / 2.0 + 12.0

        bezel = QRectF(dx - 6, dy - 6, disp_w + 12, disp_h + 12)
        p.setPen(QPen(QColor(255, 255, 255, 42), 1.5))
        p.setBrush(QColor("#141928"))
        p.drawRoundedRect(bezel, 16, 16)

        screen_rect = QRectF(dx, dy, disp_w, disp_h)
        scr_path = QPainterPath()
        scr_path.addRoundedRect(screen_rect, 12, 12)
        p.save()
        p.setClipPath(scr_path)

        if fullscreen:
            bg = QLinearGradient(dx, dy, dx + disp_w, dy + disp_h)
            bg.setColorAt(0.0, QColor("#18254a"))
            bg.setColorAt(0.5, QColor("#2a1f52"))
            bg.setColorAt(1.0, QColor("#0e3a42"))
            p.fillRect(screen_rect, bg)
            ui_rect = screen_rect
            logical_w = phys_w / dpi
            logical_h = phys_h / dpi
        else:
            p.fillRect(screen_rect, QColor("#111622"))
            p.setPen(QPen(QColor(255, 255, 255, 14), 1))
            step = max(18.0, 48.0 * fit_scale)
            gx = dx + step
            while gx < dx + disp_w:
                p.drawLine(int(gx), int(dy), int(gx), int(dy + disp_h))
                gx += step
            gy = dy + step
            while gy < dy + disp_h:
                p.drawLine(int(dx), int(gy), int(dx + disp_w), int(gy))
                gy += step

            win_phys_w = min(phys_w * 0.92, 420 * dpi)
            win_phys_h = min(phys_h * 0.92, 740 * dpi)
            uw = win_phys_w * fit_scale
            uh = win_phys_h * fit_scale
            ux = dx + (disp_w - uw) / 2.0
            uy = dy + (disp_h - uh) / 2.0
            ui_rect = QRectF(ux, uy, uw, uh)
            logical_w = win_phys_w / dpi
            logical_h = win_phys_h / dpi

            ui_path = QPainterPath()
            ui_path.addRoundedRect(ui_rect, 14, 14)
            p.setClipPath(ui_path)
            bg = QLinearGradient(ux, uy, ux + uw, uy + uh)
            bg.setColorAt(0.0, QColor("#1c2b59"))
            bg.setColorAt(0.55, QColor("#2e2058"))
            bg.setColorAt(1.0, QColor("#0f434a"))
            p.fillRect(ui_rect, bg)

        px_scale = dpi * fit_scale

        sb_h = max(24, int(self.cfg.get("sb_height", 40))) * px_scale
        pad_l = max(0, int(self.cfg.get("sb_pad_left", 18))) * px_scale
        pad_t = max(0, int(self.cfg.get("sb_pad_top", 8))) * px_scale
        pad_r = max(0, int(self.cfg.get("sb_pad_right", 18))) * px_scale
        pad_b = max(0, int(self.cfg.get("sb_pad_bottom", 4))) * px_scale
        gp_h = max(20, int(self.cfg.get("gesture_bar_h", 38))) * px_scale
        clk_pt = max(6.0, float(self.cfg.get("clock_font_pt", 12)) * px_scale * 1.1)
        bat_pt = max(5.5, float(self.cfg.get("bat_font_pt", 10)) * px_scale * 1.05)

        ux, uy, uw, uh = ui_rect.x(), ui_rect.y(), ui_rect.width(), ui_rect.height()

        sb_rect = QRectF(ux, uy, uw, min(uh * 0.25, sb_h))
        if self.show_guides:
            p.fillRect(sb_rect, QColor(56, 226, 199, 28))
            p.fillRect(QRectF(ux, uy, pad_l, sb_rect.height()), QColor(76, 102, 245, 70))
            p.fillRect(QRectF(ux + uw - pad_r, uy, pad_r, sb_rect.height()), QColor(76, 102, 245, 70))
            p.fillRect(QRectF(ux, uy, uw, pad_t), QColor(245, 158, 11, 75))
            p.fillRect(QRectF(ux, uy + sb_rect.height() - pad_b, uw, pad_b), QColor(245, 158, 11, 75))
            p.setPen(QPen(QColor(56, 226, 199, 170), 1, Qt.PenStyle.DashLine))
            p.drawLine(int(ux), int(uy + sb_rect.height()), int(ux + uw), int(uy + sb_rect.height()))

        inner_y = uy + pad_t
        inner_h = max(8.0, sb_rect.height() - pad_t - pad_b)
        p.setPen(QColor("#ffffff"))
        p.setFont(QFont("Sans", max(6, int(round(clk_pt))), QFont.Weight.Bold))
        p.drawText(
            QRectF(ux + pad_l, inner_y, uw * 0.45, inner_h),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "21:45",
        )

        bat_w = max(24.0, 42.0 * px_scale)
        bat_h = min(inner_h, max(12.0, 20.0 * px_scale))
        bat_rect = QRectF(ux + uw - pad_r - bat_w, inner_y + (inner_h - bat_h) / 2.0, bat_w, bat_h)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(50, 54, 66, 210))
        p.drawRoundedRect(bat_rect, max(3.0, 6.0 * px_scale), max(3.0, 6.0 * px_scale))
        p.setPen(QColor("#e2e8f0"))
        p.setFont(QFont("Sans", max(5, int(round(bat_pt))), QFont.Weight.Bold))
        p.drawText(bat_rect, Qt.AlignmentFlag.AlignCenter, "100%")

        grid_top = uy + sb_rect.height() + 18 * px_scale
        icon_sz = max(14.0, min(uw * 0.16, 54.0 * px_scale))
        cols = 4 if not fullscreen else max(4, min(8, int(logical_w // 150)))
        gap_x = (uw - cols * icon_sz) / (cols + 1)
        colors = ["#4c66f5", "#18bfa5", "#e0315a", "#8b5cf6", "#f59e0b", "#06b6d4", "#ec4899", "#10b981"]
        for row in range(2):
            iy = grid_top + row * (icon_sz + 18 * px_scale)
            if iy + icon_sz > uy + uh - gp_h - 46 * px_scale:
                break
            for col in range(cols):
                ix = ux + gap_x + col * (icon_sz + gap_x)
                p.setBrush(QColor(colors[(row * cols + col) % len(colors)]))
                p.setPen(QPen(QColor(255, 255, 255, 90), 1))
                p.drawRoundedRect(QRectF(ix, iy, icon_sz, icon_sz), icon_sz * 0.28, icon_sz * 0.28)

        dock_h = max(18.0, min(68.0 * px_scale, uh * 0.16))
        dock_w = min(uw * 0.88, max(uw * 0.52, 340.0 * px_scale))
        dock_rect = QRectF(ux + (uw - dock_w) / 2.0, uy + uh - gp_h - dock_h - 6 * px_scale, dock_w, dock_h)
        p.setBrush(QColor(255, 255, 255, 42))
        p.setPen(QPen(QColor(255, 255, 255, 145), 1.2))
        p.drawRoundedRect(dock_rect, dock_h * 0.36, dock_h * 0.36)

        gp_rect = QRectF(ux, uy + uh - gp_h, uw, gp_h)
        if self.show_guides:
            p.fillRect(gp_rect, QColor(139, 92, 246, 34))
        pill_w = min(uw * 0.38, max(36.0, 134.0 * px_scale))
        pill_h = max(2.5, 5.0 * px_scale)
        pill_rect = QRectF(ux + (uw - pill_w) / 2.0, uy + uh - gp_h / 2.0 - pill_h / 2.0, pill_w, pill_h)
        p.setBrush(QColor(255, 255, 255, 210))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)

        p.restore()

        mode_txt = "FULLSCREEN" if fullscreen else "WINDOWED"
        hw_txt = f"GPU:{self.cfg.get('gl_backend', 'auto')}" if self.cfg.get("hw_accel", True) else "SW"
        info_txt = (
            f"{phys_w}x{phys_h} | DPI {dpi:.2f}x | "
            f"UI {int(round(logical_w))}x{int(round(logical_h))} | "
            f"{mode_txt} | {hw_txt} | SB {int(self.cfg['sb_height'])}px"
        )
        p.setPen(QColor("#94a3b8"))
        p.setFont(QFont("Monospace", 9, QFont.Weight.Bold))
        p.drawText(QRectF(12, h - 30, w - 24, 24), Qt.AlignmentFlag.AlignCenter, info_txt)


class DpiSetupWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YuriUI DPI, Fullscreen & Termux GPU Patcher")
        self.resize(1080, 700)
        self.cfg = self._load_cfg()

        self.setStyleSheet(
            "QMainWindow, QWidget { background: #0f1422; color: #f1f5f9; font-family: Sans; }"
            "QFrame.panel { background: #161d30; border: 1px solid rgba(255,255,255,0.10); border-radius: 16px; }"
            "QComboBox, QSpinBox, QDoubleSpinBox { background: #1e2740; color: #ffffff; border: 1px solid rgba(255,255,255,0.16); border-radius: 8px; padding: 4px 8px; min-height: 26px; }"
            "QPushButton { background: #232d48; color: #f8fafc; border: 1px solid rgba(255,255,255,0.14); border-radius: 10px; padding: 7px 12px; font-weight: bold; }"
            "QPushButton:hover { background: #2e3b5e; }"
            "QSlider::groove:horizontal { height: 6px; background: #232d48; border-radius: 3px; }"
            "QSlider::handle:horizontal { width: 16px; height: 16px; margin: -5px 0; border-radius: 8px; background: #38e2c7; }"
            "QSlider::sub-page:horizontal { background: #4c66f5; border-radius: 3px; }"
        )

        root = QWidget()
        self.setCentralWidget(root)
        main_lay = QHBoxLayout(root)
        main_lay.setContentsMargins(14, 14, 14, 14)
        main_lay.setSpacing(14)

        left_panel = QFrame()
        left_panel.setProperty("class", "panel")
        lp_lay = QVBoxLayout(left_panel)
        lp_lay.setContentsMargins(10, 10, 10, 10)
        lp_lay.setSpacing(8)

        hdr_row = QHBoxLayout()
        hdr_lbl = QLabel("Simulated Screen Preview")
        hdr_lbl.setFont(QFont("Sans", 13, QFont.Weight.Bold))
        self.guides_chk = QCheckBox("Show Padding Guides")
        self.guides_chk.setChecked(True)
        self.guides_chk.toggled.connect(self._sync_preview)
        hdr_row.addWidget(hdr_lbl)
        hdr_row.addStretch()
        hdr_row.addWidget(self.guides_chk)
        lp_lay.addLayout(hdr_row)

        self.preview = SimulatedScreenPreview()
        lp_lay.addWidget(self.preview, 1)
        main_lay.addWidget(left_panel, 3)

        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.Shape.NoFrame)
        right_panel = QFrame()
        right_panel.setProperty("class", "panel")
        rp_lay = QVBoxLayout(right_panel)
        rp_lay.setContentsMargins(16, 16, 16, 16)
        rp_lay.setSpacing(11)

        title = QLabel("DPI, Layout & GPU Patcher")
        title.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        rp_lay.addWidget(title)

        res_lbl = QLabel("Target Resolution (for Patch Preview & Fullscreen)")
        res_lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: bold;")
        rp_lay.addWidget(res_lbl)

        self.preset_cb = QComboBox()
        for label, pw, ph in PRESETS:
            self.preset_cb.addItem(label, (pw, ph))
        self.preset_cb.currentIndexChanged.connect(self._on_preset_changed)
        rp_lay.addWidget(self.preset_cb)

        wh_row = QHBoxLayout()
        self.w_spin = QSpinBox()
        self.w_spin.setRange(320, 7680)
        self.w_spin.setValue(int(self.cfg["target_width"]))
        self.h_spin = QSpinBox()
        self.h_spin.setRange(320, 4320)
        self.h_spin.setValue(int(self.cfg["target_height"]))
        btn_detect = QPushButton("Detect Screen")
        btn_detect.clicked.connect(self._detect_screen)
        wh_row.addWidget(QLabel("W:"))
        wh_row.addWidget(self.w_spin)
        wh_row.addWidget(QLabel("H:"))
        wh_row.addWidget(self.h_spin)
        wh_row.addWidget(btn_detect)
        rp_lay.addLayout(wh_row)

        dpi_row = QHBoxLayout()
        dpi_lbl = QLabel("DPI Scale Factor")
        dpi_lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: bold;")
        self.dpi_spin = QDoubleSpinBox()
        self.dpi_spin.setRange(0.50, 3.50)
        self.dpi_spin.setSingleStep(0.05)
        self.dpi_spin.setDecimals(2)
        self.dpi_spin.setValue(float(self.cfg["dpi_scale"]))
        dpi_row.addWidget(dpi_lbl)
        dpi_row.addStretch()
        dpi_row.addWidget(self.dpi_spin)
        rp_lay.addLayout(dpi_row)

        self.dpi_sld = QSlider(Qt.Orientation.Horizontal)
        self.dpi_sld.setRange(50, 350)
        self.dpi_sld.setValue(int(round(float(self.cfg["dpi_scale"]) * 100)))
        rp_lay.addWidget(self.dpi_sld)

        dpi_chips = QHBoxLayout()
        for val in (1.0, 1.25, 1.5, 2.0, 2.9):
            b = QPushButton(f"{val:g}x")
            b.clicked.connect(lambda _, v=val: self.dpi_spin.setValue(v))
            dpi_chips.addWidget(b)
        rp_lay.addLayout(dpi_chips)

        self.fs_chk = QCheckBox("Enable YuriOS Fullscreen Mode by Default")
        self.fs_chk.setChecked(bool(self.cfg["fullscreen"]))
        self.fs_chk.setStyleSheet("font-weight: bold; color: #38e2c7;")
        rp_lay.addWidget(self.fs_chk)

        # Hardware Acceleration (Termux / GPU)
        self.hw_chk = QCheckBox("Hardware GPU Acceleration (Termux / WebEngine)")
        self.hw_chk.setChecked(bool(self.cfg.get("hw_accel", True)))
        self.hw_chk.setStyleSheet("font-weight: bold; color: #93c5fd;")
        rp_lay.addWidget(self.hw_chk)

        self.gl_cb = QComboBox()
        for label, key in GL_BACKENDS:
            self.gl_cb.addItem(label, key)
        cur_gl = str(self.cfg.get("gl_backend", "auto"))
        for i in range(self.gl_cb.count()):
            if self.gl_cb.itemData(i) == cur_gl:
                self.gl_cb.setCurrentIndex(i)
                break
        self.gl_cb.currentIndexChanged.connect(self._sync_preview)
        rp_lay.addWidget(self.gl_cb)

        sb_hdr = QLabel("Status Bar & Padding (px)")
        sb_hdr.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: bold; margin-top: 2px;")
        rp_lay.addWidget(sb_hdr)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.spin_map = {}
        fields = [
            ("sb_height", "Status Bar Height", 24, 80),
            ("gesture_bar_h", "Gesture Bar Height", 20, 64),
            ("sb_pad_left", "Pad Left", 0, 80),
            ("sb_pad_right", "Pad Right", 0, 80),
            ("sb_pad_top", "Pad Top", 0, 40),
            ("sb_pad_bottom", "Pad Bottom", 0, 30),
            ("clock_font_pt", "Clock Font (pt)", 8, 22),
            ("bat_font_pt", "Battery Font (pt)", 7, 18),
        ]
        for idx, (key, label, lo, hi) in enumerate(fields):
            r, c = divmod(idx, 2)
            box = QVBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet("font-size: 11px; color: #cbd5e1;")
            sp = QSpinBox()
            sp.setRange(lo, hi)
            sp.setValue(int(self.cfg.get(key, DEFAULT_CFG[key])))
            sp.valueChanged.connect(self._sync_preview)
            self.spin_map[key] = sp
            box.addWidget(lbl)
            box.addWidget(sp)
            grid.addLayout(box, r, c)
        rp_lay.addLayout(grid)

        rp_lay.addStretch()

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet("color: #38e2c7; font-size: 11px; font-weight: bold;")
        rp_lay.addWidget(self.status_lbl)

        btn_apply = QPushButton("Apply Patch (Save Config + Patch main.py)")
        btn_apply.setStyleSheet("background: #18bfa5; color: #071514; font-size: 13px; padding: 10px; border: none;")
        btn_apply.clicked.connect(self._apply_patch)
        rp_lay.addWidget(btn_apply)

        row_btns = QHBoxLayout()
        btn_test = QPushButton("Launch YuriUI")
        btn_test.setStyleSheet("background: #4c66f5; color: #ffffff; border: none; padding: 9px;")
        btn_test.clicked.connect(self._launch_yuriui)
        btn_reset = QPushButton("Reset Defaults")
        btn_reset.clicked.connect(self._reset_defaults)
        row_btns.addWidget(btn_test, 1)
        row_btns.addWidget(btn_reset)
        rp_lay.addLayout(row_btns)

        right_scroll.setWidget(right_panel)
        main_lay.addWidget(right_scroll, 2)

        self.w_spin.valueChanged.connect(self._sync_preview)
        self.h_spin.valueChanged.connect(self._sync_preview)
        self.dpi_spin.valueChanged.connect(self._on_dpi_spin)
        self.dpi_sld.valueChanged.connect(self._on_dpi_sld)
        self.fs_chk.toggled.connect(self._sync_preview)
        self.hw_chk.toggled.connect(self._sync_preview)

        self._select_matching_preset()
        self._sync_preview()

    def _load_cfg(self) -> dict:
        cfg = dict(DEFAULT_CFG)
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    cfg.update(data)
            except Exception:
                pass
        return cfg

    def _collect_cfg(self) -> dict:
        cfg = {
            "dpi_scale": round(float(self.dpi_spin.value()), 2),
            "fullscreen": bool(self.fs_chk.isChecked()),
            "target_width": int(self.w_spin.value()),
            "target_height": int(self.h_spin.value()),
            "hw_accel": bool(self.hw_chk.isChecked()),
            "gl_backend": str(self.gl_cb.currentData() or "auto"),
        }
        for key, sp in self.spin_map.items():
            cfg[key] = int(sp.value())
        return cfg

    def _select_matching_preset(self):
        tw, th = int(self.cfg["target_width"]), int(self.cfg["target_height"])
        for i in range(self.preset_cb.count()):
            if self.preset_cb.itemData(i) == (tw, th):
                self.preset_cb.blockSignals(True)
                self.preset_cb.setCurrentIndex(i)
                self.preset_cb.blockSignals(False)
                break

    def _on_preset_changed(self, idx: int):
        data = self.preset_cb.itemData(idx)
        if data:
            pw, ph = data
            self.w_spin.blockSignals(True)
            self.h_spin.blockSignals(True)
            self.w_spin.setValue(pw)
            self.h_spin.setValue(ph)
            self.w_spin.blockSignals(False)
            self.h_spin.blockSignals(False)
            if (pw, ph) == (1220, 2712):
                self.dpi_spin.setValue(2.9)
                self.fs_chk.setChecked(True)
                self.spin_map["sb_height"].setValue(44)
                self.spin_map["sb_pad_left"].setValue(24)
                self.spin_map["sb_pad_right"].setValue(24)
                self.spin_map["sb_pad_top"].setValue(10)
            self._sync_preview()

    def _detect_screen(self):
        scr = QApplication.primaryScreen()
        if scr:
            g = scr.geometry()
            dpr = scr.devicePixelRatio()
            self.w_spin.setValue(int(round(g.width() * dpr)))
            self.h_spin.setValue(int(round(g.height() * dpr)))
            self.status_lbl.setText(f"Detected primary display: {g.width()}x{g.height()} (DPR {dpr:.2f})")

    def _on_dpi_spin(self, val: float):
        self.dpi_sld.blockSignals(True)
        self.dpi_sld.setValue(int(round(val * 100)))
        self.dpi_sld.blockSignals(False)
        self._sync_preview()

    def _on_dpi_sld(self, val: int):
        self.dpi_spin.blockSignals(True)
        self.dpi_spin.setValue(val / 100.0)
        self.dpi_spin.blockSignals(False)
        self._sync_preview()

    def _sync_preview(self, *_):
        self.cfg = self._collect_cfg()
        self.preview.set_config(self.cfg, self.guides_chk.isChecked())

    def _apply_patch(self):
        cfg = self._collect_cfg()
        patched_main = save_and_patch(cfg)
        msg = f"Saved dpi_config.json for {cfg['target_width']}x{cfg['target_height']} @ {cfg['dpi_scale']:.2f}x"
        if patched_main:
            msg += " and patched main.py!"
        self.status_lbl.setText(msg)

    def _launch_yuriui(self):
        self._apply_patch()
        args = [sys.executable, MAIN_PATH]
        if self.fs_chk.isChecked():
            args.append("--yurios")
        else:
            args.append("--windowed")
        subprocess.Popen(args, cwd=BASE_DIR)

    def _reset_defaults(self):
        self.cfg = dict(DEFAULT_CFG)
        self.w_spin.setValue(self.cfg["target_width"])
        self.h_spin.setValue(self.cfg["target_height"])
        self.dpi_spin.setValue(self.cfg["dpi_scale"])
        self.fs_chk.setChecked(self.cfg["fullscreen"])
        self.hw_chk.setChecked(self.cfg["hw_accel"])
        self.gl_cb.setCurrentIndex(0)
        for k, sp in self.spin_map.items():
            if k in self.cfg:
                sp.setValue(int(self.cfg[k]))
        self._select_matching_preset()
        self._sync_preview()
        self.status_lbl.setText("Reset to defaults (click Apply Patch to save).")


def run_cli_setup():
    print("=== YuriUI Display & Termux GPU Setup (CLI Mode) ===")
    print("1) POCO X7 Pro Fullscreen (1220x2712 @ 2.9x, Termux GPU)")
    print("2) YuriOS 1280x800 Fullscreen (@ 1.0x)")
    print("3) Full HD 1920x1080 Fullscreen (@ 1.25x)")
    print("4) Desktop Windowed (420x740 @ 1.0x)")
    choice = input("Select preset [1-4, default 1]: ").strip() or "1"
    cfg = dict(DEFAULT_CFG)
    if choice == "1":
        cfg.update({
            "dpi_scale": 2.9, "fullscreen": True,
            "target_width": 1220, "target_height": 2712,
            "sb_height": 44, "sb_pad_left": 24, "sb_pad_top": 10,
            "sb_pad_right": 24, "sb_pad_bottom": 4, "gesture_bar_h": 36,
            "hw_accel": True, "gl_backend": "auto",
        })
    elif choice == "2":
        cfg.update({"dpi_scale": 1.0, "fullscreen": True, "target_width": 1280, "target_height": 800})
    elif choice == "3":
        cfg.update({"dpi_scale": 1.25, "fullscreen": True, "target_width": 1920, "target_height": 1080})
    patched = save_and_patch(cfg)
    print(f"Saved {CONFIG_PATH} (patched main.py: {patched})")


if __name__ == "__main__":
    if "--cli" in sys.argv[1:] or (not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY")):
        run_cli_setup()
        sys.exit(0)
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    win = DpiSetupWindow()
    win.show()
    sys.exit(app.exec())
