import json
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

USER_PRESET_CONFIG = {
    "time_allTmp": 0.31,
    "valScaleApp": 90,
    "valScaleWallpaper": 128,
    "cubic_ratioParam": "cubic-bezier(0.00,0.75,1.00,1.00)",
    "cubic_allParam": "cubic-bezier(0.00,0.48,1.00,1.00)",
    "timeHidingIconAppTmp": 0.3,
    "delayHidingIconAppTmp": 0,
    "positionIconOpening": "top",
    "sizeIconOpening": "100%",
    "valTimeTransform": 0.4,
    "valDampingTransform": 0,
    "timeScale": 0.4,
    "valDampingScale": 0,
    "valEasing": 0,
    "timeShowingIconAppTmp": 0.31,
    "delayShowingIconAppTmp": 0.17,
    "sensitivityNavBarValue": 0.11,
    "maxDragNavValue": 100.0,
    "easingForUnlockAnimation": 0.25,
    "speedForUnlockAnimation": 0.6,
    "animationGroupForUnlockAnimation": 1,
    "animationForUnlockAnimation": 1
}


def get_presets_dir(base_dir: Path | None = None) -> Path:
    root = base_dir if base_dir is not None else Path.cwd()
    p = root / "yuriui_data" / "anim_presets"
    p.mkdir(parents=True, exist_ok=True)
    return p


def ensure_default_presets(base_dir: Path | None = None) -> Path:
    pdir = get_presets_dir(base_dir)
    preset_file = pdir / "user_preset.json"
    if not preset_file.exists():
        preset_file.write_text(json.dumps(USER_PRESET_CONFIG, indent=2) + "\n", encoding="utf-8")
    active_file = (base_dir if base_dir is not None else Path.cwd()) / "yuriui_data" / "animation_config.json"
    active_file.parent.mkdir(parents=True, exist_ok=True)
    if not active_file.exists():
        active_file.write_text(json.dumps(USER_PRESET_CONFIG, indent=2) + "\n", encoding="utf-8")
    return preset_file


def load_active_config(base_dir: Path | None = None) -> dict:
    ensure_default_presets(base_dir)
    active_file = (base_dir if base_dir is not None else Path.cwd()) / "yuriui_data" / "animation_config.json"
    cfg = dict(USER_PRESET_CONFIG)
    try:
        data = json.loads(active_file.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for k in cfg:
                if k in data:
                    cfg[k] = data[k]
    except Exception:
        pass
    return cfg


def save_active_config(cfg: dict, base_dir: Path | None = None, preset_name: str | None = None) -> Path:
    root = base_dir if base_dir is not None else Path.cwd()
    merged = dict(USER_PRESET_CONFIG)
    for k in merged:
        if k in cfg:
            merged[k] = cfg[k]
    active_file = root / "yuriui_data" / "animation_config.json"
    active_file.parent.mkdir(parents=True, exist_ok=True)
    active_file.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    if preset_name:
        safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in preset_name.strip())
        if safe:
            pfile = get_presets_dir(root) / f"{safe}.json"
            pfile.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    return active_file


class AnimationCustomizerWindow(QDialog):
    """Full animation customizer with user JSON preset loader & editor."""

    config_applied = pyqtSignal(dict)

    def __init__(self, initial_cfg: dict | None = None, base_dir: Path | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("YuriUI Animation Customizer")
        self.setModal(True)
        self.resize(460, 640)
        self._base_dir = base_dir
        self._cfg = dict(USER_PRESET_CONFIG)
        if isinstance(initial_cfg, dict):
            for k in self._cfg:
                if k in initial_cfg:
                    self._cfg[k] = initial_cfg[k]
        else:
            self._cfg = load_active_config(base_dir)
        self._fields: dict[str, QWidget] = {}
        self._build_ui()
        self._load_to_ui(self._cfg)

    def _dspin(self, lo: float, hi: float, step: float, dec: int = 2) -> QDoubleSpinBox:
        sb = QDoubleSpinBox()
        sb.setRange(lo, hi)
        sb.setSingleStep(step)
        sb.setDecimals(dec)
        return sb

    def _spin(self, lo: int, hi: int, step: int = 1) -> QSpinBox:
        sb = QSpinBox()
        sb.setRange(lo, hi)
        sb.setSingleStep(step)
        return sb

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("Animation Customizer & Presets")
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        layout.addWidget(title)

        preset_bar = QHBoxLayout()
        self.preset_combo = QComboBox()
        self._refresh_preset_list()
        btn_load_preset = QPushButton("Load Preset")
        btn_user_preset = QPushButton("User JSON Preset")
        btn_load_preset.clicked.connect(self._on_load_selected_preset)
        btn_user_preset.clicked.connect(lambda: self._load_to_ui(USER_PRESET_CONFIG))
        preset_bar.addWidget(self.preset_combo, 1)
        preset_bar.addWidget(btn_load_preset)
        preset_bar.addWidget(btn_user_preset)
        layout.addLayout(preset_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        form = QFormLayout(inner)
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
            self._fields[key] = w
            form.addRow(QLabel(key), w)

        scroll.setWidget(inner)
        layout.addWidget(scroll, 1)

        btns = QHBoxLayout()
        btn_cancel = QPushButton("Close")
        btn_save_preset = QPushButton("Save as Preset")
        btn_apply = QPushButton("Apply")
        btn_cancel.clicked.connect(self.reject)
        btn_save_preset.clicked.connect(self._on_save_preset)
        btn_apply.clicked.connect(self._on_apply)
        btns.addWidget(btn_cancel)
        btns.addWidget(btn_save_preset)
        btns.addWidget(btn_apply)
        layout.addLayout(btns)

    def _refresh_preset_list(self) -> None:
        self.preset_combo.clear()
        self.preset_combo.addItem("user_preset")
        pdir = get_presets_dir(self._base_dir)
        for p in sorted(pdir.glob("*.json")):
            if p.stem != "user_preset":
                self.preset_combo.addItem(p.stem)

    def _load_to_ui(self, cfg: dict) -> None:
        for k, w in self._fields.items():
            v = cfg.get(k, USER_PRESET_CONFIG[k])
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

    def _read_from_ui(self) -> dict:
        out = dict(USER_PRESET_CONFIG)
        for k, w in self._fields.items():
            if isinstance(w, QDoubleSpinBox):
                out[k] = round(float(w.value()), 4)
            elif isinstance(w, QSpinBox):
                out[k] = int(w.value())
            elif isinstance(w, QComboBox):
                out[k] = w.currentText().strip()
        return out

    def _on_load_selected_preset(self) -> None:
        name = self.preset_combo.currentText().strip()
        pfile = get_presets_dir(self._base_dir) / f"{name}.json"
        if pfile.exists():
            try:
                data = json.loads(pfile.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._load_to_ui(data)
                    return
            except Exception:
                pass
        self._load_to_ui(USER_PRESET_CONFIG)

    def _on_save_preset(self) -> None:
        cfg = self._read_from_ui()
        save_active_config(cfg, self._base_dir, preset_name="custom_preset")
        self._refresh_preset_list()

    def _on_apply(self) -> None:
        cfg = self._read_from_ui()
        self._cfg = cfg
        save_active_config(cfg, self._base_dir)
        self.config_applied.emit(cfg)
        self.accept()
