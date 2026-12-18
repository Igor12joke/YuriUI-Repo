"""Finds exported Godot 4 binary (Bins/*.x86_64), pack (Assests/*.pck),
or project.godot inside Assests/Project/ or YFS/Games/Godot/, and launches via prime-run + opengl3.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def find_godot_target(bins_dir: Path, assets_dir: Path, yfs_dir: Path) -> tuple[str, Path] | None:
    # 1. Native exported binary in Bins/
    if bins_dir.is_dir():
        for pat in ("*.x86_64", "*.bin", "*"):
            for p in sorted(bins_dir.iterdir()):
                if p.is_file() and not p.name.endswith(".pck") and (p.suffix == ".x86_64" or os.access(p, os.X_OK)):
                    return ("binary", p)

    # 2. .pck pack in Assests/ or Bins/
    for root in (assets_dir, bins_dir, yfs_dir / "Games" / "Godot"):
        if root.is_dir():
            pcks = sorted(root.rglob("*.pck"))
            if pcks:
                return ("pck", pcks[0])

    # 3. Unexported project.godot in Assests/Project/ or YFS/Games/Godot/
    for root in (assets_dir / "Project", yfs_dir / "Games" / "Godot"):
        if root.is_dir():
            projs = sorted(root.rglob("project.godot"))
            if projs:
                return ("project", projs[0].parent)

    return None


def build_godot_command(
    kind: str,
    target: Path,
    display_num: int,
    res: tuple[int, int] = (960, 540),
    use_prime: bool = True,
    use_opengl3: bool = True,
) -> tuple[list[str], dict[str, str]]:
    w, h = res
    env = os.environ.copy()
    env["DISPLAY"] = f":{display_num}"
    env["SDL_VIDEODRIVER"] = "x11"

    base_args = [
        "--resolution", f"{w}x{h}",
        "--position", "0,0",
    ]
    if use_opengl3:
        base_args.extend(["--rendering-driver", "opengl3"])

    if kind == "binary":
        os.chmod(target, os.stat(target).st_mode | 0o111)
        cmd = [str(target), *base_args]
    else:
        godot_bin = shutil.which("godot") or shutil.which("godot4")
        if not godot_bin:
            raise RuntimeError("Godot 4 binary not found in PATH")
        if kind == "pck":
            cmd = [godot_bin, "--main-pack", str(target), *base_args]
        else:
            cmd = [godot_bin, "--path", str(target), *base_args]

    if use_prime and shutil.which("prime-run"):
        cmd = ["prime-run", *cmd]

    return cmd, env
