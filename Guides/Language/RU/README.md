# YuriUI OS V3 — Руководство (Русский)

[<- Назад к README](../../../README.md) | [English](../EN/README.md) | [Українська](../UK/README.md)

**YuriUI OS V3** — кастомная интерактивная мобильная оболочка на **Python + PyQt6** с поддержкой нативных `.ypkg`-приложений, изолированной файловой системой **YFS**, магазином **YuriStore** и встроенным стримингом виртуальных машин **QEMU**.

Репозиторий: [Igor12joke/YuriUI-Repo](https://github.com/Igor12joke/YuriUI-Repo)

## Основные возможности

* **Три стиля стекла (`Liquid Glass` / `Frozen Glass` / `Soft Glass`)**: живое размытие обоев, спекулярные блики (Highlights) и свечение (Glow) в шторке управления, центре уведомлений и доке.
* **60-FPS анимации и iOS-стек Недавних**: плавное открытие/закрытие с иконок с перехватом на лету, настройка скорости (`1X | 2X | 3X`), размера иконок (`50% | 100% | 150%`) и сетки (`4X5 | 4X6 | 5X6`), карусель недавних со свайпом.
* **YFS (Yuri File System)**: изолированное пространство `yuriui_data/YFS/` (`Documents`, `Downloads`, `Music`, `Pictures`, `System`), единое для Файлов, Терминала, Браузера и Музыки.
* **YuriStore (18 `.ypkg` программ) + OTA**: встроенный магазин с автообновлениями (включая **QEMU Headless**, **Музыку**, **Камеру**, **Терминал**, **Yandere 3D**, **BytesFree** и др.).
* **YuriPay**: встроенный кошелёк с валютой `YP`, переводами, промокодами и защитой баланса.

## Установка

### Linux (Доступно сейчас)

#### 1. Системные зависимости

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed git python python-pip python-pyqt6 python-pyqt6-webengine python-pyqt6-multimedia python-pillow
```

*(Опционально, для приложения **QEMU** в YuriStore):*
```bash
sudo pacman -S --needed qemu-desktop qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv python3-pyqt6 python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
```

**Fedora:**
```bash
sudo dnf install -y git python3 python3-pip python3-pyqt6 python3-pyqt6-webengine python3-pillow
```

#### 2. Клонирование и запуск

```bash
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
python main.py
```

Если ставишь зависимости через `pip` (внутри `venv`):
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Другие платформы

| Платформа | Статус | Примечание |
| :--- | :--- | :--- |
| **Termux (Non-Root, Android)** | Скоро | Запуск без root через `Termux:X11` + `proot-distro` |
| **Windows** | Скоро | Нативный установщик / запуск через Python 3.11+ |
| **macOS** | Скоро | Поддержка Apple Silicon и Intel через PyQt6 |
| **iOS** | Скоро | В планах |

## Горячие клавиши и жесты

* **`X` / `Ч`** — закрыть активную программу или шторку/недавние.
* **`Esc`** — заблокировать экран.
* **`+` / `-`** — громкость выше / ниже.
* **Нижняя полоса жестов** — потянуть вверх для возврата домой; потянуть и удержать для открытия **Недавних**.
* **Статус-бар** — потянуть/нажать на часы для центра уведомлений, на батарею для шторки управления.
