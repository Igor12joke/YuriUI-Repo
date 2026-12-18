"""Finds Saiko no Sutoka (.exe or Linux binary) in YFS/Games/Saiko or Assests/Game,
patches Unity boot.config for cut-down shaders, and launches via Wine/Native.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def find_game_executable(yfs_dir: Path, assets_dir: Path) -> Path | None:
    search_roots = [
        yfs_dir / "Games" / "Saiko",
        yfs_dir / "Games",
        yfs_dir / "Downloads",
        assets_dir / "Game",
        yfs_dir,
    ]
    # Prefer Windows .exe or Linux binary matching Saiko
    for root in search_roots:
        if not root.is_dir():
            continue
        for pat in ("*Saiko*.exe", "*saiko*.exe", "*.exe"):
            hits = sorted(root.rglob(pat))
            if hits:
                return hits[0]
        for pat in ("*Saiko*.x86_64", "*saiko*.x86_64"):
            hits = sorted(root.rglob(pat))
            if hits:
                return hits[0]
    return None


def patch_unity_boot_config(exe_path: Path) -> str:
    """Disables heavy Unity job/shader overhead in *_Data/boot.config."""
    parent = exe_path.parent
    data_dirs = [d for d in parent.iterdir() if d.is_dir() and d.name.endswith("_Data")]
    if not data_dirs:
        return "No *_Data folder found (skipped boot.config patch)"

    boot_cfg = data_dirs[0] / "boot.config"
    lines = []
    if boot_cfg.is_file():
        lines = boot_cfg.read_text(encoding="utf-8", errors="replace").splitlines()

    desired = {
        "gfx-enable-gfx-jobs": "0",
        "gfx-enable-native-gfx-jobs": "0",
        "wait-for-native-debugger": "0",
        "hdr-display-enabled": "0",
    }
    existing_keys = set()
    new_lines = []
    for ln in lines:
        if "=" in ln:
            k = ln.split("=", 1)[0].strip()
            if k in desired:
                new_lines.append(f"{k}={desired[k]}")
                existing_keys.add(k)
                continue
        new_lines.append(ln)
    for k, v in desired.items():
        if k not in existing_keys:
            new_lines.append(f"{k}={v}")

    boot_cfg.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return f"Patched {boot_cfg.name} in {data_dirs[0].name}"


def build_launch_command(
    exe_path: Path,
    yfs_dir: Path,
    preset: str = "potato",
    res: tuple[int, int] = (800, 450),
    api_backend: str = "glcore",
) -> tuple[list[str], dict[str, str]]:
    w, h = res
    unity_args = [
        "-screen-fullscreen", "0",
        "-screen-width", str(w),
        "-screen-height", str(h),
        "-nolog",
    ]

    if preset == "potato":
        unity_args.extend([
            "-screen-quality", "Fastest",
            "-disable-gpu-skinning",
        ])
    elif preset == "low":
        unity_args.extend(["-screen-quality", "Fast"])

    if api_backend == "glcore":
        unity_args.append("-force-glcore33")
    elif api_backend == "dx10":
        unity_args.extend(["-force-d3d11", "-force-feature-level-10-0"])
    elif api_backend == "dx9":
        unity_args.extend(["-force-d3d11", "-force-feature-level-9-3"])

    env = os.environ.copy()
    env["WINEDEBUG"] = "-all"
    env["PROTON_USE_WINED3D"] = "1"
    env["__GL_SHADER_DISK_CACHE"] = "1"

    if exe_path.suffix.lower() == ".exe":
        wine_bin = shutil.which("wine64") or shutil.which("wine")
        if not wine_bin:
            raise RuntimeError("Wine is not installed (sudo pacman -S wine)")
        prefix = yfs_dir.parent / "wine_prefixes" / "saiko"
        prefix.mkdir(parents=True, exist_ok=True)
        env["WINEPREFIX"] = str(prefix)
        cmd = [wine_bin, str(exe_path), *unity_args]
    else:
        os.chmod(exe_path, os.stat(exe_path).st_mode | 0o111)
        cmd = [str(exe_path), *unity_args]

    return cmd, env
