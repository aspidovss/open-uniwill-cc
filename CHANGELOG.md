# Changelog

## 1.9.5.0

- **Windows:** The interface remains responsive when WMI stalls, including after system memory exhaustion. The service restart waits for the previous OUCC process to exit and prevents duplicate service instances.
- **Liquid cooling:** Added Bluetooth support for [CWC1.0](https://github.com/aspidovss/esp32-custom-water-cooling), a custom ESP32 liquid cooling controller. Supports pump and fan control, temperature curves, pump history, and enclosure temperature and fan mode telemetry from Standard 1.9.0.

## 1.9.4.13

- Cooler history records ESP32 pump PWM or relay state.
- CWC1.0 pump and radiator fan each have independent switch-on and switch-off delays. Each delay defaults to 30 seconds.

## 1.9.4.12

- Fixed Turbo profile validation when enabling Dynamic Boost. On systems with a fixed base TGP, saved profiles now keep the base TGP and the boost allowance in separate fields.
- The CWC1.0 radiator fan chart shows the ESP32 PWM limits. Automatic control can run the fan at its configured maximum whenever the curve and timers call for it.
- Read CWC Standard 1.8.1 flow telemetry flags and distinguish simulated flow from unmeasured flow. An optional display setting always shows simulated normal flow while connected. Simulated flow cannot enable PWUP.

## 1.9.4.11

**ESP32 CWC1.0 Standard 1.7.0 and later**

- Set pump PWM manually or edit a separate temperature curve for MOSFET and Relay + MOSFET. Below the configured minimum the pump requests a stop, subject to the existing timers. The maximum caps running duty.
- Relay + MOSFET can optionally run at 100% whenever on, limited by the controller maximum. The curve still controls switching. The option is saved with the cooling profile.
- Thermal protection requests maximum pump duty. Pure relay control retains the on/off graph.

## 1.9.4.10

**ESP32 CWC1.0 Standard 1.6.0**

- Recognize Relay + MOSFET mode and show live pump PWM limits, target and applied duty. The settings link opens the pump section on the ESP32.
- Confirm pump commands using reported pump state and recheck the state after a timeout.

## 1.9.4.9

**ESP32 CWC1.0**

- The radiator fan now has separate minimum running and idle times. Both default to 180 seconds. Set either to zero to disable that limit. Profiles store both settings independently of the pump timers.
- The temperature curve still controls fan speed. If it requests a stop too early, the fan runs at its minimum PWM until the timer expires. Overheat protection bypasses both timers.
- The Pump and fans card shows the radiator fan's current PWM, control mode and countdown, with a shortcut to its curve.
- The enclosure fan cools the power supply electronics and ESP32 independently of the radiator curve. New schedules default to one minute per hour at 50% PWM. Periodic ventilation remains off by default. Existing schedules are preserved.

## 1.9.4.8

**ESP32 CWC1.0**

- The new Pump and enclosure ventilation card shows countdowns and saves timer settings in cooler profiles.
- Automatic pump control now respects minimum running and idle times. Both default to 180 seconds.
- The enclosure fan runs independently of the radiator curve. Optional periodic ventilation starts immediately and defaults to 3 minutes every 15 minutes at 50% PWM. It is disabled by default.
- When Control Center detects 95 °C or higher on the CPU or GPU, it requests pump activation and both fans at their configured maximums, even in Manual mode. Normal control resumes after 30 seconds below 85 °C. This requires active temperature monitoring and a connected controller.

## 1.9.4.7

**ESP32 CWC1.0**

- Automatic and Follow the laptop curves now set PWM directly. A 90% request gives 90% PWM when the configured maximum allows it.
- Each automatic fan switches off below its own minimum, restarts at or above that threshold and respects its maximum. With a 30-100% range, 29% turns the fan off and 30% runs it at 30% PWM.

## 1.9.4.6

- **CWC1.0 Standard 1.5.1:** Manual sliders show actual PWM limits. A fan with a zero minimum can reach 0% PWM while its channel stays enabled. Curve values remain relative to each fan's range.
- **CWC1.0 Standard 1.5.0:** Manual controls and automatic curves use separate radiator and enclosure PWM ranges. Control Center displays live limits and supports fixed PWM when the limits match.
- **Cooling mode:** Restore Automatic, Follow the laptop or Manual after reconnecting to a known ESP32 controller.

## 1.9.4.5

- **CWC1.0 Standard 1.4.0:** Detect relay and MOSFET pump modes. Show applied PWM, target, limits and output readiness. Open the ESP32 dashboard to change the pump mode or PWM settings.
- **CWC pairing:** Reuse the saved BLE key on reconnect and support protected Windows service storage when Credential Manager is unavailable.

## 1.9.4.4

- **CWC1.0 Standard 1.2.0:** Set up 2.4 GHz Wi-Fi over BLE with encrypted credentials and choose whether to keep the access point. Use the custom BLE key or the original Access key.
- **Liquid cooling:** Improved rediscovery after forgetting a device, live scan results and recovery from stale Bluetooth connections.

## 1.9.4.3

- **Pairing:** Choose whether to remember the CWC access key. The pairing dialog now follows the interface theme.
- **CWC1.0:** Choose Automatic, Follow the laptop or Manual. Coolant filling pulses the pump eight times and restores its previous state on completion or stop.
- **Automation:** CWC1.0 uses liquid cooler profiles, shared and per-mode fan curves and the pump idle threshold. The pump relay treats any nonzero voltage as on.

- **CWC1.0:** The sidebar shows pump status and radiator fan PWM on one line. The monitor displays separate bars for the pump relay and applied fan PWM.

## 1.9.4.2

- **CWC1.0:** Firmware 1.1.0 adds Wi-Fi and access point controls, network status, a link to web settings and OTA, and a confirmed ESP32 restart.

## 1.9.4.1

- **Liquid cooling:** Added experimental CWC1.0 (ESP32) BLE support with key authentication, independent radiator and enclosure fan controls, pump relay, simulated flow and a 21-button infrared remote.

## 1.9.4

- **Platforms:** Recognize the MECHREVO Yaoshi16Super GM6IX8B (Uniwill project 0x19). The platform profile is based on a read-only Windows 11 diagnostic report.
- **Automation:** Rules can check whether the liquid cooler is connected or disconnected and combine this with the existing Flydigi connection condition.
- **Monitor:** The Flydigi BS fan-speed line and its legend use the same amber colour as RAM in the history chart.
- **Documentation:** The English, Russian and Simplified Chinese READMEs describe the Android companion app and link to its downloads.

## 1.9.3.5

- **Mobile APP:** Fixed the disabled checkbox for allowing phone shutdown and restart. The permission defaults to off.

## 1.9.3.4

- **Mobile APP:** The pairing QR code includes the MAC address of the adapter matching the selected laptop IP, when available. Control Center Mobile 1.3.1 can save it for Wake-on-LAN.

## 1.9.3.3

- **Mobile APP:** Paired phones with full access can request Windows or Linux shutdown and restart after confirmation. Enable this permission on the laptop under API → Mobile APP. It defaults to off.

## 1.9.3.2

- **API → Mobile APP:** The card shows “Generating keys…” during activation and explains how to control lighting and operating modes from a phone. The API guide covers pairing, access permissions and phone key management.

## 1.9.3.1

- **API → Mobile APP:** Enable HTTPS access from the local network and pair a phone with a QR code. The code includes the laptop address, phone key and certificate fingerprint. You can edit the suggested IP address before scanning.
- **Phone key:** Revoke or regenerate the phone key independently of the external API key used by scripts.

## 1.9.3.0

- **Monitor:** CPU and GPU temperature cards display readings rounded to the nearest whole degree.

## 1.9.2.2

Optional interface update.

- **Monitor → History → Load:** RAM used has an amber line, distinct from CPU and GPU, including in PNG exports.
- **Switches → Interface theme:** choose Light or Dark. The choice is saved locally for this UI client.

## 1.9.2.1

An intermediate (optional) update: the service no longer gets stuck "without connection"; battery protection on
MECHREVO Aurora X / Jiguang B2.

- **A hung part no longer blocks the whole state.** Seen on Windows under memory pressure (nvidia-smi failing,
  PowerShell timing out): one part of `/api/state` blocked for good, the window showed *Connecting…* and the tray
  *no connection to the service* while the rest of the service still ran; only a restart helped. Now every part of
  the state is built with a 5 s limit — a part that does not answer is sent with its last value (named in
  `state.stale`) and is not waited for again while it is stuck.
- **Watchdog:** when a part of the state or a `/api/state` request hangs for 30 s, the service writes the stacks of all
  its threads to the log (`uwccd.log`, once per hang) — so the cause can be found; after 3 minutes it restarts itself.
- **nvidia-smi printing an error** instead of its data line (GPU driver trouble) no longer breaks the sensor sampler
  (`IndexError`); the GPU values are just missing for that moment.
- **Battery — protection mode and charge limit exclude each other** (issue #7, MECHREVO Aurora X / Jiguang B2,
  `0x1A`): 1.8.2.2 kept *balanced* (`0x7A6` bits 4..5) **and** 90/85 % (`0x7B9`) at once — the EC never set its
  "limit reached" flag and charged to 100 %. Now choosing *Balanced* or *Stationary* resets the limit to 100 %, and
  applying a limit below 100 % sets the mode to *Full capacity*; only the chosen one is written again on AC change
  and after resume. A configuration with both (saved by 1.8.2.2) keeps the mode and clears the limit, with a line in
  the log. The *Battery* page says so; `state.battery.active` = `mode` / `limit` / `null`.
- **Diagnostic report (Linux):** the battery's sysfs values (`status`, `capacity`, `current_now`, `charge_types`,
  `charge_control_end_threshold` …) and the loaded `uniwill` / `uwcc` / `tuxedo` modules — which charge control the
  kernel offers and what the battery really does.
- **RAM used** is in the sensor history (Monitor → History → *Load*, export column `ram_used_pct`), so a memory leak
  shows on the 24-hour chart.

## 1.9.2.0

- **Flydigi BS — curve edits are a draft now:** dragging, adding or removing points changes only the chart
  (*Changed — not applied yet*). **Apply** makes the cooler use the edited curve without keeping it (*Applied — not
  saved*; switching to another curve or a restart goes back to the saved one), **Save** keeps it in the curve in use,
  **Cancel** drops the edits. The checkbox **Apply changes at once** brings back the old way (every edit is applied
  and saved at once); it is off by default and kept in the cooler settings (`instant_apply`). Switching to another
  curve with unsaved edits asks first. `POST /api/flydigi/config {curve, save: false}` applies without saving.
- **README in Simplified Chinese** (`README.zh-CN.md`, linked from the English and Russian ones); the README
  introduction lists the Flydigi BS coolers, the Clevo / Tongfang and Thunderobot modules, automation, BetterRGB and
  the languages; new screenshots (Monitor, Flydigi BS, automation, BetterRGB, colour calibration).
- **Flydigi BS — add to the automation rules** is **on by default** now: with the Flydigi BS component on, rules can
  use the cooler at once (a choice made before is kept; it still works only while *Enable Flydigi BS* is on).
- **Automation without the cooler:** when the Flydigi BS cooler is not connected (not found by Bluetooth / USB), a rule
  still does everything else (mode, profile, Fan Boost, liquid cooler) and only skips the Flydigi part; an error
  from the cooler never stops a rule. Conditions on the cooler (*Flydigi cooler connected*, *Flydigi fan speed*) see
  it as not connected.
- **Flydigi BS — "does not reach the set speed"** waits 25 s instead of 15 s: a steep step of the curve (e.g. 1000 →
  3400 rpm) takes about 11 s of ramp plus the fan's spin-up, and the warning came up for nothing.

## 1.9.1.0

- **The language switch at the foot of the side bar is gone:** with three languages (EN / RU / ZH) it pushed the
  connection status out of place and broke the layout. The language is chosen at the first start and changed in
  **Switches → Interface language** (also in the Windows tray menu and with `uwccctl lang`).
- **Information → About** has the update switches again — *Check for updates automatically* and, under it, *Check
  intermediate updates*: the same settings as in Switches, so changing one place changes the other.
- **Flydigi BS:** the connection hint is one short line (BS1: Search by Bluetooth; BS2 / BS3 (Pro): pair once in the
  Bluetooth settings or plug in by USB).

## 1.9.0.0

The feature release for the Flydigi BS coolers: everything of 1.8.2.7 and 1.8.2.8 (intermediate releases, not offered
to everyone) plus the points below. The Flydigi BS support is a port of **THRM by Tianli**
(https://github.com/TIANLI0/THRM, MIT): the protocol and the control and pairing logic, unchanged.

- **Search by Bluetooth for every Flydigi BS model** (was *Search BS1*): a BS1 connects at once; a BS2 / BS2 Pro /
  BS3 / BS3 Pro found this way is reported with a hint to pair it once in the system's Bluetooth settings (Windows: a
  link to them) — those models are controlled over HID after pairing, as in THRM. `uwccctl flydigi search`,
  `POST /api/flydigi/search` → `{found_other: {name, model, address}}`; `state.flydigi.found_other`.
- The page's connection text says that every model is found by Bluetooth LE and how each one connects.
- **Monitor:** the Flydigi bar is scaled to the model's highest speed (BS1: 3400 rpm is a full bar, not 5000); a
  reading a little above it (the BS1 tachometer shows up to about 3500 at a target of 3400) fills the bar.
  The monitor stream's `flydigi` has `max`.
- **Layout:** the fixed-speed slider row no longer runs past the card (the value has its own column) and the BS1
  speed note sits under the slider.
- **Flydigi BS — five own temperature curves:** *Curve 1…5* above the chart (each can be renamed); the one picked is
  used and edited. The curve from before 1.9.0.0 becomes *Curve 1*, the others start with THRM's default curve (fitted
  to the model's limit). **Automation rules** can switch the cooler to any of them (*Flydigi cooler → Temperature
  curve → Curve N*; `fd_slot` 0..4) and put the previous one back. `uwccctl flydigi slot [1-5] [NAME]`;
  `POST /api/flydigi/config {slot, slot_name}`; `state.flydigi.config.curves` / `.slot`, `curve_slots`.
- **Simplified Chinese (简体中文)** interface: the window (every text), the tray menu and the notifications —
  `uwccd/web/lang/zh-cn.json`, picked with **ZH** in the language switch, in the tray (*Language*) or
  `uwccctl lang zh-cn`. The user agreement and the help pages stay English for it; `uwccctl` itself speaks
  English for it.
- The window waits for an extra language's dictionary before the start dialogs (agreement, *Your laptop*), so they
  come up in that language, not in English. The language switch shows an extra language by its main code
  (`zh-cn` → **ZH**; the full name is the button's tooltip).
- **Language at the first start:** before the user agreement the window asks for the interface language (English,
  Русский, 简体中文 …), the one matching the system language highlighted; an installation that already ran is not
  asked. **Switches → Interface language** changes it at any time (besides EN / RU / ZH at the foot of the side bar).
  `state.settings.lang_chosen`.
- **Switches:** *Interface language* is the first item; *Check intermediate updates* moved there from
  *Information → About* as the sub-item of *Check for updates automatically*.
- The Windows tray's *Language* menu lists every language the service has (it offered only English and Russian).
- `uwccctl` no longer fails when the interface language is not English or Russian; `uwccctl lang` takes any code
  the service has.
- `tools/make_lang_template.py` found only the texts that start a line of the dictionary (1081 of 1660); it now
  reads every pair.
- **Front light bar `048D:7001` of XMG NEO 16 (E25): confirmed** by a user report — its own protocol (1.8.2.4)
  works fully on Windows 11; *breathing* is no longer marked experimental. README compatibility table and
  docs/FEATURES updated.
- **Credits:** THRM by Tianli is named in README (features and licence), LICENSE (scope of the licence),
  THIRD_PARTY_LICENSES.txt (its MIT notice), NOTICE.md, *Information → About → Third-party code*, the first-visit note
  and the foot of the Flydigi BS page.

## 1.8.2.8

- **Flydigi BS in Switches:** a group of its own — *Enable Flydigi BS* (the component: page, connection, control) and,
  under it, *Flydigi BS — add to the automation rules*. The second one is **off by default** and can be turned on
  only while Flydigi BS is on; while it is off the rules neither see the cooler (its conditions) nor change it (its
  actions are kept in the rule but not applied). `uwccctl flydigi automation on|off`, setting `flydigi_automation`.
- **First visit of the Flydigi BS page:** a note that the page is a port of THRM (Tianli, MIT) and that the component
  can be turned off when there is no Flydigi BS — *I have a Flydigi BS* / *Turn off Flydigi BS*; shown once, the
  choice can be changed in *Switches → Flydigi BS*.
- **Flydigi BS on the Monitor page and in the sidebar:** while the component is on, *Monitor → Fans* has a bar with
  the cooler's fan speed and target (a click opens its page), and the sidebar shows the model and the speed; the
  monitor stream carries `flydigi {connected, model, mode, rpm, target, temp}`.
- **Flydigi BS page layout:** the five modes in one row, the curve across the whole card and centred, its settings
  (temperature, hysteresis, step, rise, fall, *Default*) in one row; the settings stored in the cooler in one even
  grid with On/Off buttons, with a note that the cooler does not report their value. BS1 shows only what it has:
  *Start when powered* (no gear light, no smart start/stop, no highest gear).
- **Highest speed per model:** BS1 is cut to 3400 rpm (rated 3000 rpm on its top gear; the protocol and THRM take
  0..5000 for every model, but the fan stops at its ceiling): the fixed speed, the curve (the default curve is fitted;
  the limit is a dashed line) and the rules. When the fan stays below 90 % of the target for 15 s the page says so —
  the model's limit or a weak charger (the top speeds need a PD charger: 18–20 W BS1 / BS2, 27 W BS2 Pro).
- **Lighting on / off for every Flydigi BS model, BS1 too** (THRM rgb.go: `0x46`; its state is read with `0x45` and a
  value the cooler already holds is not written again, as the firmware rewrites a flash page each time). BS1 now waits
  for the ACKs of its settings commands and reads the basic settings (`0x27`, `0x25`, `0x45`), as THRM does.
  `uwccctl flydigi rgb on|off`, `POST /api/flydigi/device {"rgb": bool}`.

## 1.8.2.7

- **Flydigi BS coolers: BS1, BS2, BS2 Pro, BS3, BS3 Pro** — a new page *Performance → Flydigi BS*, a switchable
  service module (`flydigi`; off: the page is hidden and the cooler is left alone). The protocol and the control and
  pairing logic are ported from [THRM](https://github.com/TIANLI0/THRM) by Tianli (MIT) to Python without changing
  them (`uwccd/flydigi/`): HID for BS2 and later after pairing in the system's Bluetooth settings or by USB, BS1 by USB
  HID or Bluetooth LE (*Search BS1*); realtime speed with THRM's wake-from-0 start path and its 3 s check, the write
  error probe, flash writes spaced 150 ms and skipped when unchanged, gear selection checked against the capability
  tier and confirmed by the status report.
- Modes: temperature curve (THRM's default curve and smoothing), fixed speed, gear with THRM's low / medium / high
  presets, stop, the cooler's own buttons. Settings stored in the cooler: gear light, start when powered, smart
  start/stop; device information (firmware, ID, capability tier, gear speeds).
- **Automation:** rules can set the Flydigi cooler's mode, speed or gear and put it back; new conditions *Flydigi fan
  speed* and *Flydigi cooler connected*; template *Hot → Flydigi cooler at 4000 rpm*. The speed is in the history
  (*Fans*) and the CSV export (`flydigi_fan_rpm`).
- `POST /api/flydigi/config|device|search|forget|refresh`, `state.flydigi`, event `flydigi`, capability
  `flydigi_cooler`; `uwccctl flydigi`; [docs/FEATURES.md](docs/FEATURES.md#flydigi-bs-coolers).

## 1.8.2.6

- **The program is called OUCC (Open Uniwill Control Center)** in Windows — setup, *Start* menu, *Settings → Apps*,
  autostart and the service's display name (it was *UWCC Control Center*). Installed to `C:\Program Files\OUCC`.
  Internal names stay: the service `uwccd`, `uwccctl`, the settings in `C:\ProgramData\UWCC`.
- **Updating over an earlier version.** The setup finds an installation made by an earlier setup or by `install.ps1`
  (in the old folder `UWCC Control Center` or any other) and replaces it: the old files, PATH entry, autostart entry
  and *Start* menu items are removed, the service is pointed at the new folder; the settings are kept. The ready page
  names what will be replaced. It is done without the old uninstaller, which would hand the fans back to the EC and
  switch the original Control Center on again in the middle of the update.
- **`install.ps1` registers an uninstaller**: the portable installation appears in *Settings → Apps* as *OUCC* and
  *Uninstall* runs `uninstall.ps1`; `install.ps1` replaces an earlier installation the same way, `uninstall.ps1` finds
  the installed folder by itself. The tray moves its per-user autostart switch to the new name.

## 1.8.2.5

- **Colour calibration for every lighting device.** *Keyboard backlight* and *Laptop light bar* → *Colour
  calibration*: the device shows pure red, green and blue (and, optionally, white) as they are sent, the user picks
  the colour seen for each, and the program corrects every colour from then on (a 3 × 3 matrix in linear light:
  swapped channels, a colour bleeding into another, a tinted white). Separate for the RGB keyboard (all effects and
  BetterRGB), the one-zone RGB keyboard on the EC and the light bar. Made for the front bar of XMG NEO 16 E25, which
  swaps some colours in every program. BetterRGB's white calibration became its white step (older white gains are
  carried over). `POST /api/lighting/calibrate`, `uwccctl calibrate`, [docs/FEATURES.md](docs/FEATURES.md).

## 1.8.2.4

- **Front light bar of XMG NEO 16 (E25) (`048D:7001`).** Driven like the `048D:7000` bar it stayed dark (user
  report). It has its own addresses — facts from TUXEDO's Linux driver (`tuxedo-drivers`, `ite_8291_lb`, the same
  chassis as TUXEDO Stellaris Gen7): one strip, colour `14h` with byte 1 = `00`, static `08h 22h`, brightness 0..100,
  and an "on" command `1Ah 02 …` that is sent when it is opened and after sleep. The *Laptop light bar* page shows it
  as one zone *Front* with static colour, 5 brightness levels and breathing (experimental). `uwccctl lb` takes the
  bar's first zone by default (`front` here).

## 1.8.2.3

- **Automation: RAM conditions.** Rules can test the memory in use — *RAM load* in % of the total or *RAM used* in
  GB (`ram_load`, `ram_used`; one-minute averages work for them too). Linux: `/proc/meminfo` (total − available);
  Windows: the same figure as the Task Manager (`psutil`). `uwccctl rules` and [docs/CLI.md](docs/CLI.md) know them.

## 1.8.2.2

- **Battery protection did not hold** (MECHREVO Aurora X on Linux: balanced mode and 90/85 % set in the EC, charged
  to 100 %). The EC may switch the protection mode by itself when a charger is plugged in, and the limit is not kept
  through sleep on every board. The service now writes the saved mode and limits again on every AC change (at once
  and 6 s later) and after resume, like the Linux kernel driver `uniwill-laptop`; limits set before this version are
  taken from the EC once.
- **Limit or modes.** A Uniwill board has either the custom charge limit or the protection modes. When the kernel
  driver `uniwill-laptop` is loaded, the service writes through its sysfs files (`charge_types`,
  `charge_control_end_threshold`) so that the driver does not put its own value back, and the Battery page greys out
  the card the laptop does not have (capability reasons `modes_only` / `limit_only`).
- Bit 7 of `0x7B9` is the EC's "limit reached" flag; it is no longer written back with the limit.
  [docs/EC/Registers.md](docs/EC/Registers.md) §5.

## 1.8.2.1

Fixes from the MECHREVO Aurora X (project `0x1A`) report on Linux.

- **Custom mode: on some curves the fans crept to full speed.** With only `CUME` set the EC followed some user
  curves, but on others drove the fans steadily to maximum within ~45 s whatever the temperature. On boards with
  `CUME` the service now also sets the "user fan mode" flag `UFME` (`0x751` bit7, address from the DSDT) in Custom —
  the combination the Aurora X owner found to follow every curve. The DSDT checks `CUME` before `UFME`, so the mode
  stays Custom; the other modes write the whole mode byte, so Office / Gaming / Turbo are unchanged.
  [docs/EC/Registers.md](docs/EC/Registers.md) §2.1.
- **The window stayed on "The service is restarting" forever** after a restart of the service (fan manager change,
  settings import) — on Linux every time: the restarted service made a new access token and the window kept asking
  with the old one. The token now stays the same until the computer restarts (`/run/uwcc` is emptied at boot; on
  Windows a token file older than the boot is not reused), so the window reloads by itself. If the key did change
  anyway, the window says to open Control Center again instead of waiting.

## 1.8.2.0

- **Unavailable functions are greyed out, with the reason and a way to unlock them.** The capability registry now
  says *why* a function is not available (`reason`: the laptop does not have it, the service module is off, not
  confirmed on this project over WMI, experimental platform without consent, no EC access, …) and *how* it can be
  turned on (`unlock`). The window greys out the controls of such a function and puts a line above them: *Enable the
  module* for a module that is off; *Unlock…* for a function the platform profile keeps off on the WMI path — with a
  warning that the service will write to the EC over an unverified path. Information → *Functions on this laptop*
  shows the reason next to every function with the same buttons, and *Lock* for what you unlocked. Every risky
  unlock is written to the service log and listed in the diagnostic report. `POST /api/unlock`.
- **Liquid cooler: a hint when the Bluetooth adapter itself is off or broken** ("No Bluetooth adapter found" and
  alike) instead of the advice to switch the cooler off and on.
- **Help "?" next to the card titles.** Long explanations moved from the cards into the built-in help (one short line
  stays on the card); the "?" opens the right section and its tooltip shows the first sentences. Automation, Liquid
  cooling, Diagnostic report, the EC Manager cards and the new API page have it. The help gained the sections
  *Diagnostic report* and *Averaged conditions* and the page *API for scripts and other computers*.
- **Settings → API: external access, off by default.** A separate token for scripts, Home Assistant, a monitoring
  server: *read only* (state, sensors, history, events) or *full* (modes, fans, switches, battery, lighting, cooler —
  never administrator paths, consents, unlocks, updates, import, reports or the API settings). The token is shown
  once; the service keeps only its SHA-256. Optional **access from the local network**: a second listener (port
  47322) for the allowed addresses / networks only, HTTPS with a self-signed certificate made by the service
  (fingerprint shown on the page), lock-out of an address for 5 minutes after 10 wrong tokens, the Windows Firewall
  rule added and removed with it, a list of the recent external requests. Changing it needs administrator rights.
  [docs/API.md](docs/API.md) *External access*.
- **The window's own API refuses other web sites** (`Origin:` check), and `GET /api/version` answers without a token.
- `.vs/` and `*.sln` (Visual Studio files) are ignored by git.

## 1.8.1.1

Fixes from the MECHREVO Aurora X (Jiguang / Kuangshi, project `0x1A`) report on Linux.

- **GPU fan speed was read from the wrong byte on every laptop.** The speed is `0x46C << 8 | 0x46D`; `0x46B`, used
  until now as the low byte, turned out to hold one constant per board (`0x32`, `0xA0`, `0x55`, `0x2D` across 12
  reports from 5 boards), so the shown GPU rpm could be off by up to 255 and never reached 0 when the fan stopped.
  Documented in [docs/EC/Registers.md](docs/EC/Registers.md) §2.2 and §10.6.
- **One-zone RGB keyboards driven by the EC** (MECHREVO Aurora X and alike: no ITE USB controller, `0x766` bit2
  set) were treated as single-colour. The keyboard page now offers a colour (swatches and any colour) next to the
  brightness; the colour goes to `0x769`–`0x76B` (0..50 per channel) and is applied with `0x767` bit5. The colour is
  kept and restored at the service start. API: `POST /api/keyboard/colour {colour: [r, g, b]}`.
- **Custom mode did not take effect on project `0x1A`** (MECHREVO Yaoshi, Aurora X, XMG NEO 16 E25): these ECs
  enable Custom only with `0x727` bit6 (`CUME` in their DSDT), which the service never set — so in Custom the fans
  stayed on the firmware's Gaming curve (the user's curve was written but ignored) and the custom power limits were
  not applied. The service now sets `CUME` together with `0x726` bit7, and finds it in the laptop's own DSDT
  (`uwccd/acpifields.py` reads the named EC fields without running any AML); boards without the field are not
  touched. Found by the Aurora X owner; the DSDT confirms the same field on Yaoshi and NEO 16 E25.
- Single-colour brightness is limited to levels 0..4: the EC resets the backlight to 0 for 5..7.

## 1.8.1.0

- **Automation: conditions by one-minute averages.** A load rule whose time is set in minutes or hours now compares
  the one-minute averages of the numeric values (load, temperature, power, battery) instead of the instant ones, so a
  single spike or dip between samples neither resets its hold nor triggers it. Next to the time a new choice picks
  *of the one-minute averages* (default) or *of the instant values*; a time in seconds asks for a fast reaction, so it
  always uses the instant values and shows no choice. States (power source, mode, cooler profile, another rule) are
  compared as before. The editor shows the current average next to each numeric condition, and `/api/state`
  (`load_rules.avg`, `avg_window`) carries them for scripts.
- Note: averaging is itself a delay — the one-minute average crosses a limit 20–40 s after the real change. Existing
  rules with a time in minutes switch to averages with this update; put the rule to *of the instant values* if it must
  react to short spikes.

## 1.8.0.0

The service is reorganized around four explicit contracts; nothing changes on the laptop by itself.

- **API as a contract** ([docs/API.md](docs/API.md)): `/api/state` now carries `api.version` (1), and the documented
  endpoints, fields and events only change with that version. First "outside plugin" example:
  [examples/zabbix_exporter.py](examples/zabbix_exporter.py) — sensors for Zabbix or any monitoring agent in ~40
  lines, no dependencies.
- **Event bus** (`uwccd/bus.py`): every event of the service goes through one typed bus with the contract list
  `bus.EVENTS`; parts of the service subscribe to events instead of calling each other, and the same events go to
  the clients as `/api/events`. Commands to the hardware stay ordinary calls (they need order, locks and results).
- **Capability registry** (`uwccd/capabilities.py`): one explicit list of what this laptop has and where the answer
  comes from (EC bits / platform profile / access path / OS). Shown on *Information → Functions on this laptop*,
  by `uwccctl caps`, and read by the tray; part of `/api/state`.
- **Service modules** (`uwccd/modules.py`): the switchable parts of the service — liquid cooling, MSI Afterburner,
  automation, lighting, Clevo, Leishen — under one interface (name / start / stop / running / enabled). New switches
  on *Switches → Service modules* and `uwccctl modules [NAME on|off]`; liquid, Afterburner and automation switch
  live, the rest at the next service start. The choice is kept in the settings.
- **Translatable interface** ([docs/TRANSLATING.md](docs/TRANSLATING.md)): any language beyond the built-in English
  and Russian is one JSON file — window texts, notifications and the tray menu, with English as the key-by-key
  fallback. `tools/make_lang_template.py` makes the blank; the file goes to `uwccd/web/lang/<code>.json` (pull
  requests welcome) or `<data dir>/langs/<code>.json` to try locally. The language switch and `GET /api/langs` list
  every language found; `GET /api/lang/<code>` serves one.
- The liquid-cooling thread is restartable (the "liquid" module can be switched off and on without a service
  restart); the automation rules check their module before acting.

## 1.7.7.1

- **Windows: the Control Center window did not open in 1.7.7.0.** The tray now starts Edge so that its own sandbox
  works inside the tray's job object (breakaway allowed), and it no longer ends the window when the first Edge process
  exits — Edge may hand its work over to another of its processes. Whether the window is open is taken from the
  processes of the job. If the window cannot be tracked, it is started as in 1.7.6 (Edge without a job), so it always
  opens; the reason is written to `%LOCALAPPDATA%\UWCC\tray.log`.

## 1.7.7.0

- **The window uses memory only while it is open.** ✕ closes it completely; the service and the tray keep working,
  and *Open* starts it again in about a second.
  - **Windows:** the tray owns the window (`uwccd/win/appwindow.py`). Edge in app mode starts without background
    mode, extensions or sync and with one page process, so nothing of it stays after ✕. Its processes run in a job
    object of the tray: they end with the tray too. There is only one window — *Open* (also `ControlCenter.exe
    --open`) brings it to the front. New tray item **Close the window (free memory)**, shown while the window is open.
  - **Linux:** the window (`uwcc`, WebKitGTK) is a single-instance GApplication `io.github.aspidovss.uwcc`: a second
    `uwcc` brings it to the front. The desktop file is installed as `io.github.aspidovss.uwcc.desktop`, so Wayland
    docks match the window to it.
- **Linux tray** in `uwcc-agent` (AppIndicator): **Show the configuration window** and **Close the window (free
  memory)**; a middle click on the icon opens the window. The installer adds `gir1.2-ayatanaappindicator3-0.1`;
  without it the agent works as before, only without the icon.

## 1.7.6.0

- **Switch "Check intermediate updates"** on *Information → About* (on by default). Intermediate updates are releases
  that change only the 4th number of the version (settings for particular laptops). When the switch is on they are
  shown as before, marked as optional; when it is off they are not offered at all — no notification, no tray item, and
  the card says "Intermediate update X is not offered". The switch takes effect at once, without a new check.
- The optional 4th-number updates are now called *intermediate* in the window, the tray and the notifications.
- **Liquid cooling (Windows): "Thread is configured for Windows GUI but callbacks are not working. Suspect unwanted side
  effects from importing 'pythoncom'".** The temperature reading of the cooler thread went through WMI, which set
  up COM in that thread as single-threaded (STA); the Bluetooth library (bleak, WinRT) then refused to search or
  connect. WMI now uses the multi-threaded apartment (MTA), and the cooler thread sets it up before anything else.
- **Liquid cooling: hint to power-cycle the cooler.** After a Bluetooth error that usually goes away this way (the
  error above, device not found, time-out, lost link…) the card and the error message say: switch the cooler off and
  on again, wait until its light blinks, then press Search and connect it again.
- **Tray, MSI Afterburner:** only the last profile applied has a dot (before, on some Windows menus every profile had
  one). The last profile is kept in the settings, so the mark is there after a restart too. The other radio lists of
  the tray (modes, presets, cooler mode, language) show the dot the same way.

## 1.7.5.0

- **Version numbers have four parts** — `MAJOR.FEATURE.FIX.PLATFORM`, e.g. `1.7.5.3`: the 1st number for a
  fundamental change of how the program works, the 2nd for new or changed functions, the 3rd for fixes, the 4th for
  settings of particular laptops only (platform profiles, tables). `1.7.5` is the same as `1.7.5.0`; the 4th number
  goes back to 0 when one of the first three changes. Tags are `v1.7.5.0`.
- **Optional updates.** The update check compares all four numbers. A release that changes only the 4th number is
  still shown — on *Information*, in the tray menu and in one notification — but marked as **optional** ("only
  settings for particular laptops, you can skip it"), and the install prompt says so. A release that changes one of
  the first three numbers is announced as before. Versions up to 1.7.4 compare only the first three numbers, so they
  do not announce a 4th-number release at all.
- `.gitignore`: archives (`*.rar`, `*.zip`, `*.7z`) next to the sources are ignored.

## 1.7.4

- **MECHREVO Yaoshi X6AR55xY (project `0x1A`) is supported on Linux** — confirmed by a user report after 1.7.3
  ([issue #5](https://github.com/aspidovss/open-uniwill-cc/issues/5)): modes, Fan Boost, fan tables, power limits from
  the firmware table `SMRW`, cTGP / Dynamic Boost, battery, switches, liquid cooler, keyboard and light bar.
- **Project `0x1A` is shown as *tested*** (was *experimental*): MECHREVO Yaoshi, MECHREVO Aurora X (Kuangshi /
  Jiguang B2) and XMG NEO 16 (E25) work by user reports.
- **Built-in platform profile `uniwill-0x1a`** (status *community*): the self-check no longer makes a draft for this
  project. It holds no power limits of its own — they differ between the models and graphics cards of `0x1A` and are
  read from the firmware table `SMRW` (kernel module or OEM driver). On the WMI path (free Windows build) only reading
  is confirmed, so writing functions stay off there until the self-check confirms them.
- README: the supported-models tables are updated.

## 1.7.3

- **Linux: the firmware power limit table `SMRW` is read on MECHREVO Yaoshi X6AR55xY (project 0x1A) and other boards
  whose method needs a longer argument** ([issue #5](https://github.com/aspidovss/open-uniwill-cc/issues/5), found by
  [Maximora-byte](https://github.com/Maximora-byte)). Their `SMRW` creates a 13-byte write field in its argument even
  for a read, and the kernel module passed 4 bytes, so ACPICA stopped the method with `AE_AML_BUFFER_LIMIT` for every
  key and the limits fell back to the controller defaults (no Dynamic Boost, processor maxima from the EC). The module
  `uwcc` (DKMS 1.7.3) and the `acpi_call` path now pass the request zero-padded, and find the length at the first
  read: 16 bytes first, then 32, 64 and 4, the next one only after `AE_AML_BUFFER_LIMIT`. Only a read is used for
  this, never a write. The length found is kept, written to the kernel log (`uwcc: SMRW: argument 16 bytes`), shown by
  the module parameter `/sys/module/uwcc/parameters/smrw_len` and in the self-check. The ioctl is unchanged.
  Reinstall (`sudo ./install.sh`) to rebuild the module. Windows (OEM driver) was not affected.

## 1.7.2

- **Power limit table on boards where some keys do not answer** ([issue #5](https://github.com/aspidovss/open-uniwill-cc/issues/5),
  MECHREVO Yaoshi X6AR55xY, project 0x1A, Linux). One key of the firmware table `SMRW` that failed used to drop the
  whole table, so the limits fell back to the controller defaults and cTGP / Dynamic Boost of the graphics card were not
  offered. Now the keys that answer are kept, a processor limit that does not answer comes from the controller
  defaults, the others are not offered, and the self-check, the profile editor and the log name the missing keys. Only
  the 9 keys in use are read (12 before).
- **Kernel module `uwcc` (DKMS 1.7.2):** `SMRW` errors are told apart — `EIO` when the ACPI method fails, `EPROTO`
  when it returns no value or something else than a buffer or a number — and each is written to the kernel log with
  the ACPI status or the reply type (`dmesg | grep uwcc`). Reinstall (`sudo ./install.sh`) to rebuild it.
- **Platform window** (PR #6 by [Maximora-byte](https://github.com/Maximora-byte)): a Uniwill board that also answers
  the Clevo interface (MECHREVO Yaoshi X6AR55xY) is shown as Uniwill, without the "allow Clevo commands" offer — the
  same rule the service uses.

## 1.7.1

- **MSI Afterburner profiles with the mode** (Windows, experimental). Every mode — and on Uniwill every preset of a mode
  (Office 1 / 2, Gaming 1 / 2, Turbo 1 / 2, Custom 1–5) — can switch an Afterburner profile slot 1–5, for example an
  undervolt in Office and an overclock in Turbo 2; the overclock itself stays in Afterburner. By default nothing changes
  the profile. The slot is applied when the mode or preset changes (window, tray, rules, Fn mode key, AC / battery), when the service starts and when Afterburner starts later. The service runs Afterburner's own command
  line (`MSIAfterburner.exe -ProfileN`) in the signed-in user's session with the user's full token, so there is no UAC
  prompt. *Start Afterburner if it is not running* (on by default). **Default profile (stock settings)**: the slot saved
  after Reset in Afterburner — the *Default* button and tray item apply it, *Default* in a mode's list follows it, and
  *Restore default settings* also clears the Afterburner choices of all modes. Card on *Mode selection*, the tray menu
  *MSI Afterburner → Profile N*, a line on *Information*, `uwccctl afterburner`, help page
  [AFTERBURNER.md](docs/AFTERBURNER.md) (new module `uwccd/afterburner.py`).
- **Contributors:** the license names the project's contributors, new [CONTRIBUTORS.md](CONTRIBUTORS.md), and a thank-you
  to everyone who sent reports (names are added on request).

## 1.7.0

- **Control Center 3.0 / Clevo and Leishen / Thunderobot on the usual pages.** Without a Uniwill embedded controller
  the modules no longer have pages of their own: *Mode selection* shows their power modes and switches, *Fan settings*
  their fans, *Keyboard backlight* their keyboard (a USB keyboard controller keeps its own page), *Switches* the
  Windows key and the touchpad (Leishen), *Information* the firmware data. The tray menu, the automation rules (mode
  conditions and actions, mode on AC / battery) and `uwccctl mode` work with their modes too, numbered like the Uniwill
  ones (Clevo: 0 Silent, 1 Entertainment, 2 Performance, 3 Power saving; Leishen: 0 Office, 1 Gaming, 2 High
  performance). Both stay experimental, like the WMI driver: a badge *CC 3.0 · EXPERIMENTAL* / *LEISHEN ·
  EXPERIMENTAL*, and a banner with *Allow commands* until their commands are allowed. Control Center 3.x also covers
  Tongfang laptops, where reports confirmed all functions (new module `uwccd/altplat.py`).
- **Clevo fan curve as a file.** *Export curve* / *Import curve* on *Fan settings* (`uwccctl clevo curve export|import
  FILE`) in its own format (`open-uniwill-cc-clevo-fan-curve`): it does not mix with the Uniwill fan tables, each import
  refuses the other one, and the first point stays the factory one of this laptop (`uwccd/clevo/tables.py`).
- **The platform window says why and what to do.** Every function that does not work gets a reason and the next step:
  *Allow commands* (experimental module), *Install the OEM driver*, *Run the self-check* (unknown project, WMI without
  a profile) or *Make a report and send it* — the report is made and the GitHub issue form *New laptop* opens with the
  laptop, the platform and the functions filled in (the zip is attached by hand; nothing is sent by itself). The window
  comes again when what it shows changes (a driver installed, commands allowed); its technical lines are translated.
  `uwccctl detect` prints the same with commands.
- **Diagnostic report: fewer personal details.** Serial numbers and the system UUID are now also hidden on Windows
  (they were read only on Linux before), the chassis serial too, inside the ACPI tables as well (same length, so the
  tables stay readable); computer names in any letter case, `COMPUTER\user` and the user name outside paths are hidden.
- **PR #4 by noteMASTER11:** a constant per-key picture is sent again once a second, so Windows does not suspend the
  USB keyboard (a held colour no longer drops).

## 1.6.13

- **Light bar power on the *Laptop light bar* page.** Models with an RGB light bar in the embedded controller (EC caps
  `0x78E` bit 4) get a switch for the whole bar, like the Fn key (trigger `0x767` bit 1, state `0x768` bit 1); it is
  sent only when the state differs, because the firmware toggles. The page also opens on models with only this switch;
  the button on *Settings* is gone. Command line: `uwccctl lb ec on|off`.
- **Diagnostic report on Leishen / Thunderobot:** the head of `report.txt` shows the platform, the module's keyboard
  type, fans and fan table, power mode and whether commands are allowed, instead of the Uniwill lines (`keyboard none`,
  `fan_control False`) that do not apply there. Other laptops get a `platform` line too.

## 1.6.12

- **Liquid cooler: the Behaviour belongs to the profile.** A change of the Behaviour applies at once (no Save button)
  and is kept in the own profile in use; a built-in profile becomes *changed* (*New…* keeps it as your own). The block
  follows a profile change at once, also one made by an automation rule. Own profiles saved by 1.6.8–1.6.10 had curves
  only: they get the Behaviour in use when the service starts.
- **Automatic profile switching: conditions on the state** — the laptop's mode (= / ≠), the cooler profile in use
  (= / ≠) and another rule (*is on* / *is not on*: its conditions held long enough, or it is active; or *any other
  rule*). Rule numbers in conditions follow the rules when they are moved or removed.
- **Leishen / Thunderobot (experimental, separate module `uwccd/leishen`)** for Quanta laptops with Leishen
  ControlCenter 3.x (Thunderobot R16, board NLY), which have neither the Uniwill nor the Clevo interface. Through the
  firmware's WMI block `RW_GMWMI` (GUID `644C5791-…`, the WMI driver of Windows; Linux: `acpi_call`):
  - CPU / GPU temperature and 2–3 fan speeds, also on the Monitor page and in the history;
  - power mode High performance / Gaming / Office (with the firmware's NVIDIA power limits);
  - fans: automatic, fixed speed or a curve run by the service, as Leishen ControlCenter does; automatic again when the
    service stops;
  - Windows key lock, touchpad, RGB keyboard light (zone, effect, level, colour), the Fn mode key (optional);
  - commands only after *Allow commands*; the diagnostic report has the raw answers of the firmware.
  Page *Leishen (experimental)*, `uwccctl leishen …`, [docs/LEISHEN.md](docs/LEISHEN.md). Written from the firmware's
  ACPI tables and how Leishen ControlCenter uses them; checked on a Thunderobot R16 (test builds
  1.6.11_Leishen_dev, _dev2). *Automatic* fans send `0xFF` for every fan (the switch alone did not give the firmware
  its control back); the system fan stays automatic unless a speed is given for it; on battery the mode is Office like
  in Leishen ControlCenter, the mode chosen on AC comes back with the charger (*Office on battery*).
- **Platform found at the first start:** the service checks, reading only, which interface the laptop has (Uniwill EC,
  Control Center 3.0 / Clevo, Leishen / Thunderobot or none) and which vendor control programs run at the same time.
  At the first start the window shows the laptop, the platform with its level (tested / known / experimental / not
  found), what can be controlled, and offers to close the vendor program (both would undo each other's settings).
  Again: *Information → Platform → Check the platform*, `uwccctl detect`; in the diagnostic report.

## 1.6.11

- **Automatic profile switching:**
  - times in **s / min / h** (up to 24 h); *for 0* switches **at once**, on the first sample that meets the conditions;
  - **Then:** *stay (do not return)*, *return as soon as the condition stops*, or *return when it has not held for N*;
  - besides the mode (now also *keep the mode*) a rule can turn **Fan Boost** on or off and set the **liquid cooler's mode**
    (Automatic, Follow the laptop, Controller, Manual, High, Medium, Low, Off) and **profile**; on the return each of
    them is put back only if nobody changed it meanwhile;
  - **What the rules did:** the last 10 events, *Show all*, the service keeps the last 100; *Clear* (also
    `uwccctl rules clear-log`).
- **Liquid cooler profiles keep the Behaviour** (temperature source, delays, smoothing, stopping the pump when cool)
  with the curves: *Save* / *New…* store it, applying a profile sets both, the built-in profiles have their own
  (Quiet: slower, Performance: quicker up, slower down). A profile picked in the list shows its Behaviour read-only;
  profile files carry it too. Profiles saved by 1.6.8–1.6.10 keep the current Behaviour when applied.
- **Help:** *Features and how they work* in Russian (`docs/FEATURES.ru.md`); the features page and the command line
  reference describe the 1.6.10–1.6.11 additions (rule fields, `rules clear-log`, `profile_autoapply`, profile Behaviour).
- **Monitor → History:** the period is a clock button (*24 hours* by default) with a drop-down list; the cooler
  chart is called *СЖО* in Russian, so the chart tabs fit in one row.
- **Sliders** in the look of the app: a filled track and a round thumb like the points of the charts.

## 1.6.10

- **Mode selection: the profile settings apply by themselves** — a slider when it is released, a switch at once (several
  quick changes become one write). *Apply the settings as soon as they change* (on by default) turns it off: then the
  Apply button is back. `uwccctl set profile_autoapply on|off`.

## 1.6.9

- **New keyboard effect: CPU / GPU temperature** (BetterRGB engine, per-key keyboards) — contributed by
  [noteMASTER11](https://github.com/noteMASTER11) in pull request #3. The keyboard is split in two halves, CPU and GPU
  (which one is on the left is a setting); each half takes its colour from a temperature colour curve of 2–15 points
  (default: blue at 40 °C to red at 85 °C), with smoothing of 0–5000 ms. The temperatures come from the monitoring
  (no extra sensor reads); while a reading is missing or stale the last colour stays. Curve editor on the Keyboard
  backlight page: drag a point, click the colour band to add one, Remove point, Reset curve; the current temperature
  is marked. `uwccctl kb fx 116 cpu_points=40:00B4FF,85:FF0000 …`. Needs full monitoring.
- **Light bar `048D:7001` (experimental):** the RGB light bar of XMG NEO 16 (E25) / MECHREVO on project 0x1A
  (board X6AR5xxY) is now opened like the other ITE light bars (page *Laptop light bar*). It was found in a
  diagnostic report (the OEM Control Center on that laptop drives a light bar too) but is not checked on the laptop
  yet — a report or a note whether it works is welcome.

## 1.6.8

- **Automation: automatic profile switching.** Rules like *CPU + GPU power above 120 W for 30 s → Turbo, profile 2*,
  *CPU power below 15 W for 60 s → Office*, *CPU above 90 °C or GPU above 85 °C for 20 s → Gaming*: up to 3
  conditions (and / or) on CPU / GPU / CPU + GPU power, temperature and load; the target is a mode and a profile slot;
  optionally back to the previous mode when the condition has not held for N s. Rules are checked from the top, the
  first that held long enough is applied; while one is active, App binding and the power-source settings do not
  change the mode. Templates, reordering; `uwccctl rules [list|export|import|enable|disable|clear]`.
  Also: conditions on the battery charge and the power source (mains / battery); a **cooler profile** with the
  mode (its curves come back with the return); **what the rules did** — a log in the card and in `uwccctl rules`;
  the comparisons are shown as > and <.
- **System power profile, both ways:** besides moving the Windows power mode / power-profiles-daemon with the
  laptop's mode, the laptop's mode can now follow it — power saver / balanced / performance → a mode of your choice
  (Automation → Power source; changes the program makes itself are not followed back; rules and App binding come
  first). The rules can test the system power profile and Windows battery saver. `uwccctl set ppd_follow on`,
  `uwccctl set ppd_modes power-saver=office,balanced=keep,performance=turbo`.
- **Fan settings: a red dot shows the fan's current temperature and speed** on the curve of the active table
  (CPU or GPU, with full monitoring): it lies on the curve at the sensor's temperature, the label has the real rpm.
- **Switches** in two groups: *System* (notifications, updates, CPU temperature limit range, sensor history, debug
  log, fan manager) and *Laptop functions* (keys, USB, touchpad, power-on, NVIDIA, webcam / radios, keyboard).
  *Record sensor history* is also in EC Manager → Monitoring, with a corrected description; the Monitoring block is
  laid out in two even columns.
- **Information:** *RamFan 1.5 ⓘ* opens its explanation on a click (the hover tooltip did not show in the app
  window).
- **Dragging a point** on any chart (fan settings, cooler fan, pump, Off) shows its temperature and value next to it.
- **Fan settings: the *Off, °C* row is hidden.** The return to the lower level follows the next level's *On* by
  itself (keeping the distance the table had); *Show the return temperatures* brings the row back.
- **Liquid cooling: curves instead of temperature tiers.**
  - **Modes in two rows:** Automatic, Follow the laptop, Controller, Manual / High, Medium, Low, Off.
  - **Automatic** follows a **fan curve** (2..17 points, linear between them) and **pump steps** (off / 7 / 8 / 11 V; a step
    down waits until 3 °C below it). Both are edited by dragging the points (double-click adds / removes a point);
    a red dot shows the current temperature and value, labelled with them.
  - **Follow the laptop** uses the same **common** curve, or **its own curve** for each laptop mode (tabs Common /
    Office / Gaming / Turbo / Custom, *Own curve for this mode*). A mode change switches the curve at once; the fan
    still ramps. The Controller mode falls back to the common curve when the EC publishes no targets.
  - Kept: temperature averaging, up / down delays, ramping, flow guard, emergency rise (95 °C, or the curve asking
    25 % more at once), pump stop when cool. A curve has no 12 V.
  - **Pump chart:** one point per allowed voltage (7 / 8 / 11 V, or the own limits), moved along the temperature —
    where that voltage starts; a voltage whose point sits on the next one is not used. The **Off** point is *Stop the
    pump when it is cool*: at the left edge it is off; dragged right (30..85 °C) the pump stops below that temperature
    (after the minimum run time) and starts again a few degrees above it. The pump curve itself has no Off level any
    more (an older curve's leading Off step is dropped).
  - **Cooler profiles:** Default (the factory steps of 1.6.7), Quiet, Balanced, Performance and your own — Apply / Save /
    New… / Remove / Export / Import… (a profile holds the common and the per-mode curves; a profile file is JSON),
    in the *Profiles* block under the charts; a profile picked in the list is shown on the charts before Apply;
    `uwccctl lc profile … | export ID [FILE] | import FILE [NAME]`.
  - `uwccctl lc curve [KEY] [fan T:D … pump T:V …]`, `lc curve KEY flat N`, `lc curve MODE off`; `lc tiers` still
    works and becomes the common curve.
  - The charts look like the fan curve of *Fan settings*; fan and pump side by side on a wide window.
  - The red dots follow *Temperature*: CPU — the CPU dot, GPU — the GPU dot (the CPU while the GPU
    sleeps), hotter of CPU and GPU — two dots. The sensor that drives the cooler shows its real output, the other its
    point on the curve.
  - **Own pump voltage limits** (after a risk warning): choose which of 7 / 8 / 11 / 12 V may be used — the cooler
    knows only these four and cannot report what a pump supports (6 V does not exist in its protocol). Every mode
    keeps to the choice (Low becomes 8 V if 7 V is off); `uwccctl lc pump-limits 7,8,11,12 --accept-risks`.
  - **Controller** mode shows the curves read-only (the EC drives the cooler).
  - **Update:** the tiers of 1.6.7 become a common curve with the same behaviour, and the old fixed duties of Follow
    the laptop (40 / 60 / 90 / 90 %, pump 11 V) become flat curves of those modes. A new install starts with Default.
- **Setup:** the WMI note on the EC access page is shorter — check with the self-check (EC Manager) which
  functions your platform has.

## 1.6.7

- **Project 0x1A: Mechrevo Yaoshi (X6AR55xY, Core Ultra 9 275HX, RTX 5080)** — a second model of this project (user
  report, OEM driver): self-check stage 2 passed completely. The window now names 0x1A laptops by vendor + model
  from DMI (the project is shared by several models) instead of "Kuangshi / Jiguang B2".
- **Fix — keyboard backlight did nothing on the Mechrevo Yaoshi:** its keyboard is a per-key ITE 8291 with USB id
  `048D:600B` (the one BetterRGB is made for), which is not in the tables of the original service, so the program
  fell back to the single-colour EC backlight of the Aurora X (`0x78C`) — and toggles and sliders had no effect.
  `600B` is now a keyboard; of its two vendor collections the per-key one (usage page `FF03`) is used, not `FF89`.
- **Fix — the self-check draft dropped all power limits** when one firmware value was above the program's hard cap:
  this laptop reports PL1 210 W and cTGP +70 W. The caps are now PL1 250 W, cTGP 100 W, DynamicBoostCpuTdp 255
  (the firmware's "no value"), and a value out of range drops only that value.
- **Diagnostic report:** a stage 2 self-check kept in EC Manager is now included (`selfcheck.json` and `report.txt`
  show its write tests and features) next to the fresh stage 1, and its draft profile is the one exported.

## 1.6.6

- **Control Center 3.0 / Clevo — experimental, separate module** (`uwccd/clevo/`) for laptops with Control Center 3.x,
  which have no Uniwill EC. Its own page (*Control Center 3.0 / Clevo → Clevo (experimental)*), `uwccctl clevo`, API
  `/api/clevo` and report section. Clevo DCHU commands (ACPI `_DSM` of `CLV0001`, or WMI `ABBC0F6D` on older
  firmware): power modes, fan mode / offset / custom curve / factory curve / anti-dust, fan speeds and temperatures,
  keyboard on/off, colour, brightness, firmware effects, sleep timer and boot effect, EC version, capability bits.
  - Windows: the Control Center 3 driver is opened directly (device interface `{86994C74-…}`, IOCTL `0x322400`);
    no vendor DLL is used or shipped.
  - Linux: kernel module `uwcc` gets ioctl `UWCC_IOC_CLEVO` and loads on `CLV0001` too (reinstall to rebuild).
  - Commands are off until allowed (*Allow commands*, `uwccctl clevo writes on`); the settings set here are kept and
    sent again at start (`clevo_restore`). Without a Uniwill EC the service runs in "Clevo only" mode with a banner.
  - **Diagnostic report:** new section *Control Center 3.0 / Clevo*, on by default and collected on every laptop
    (read only): what the module found, capability words, fan buffers, EC version; DMI; Windows — Control Center 3
    Store packages, `CLV0001` / Clevo / Insyde devices, drivers, services, `CLEVO_*` WMI classes, the CC3 driver
    interface; Linux — `CLV0001`, WMI `ABBC0F6x`, loaded modules. `report.txt` gets a one-line verdict.
  - Not tested on a Clevo laptop yet — reports welcome. Docs: [docs/CLEVO.md](docs/CLEVO.md).
- **BetterRGB *Screen ambient* is off by default on Linux** — the session agent would read the X11 screen while the
  effect runs. The tile is greyed until *Keyboard backlight → BetterRGB engine → Allow Screen ambient* is ticked
  (`uwccctl set kb_fx_screen on`); unticking it while the effect runs switches the keyboard to a plain colour.
  Windows is unchanged.

## 1.6.5

- **Fix — CPU power on Windows was too high:** the Energy Meter counters have one instance per RAPL domain
  (`rapl_package0_pkg`, `_pp0` cores, `_pp1` integrated graphics, `_dram`), and all instances with "package" in the
  name were added up — the cores were counted twice (e.g. 68 W shown, 41 W real, as OCCT shows). Now only the
  package domain counts. Linux was not affected.
- **History: zoom with the mouse** — drag across the chart to look at a period in detail: the chart shows only that
  period with clock-time labels, the figures below it (last / average / max) are for the period, refresh pauses
  while zoomed. A click still pins a point (also inside the period); double-click, Esc or *Reset zoom* go back.
- **Folding cards:** *Profile settings* (Mode selection) and *Diagnostic report* (Information) fold by a click on
  their title, like the EC Manager cards; the window remembers it.
- **Fix — help pages broke the keyboard page:** a heading such as *Effects* got the same id as an element of the
  window (`#effects`), so the effect tiles were drawn into the help page. Help headings now have their own ids.
- *RamFan 1.5* explained in the help (*Features*) and as a tooltip in *Information*.
- **Untested keyboard effects can be tried** — the greyed effects (not offered for this keyboard type by the original
  window, e.g. Reactive or Ripple on four-zone keyboards; light-bar effects on a keyboard) are no longer a dead end:
  - *Unlock untested effects (experimental)* under the effects shows them as dashed tiles; without it a greyed tile
    can still be clicked;
  - before the first try a question explains what can happen (*Try it* / *Yes, do not ask again* / *Cancel*);
    locking again asks again;
  - after the try: *Does it work on this keyboard? Yes / No* — the answer is kept per keyboard type (PID, ITE
    firmware, type), marked ✓ / ✕ on the tile and included in the diagnostic report, so the effect can be marked as
    working for everybody in a later version;
  - Music mode stays off (it needs audio capture). No administrator rights needed: it is only the lighting, nothing
    is stored in the controller;
  - `uwccctl kb effect NAME --try`, `uwccctl kb feedback NAME yes|no`; `kb effects` marks them.
- Help (*Features*): what the CPU values mean next to OCCT / HWiNFO — the clock is the clock of the busy cores like
  *Speed* in Task Manager, not the lower "effective" clock.

## 1.6.4

- **Diagnostic report: self-check stage 1 by default** — the report runs the read-only stage 1 and adds its table
  (✓ / ! / ✕ / – with the evidence, *Not clear*, the functions found) to `report.txt`, the whole result to
  `report.json` and `selfcheck.json` — the same file as *EC Manager → Export for GitHub*, with the draft platform
  profile. One report is enough to add a laptop. The section *Self-check, stage 1 (read only)* can be unticked; the
  check does not cover the window, waits while another self-check runs and keeps a stage 2 result shown in EC Manager;
  stage 2 becomes available after the report.
- **MECHREVO Kuangshi / Jiguang B2 (Aurora X, project `0x1A`): single-colour keyboard backlight** through EC `0x78C`
  (on / off, level 0–4), as its Control Center 5.56 does (*SingleZone*). An ITE RGB keyboard is still looked for first.
  README: the model in *Tested on* from a user report (Windows, OEM driver: modes, fans, limits, monitoring).

## 1.6.3

- **BetterRGB keyboard effects** — 16 effects drawn by the service frame by frame, rewritten in Python from
  [BetterRGB ITE8291 Adaptive](https://github.com/ZavierChen/BetterRGB-ITE8291-Adaptive) (MIT, ZavierChen; based on
  Better RGB by TheYamo): Breathing, Wave, Sparkle, Reactive, Colour wheel, Lightning, Flame, Rain, Matrix (four
  styles), Static zones, Reactive ripple, Rainbow, Quicksand, Current, Reactive current and Screen ambient. Each has
  its own parameters (speed, density, width, colours …) in the window (*Keyboard backlight → BetterRGB*) and on the
  command line (`uwccctl kb fx`).
  - Per-key keyboards get the user-mode picture (`08h`, `12h`, 8 rows of 65 bytes — the packets BetterRGB sends);
    four-zone keyboards (MAIBENBEN Tsunami) get the average colour of each zone.
  - **Engine:** frame rate on AC and on battery (10–60, lowered automatically while the keyboard does not keep up),
    transitions (fade, ripples, wipes, twin spirals) when an effect starts and when the backlight goes dark after
    inactivity and comes back, **white calibration** (raw white on the keys → pick the colour you see → per-channel
    gains), **top-row bar** (battery, volume, microphone, CPU, GPU, playback level; a volume change shows the volume
    for 1.8 s).
  - **Input from the user session** only while an effect needs it, nothing stored: key presses (Linux: the service
    reads `/dev/input`; Windows: the tray program), a 64 × 24 picture of the screen (Windows: the tray program;
    Linux: the session agent, X11 only), volume and audio levels (Windows: Core Audio; Linux: volume through `pactl`).
  - API `POST /api/keyboard/fx/config | fx/calibrate | fx/input`, the effect body gets `"fx": {...}`.
  - Help page *BetterRGB keyboard effects* (`docs/LIGHTING.md`); the MIT notice of BetterRGB is in
    `THIRD_PARTY_LICENSES.txt`, credits in `NOTICE.md`. The Linux installer now copies `LICENSE`, `NOTICE.md` and
    `THIRD_PARTY_LICENSES.txt` too.
- **Fix — built-in help, tables:** a table whose separator row has centred columns with one dash (`|---|:-:|:-:|---|`,
  e.g. *What was ported* in `docs/FEATURES.md`) was shown as plain text with `|`. The viewer now accepts one dash like
  GitHub, aligns the columns as the separator row says, and keeps `|` inside `code` and `\|` in a cell.
- README: supported Control Center versions (5.52.x supported, 5.56.x with service 1.2 untested, 3.x not supported)
  and the theoretical list of platforms with their support level.

## 1.6.2

- **Built-in help** (*Help* in the side bar): the documentation inside the program, offline, in English and Russian —
  EC Manager and platform profiles, getting the OEM driver, OEM driver vs WMI, the WMI settings, the EC registers, the
  EC test tool, the features and the command line. **?** next to the EC Manager cards opens the matching section.
- **OEM driver for the free build** — three ways in EC Manager: *Get the driver from this system* (copies it from the
  Windows driver store when the manufacturer's Control Center is or was installed; `uwccctl ec fetch-driver`),
  *Driver in the repository* (link to `proprietary/driver`) and *How to get the driver* (help page
  `docs/EC/OEM-driver.md`, also with the manual PowerShell / innoextract commands as one-liners).
- **Check of the driver before it is installed** — in EC Manager, the installer, `install.ps1` and the self-check:
  the three files and their sizes, the INF is the `UWACPIDriver` for `ACPI\INOU0000` (amd64), the signatures of the
  catalog and the driver, SHA-256 against the known version (17.53.43.609). An unknown version or a signature problem
  needs *I still want to use this driver and understand the risk* (`--accept-risks`); a package for another device or
  with missing files is never installed. `uwccctl ec check-driver`, `uwccctl driver-verify DIR` (works without the
  service; exit codes 0 / 10 / 11 / 12).
- **Monitoring card** in EC Manager is compact: one drop-down (full / off with the OEM driver / off with WMI / off with
  both / all off), the **sampling interval** (automatic or 1–60 s), and the **history**: size on disk, **maximum size**
  (the oldest minutes are dropped beyond it; the file is written compactly now), **folder** (administrator) and
  **Clear the history**.
- **Self-check stage 2 backs up every value it writes first** — 106 EC values (the switched registers, the fan-table
  handshake and the fan table): to the crash snapshot and a dated copy `selfcheck-backups/ec-backup-*.json` (the last
  ten are kept), both read back before anything is written; no backup — no test writes. The window shows *EC backup
  saved* with the file while the check runs, and at the end how many values read back equal after the restore.
- EC Manager: the self-check buttons go left to right in the order of use; *Stage 2* is available only after a
  stage 1 since the service started (also enforced by the service); every card folds by a click on its title (remembered).
- New screenshots (English and Russian), including EC Manager and the help.

## 1.6.1

- **Mode switches on the WMI path no longer look frozen.** The window covers itself with *Applying…* until the
  mode is set; the mode, power limits and Fan Boost are written first (about 1–2 s), the fan curve follows in the
  background (*Fan curve: writing N %* in the side bar; the mode cards and the fan page wait for it). A curve that is
  already in the EC is not written again (also at start-up). A second click while a mode is applied is refused
  (`409 busy`) instead of queueing.
- **Driver Manager is now EC Manager** (`uwccctl ec …`, `uwccctl driver …` still works). The OEM driver path is marked
  as the recommended one.
- **Administrator rights for EC settings.** Changing the EC access path, accepting the WMI warning, `ec_wmi.json`,
  platform profiles and the self-check with writes need administrator rights: the window asks for them through the
  tray (UAC prompt, then 10 minutes unlocked); `uwccctl ec unlock` as administrator / `sudo`. Before, every local user
  could change them.
- **Hard caps**: no profile or `ec_wmi.json` can set PL1 > 200, PL2 > 250, PL4 > 300 W, base TGP > 200, cTGP or Dynamic
  Boost > 50 W; on a verified platform the limits cannot exceed the factory values.
- **Platform profiles** (`uwccd/platforms/*.json`): identity, tested versions, the WMI call layout, which functions work
  through WMI, limits and notes as data. Built in: MAIBENBEN Tsunami X629 / Mechrevo Questyle 16 Super / XMG NEO 16
  (E23) — verified — and a generic profile in which every function stays off on the WMI path for unknown laptops.
  Export / import / back to the built-in profile in EC Manager.
- **Self-check** in EC Manager / `uwccctl ec selfcheck`: stage 1 reads only (identity, both access paths compared byte
  by byte, plausibility of known registers, time per access, firmware methods); stage 2 (administrator, AC power)
  switches each function a little and back with read-back — Fn Lock, touchpad flag, mode byte, Fan Boost (do the fans
  react?), PL1, cTGP, charge limit, fan-table handshake — and restores the registers, also after a crash. Result: what
  works, what is not clear, a draft platform profile; *Export for GitHub* and *Apply as platform profile*.
- **Monitoring switches** in EC Manager: off for the OEM driver, off for WMI (temperatures for the liquid cooler and
  alerts only, every 20 s) or all off (nothing is read; the liquid cooler in the automatic mode runs the Medium preset).
- **Restart of the service** (EC path changed, *Restart the service*): the window shows *The service is restarting*
  and reloads by itself when it is back. The service restarts itself cleanly through the service manager instead of
  exiting with an error, so repeated restarts no longer wait for the growing recovery delays.
- WMI notes: the extra graphics power is reached only in the stock Turbo mode (150 W Office / Gaming, 175 W Turbo on the
  Tsunami); Dynamic Boost in the Custom mode adds power only while the processor leaves room.
- Fixed: on the WMI path every liquid-cooler event `0xC2` logged *PWUP is not available through WMI*.
- **Two Windows builds**: non-free `open-uniwill-cc-windows-<ver>-setup.exe` (OEM driver + WMI) and **free**
  `open-uniwill-cc-windows-<ver>-free-setup.exe` (WMI only). The free build does not contain the original OEM driver or
  any other proprietary file and is distributed completely freely; the installer, EC Manager and `install.ps1` say so
  and recommend putting the OEM driver (`UWACPIDriver.inf`, `.sys`, `.cat`) into `C:\ProgramData\UWCC\driver` — it is
  installed from there by the installer or *EC Manager → Install the OEM driver* (`uwccctl ec install-driver`). Each
  build updates itself to its own edition. `build_windows.ps1 -Edition both|full|free`.
- Documentation: `docs/EC/Platforms.md` (English / Russian).

## 1.6.0

- **Open EC access through WMI (Windows, beta).** Besides the manufacturer's driver `UWACPIDriver.sys` the service can
  reach the embedded controller through the WMI interface built into Windows (`root\WMI AcpiTest_MULong`), without
  proprietary files. Three choices — in the installer, in the window and with `uwccctl driver use`:
  - **OEM driver + WMI** (default, recommended): the OEM driver; WMI only when the driver is missing and the warning was
    accepted;
  - **OEM driver only**;
  - **WMI only** — open implementation, not recommended, beta; the installer then does not copy the OEM driver.
- On the WMI path every EC access takes ~125 ms (wait loops in the firmware), so reads are cached, unchanged writes are
  skipped and sensors are sampled every 5 s. Not reachable through WMI: the liquid-cooling power level `PWUP` (the
  *Power boost with liquid cooling* option is greyed out; tests: ~13–15 % lower GPU clock under load without it) and the
  Smart APC limit table `SMRW` (limits come from the WMI settings; values for project 0x10 are built in).
- When the OEM driver is missing the service starts without EC access and the window recommends the OEM driver or
  offers WMI after a warning: why some functions need the driver, what the open implementation is, the risks, a link
  to the documentation and, in red, that it is not recommended on platforms other than MAIBENBEN Tsunami X629 /
  Mechrevo Questyle 16 Super / XMG NEO 16 (E23).
- New **Driver Manager** page: the active path and the OEM driver version, the three choices, the WMI settings
  (`ec_wmi.json`: which functions stay available or are marked slow, polling, timeout, limits, registers) with import,
  export and factory reset, and a test of the EC path. Functions that do not work on the WMI path are greyed out.
  **WMI DRIVER ON** in the side bar while the WMI path is active; an *EC access* block on the Information page.
- `uwccctl driver [use auto|oem|wmi] [--accept-risks]`, `uwccctl driver config export|import|reset`, `uwccctl driver test`.
- Documentation: `docs/EC` — EC registers of the Tsunami X629, OEM driver vs WMI, the WMI settings, `ec_tool.py`
  (English and Russian).

## 1.5.5

- *Fan settings*: the profile tabs fit in one line — the mode name once, then its slots as numbers (the full
  name is in the tooltip, a dot marks the active table).
- **Fan manager switch** in *Settings → Switches* (automatic by project / commercial `_CML` / RamFan 1.5 with the
  Custom mode) and `uwccctl set fan_manager auto|cml|std`; the service restarts by itself. Before, it could only be
  forced by editing `settings.json`.
- **Full control from the command line.** `uwccctl` now changes everything the window does:
  - `profile list|show|set|reset` — PL1/PL2/PL4, TCC offset, cTGP, Dynamic Boost, GPU temperature limit, fan switch
    speed and the name of any profile (`custom:2`, `office`, `Mode4_Profile3`);
  - `fan list|show|set|separate|reset` — fan curves as `UP/DOWN:DUTY` points or from a JSON file;
  - `battery mode|limit|typec`; `super`, `ramoc`; `restore --yes`;
  - `kb effects` and `kb effect NAME [--light --speed --dir --color --multi --text]`, `kb level`;
  - `get` / `set KEY VALUE` for every switch and automation setting; `apps add|remove|enable|disable`;
  - `lc tiers`, `lc set` (temperature source, delays, smoothing, flow guard, boosts), `lc idle`;
  - `monitor [--watch SEC]`;
  - `--json` for every command (errors as `{"error": ...}`), exit codes 0 / 1 rejected / 2 usage / 3 no service;
  - `UWCC_TOKEN`, `UWCC_TOKEN_FILE` and `UWCC_PORT` environment variables.
- **Man page** `uwccctl(1)` in English and Russian (`man uwccctl`, `man -L ru uwccctl`) and **bash completion**,
  installed by `install.sh`; `uwccctl help COMMAND` on both systems; reference in `docs/CLI.md` / `docs/CLI.ru.md`.

## 1.5.4

- **Keyboard type detection fixed** (checked against the IL of `ILM_RGBKB_Init`): an ITE keyboard with usage page
  `FF12` is a **four-zone** keyboard (type 2, type 3 on project 0x11) and `FF02` is type 4 — the two were swapped.
  MAIBENBEN Tsunami (ITE CE00, firmware 11.5) is such a four-zone keyboard. Consequences:
  - single colour goes to every zone (all palette slots, colour argument 8) — before only the first zone (the left
    third) changed;
  - colour correction for four-zone keyboards (`cheatRGB_4Zone`) is used;
  - the firmware effects of the original window for this keyboard type (CCU.WinUI 5.56, `FourZone`): Single,
    Breathing, Wave, Rainbow (a still rainbow, as on every ITE firmware), Flash, Mix — exactly the ones that work on
    MAIBENBEN Tsunami; the others are greyed out;
  - drawn by the service zone by zone (palette slots 1–4 + firmware static effect), with smooth transitions:
    Neon, Stack and Impact (the frames of the original averaged per zone and blended), Colour wave, Wave and Flash
    (fading flashes instead of the hard on/off of the firmware);
  - Wave starts with all palette colours (*Multicolour*) by default, and on these keyboards it is drawn by the
    service as a smooth blend of the palette colours flowing across the zones (the firmware Wave jumped between
    colours);
  - between two effects the backlight is switched off completely (reset + off), otherwise the firmware kept parts of
    the previous effect.
- Reactive, Ripple, Aurora and Spark on per-key keyboards: the EC is told to pass key presses to the keyboard
  (`0x741` bit 3, `Enable_EC_OnkeyPressed`).
- A repeated identical effect request within 0.6 s (double click) is dropped, and effect changes are kept 150 ms apart.
- *Debug logging* switch on the diagnostic report card (it is also in *Settings → Switches*).
- **Monitor:** a *Clocks* tab in the history (CPU and GPU clock, also in the CSV / JSON export and the point details);
  the *Temperature history* card is replaced by a liquid cooler summary (state, mode, pump, fan, coolant flow,
  temperature tier) with a button to its page.
- Windows: the CPU clock is the current one ("Processor Frequency" × "% Processor Performance", as Task Manager shows
  it) — it stayed at the nominal clock (e.g. 2300 MHz) before.

## 1.5.3

- **Performance boost** card (*Mode selection*), independent of the mode — both switches stay on when you change
  modes:
  - **Super performance** (`LoadOverClockingValue` of the original, there a switch of the Custom slots): the EC runs
    the Turbo fan mode with the factory Turbo fan curve and the graphics card gets the maximum power (cTGP + Dynamic
    Boost); the power limits of the current mode stay. GPU clock offsets and the CPU voltage offset of the original are
    not applied.
  - **RAM overclocking**, when the BIOS reports support (`MemoryOverClockSupport` in the UEFI variable
    `UniWillVariable`): the switch is written to `MemoryOverClockSwitch` and the BIOS applies it at the next start (the
    window says *Restart to apply*). Uninstalling switches it off (as the original does).
- The liquid-cooling option of 1.5.0 is now called *Power boost with liquid cooling* (original: CoolingOC), so the two
  are not confused.
- Fixed: switching Dynamic Boost on or off in a profile did not redraw the cTGP range until the page was reloaded.

## 1.5.2

- **User agreement** (English / Russian, `uwccd/web/eula.*.txt`): the Windows installer shows it on a licence page, the
  Linux `install.sh` asks to accept it (`--accept-agreement` for unattended installs), and the window shows it at the
  first start until it is accepted (also for the portable build). Main points: MIT, *as is*; the user is responsible
  for using the program; the bundled OEM components (ACPI driver, factory fan tables, lighting code) were added by hand
  to demonstrate compatibility — you confirm you may use them or replace them yourself. A new edition of the agreement
  asks again.

## 1.5.1

- **Restart the service by hand** when it has not answered for a minute: the tray menu gets *Restart service*
  (Windows asks for administrator rights; a hung process is ended after 15 s), the window shows a banner with
  instructions and *Settings → About* has a *Restart service* button; on Linux the agent offers a notification with a
  *Restart* action (polkit rule for the `uwcc` group, installed by `install.sh`). New command: `uwccctl restart`.
- **Platforms of the newer official service (GCUService 1.2)**, e.g. MECHREVO Kuangshi / Jiguang …B2 (project 0x1A):
  recognised and run with the same RamFan 1.5 control, marked *experimental*. The code of service 1.2 is protected, so
  nothing laptop-specific could be taken over from it — reports from owners decide what to add.
- The Info page shows the support level (*tested* / *known platform* / *experimental*) and the model name for projects
  missing from the original tables (0x10 MAIBENBEN Tsunami — tested); untested laptops get a request for a report.

## 1.5.0

- **Super performance with liquid cooling** (*Liquid cooling → Options*, off by default; laptops whose EC supports
  liquid-cooling fan tables, 0x7C8 bit5): while the cooler runs with normal coolant flow, the EC loads its own
  liquid-cooling fan table for the mode (Office / Gaming / Turbo / Custom) and the program passes the EC's OC power level
  to the firmware method `INOU.PWUP` (also on WMI event 0xC2), as `LiquidHWOC` of the original service does. User fan
  curves are kept but not written meanwhile; everything returns when the cooler disconnects or the flow fails.
  The original's GPU clock offsets in Turbo are not applied.
- Linux kernel module 1.5.0: ioctl for `PWUP` (DKMS version bump; older module versions are removed on install).

## 1.4.3

- **Diagnostic report, more for new laptops:** ACPI tables (DSDT, SSDT… — without MSDM / SLIC, which hold the Windows
  licence); the EC interface devices (ACPI INOU0000 / UNIW / PNP0C14, WMI) and their drivers; on Windows the whole
  `HKLM\SOFTWARE\OEM` registry of the original Control Center with its feature flags decoded (ItemSupport, Support,
  MySetting, SMAPCTable) and its brand (`CustomizeTarget`); its services, packages, scheduled tasks and file versions /
  signatures; its settings files, fan tables, profiles and logs of the last 14 days (text only, redacted) with a list of
  all files; power plans. *Original Control Center folders complete* (programs included, large) is a separate option,
  off by default (`uwccctl report --full`). The summary notes boards known to run the same official service.
- The report is collected in the background with a progress line (up to a minute or two on Windows), then downloaded
  with a button — a second report works too (the window blocked automatic downloads after the first one).

## 1.4.2

- **Updates (Windows):** the tray app downloads the installer to your **Downloads** folder, checks it against
  `SHA256SUMS.txt` and starts it (Windows asks for administrator rights). If the prompt is declined the installer stays
  in Downloads and Explorer shows it. Fixes *Permission denied* of 1.4.1 (the service downloaded into a folder the tray
  could not read). Without the tray app the button opens the release page.
- **Build date and commit** next to the version: *Information → About*, the service log, `uwccctl version`
  (`1.4.2 · build 2026-10-23 · a1b2c3d`).
- **Diagnostic report** (*Information → Diagnostic report*, `uwccctl report`): a zip with the system and BIOS versions,
  platform, EC registers the program uses (read only), UniWillVariable and SmartAPC, keyboard / light bar HID devices
  with report descriptors, NVIDIA limits, sensors, original Control Center files, liquid cooler, log and settings.
  Serial numbers, UUID, MAC addresses, computer / user names and program lists are left out unless ticked.
  Buttons to open a GitHub issue or an e-mail to **OUCC@aspidov.ru** with a prefilled summary.
- Contact e-mail in README, SECURITY.md, *About* and the installer.

## 1.4.1

- **Liquid cooler, calm control** (Automatic and Controller modes): the temperature is averaged over 10 s; a faster
  tier is taken after the temperature holds for 10 s, a slower one after 30 s (both adjustable, 0–300 s); at 95 °C or
  8 °C above the tier's threshold at once. The fan changes by 10 % and the pump by one voltage step per 3 s.
  The same delays apply to the targets the EC publishes in the Controller mode. On by default.
- **Stop the pump when it is cool** (off by default): below 50 °C for 60 s the pump stops, above 55 °C for 10 s it
  starts again, at least 2 minutes of running after each start — all adjustable. Tiers may also use *Off* for the pump.
- Cooler temperature source: the hotter of CPU and GPU, CPU only, or GPU only (the CPU is used while the GPU sleeps).

## 1.4.0

- **CPU temperature limit** in each mode / profile, set in °C (the original's *CPU limit*; stored as the TCC offset
  Tjmax − limit, EC 0x786). Default range down to 85 °C; *Settings → Switches → Extended CPU temperature limit range*
  allows down to 60 °C, as the original Control Center did.
- **GPU temperature limit** (NVIDIA target temperature) per profile: Windows through NVAPI client thermal policies,
  Linux through `nvidia-smi -gtt`. Range comes from the driver; *off* returns the driver default.
- **Export / import**: fan curves (this table or all) with a preview in the editor; full backup of profiles, curves and
  all settings (lighting, battery, automation, cooler…); import from the original Control Center's `UserFanTables` /
  `UserPofiles`. Files from another project are refused unless confirmed. `uwccctl export` / `uwccctl import`.
- **Dynamic Boost** hint: when `nvidia-powerd` (Linux) or *NVIDIA Platform Controllers and Framework* (Windows) is
  missing or stopped, the profile editor says so; on Linux it can start the service.
- Per-key (UserMode) and gaming lighting modes are hidden on ITE keyboard firmware 0x11, which ignores them;
  a switch brings them back.
- **About** card on the Information page: version, repository, license, issues link.
- **Update check** against the GitHub releases, once a day (on by default, *Settings → Switches* to turn off; only
  the public releases API is requested). Windows: *Download and install* in the window or the tray downloads
  the setup, checks it against `SHA256SUMS.txt` and starts it. Linux: link and install commands. `uwccctl update`.
- Linux window: external links open in the default browser.
- **History** on the Monitor page: periods 1 min / 5 min / 15 min / 1 hour / 24 hours (2 s samples for up to
  15 min, 5 s for the hour, per-minute averages with peaks for 24 h, kept on disk across restarts). Hover shows the
  values at that moment; a click pins the point (the chart stops) and lists all sensors of that moment; Esc resumes.
  *Record sensor history* switch; export as a compact menu; `uwccctl history … 24h`.
- Buttons show their result in place (*Working…* → *✓ Profile applied*, or the error next to the button until a value
  changes); the other notifications appear at the top right instead of the bottom.
- Profile editor: Apply works again; PL2 follows PL1 (and PL4 follows PL2) and cannot be set below it.
- The EC *Light bar* switch is hidden when the light bar device is controlled on its own page.

## 1.3.2

- **Chassis light bar** (ITE 048D:7000, HIDLightbar4): zones rear/hinge, base, logo as the device reports them;
  static colour, breathing, wave, colour cycle, rainbow, colour breathing / wave; brightness, speed, on/off per zone.
  Own menu item *Lighting → Laptop light bar*, `uwccctl lb`.
- Keyboard *Single colour* now works on ITE firmware 0x11 (it ignores the 12h picture GCUService sends there).
- Monitor → Last hour: separate **CPU power** and **GPU power** charts with now / average / max; CPU package power on
  Windows from the Energy Meter counters (Linux: RAPL). Dashed marks for the current limits: PL1 / PL2 (PL4 on Custom-mode
  platforms) and the NVIDIA power limit.
- **Total power** chart: CPU + GPU, power drawn from the battery when unplugged, the adapter rating as a mark.
- **Export** of the last hour: CSV, CSV for Excel (`;` and decimal comma), JSON, PNG of the chart;
  `uwccctl history [csv|csv-excel|json] [FILE]`. The Linux window saves downloads to ~/Downloads.
- Lighting diagnostics: `uwccctl lighting` (all ITE HID devices, keyboard type, firmware); HID traffic in the debug log.
- Fan curves: two levels may start at the same temperature — factory tables do that (e.g. 55/55 °C on project
  0x10), which made saving fail with "level temperatures must increase". Decreasing temperatures are still refused.
- Fan curves: levels after the first unused one are ignored; ECs that pad unused levels with zeros are handled.
- Fan curve editor: dragging points works on Windows (no text selection; the drag no longer stops after the first move).

## 1.3.1 — 2026-10-23 — first public release

- Windows: fixed monitoring with `--mock`, "Operating system" and "WMI" on the Information page,
  SSD/HDD detection (MSFT_PhysicalDisk), console messages of `uwccctl.exe`.
- Debug logging switch (Settings → Switches, `uwccctl debug on|off`, `UWCC_DEBUG=1`).
- OEM files and OEM-derived code moved to `proprietary/` and `uwccd/lighting/oem/` with their own license;
  the program works without them. `build_windows.ps1 -Public` builds a package without them.
- Project renamed to **open-uniwill-cc**; README in English and Russian, NOTICE, BUILD guide.

## 1.3.0

- Windows version: `uwccd` service (UWACPIDriver, WMI hot keys), tray application hidden in the tray and started
  with Windows, `uwccctl.exe`; `build_windows.ps1`, Inno Setup installer, portable `install.ps1`.

## 1.2.0

- Custom mode with 5 slots, PL4, TCC offset and Smart APC limits on RamFan1p5 platforms.
- Automation: mode per power source, overheating alerts, power-profiles-daemon sync. One-hour history chart.
- Liquid cooler: follow-the-laptop mode, flow guard; webcam switch; discrete GPU card.

## 1.1.0

- XMG Oasis liquid cooler over Bluetooth; English / Russian interface (English by default).

## 1.0.0

- Linux port of Control Center 5.52.49.6: modes, profiles, fan curves, power limits, keyboard lighting,
  battery, switches, monitoring, app binding.
