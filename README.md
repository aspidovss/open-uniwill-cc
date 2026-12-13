<p align="center">
  <img src="uwccd/web/icon.svg" width="112" height="112" alt="open-uniwill-cc">
</p>

<h1 align="center">open-uniwill-cc</h1>

<p align="center"><b>Open Control Center for Uniwill-based laptops — modes, fans, power, lighting, liquid cooling. No tracking.</b></p>

<p align="center"><b>Possibly the first 100&nbsp;% open Control Center for Windows and Linux that needs no third-party drivers.</b></p>

<p align="center"><b>English</b> · <a href="README.ru.md">Русский</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="docs/STRUCTURE.md">Project structure</a> · <a href="docs/CLI.md">Command line</a></p>

<p align="center">
  <a href="https://github.com/aspidovss/open-uniwill-cc/releases/latest"><img src="https://img.shields.io/badge/Download-latest%20release-e8613c?logo=github&logoColor=white" alt="Download"></a>
  <a href="https://github.com/aspidovss/open-uniwill-cc-mobile-app/releases"><img src="https://img.shields.io/badge/Mobile%20app-Android-176b43?logo=android&amp;logoColor=white" alt="Download the Android app"></a>
</p>

<p align="center">
  <a href="https://github.com/aspidovss/open-uniwill-cc/releases/latest"><img src="https://img.shields.io/github/v/release/aspidovss/open-uniwill-cc?label=release&color=2ea44f" alt="release"></a>
  <a href="https://github.com/aspidovss/open-uniwill-cc/releases"><img src="https://img.shields.io/github/downloads/aspidovss/open-uniwill-cc/total?label=downloads&color=2ea44f" alt="downloads"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4" alt="Windows 10 | 11">
  <img src="https://img.shields.io/badge/Linux-DKMS-f0b400?logo=linux&logoColor=white" alt="Linux">
  <img src="https://img.shields.io/badge/Python-3.9+-3776ab?logo=python&logoColor=white" alt="Python 3.9+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-4c1" alt="license MIT"></a>
  <img src="https://img.shields.io/badge/telemetry-none-4c1" alt="telemetry none">
  <img src="https://img.shields.io/badge/third--party%20drivers-none%20(free%20build)-4c1" alt="no third-party drivers">
  <img src="https://img.shields.io/badge/EC%20access-WMI%20%7C%20OEM%20%7C%20kernel%20module-0078d4" alt="EC access: WMI, OEM driver, kernel module">
</p>

An open replacement for the **Uniwill "Control Center"** (5.52.x) of Uniwill-based gaming laptops, for
**Linux** and **Windows**: performance modes, fan curves, CPU/GPU power limits, RGB keyboard and light bar, battery
care, hardware switches — plus:

- Experimental support for controlling custom liquid cooling systems over BLE with the ESP32-based [**CWC1.0**](https://github.com/aspidovss/esp32-custom-water-cooling) controller. Enter the 16-character BLE key or original USB Access key under Liquid cooling. Standard firmware 1.2.0 supports encrypted setup of 2.4 GHz Wi-Fi over Bluetooth. You can keep the access point enabled. Flow is simulated from the pump relay and cannot detect a blockage. Firmware 1.1.0 adds Wi-Fi, access point controls and web updates. Opening settings pauses both fan curves. Restarting the board turns off the pump and fans.
- **XMG Oasis** liquid cooler and its twins (LCT21001 / LCT22002) over Bluetooth: curves, pump limits, lighting;
- **Flydigi BS1 / BS2 / BS2 Pro / BS3 / BS3 Pro** laptop coolers over Bluetooth LE or USB: five own temperature
  curves, fixed speed, gears, lighting (a port of [THRM](https://github.com/TIANLI0/THRM) by Tianli);
- laptops with **Control Center 3.x (Clevo, Tongfang)** and **Leishen ControlCenter (Thunderobot)** — experimental
  modules on the same pages: modes, fans and keyboard backlight;
- **automation**: rules that switch the mode, profiles and both coolers by power, temperature, load or battery;
  bindings to running programs; MSI Afterburner profiles per mode;
- **BetterRGB** keyboard effects drawn by the service, colour calibration of the keyboard and the light bar;
- **sensor history**, a diagnostic report, built-in help, an external API for scripts and Home Assistant;
- The **Android app** pairs over your local network by QR code. Monitor temperatures and fan speeds, switch performance modes and adjust lighting from your phone. [Download the app](https://github.com/aspidovss/open-uniwill-cc-mobile-app/releases)
- the interface in **English, Russian and Simplified Chinese** (any other language is one JSON file).

**Everything runs in a standalone background service** (`uwccd`, systemd on Linux, a Windows service): it applies
your settings at boot and after sleep and keeps the fan curves, power limits, the liquid cooler, the Flydigi cooler
and the automation rules working with no window open — without the original OEM service and its Microsoft Store
app. The window, the tray app and the `uwccctl` command line are only remote controls for it.

## 100 % open, no third-party drivers

As far as we know, this is **the first Control Center for Uniwill laptops that runs fully on open code, on Windows and
on Linux, without the manufacturer's driver or any other third-party driver**:

| | How the program reaches the embedded controller (EC) | Proprietary files |
|---|---|---|
| **Windows — free build** | **WMI**: the firmware's own WMI interface (`root\WMI AcpiTest_MULong`) through the driver built into Windows | **none** |
| Windows — non-free build | the manufacturer's OEM driver `UWACPIDriver.sys` (fastest, all functions), WMI as a fallback | OEM driver |
| **Linux** | the open kernel module `uwcc` (DKMS, source in [`kernel/`](kernel)), fallback `acpi_call` | **none** |

**Key feature — EC access through WMI.** Windows already ships the driver the firmware needs (`wmiacpi.sys`), so the
free build controls modes, power limits, cTGP / Dynamic Boost, Fan Boost, fan curves, battery protection, switches,
the light bar and the liquid cooler **without installing any driver**. It is slower (~125 ms per EC access: the mode is
applied first, the fan curve follows in the background) and two firmware methods stay with the OEM driver — the
liquid-cooling power level (`PWUP`) and the firmware limit table (`SMRW`, replaced by the platform profile). Details,
measurements and the register map: [docs/EC](docs/EC/README.md).

Around it: **EC Manager** (choose OEM / WMI, administrator-only settings, hard power caps), **platform profiles** as data
files and a **self-check** that tells what works on your laptop and makes a profile you can send for a new model —
[docs/EC/Platforms.md](docs/EC/Platforms.md). WMI access is tested on MAIBENBEN Tsunami X629 / Mechrevo Questyle 16
Super / XMG NEO 16 (E23); on other models every function stays off until the self-check confirms it.

> **Unofficial.** Not affiliated with or supported by Uniwill or any laptop vendor. It writes to the embedded
> controller (EC) of your laptop exactly like the original service does, but use it at your own risk.
> The original Control Center can be restored at any time (see *Uninstall*).

> [!WARNING]
> **AI-generated project.** All source code, documentation and other text in this repository were generated by an
> AI model at the request and under the direction of the maintainer. The maintainer tested the program on a real
> laptop (see *Tested on*). Review the code before relying on it.

<p align="center">
  <img src="docs/screenshots/monitor.png" width="49%" alt="System monitor with the liquid cooler and the Flydigi BS cooler">
  <img src="docs/screenshots/flydigi.png" width="49%" alt="Flydigi BS cooler: five own temperature curves">
  <img src="docs/screenshots/modes.png" width="49%" alt="Modes and power limits">
  <img src="docs/screenshots/fans.png" width="49%" alt="Fan curves">
  <img src="docs/screenshots/liquid.png" width="49%" alt="Liquid cooler">
  <img src="docs/screenshots/automation.png" width="49%" alt="Automatic profile switching">
  <img src="docs/screenshots/betterrgb.png" width="49%" alt="Keyboard lighting with the BetterRGB effects">
  <img src="docs/screenshots/calibration.png" width="49%" alt="Colour calibration of the keyboard">
  <img src="docs/screenshots/battery.png" width="49%" alt="Battery care">
  <img src="docs/screenshots/info-windows.png" width="49%" alt="System information on Windows">
  <img src="docs/screenshots/ec-manager.png" width="49%" alt="EC Manager: free build, WMI path">
  <img src="docs/screenshots/help.png" width="49%" alt="Built-in help">
</p>

## Features

- **Open EC access on Windows through WMI** — no OEM or other third-party driver needed (free build); or the OEM driver
  for full speed. **EC Manager**, platform profiles, self-check — see [above](#100--open-no-third-party-drivers)
- **Modes** Office / Gaming / Turbo (and **Custom** with 5 named slots on platforms that have it), the Fn mode key, Fan Boost;
  **super performance** in any mode (Turbo fans, maximum graphics power) and **RAM overclocking** where the BIOS supports it
- **Power limits** PL1 / PL2 / PL4, NVIDIA cTGP and Dynamic Boost — within the limits the firmware reports
- **Temperature limits** per mode / profile: CPU in °C (85–100 °C, optionally down to 60 °C) and NVIDIA GPU target
  temperature
- **Fan curves** for CPU and GPU (16 points), presets, reset to factory
- **Keyboard lighting**: 17 hardware effects, per-key colours, gaming zones, software effects, auto-off;
  **chassis light bar** (rear / base / logo zones)
- **BetterRGB effects** (new in 1.6.3): 16 effects drawn by the service — Rain, Matrix, Flame, Lightning, Quicksand,
  Screen ambient, reactive ripples, CPU / GPU temperature colours (1.6.9) … — with transitions, white calibration and a top-row bar (battery, volume, CPU,
  GPU): [docs/LIGHTING.md](docs/LIGHTING.md)
- **Battery**: protection modes, custom charge limits, USB-C charging priority
- **Switches**: Win-key lock, Fn lock, touchpad, USB power in sleep, power-on with AC, MUX (dGPU direct), webcam
- **Monitoring**: temperatures, load, clocks, fans, CPU and GPU power, memory, drives, battery; one-hour history
  with export to CSV / JSON / PNG
- **Automation**: mode per power source, overheating alerts (with optional Fan Boost), app → mode binding,
  automatic profile switching by power / temperature / load (1.6.8)
- **Control Center 3.0 / Clevo** (new in 1.6.6, experimental, separate module): power modes, fan modes and curve,
  keyboard colour and effects on laptops with Control Center 3.x — [docs/CLEVO.md](docs/CLEVO.md)
- **MSI Afterburner** (new in 1.7.1, experimental, Windows): every mode can switch an Afterburner profile 1–5 —
  undervolt in Office, overclock in Turbo — [docs/AFTERBURNER.md](docs/AFTERBURNER.md)
- **Liquid cooler** XMG Oasis (LCT21001 Mk1 / LCT22002 Mk2), Eluktronics Liquid Pad Pro, PCS Liquid Series,
  TUXEDO Aquaris: fan and pump curves (common and per laptop mode), cooler profiles, lighting, coolant flow guard, filling cycle
- **Flydigi BS laptop coolers** (new in 1.9.0.0) BS1, BS2, BS2 Pro, BS3, BS3 Pro, found by Bluetooth LE or USB:
  own page, temperature curve, fixed speed, gears, stop, lighting on/off, settings stored in the cooler, fan speed on
  the Monitor page, automation rules (optional). The protocol and the control and pairing logic are a port of
  **[THRM](https://github.com/TIANLI0/THRM) by Tianli** (MIT) — [docs/FEATURES.md](docs/FEATURES.md#flydigi-bs-coolers)
- **English, Russian and Simplified Chinese** interface (new in 1.9.0.0: 简体中文); tray app with notifications on Windows; desktop notifications on Linux
- **Backup and transfer**: export / import of fan curves (one or all), full backup, import from the original Control Center
- **API for scripts and integrations**: plain HTTP + JSON on 127.0.0.1 with a stable contract
  ([docs/API.md](docs/API.md)) — events stream, capability registry, switchable service modules; a Zabbix /
  monitoring exporter is ~40 lines ([examples/zabbix_exporter.py](examples/zabbix_exporter.py)). *Settings → API*
  (off by default): a separate token with read-only or full access, and optionally access from the local network
  over HTTPS with an address list
- **Translatable interface**: English and Russian built in, any other language is one JSON file (Simplified Chinese
  ships as `uwccd/web/lang/zh-cn.json`) —
  [docs/TRANSLATING.md](docs/TRANSLATING.md)
- **Update check** against the GitHub releases (once a day, can be switched off); on Windows download, checksum check and
  install from the window or the tray; optional *intermediate* updates for particular laptops —
  [Versions and updates](#versions-and-updates)
- **Diagnostic report** for bug reports and new laptops (privacy options, send via GitHub or e-mail)
- **`uwccctl`** command line tool on both systems
- **Built-in help**: this documentation inside the program, offline, English and Russian (*Help*)

Full list with the EC registers behind each feature: [docs/FEATURES.md](docs/FEATURES.md).

## Supported laptops

**Control Center versions.** The service is a port of the official service GCUService 1.0.2.70 from Uniwill
Control Center **5.52.x** (checked against 5.52.49.6, MBB). It replaces that Control Center:

| Manufacturer's Control Center | Status |
|---|---|
| 5.52.x (service GCUService 1.0.2.x) | **supported** — the program is ported from it |
| 5.56.x with the newer service 1.2 (e.g. Mechrevo 5.56.60.12) | runs (same EC layout, RamFan 1.5), **not tested** — its code is protected, nothing was taken from it |
| 3.x for Clevo and Tongfang (Microsoft Store app) | **experimental** since 1.6.6 — module *Control Center 3.0 / Clevo* (DCHU interface), on the usual pages since 1.7.0; reports from a Tongfang laptop confirmed all functions: [docs/CLEVO.md](docs/CLEVO.md) |
| Leishen ControlCenter 3.x (Thunderobot, built by Quanta) | **experimental** since 1.6.12 — module *Leishen / Thunderobot* (WMI block `RW_GMWMI`), on the usual pages since 1.7.0; checked on a Thunderobot R16: [docs/LEISHEN.md](docs/LEISHEN.md) |
| other vendor centers (e.g. Mechrevo's own 3.x) | **not supported** — not ported, not tested |

**Theoretical list of platforms.** The program reads the **project ID** from the EC (`0x740`) and recognises these
projects; `0x10` and `0x1A` have been checked on real hardware. The level is shown in the window (*Information*):

| Family | Project ID | Projects / laptops | Level |
|---|---|---|---|
| — | `0x10` | MAIBENBEN Tsunami X629, Mechrevo Questyle 16 Super (蛟龙16, Jiaolong 16), XMG NEO 16 (E23) | **tested** |
| PHxT | `0x12`–`0x16` | PH4TRX1, PH4TUX1, PH4TQx1, PH6TRX1, PH6TQxx | known |
| PHxA | `0x17`, `0x1701`–`0x1707` | PH4ARxx, PH4AUxx, PH4AXxx, PH6AQxx, PH6ARxx, PH6AGxx, PH4AUxf | known |
| PHxP | `0x18`, `0x1801`–`0x180D` | PH4PRxx, PH4PUxx, PH4PGx1, PH4PGx2, PH6PRxx, PH6PGEx, PH6PG0x, PH6PG3x, PH6PG7x (also 150 W), PH4AQE3 | known |
| — | `0x19` | MECHREVO Yaoshi16Super GM6IX8B | known |
| service 1.2 | `0x1A` | MECHREVO Yaoshi (X6AR55xY), MECHREVO Kuangshi / Jiguang B2 (Jiguang X / Aurora X), XMG NEO 16 (E25) | **tested** (user reports, Linux and Windows, see below) |
| any other Uniwill project with RamFan 1.5 | — | | experimental |

*tested* — checked with this program; *known* — in the platform tables of the official service, not checked here;
*experimental* — not in those tables. Fan control needs RamFan 1.5 (the window warns if the EC does not report it).
On the WMI path only a platform with a profile gets functions; for the others use the OEM driver or make a profile
with the [self-check](docs/EC/Platforms.md).

These chassis are sold under many brands (MAIBENBEN, XMG/Schenker, Eluktronics, Mechrevo, Thunderobot, …).
Run `uwccctl status` — the first line shows the project. Clevo and Tongfang laptops with Control Center 3.x (e.g. Tongfang GK/GM barebones, whose EC differs from the
Uniwill one): only the experimental *Control Center 3.0 / Clevo* module ([docs/CLEVO.md](docs/CLEVO.md)).

**Tested on**

| Laptop | CPU / GPU | Project | BIOS / EC | Linux | Windows |
|---|---|---|---|---|---|
| MAIBENBEN Tsunami Series | i9-12900HX / NVIDIA | `0x10` | N.1.23A14 / 1.13 | ✅ Ubuntu 24.04 | ✅ Windows 11 24H2 |
| MECHREVO Yaoshi16Super GM6IX8B | i9-14900HX / RTX 4080 Laptop | `0x19` | N.1.10A13 / 1.15 | — | Windows 11: OEM and WMI reads matched on 34 EC registers. RGB keyboard 600B and light bar 7001 detected, LCT22002 connected. |
| MECHREVO Aurora X (Kuangshi / Jiguang B2) — user reports | i7-13700HX / RTX 5060 | `0x1A` | N.1.25MRO33 / 1.31 | ✅ CachyOS, kernel 7.3 (kernel module `uwcc`): modes, power limits, monitoring; custom fan curves from 1.8.2.1 (the EC needs its Custom-mode flags `CUME` + `UFME`); one-zone RGB keyboard backlight (EC, colour + 5 levels) and the GPU fan speed from 1.8.1.1; battery protection held from 1.8.2.2 (waiting for confirmation) | ✅ Windows 11 (OEM driver): modes, fans, limits, monitoring; single-colour backlight from 1.6.4; BIOS-variable features not yet |
| MECHREVO Yaoshi (X6AR55xY) — user reports | Core Ultra 9 275HX / RTX 5080, RTX 5070 Ti | `0x1A` | N.1.18MRO24 / 1.25, N.1.13MRO16 / 2.6 | ✅ Ubuntu 26.04 (kernel module `uwcc`): modes, Fan Boost, fan tables, power limits from the firmware table `SMRW` (from 1.7.3), cTGP / Dynamic Boost, battery, switches, liquid cooler LCT22002, per-key RGB keyboard and light bar | ✅ Windows 10 (OEM driver): self-check stage 2 all OK (modes, Fan Boost, limits, cTGP, battery, fan tables), liquid cooler LCT22002; per-key RGB keyboard ITE `600B` works from 1.6.7 |
| XMG NEO 16 (E25) — user report | Core Ultra 9 275HX / NVIDIA | `0x1A` | N.1.33A27 / 2.11 | — | ✅ Windows 11 (OEM driver): per-key RGB keyboard ITE `600B` works from 1.6.7; front light bar ITE `7001` works with its own protocol from 1.8.2.4 (fully confirmed on Windows in 1.9.0.0; it did not light with the `7000` commands) |

Tested yours? Please open a [model report](https://github.com/aspidovss/open-uniwill-cc/issues/new?template=model_report.yml).

**Your laptop is not supported or something does not work?** Create a diagnostic report: *Information → Diagnostic
report → Create report* (or `uwccctl report`). It collects what is needed to add a platform — EC registers, BIOS
settings, the self-check stage 1 (read only) with a draft platform profile, keyboard / light bar devices, NVIDIA limits, the log — without serial numbers, MAC addresses or user names
(those can be ticked separately if asked). Attach the zip to an issue or send it to **OUCC@aspidov.ru**.

## Download

From [Releases](https://github.com/aspidovss/open-uniwill-cc/releases):

| File | For |
|---|---|
| `open-uniwill-cc-windows-<ver>-setup.exe` | Windows 10/11 x64 — installer, **non-free**: OEM driver + WMI |
| `open-uniwill-cc-windows-<ver>-portable.zip` | Windows — the same, installed with `install.ps1` |
| `open-uniwill-cc-windows-<ver>-free-setup.exe` | Windows — **free** build: WMI only, no OEM driver and no other proprietary files, distributed completely freely |
| `open-uniwill-cc-windows-<ver>-free-portable.zip` | Windows — the free build, installed with `install.ps1` |
| `open-uniwill-cc-linux-<ver>.tar.gz` | Ubuntu / Debian-based Linux (installer uses apt; developed on Ubuntu 24.04) |
| `SHA256SUMS.txt` | checksums |

### Android app

Connect the phone and laptop to the same network. On the laptop, open **API → Mobile APP**, enable access and show the pairing QR code. Scan it in the app. Select full access to switch modes and control lighting. [Download the Android app](https://github.com/aspidovss/open-uniwill-cc-mobile-app/releases)

## Versions and updates

### Version numbers

Since 1.7.5.0 a version has four numbers — `MAJOR.FEATURE.FIX.PLATFORM`, for example `1.7.6.2`:

| Number | Changes when | Example | Should you install it? |
|---|---|---|---|
| 1st — major | the way the program works changes fundamentally | `1.9.3.0` → `2.0.0.0` | yes, read the release notes first |
| 2nd — feature | functions are added or changed | `1.7.6.0` → `1.8.0.0` | yes |
| 3rd — fix | functions are fixed | `1.7.6.0` → `1.7.7.0` | yes |
| 4th — platform | only settings for particular laptops change: platform profiles, tables, limits | `1.7.6.0` → `1.7.6.1` | only if the release notes name your laptop |

- When a number goes up, the numbers after it go back to 0: `1.7.6.3` → `1.7.7.0`.
- A missing 4th number is 0: `1.7.5` is the same as `1.7.5.0`.
- Tags and release titles are the version: tag `v1.7.6.0`, release *1.7.6.0*.
- Each release is complete. You can install any newer version over the one you have; nothing has to be installed in
  between (`1.7.6.0` → `1.7.7.0` skips `1.7.6.1`, `1.7.6.2`, … and still contains them).
- The kernel module `uwcc` on Linux has its own DKMS version (for example 1.7.3). It changes only when the module
  changes, so a program update does not always rebuild it.

### Update check

Once a day (and on *Information → About → Check for updates*) the service asks GitHub for the latest release. Only
`https://api.github.com/repos/aspidovss/open-uniwill-cc/releases/latest` is requested, with the usual User-Agent and
nothing else. *Check for updates automatically* (*Switches*) turns the daily check off.

| The latest release changes | What you see |
|---|---|
| the 1st, 2nd or 3rd number | **Update**: a notification once, *Version X is available* on *Information*, *Install update X* in the tray |
| only the 4th number | **Intermediate update**, marked as optional: *Intermediate update X: only settings for particular laptops, you can skip it* |
| nothing newer | *You have the latest version* |

**Check intermediate updates** (*Switches* under *Check for updates automatically*, also in *Information → About*; on by default): turn it off and intermediate updates are not
offered at all — no notification, no tray item; the card only says *Intermediate update X is not offered*. Updates
that change one of the first three numbers are always shown. The switch works at once, without a new check.

**Installing.** On Windows, *Download and install* (window or tray) downloads the installer of the release to your
Downloads folder, checks it against `SHA256SUMS.txt` of the same release and starts it. On Linux, download the archive
from the release page and run `sudo bash install.sh` in it (see [Installation](#installation)).

> Versions up to 1.7.4 compare only the first three numbers, so they do not show intermediate updates at all; the
> next fix or feature release reaches them as usual.

## Installation

### Windows

1. Run `open-uniwill-cc-windows-<ver>-setup.exe` and keep **"Disable the original Control Center service"** ticked
   (two programs must not drive the same EC).
2. Choose how the program reaches the embedded controller:
   **OEM driver + WMI** (default, recommended), **OEM driver only**, or **WMI only** — an open implementation without
   proprietary files (not recommended, beta: slower, no liquid-cooling power boost; tested only on MAIBENBEN Tsunami X629 /
   Mechrevo Questyle 16 Super / XMG NEO 16 (E23)). It can be changed later in **EC Manager**.
   See [docs/EC](docs/EC/README.md).
3. The icon appears in the notification area. The program **starts with Windows hidden in the tray**;
   click the icon (or *Start → OUCC*) to open the window.
4. **Updating:** run the new setup over the old version — it is found and replaced (also an installation made with
   `install.ps1`, and the folder `UWCC Control Center` from before 1.8.2.6, when the program was called *UWCC Control
   Center*); the settings are kept. Since 1.8.2.6 the program is called **OUCC** (Open Uniwill Control Center) and is
   installed to `C:\Program Files\OUCC`.

**Free build** (`-free-setup.exe`): it does not contain the original OEM driver and is distributed completely freely.
Without the driver it works through WMI (beta). Recommended: put the OEM driver of the manufacturer's Control Center
(`UWACPIDriver.inf`, `.sys`, `.cat`) into `C:\ProgramData\UWCC\driver` — the installer installs it from there, or later
*EC Manager → Install the OEM driver* (`uwccctl ec install-driver`). By installing it you confirm that you have the
right to use the file.

#### Where to get the OEM driver

The driver is **not MIT** — use it only if you have the right to (for example, your laptop shipped with the
manufacturer's Control Center). The non-free build already contains it. For the free build:

1. **From this laptop, one button:** *EC Manager → Get the driver from this system* — copies the driver Windows keeps
   in its driver store (if the manufacturer's Control Center is or was installed) into `C:\ProgramData\UWCC\driver`
   (`uwccctl ec fetch-driver`).
2. **From this repository:** [`proprietary/driver`](https://github.com/aspidovss/open-uniwill-cc/tree/main/proprietary/driver)
   (17.53.43.609 from Control Center 5.52.49.6, unmodified) → `C:\ProgramData\UWCC\driver`.
3. **By hand** (driver store, the manufacturer's installer with innoextract): [docs/EC/OEM-driver.md](docs/EC/OEM-driver.md),
   also in the program: *Help → Getting the OEM driver*.

Then *EC Manager → Install the OEM driver* (`uwccctl ec install-driver`). The package is checked first — files, INF for
`ACPI\INOU0000`, signature, known version; an unknown version or a signature problem needs *I still want to use this
driver and understand the risk* (`--accept-risks`).

Portable zip: unpack, then in PowerShell `powershell -ExecutionPolicy Bypass -File .\install.ps1` (asks for admin rights).

What gets installed: the `uwccd` service (LocalSystem), `ControlCenter.exe` (tray / window),
`uwccctl.exe` (console), and — non-free build only — the OEM ACPI driver `UWACPIDriver` if it is not installed yet
(not with *WMI only*). The free build installs no driver at all.
Details: [README.windows.md](README.windows.md).

### Linux

```bash
tar xzf open-uniwill-cc-linux-<ver>.tar.gz
cd open-uniwill-cc-<ver>
sudo bash install.sh
```

The installer shows the [user agreement](uwccd/web/eula.en.txt) and asks you to accept it (`--accept-agreement`
for unattended installs). Then log out and in (your user joins the `uwcc` group) and start **Control Center** from the menu or run `uwcc`.
The installer builds the `uwcc` kernel module with DKMS (falls back to `acpi_call` if it cannot load).

**Secure Boot:** if `modprobe uwcc` says *Key was rejected*, run
`sudo mokutil --import /var/lib/shim-signed/mok/MOK.der`, reboot and choose *Enroll MOK*.
**TUXEDO Control Center** drives the same EC — the installer stops `tccd`; do not run both.

## Usage

- **Window** — all settings; the language is asked at the first start and can be changed at any time in *Switches → Interface language*.
- **Tray (Windows)** — right click: mode, Fan Boost, keyboard backlight, liquid cooler, language, updates, *Start with Windows*.
- **Tray (Linux)** — *Show the configuration window* and *Close the window (free memory)*; needs
  `gir1.2-ayatanaappindicator3-0.1` (the installer adds it) and a desktop that shows AppIndicator icons (Ubuntu does).
- **The window uses memory only while it is open.** ✕ closes it completely (about 150–200 MB on Windows — Edge in app
  mode — and less on Linux); the service and the tray keep working, and *Open* starts it again in about a second. There
  is only one window: *Open* brings it to the front. *Close the window* in the tray does the same as ✕.
- **Console** (`uwccctl` on Linux, `uwccctl.exe` on Windows):

```text
uwccctl status                   mode, fans, temperatures, battery, cooler
uwccctl monitor --watch 2        sensors every 2 s
uwccctl mode office|gaming|turbo|custom
uwccctl profile set custom:0 pl1=65 pl2=90 tcc=10 name=Quiet
uwccctl fan set current cpu 0/45:0 55/50:30 70/65:60 85/80:100
uwccctl boost on|off  /  super on|off  /  ramoc on|off
uwccctl battery limit 80 60      charge limits
uwccctl kb effect wave --speed 3 --multi
uwccctl set fn_lock on           any switch or automation setting (uwccctl get lists them)
uwccctl apps add steam gaming    mode while a program runs
uwccctl lc curve common fan 40:25 70:60 90:100   liquid cooler fan curve
uwccctl export all backup.json   fan curves, profiles and settings to a file
uwccctl report                   diagnostic report (zip) for bug reports and new laptops
uwccctl --json status            any command as JSON, for scripts
```

Everything the window changes is available from the console. Full reference: [docs/CLI.md](docs/CLI.md), `man uwccctl` on Linux
(`man -L ru uwccctl` in Russian; bash completion is installed too), `uwccctl help COMMAND` on both systems.

## Uninstall / back to the original

- **Windows:** *Settings → Apps → OUCC → Uninstall* (also for an installation made with `install.ps1`). Fan control is handed back to
  the EC and the original `GCUService` is re-enabled.
- **Linux:** `sudo bash uninstall.sh` (`--purge` also removes settings from `/var/lib/uwcc`).

## Safety

- Only the EC registers the original service writes, written the same way. If the EC does not report RamFan 1.5,
  modes and fan curves stay disabled.
- Fan curves and cooler curves are validated before writing; risky settings ask for confirmation.
- The UEFI variable `UniWillVariable` is written only after its layout has been verified.
- The service listens on `127.0.0.1` only and requires a token readable by local users / group `uwcc`.
  See [SECURITY.md](SECURITY.md).

## Troubleshooting, building, debugging

[docs/STRUCTURE.md](docs/STRUCTURE.md) — how the project is organised: service, clients, every module.

[docs/BUILD.md](docs/BUILD.md) — building the Linux and Windows packages, running without hardware (`--mock`),
debug logging, where the logs are, what to attach to a bug report.

## Contact

- Bugs, questions, new laptops: [GitHub issues](https://github.com/aspidovss/open-uniwill-cc/issues)
- E-mail: **OUCC@aspidov.ru** (also for security reports, see [SECURITY.md](SECURITY.md))

## Contributors

Thanks to everyone who contributes code — [CONTRIBUTORS.md](CONTRIBUTORS.md),
[GitHub contributors](https://github.com/aspidovss/open-uniwill-cc/graphs/contributors).

**A special thank-you to every user who sent reports**: most new laptops are supported because someone tested a build
and wrote back. If you would like your name listed as a tester, please write in the project's discussion thread or
open an [issue](https://github.com/aspidovss/open-uniwill-cc/issues) — names are added only on request.

## License

MIT — see [LICENSE](LICENSE), **except** `kernel/` (GPL-2.0), and `proprietary/` and `uwccd/lighting/oem/`
(OEM files and OEM-derived code, all rights reserved by their owners, included for interoperability).
The BetterRGB keyboard effects (`uwccd/lighting/fx.py`) are rewritten from
[BetterRGB ITE8291 Adaptive](https://github.com/ZavierChen/BetterRGB-ITE8291-Adaptive) by ZavierChen and
[Better RGB](https://github.com/EpicYamo/Better-RGB-for-Tongfang-ITE8291) by TheYamo — MIT as well; their copyright
notices are kept in [LICENSE](LICENSE) and [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
The Flydigi BS cooler support (`uwccd/flydigi/`) is a port of [THRM](https://github.com/TIANLI0/THRM) by Tianli from
Go to Python — the protocol and the control and pairing logic, unchanged — MIT, Copyright (c) 2025 Tianli; the
notice is kept in [LICENSE](LICENSE) and [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
Credits and the projects that helped: [NOTICE.md](NOTICE.md), contributors: [CONTRIBUTORS.md](CONTRIBUTORS.md).

**User agreement** ([English](uwccd/web/eula.en.txt) · [Русский](uwccd/web/eula.ru.txt)) — shown by the installers and
at the first start of the window: the program is provided *as is*, you are responsible for using it, and you confirm
that you may use the bundled OEM components or replace them yourself.
