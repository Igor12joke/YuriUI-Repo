from pathlib import Path
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from homescreen_anim_app import DEFAULT_ANIM_CONFIG, load_home_anim_config, save_home_anim_config


class AnimCustomizerAppWindow(QDialog):
    """Standalone app window opened from the Home Screen app icon (not overlaid on Home Screen)."""

    config_updated = pyqtSignal(dict)

    def __init__(self, initial_cfg: dict | None = None, base_dir: Path | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Anim Studio")
        self.setModal(True)
        self.resize(440, 620)
        self._base_dir = base_dir
        self._cfg = dict(DEFAULT_ANIM_CONFIG)
        if isinstance(initial_cfg, dict):
            for k in self._cfg:
                if k in initial_cfg:
                    self._cfg[k] = initial_cfg[k]
        else:
            self._cfg = load_home_anim_config(base_dir)
        self._widgets: dict[str, QWidget] = {}
        self._init_ui()
        self._fill(self._cfg)

    def _dspin(self, lo: float, hi: float, step: float, dec: int = 2) -> QDoubleSpinBox:
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setSingleStep(step)
        w.setDecimals(dec)
        return w

    def _spin(self, lo: int, hi: int, step: int = 1) -> QSpinBox:
        w = QSpinBox()
        w.setRange(lo, hi)
        w.setSingleStep(step)
        return w

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("YuriUI Home Screen Animations")
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        form = QFormLayout(body)
        form.setSpacing(8)

        specs = [
            ("time_allTmp", self._dspin(0.05, 2.0, 0.01, 2)),
            ("valScaleApp", self._spin(10, 200, 1)),
            ("valScaleWallpaper", self._spin(50, 300, 1)),
            ("cubic_ratioParam", QComboBox()),
            ("cubic_allParam", QComboBox()),
            ("timeHidingIconAppTmp", self._dspin(0.0, 2.0, 0.01, 2)),
            ("delayHidingIconAppTmp", self._dspin(0.0, 2.0, 0.01, 2)),
            ("positionIconOpening", QComboBox()),
            ("sizeIconOpening", QComboBox()),
            ("valTimeTransform", self._dspin(0.05, 2.0, 0.01, 2)),
            ("valDampingTransform", self._dspin(0.0, 5.0, 0.05, 2)),
            ("timeScale", self._dspin(0.05, 2.0, 0.01, 2)),
            ("valDampingScale", self._dspin(0.0, 5.0, 0.05, 2)),
            ("valEasing", self._dspin(0.0, 5.0, 0.05, 2)),
            ("timeShowingIconAppTmp", self._dspin(0.0, 2.0, 0.01, 2)),
            ("delayShowingIconAppTmp", self._dspin(0.0, 2.0, 0.01, 2)),
            ("sensitivityNavBarValue", self._dspin(0.01, 2.0, 0.01, 2)),
            ("maxDragNavValue", self._dspin(10.0, 500.0, 5.0, 2)),
            ("easingForUnlockAnimation", self._dspin(0.0, 2.0, 0.01, 2)),
            ("speedForUnlockAnimation", self._dspin(0.05, 3.0, 0.05, 2)),
            ("animationGroupForUnlockAnimation", self._spin(0, 20, 1)),
            ("animationForUnlockAnimation", self._spin(0, 20, 1)),
        ]

        curves = [
            "cubic-bezier(0.00,0.75,1.00,1.00)",
            "cubic-bezier(0.00,0.48,1.00,1.00)",
            "cubic-bezier(0.22,1.00,0.36,1.00)",
            "cubic-bezier(0.40,0.00,0.20,1.00)",
        ]
        for key, w in specs:
            if key in ("cubic_ratioParam", "cubic_allParam") and isinstance(w, QComboBox):
                w.setEditable(True)
                w.addItems(curves)
            elif key == "positionIconOpening" and isinstance(w, QComboBox):
                w.addItems(["top", "center", "bottom", "icon"])
            elif key == "sizeIconOpening" and isinstance(w, QComboBox):
                w.addItems(["100%", "90%", "85%", "auto"])
            self._widgets[key] = w
            form.addRow(QLabel(key), w)

        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        btns = QHBoxLayout()
        btn_close = QPushButton("Cancel")
        btn_save = QPushButton("Save")
        btn_close.clicked.connect(self.reject)
        btn_save.clicked.connect(self._save)
        btns.addWidget(btn_close)
        btns.addWidget(btn_save)
        layout.addLayout(btns)

    def _fill(self, cfg: dict) -> None:
        for k, w in self._widgets.items():
            v = cfg.get(k, DEFAULT_ANIM_CONFIG[k])
            if isinstance(w, QDoubleSpinBox):
                w.setValue(float(v))
            elif isinstance(w, QSpinBox):
                w.setValue(int(round(float(v))))
            elif isinstance(w, QComboBox):
                idx = w.findText(str(v))
                if idx >= 0:
                    w.setCurrentIndex(idx)
                else:
                    w.setEditText(str(v))

    def _save(self) -> None:
        res = dict(DEFAULT_ANIM_CONFIG)
        for k, w in self._widgets.items():
            if isinstance(w, QDoubleSpinBox):
                res[k] = round(float(w.value()), 4)
            elif isinstance(w, QSpinBox):
                res[k] = int(w.value())
            elif isinstance(w, QComboBox):
                res[k] = w.currentText().strip()
        save_home_anim_config(res, self._base_dir)
        self.config_updated.emit(res)
        self.accept()
