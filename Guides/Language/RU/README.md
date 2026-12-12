# YuriUI OS V3 — Руководство (Русский)

[<- Назад к README](../../../README.md) | [English](../EN/README.md) | [Українська](../UK/README.md)

**YuriUI OS V3** — кастомная интерактивная мобильная оболочка на **Python + PyQt6** с поддержкой нативных `.ypkg`-приложений, изолированной файловой системой **YFS**, магазином **YuriStore** и встроенным стримингом виртуальных машин **QEMU**.

Репозиторий: [Igor12joke/YuriUI-Repo](https://github.com/Igor12joke/YuriUI-Repo)

## Основные возможности

- **Три стиля стекла (`Liquid Glass` / `Frozen Glass` / `Soft Glass`)**: живое размытие обоев, спекулярные блики (Highlights) и свечение (Glow) в шторке управления, центре уведомлений и доке.
- **60-FPS анимации и iOS-стек Недавних**: плавное открытие/закрытие с иконок с перехватом на лету, настройка скорости (`1X | 2X | 3X`), размера иконок (`50% | 100% | 150%`) и сетки (`4X5 | 4X6 | 5X6`), карусель недавних со свайпом.
- **YFS (Yuri File System)**: изолированное пространство `yuriui_data/YFS/` (`Documents`, `Downloads`, `Music`, `Pictures`, `System`), единое для Файлов, Терминала, Браузера и Музыки.
- **YuriStore (18 `.ypkg` программ) + OTA**: встроенный магазин с автообновлениями (включая **QEMU Headless**, **Музыку**, **Камеру**, **Терминал**, **Yandere 3D**, **BytesFree** и др.).
- **YuriPay**: встроенный кошелёк с валютой `YP`, переводами, промокодами и защитой баланса.

## Установка

### Linux (Доступно сейчас)

#### 1. Системные зависимости

**Arch Linux / EndeavourOS / Manjaro:**
```bash
sudo pacman -S --needed git python python-pip python-pyqt6 qt6-svg xcb-util-cursor python-pyqt6-webengine python-pyqt6-multimedia python-pillow tailscale
```

*(Опционально, для приложения **QEMU** в YuriStore):*
```bash
sudo pacman -S --needed qemu-desktop qemu-system-aarch64 edk2-ovmf edk2-aarch64
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv python3-pyqt6 python3-pyqt6.qtsvg python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
```
*(Для **BytesFree** и сетевых приложений дополнительно установите `tailscale`: `curl -fsSL https://tailscale.com/install.sh | sh` на Debian/Ubuntu или `sudo pacman -S --needed tailscale` на Arch.)*


**Fedora:**
```bash
sudo dnf install -y git python3 python3-pip python3-pyqt6 qt6-qtsvg python3-pyqt6-webengine python3-pillow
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

### Termux (Android, Non-Root — Доступно сейчас)

> **Если используете `proot-distro` с Arch Linux (`archlinux`):** внутри контейнера ставьте `pacman -Syu --noconfirm git python python-pip python-pyqt6 qt6-svg xcb-util-cursor python-pillow tailscale`.

Запуск **без root-прав** через **Termux:X11** и `proot-distro` (Debian).

#### 1. Установите приложения на Android
Скачайте и установите с GitHub / F-Droid (версия из Google Play устарела):
- **Termux**
- **Termux:X11**

#### 2. Настройка Termux и установка Debian (без root)
Откройте **Termux** и выполните:
```bash
pkg update && pkg upgrade -y
pkg install -y x11-repo
pkg install -y termux-x11-nightly proot-distro pulseaudio
proot-distro install debian
```

#### 3. Установка YuriUI внутри Debian
Войдите в контейнер с общим `/tmp`:
```bash
proot-distro login debian --shared-tmp
```
Внутри Debian установите зависимости и клонируйте репозиторий:
```bash
apt update && apt upgrade -y
apt install -y git python3 python3-pip python3-pyqt6 python3-pyqt6.qtsvg python3-pyqt6.qtwebengine python3-pyqt6.qtmultimedia python3-pil
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
```

#### 4. Запуск YuriUI на экране телефона
1. В первой вкладке Termux запустите X11-сервер и откройте приложение **Termux:X11**:
```bash
termux-x11 :0 &
```
2. Войдите в Debian и запустите YuriUI:
```bash
proot-distro login debian --shared-tmp
export DISPLAY=:0
export QT_QPA_PLATFORM=xcb
export QTWEBENGINE_DISABLE_SANDBOX=1
cd YuriUI-Repo && python3 main.py
```

### Windows 11 (Доступно сейчас — Подтверждена стабильная работа)

YuriUI протестирован и **стабильно работает на Windows 11**: корректно функционируют основной интерфейс, WebEngine-приложения, встроенный стек анимаций и консольный режим XMB (`--xmb` / `F10`).

#### 1. Установите Python 3.11+ и Git
Установите **Python 3.11 или 3.12 (64-bit)** с [python.org](https://www.python.org/downloads/windows/) (обязательно отметьте **Add python.exe to PATH**) или через `winget` в PowerShell:
```powershell
winget install Python.Python.3.12
winget install Git.Git
```

#### 2. Клонирование и запуск (PowerShell)
```powershell
git clone https://github.com/Igor12joke/YuriUI-Repo.git
cd YuriUI-Repo
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

*(Для запуска сразу в консольном режиме XMB используйте `python main.py --xmb` или нажмите `F10` в запущенной оболочке.)*

### Другие платформы

| Платформа | Статус | Примечание |
| :--- | :--- | :--- |
| **Linux** | Готово | См. инструкцию выше |
| **Termux (Non-Root, Android)** | Готово | См. инструкцию выше (`Termux:X11` + `proot-distro`) |
| **Windows 11** | Готово (стабильно) | Протестировано, см. инструкцию выше (Python 3.11+) |
| **macOS** | Скоро | Поддержка Apple Silicon и Intel через PyQt6 |
| **iOS** | Скоро | В планах |
## Горячие клавиши и жесты

- **`X` / `Ч`** — закрыть активную программу или шторку/недавние.
- **`Esc`** — заблокировать экран.
- **`+` / `-`** — громкость выше / ниже.
- **Нижняя полоса жестов** — потянуть вверх для возврата домой; потянуть и удержать для открытия **Недавних**.
- **Статус-бар** — потянуть/нажать на часы для центра уведомлений, на батарею для шторки управления.

- **Настройка QEMU (Linux и Windows)**: [Guides/Language/RU/QEMU.md](QEMU.md)

## Аварийное обновление (Emergency Update)

Если после OTA-обновления или ручных правок YuriUI не запускается, зависает или не даёт выйти:

1. **Принудительно остановите YuriUI** (в терминале нажмите `Ctrl + C` или в новой вкладке выполните):
```bash
pkill -f main.py
```

2. **Сбросьте файлы до актуальной версии с GitHub (если установлен через `git`):**
```bash
cd YuriUI-Repo && git fetch origin && git reset --hard origin/master
```

3. **Или скачайте `main.py` и `ota.json` напрямую (в обход кэша CDN):**
```bash
cd YuriUI-Repo
curl -L "https://raw.githubusercontent.com/Igor12joke/YuriUI-Repo/master/main.py?t=$(date +%s)" -o main.py
curl -L "https://raw.githubusercontent.com/Igor12joke/YuriUI-Repo/master/ota.json?t=$(date +%s)" -o ota.json
```

4. **Временный откат на старый коммит (если нужно проверить прошлую версию):**
```bash
git log --oneline -n 20
git checkout -f <ХЭШ_КОММИТА>
# Вернуться обратно на актуальную версию:
git checkout -f master
```
