# QEMU Setup Guide for YuriUI (English)

[<- Back to Guide](README.md) | [Русский](../RU/QEMU.md) | [Українська](../UK/QEMU.md)

The **QEMU** app in **YuriStore** runs virtual machines headlessly (`vnc=127.0.0.1:1`) and streams the display, touchpad, and keyboard directly inside YuriUI.

## 1. Installing QEMU on Linux

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed qemu-desktop qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y qemu-system-x86 qemu-system-arm qemu-utils ovmf qemu-efi-aarch64
```

**Fedora:**
```bash
sudo dnf install -y qemu-system-x86 qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

*(Recommended for near-native speed — add your user to the `kvm` group):*
```bash
sudo usermod -aG kvm $USER
```
*(Log out and back in for the group change to take effect.)*

## 2. Installing QEMU on Windows

1. Install QEMU via `winget` (PowerShell) or download the official installer from [qemu.org](https://www.qemu.org/download/#windows):
```powershell
winget install SoftwareFreedomConservancy.QEMU
```
2. Add the QEMU folder (`C:\Program Files\qemu`) to your system **`PATH`** so YuriUI detects `qemu-system-x86_64.exe` and `qemu-img.exe` automatically.
3. Restart your terminal and **YuriUI**.

## 3. Configuring & Booting Inside YuriUI

1. Open **YuriStore** and install **QEMU**.
2. Place your `.iso`, `.img`, or `.qcow2` image in `yuriui_data/YFS/Downloads/` (or browse any folder with the built-in File Chooser).
3. Configure VM options:
   * **Arch**: `x86_64` (fastest with KVM) or `ARM64 (aarch64)`.
   * **Boot**: `Legacy BIOS` or `UEFI (OVMF)`.
   * **RAM**: `1024 / 2048 / 4096 MB`.
   * **Res**: `640x480`, `800x600`, or `480x800` (passes virtual EDID via `virtio-vga`/`virtio-gpu-pci` so Linux guests auto-switch resolution).
4. Tap **Boot QEMU**.
5. Use the top-right **`...`** button for **Touchpad** (with LMB/RMB), **Keyboard** (on-screen RFB keyboard), **Rotate 90**, **Vol Up/Down**, **Reboot**, **Minimize**, and **Shut Down**.
