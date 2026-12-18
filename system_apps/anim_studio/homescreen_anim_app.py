import json
from pathlib import Path

DEFAULT_ANIM_CONFIG = {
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
    "animationForUnlockAnimation": 1,
}


def config_path(base_dir: Path | None = None) -> Path:
    root = base_dir if base_dir is not None else Path.cwd()
    return root / "yuriui_data" / "animation_config.json"


def load_home_anim_config(base_dir: Path | None = None) -> dict:
    cfg = dict(DEFAULT_ANIM_CONFIG)
    p = config_path(base_dir)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k in cfg:
                    if k in data:
                        cfg[k] = data[k]
        except Exception:
            pass
    return cfg


def save_home_anim_config(cfg: dict, base_dir: Path | None = None) -> Path:
    p = config_path(base_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    merged = dict(DEFAULT_ANIM_CONFIG)
    for k in merged:
        if k in cfg:
            merged[k] = cfg[k]
    p.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    return p


def build_homescreen_anim_app_entry(
    app_id: str = "hs_anim_customizer",
    name: str = "Anim Studio",
    icon: str = "",
) -> dict:
    """Return a Home Screen app grid entry that opens the animation customizer app."""
    return {
        "id": app_id,
        "name": name,
        "icon": icon,
        "action": "open_anim_customizer",
        "system_app": True,
    }


def register_on_homescreen(apps_list: list[dict], base_dir: Path | None = None) -> list[dict]:
    """Ensure the animation customizer app entry is present in the Home Screen apps list."""
    entry = build_homescreen_anim_app_entry()
    if not any(item.get("id") == entry["id"] for item in apps_list):
        apps_list.append(entry)
    save_home_anim_config(load_home_anim_config(base_dir), base_dir)
    return apps_list
