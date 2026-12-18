"""Saiko no Sutoka DX9-only Wine Runner (cut-down shaders + boot.config patcher)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def find_game_executable(yfs_dir: Path, assets_dir: Path) -> Path | None:
    search_roots = [
        yfs_dir / "Games" / "Saiko",
        yfs_dir / "Games",
        yfs_dir / "Downloads",
        assets_dir / "Game",
        yfs_dir,
    ]
    for root in search_roots:
        if not root.is_dir():
            continue
        for pat in ("*Saiko*.exe", "*saiko*.exe", "*.exe"):
            hits = sorted(root.rglob(pat))
            if hits:
                return hits[0]
    return None


def patch_unity_boot_config(exe_path: Path) -> str:
    parent = exe_path.parent
    data_dirs = [d for d in parent.iterdir() if d.is_dir() and d.name.endswith("_Data")]
    if not data_dirs:
        return "No *_Data folder found"

    boot_cfg = data_dirs[0] / "boot.config"
    lines = boot_cfg.read_text(encoding="utf-8", errors="replace").splitlines() if boot_cfg.is_file() else []
    desired = {
        "gfx-enable-gfx-jobs": "0",
        "gfx-enable-native-gfx-jobs": "0",
        "wait-for-native-debugger": "0",
        "hdr-display-enabled": "0",
    }
    seen = set()
    out = []
    for ln in lines:
        if "=" in ln:
            k = ln.split("=", 1)[0].strip()
            if k in desired:
                out.append(f"{k}={desired[k]}")
                seen.add(k)
                continue
        out.append(ln)
    for k, v in desired.items():
        if k not in seen:
            out.append(f"{k}={v}")
    boot_cfg.write_text("\n".join(out) + "\n", encoding="utf-8")
    return f"Patched {boot_cfg.name} in {data_dirs[0].name}"


def build_dx9_wine_command(
    exe_path: Path,
    yfs_dir: Path,
    display_num: int,
    res: tuple[int, int] = (800, 450),
    potato: bool = True,
) -> tuple[list[str], dict[str, str]]:
    wine_bin = shutil.which("wine64") or shutil.which("wine")
    if not wine_bin:
        raise RuntimeError("Wine is not installed (sudo pacman -S wine)")

    w, h = res
    prefix = yfs_dir.parent / "wine_prefixes" / "saiko"
    prefix.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["DISPLAY"] = f":{display_num}"
    env["SDL_VIDEODRIVER"] = "x11"
    env["WINEPREFIX"] = str(prefix)
    env["WINEDEBUG"] = "-all"
    env["PROTON_USE_WINED3D"] = "1"
    env["__GL_SHADER_DISK_CACHE"] = "1"

    unity_args = [
        "-force-d3d11",
        "-force-feature-level-9-3",
        "-screen-fullscreen", "0",
        "-screen-width", str(w),
        "-screen-height", str(h),
        "-nolog",
    ]
    if potato:
        unity_args.extend(["-screen-quality", "Fastest", "-disable-gpu-skinning"])

    # Run inside Wine virtual desktop inside isolated Xvfb display (no external window on Hyprland)
    cmd = [
        wine_bin,
        "explorer",
        f"/desktop=YuriSaiko,{w}x{h}",
        str(exe_path),
        *unity_args,
    ]
    return cmd, env
