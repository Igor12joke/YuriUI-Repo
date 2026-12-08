# Налаштування QEMU для YuriUI (Українська)

[<- Назад до посібника](README.md) | [English](../EN/QEMU.md) | [Русский](../RU/QEMU.md)

Вбудований застосунок **QEMU** із **YuriStore** запускає віртуальні машини в headless-режимі (`vnc=127.0.0.1:1`) і стримить зображення, тачпад та клавіатуру прямо у вікно YuriUI.

## 1. Встановлення QEMU на Linux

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

*(Рекомендовано для максимальної швидкості — додати користувача до групи KVM):*
```bash
sudo usermod -aG kvm $USER
```
*(Після цього перезайдіть у систему.)*

## 2. Встановлення QEMU на Windows

1. Встановіть QEMU через `winget` (у PowerShell) або завантажте інсталятор із [qemu.org](https://www.qemu.org/download/#windows):
```powershell
winget install SoftwareFreedomConservancy.QEMU
```
2. Додайте папку QEMU (`C:\Program Files\qemu`) до змінної середовища **`PATH`**, щоб YuriUI автоматично знаходив `qemu-system-x86_64.exe` і `qemu-img.exe`.
3. Перезапустіть термінал та **YuriUI**.

## 3. Налаштування та запуск усередині YuriUI

1. Відкрийте **YuriStore** та встановіть **QEMU**.
2. Покладіть образ `.iso`, `.img` або `.qcow2` у `yuriui_data/YFS/Downloads/` (або оберіть із будь-якої папки через вбудований провідник).
3. Оберіть параметри:
   * **Arch**: `x86_64` (швидше з KVM) або `ARM64 (aarch64)`.
   * **Boot**: `Legacy BIOS` або `UEFI (OVMF)`.
   * **RAM**: `1024 / 2048 / 4096 MB`.
   * **Res**: `640x480`, `800x600` або `480x800` (передає віртуальний EDID у `virtio-vga`/`virtio-gpu-pci`, щоб Linux автоматично перемикав роздільну здатність).
4. Натисніть **Boot QEMU**.
5. Кнопка **`...`** зверху праворуч відкриває керування VM: **Touchpad** (з LMB/RMB), **Keyboard** (екранна клавіатура), **Rotate 90**, **Vol Up/Down**, **Reboot**, **Minimize** і **Shut Down**.
