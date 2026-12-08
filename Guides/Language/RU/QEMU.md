# Настройка QEMU для YuriUI (Русский)

[<- Назад к гайду](README.md) | [English](../EN/QEMU.md) | [Українська](../UK/QEMU.md)

Встроенное приложение **QEMU** из **YuriStore** запускает виртуальные машины в headless-режиме (`vnc=127.0.0.1:1`) и стримит картинку, тачпад и клавиатуру прямо внутрь окна YuriUI.

## 1. Установка QEMU на Linux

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

*(Рекомендуется для максимальной скорости — добавить пользователя в группу KVM):*
```bash
sudo usermod -aG kvm $USER
```
*(После этого перезайдите в систему.)*

## 2. Установка QEMU на Windows

1. Установите QEMU через `winget` (в PowerShell) или скачайте установщик с [qemu.org](https://www.qemu.org/download/#windows):
```powershell
winget install SoftwareFreedomConservancy.QEMU
```
2. Добавьте папку QEMU (`C:\Program Files\qemu`) в переменную среды **`PATH`**, чтобы YuriUI автоматически находил `qemu-system-x86_64.exe` и `qemu-img.exe`.
3. Перезапустите терминал и **YuriUI**.

## 3. Настройка и запуск внутри YuriUI

1. Откройте **YuriStore** и установите **QEMU**.
2. Положите образ `.iso`, `.img` или `.qcow2` в `yuriui_data/YFS/Downloads/` (либо выберите из любой папки через встроенный проводник).
3. Настройте параметры:
   * **Arch**: `x86_64` (быстрее с KVM) или `ARM64 (aarch64)`.
   * **Boot**: `Legacy BIOS` или `UEFI (OVMF)`.
   * **RAM**: `1024 / 2048 / 4096 MB`.
   * **Res**: `640x480`, `800x600` или `480x800` (передаёт виртуальный EDID в `virtio-vga`/`virtio-gpu-pci`, чтобы Linux автоматически переключал разрешение).
4. Нажмите **Boot QEMU**.
5. Кнопка **`...`** справа сверху открывает управление VM: **Touchpad** (с LMB/RMB), **Keyboard** (экранная клавиатура), **Rotate 90**, **Vol Up/Down**, **Reboot**, **Minimize** и **Shut Down**.
