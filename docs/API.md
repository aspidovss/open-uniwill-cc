# Service API — the contract for scripts and integrations

**English** · [Русский](API.ru.md)

The service `uwccd` listens on **`http://127.0.0.1:47321`** (set `UWCC_PORT` to change it) and serves the window,
the tray, `uwccctl` **and your scripts** over plain HTTP + JSON. This page is the contract: what is stable, how to
authenticate, every endpoint and every event. An exporter for a monitoring system is ~40 lines —
see [`examples/zabbix_exporter.py`](../examples/zabbix_exporter.py).

## Phone pairing

A paired phone with full access can send `POST /api/system/power` over the LAN listener with `{"action":"shutdown","confirmed":true}` or action `reboot`. Under **API → Mobile APP**, enable **Allow the phone to shut down or restart the PC**. This permission defaults to off. The app requests confirmation before sending either command.

1. Connect the phone and laptop to the same local network. Under **API → Mobile APP**, download the app and turn on the switch. While **Generating keys…** is visible, the service configures HTTPS and creates a separate phone key.
2. Select **Show pairing code** and check the laptop IPv4 address next to the QR code. The suggested address prioritizes 192.168.x.x. If it belongs to another adapter, enter the laptop address on the phone’s network.
3. On the phone, open **Connection → Scan pairing QR**, scan the code and confirm the address. The code includes the address, token and SHA-256 certificate fingerprint. The default scope permits monitoring. Select full access under External API to control lighting and operating modes.

**Regenerate phone key** replaces the key for all paired phones. Scan the new code to pair them again. **Revoke phone key** disconnects them. The separate key used by scripts stays valid.

## Stability

`GET /api/state` returns `"api": {"version": 1, "program": "<version>"}`.

- **`api.version` grows only when something breaks**: an endpoint or field below is removed or changes meaning.
  New endpoints, events and fields appear without a version change — ignore what you do not know.
- Everything on this page is covered by that promise. Fields *not* documented here may change in any release.
- The event names are `uwccd/bus.py` → `EVENTS`; a new event is added there and here first.

## Authentication

Every `/api/` request needs the access token — the service writes it on start to:

| OS | Token file |
|---|---|
| Linux | `/run/uwcc/token` (readable by group `uwcc`) |
| Windows | `%ProgramData%\UWCC\run\token` |

Send it as the header **`X-UWCC-Token: <token>`** (for `/api/events` the query `?token=` also works).
The server answers only on 127.0.0.1 and checks the `Host:` header; since 1.8.2.0 it also refuses requests whose
`Origin:` is another web site, so a page open in a browser cannot drive the service. `GET /api/version` answers
without a token: `{"api": {...}, "external": bool}`.

This token is meant for the program's own clients (the window, the tray, `uwccctl`). For your scripts and for other
computers use the **external token** — see [External access](#external-access-settings--api) below.

## Endpoints (the stable set)

| Method, path | Returns / does |
|---|---|
| `GET /api/state` | everything at once: `api`, `platform`, `power`, `settings`, `battery`, `keyboard`, `liquid`, `afterburner`, `update`, `modules`, `capabilities`, … |
| `GET /api/monitor` | one sensor sample: temperatures, fans, load, power |
| `GET /api/history?range=1h` | recorded sensor history (`1m 5m 15m 1h 24h`) |
| `GET /api/events` | the event stream (SSE, see below); `&monitor=1` adds a `monitor` event per sample |
| `GET /api/langs` | interface languages: `{languages: [{code, name, builtin}]}` |
| `GET /api/lang/<code>` | one language file (docs/TRANSLATING.md) |
| `POST /api/mode` | `{mode: 0..3}` — switch the laptop mode |
| `POST /api/fanboost` | `{on: bool}` |
| `POST /api/setting` | `{key, value}` — any switch (`uwccctl get` lists the keys) |
| `POST /api/module` | `{name, enabled}` — switch a service module; answers `{modules: [...]}` |
| `POST /api/battery` | `{limit_up?, limit_down?, health_mode?}` |
| `POST /api/lc/...` | liquid cooler: `scan`, `connect`, `disconnect`, `config` |
| `POST /api/flydigi/...` | Flydigi BS cooler (1.8.2.7): `config` `{mode: curve/rpm/gear/stop/device, rpm, gear, level, curve, temp_source, hysteresis, min_change, ramp_up, ramp_down, slot (0..4, 1.9.0.0), slot_name, save (false = apply without saving, 1.9.2.0), instant_apply}`, `device` `{rgb, gear_light, power_on_start, smart_start_stop}`, `search` (BS1 by Bluetooth LE), `forget`, `refresh`; state in `state.flydigi` |
| `POST /api/afterburner` | `{action: "apply", slot}` and the other actions of the card |

The window uses more endpoints than this table; they work but are not part of the promise yet.

### Capabilities

`state.capabilities` is the **capability registry**: one explicit answer to "what does this laptop have", the same
list the window (Information → *Functions on this laptop*), the tray and `uwccctl caps` read:

```json
"capabilities": {"modes": {"available": true, "source": "ec"},
                 "power_limits": {"available": true, "source": "driver", "detail": "from the firmware table SMRW"},
                 "liquid_cooler": {"available": false, "source": "none", "detail": "python3-bleak is not installed"},
                 ...}
```

`source`: `ec` — the EC capability bits of this laptop; `profile` — the platform profile; `driver` — depends on
the access path (OEM driver / kernel module vs WMI); `os` — the OS or another program provides it; `user` — turned on
by the user over the profile (unlocked); `none` — absent.

Since 1.8.2.0 an unavailable capability says **why** (`reason`) and, when it can be turned on, **how** (`unlock`):

```json
"fan_tables": {"available": false, "source": "profile", "reason": "wmi_feature_off",
               "unlock": {"type": "wmi_feature", "key": "fan_tables", "risk": true, "restart": true}}
```

`reason`: `no_hardware`, `no_fan_control`, `module_off`, `wmi_feature_off`, `writes_off`, `wmi_consent`,
`oem_missing`, `no_driver`, `not_installed`, `locked`, `no_custom`, `no_events`, `modes_only`, `limit_only`. `unlock.type`: `module` (a service module), `wmi_feature` (a
function the platform profile keeps off on the WMI path), `consent` (Clevo / Leishen commands), `page` (open EC
Manager). The window greys out the controls of an unavailable function and shows the unlock button; `risk: true`
means it shows a warning first. `POST /api/unlock {type, key, enabled}` does it (the window's token only); a
capability the user unlocked carries `lock` with the reverse action. Risky unlocks are logged and listed in
diagnostic reports.

### Modules

`state.modules` lists the switchable parts of the service (`uwccd/modules.py`): `name`, `title`, `available`,
`enabled`, `running`, `live` (`false`: the switch takes effect at the next service start). Switch with
`POST /api/module` or `uwccctl modules NAME on|off`; the choice is kept in the settings.

## Events (`GET /api/events`)

Server-sent events: each line is `data: {"type": "<kind>", "data": {...}, "t": <unix time>}`.
Inside the service the same bus carries them (`uwccd/bus.py`); modules subscribe instead of calling each other.

| Kind | Meaning |
|---|---|
| `status` | something changed — re-read `/api/state` |
| `mode` | mode applied `{mode, slot?, osd}` |
| `fanboost` | Fan Boost switched `{on}` |
| `setting` | a setting changed `{key, value}` |
| `monitor` | sensor sample (only with `?monitor=1`) |
| `ac` | power source changed `{online}` |
| `overheat`, `overheat_boost` | temperature held over the limit / Fan Boost forced |
| `lc` | liquid cooler `{event: connected / disconnected / flow_fault / hwoc, ...}` |
| `flydigi` | Flydigi BS cooler `{event: connected / disconnected / state}` (1.8.2.7) |
| `keyboard`, `kb_level` | keyboard backlight state / level |
| `load_rule` | an automation rule fired `{rule, mode, slot}` |
| `update` | an update is available `{version, url, optional}` |
| `busy` | long operation progress `{ops}` |
| `modules` | a module was switched `{name, enabled, running}` |
| `afterburner`, `clevo`, `leishen`, `selfcheck`, `detect`, `admin`, `osd`, `toast`, … | the rest of `bus.EVENTS` |

Unknown kinds must be ignored — new ones appear without an API version change.

## External access (Settings → API)

Off by default. *Settings → API* turns on a **separate token** for scripts, Home Assistant, a monitoring server and
the like, and optionally a listener in the local network. Changing these settings needs administrator rights.

| Setting | Meaning |
|---|---|
| Allow the external API | off: the external token is refused everywhere |
| Access: **read only** | `GET /api/version`, `/api/state`, `/api/monitor`, `/api/history`, `/api/events`, `/api/langs`, `/api/lang/<code>` |
| Access: **full** | read + `POST /api/mode`, `/api/profile`, `/api/fanboost`, `/api/setting`, `/api/module`, `/api/battery`, `/api/lightbar`, `/api/keyboard/power`, `/level`, `/colour`, `/effect`, `/api/lc/...`, `/api/flydigi/...`, `/api/afterburner` |
| Token | `uwx_…`, shown **once** when it is made; the service keeps only its SHA-256. *Make a new token* revokes the old one |
| Access from the local network | a second listener on `0.0.0.0:<port>` (default **47322**) |
| Allowed addresses | IPv4 addresses or networks (`192.168.1.0/24`, `192.168.1.20`); others get `403` |
| HTTPS | on by default: a self-signed certificate made by the service; check its SHA-256 fingerprint shown on the page |

Send the token as **`Authorization: Bearer <token>`** (or `X-UWCC-Token`). Never in the URL on the network listener.

Even the **full** token cannot reach: administrator paths (EC access, WMI settings, platform profiles, self-check with
writes), unlocks and consents (`/api/unlock`, `clevo_writes`, `leishen_writes`, `eula_accepted`, untested keyboard
effects), risky switches (`super_performance`, `tcc_extended`, `mem_oc`, `lc_hwoc`, `fan_manager`, `monitoring`),
updates, import / export, reports, raw EC access and the API settings themselves. Such requests get `403`.

The network listener answers **only `/api/`** (no window), accepts only the external token, and after **10 wrong
tokens in 10 minutes blocks the address for 5 minutes** (`429`). On Windows the service adds the inbound firewall
rule *open-uniwill-cc API* for the port and the allowed addresses and removes it when the listener stops; on Linux open
the port yourself if a firewall is on (`sudo ufw allow from 192.168.1.0/24 to any port 47322 proto tcp`).
The page lists the last external requests (time, address, request, answer) and the blocked addresses.

> [!WARNING]
> Anyone in the allowed networks who has the token can use it. Turn the network access on only in a network you
> trust. Without HTTPS the token crosses the network in plain text.

```bash
curl -s -H "Authorization: Bearer $UWX" http://127.0.0.1:47321/api/monitor            # this computer
curl -sk -H "Authorization: Bearer $UWX" https://192.168.1.5:47322/api/state           # another computer (-k: self-signed)
curl -sk -H "Authorization: Bearer $UWX" -d '{"mode": 0}' https://192.168.1.5:47322/api/mode   # full access
```

To check the certificate instead of `-k`, compare the fingerprint
(`openssl s_client -connect 192.168.1.5:47322 </dev/null | openssl x509 -noout -fingerprint -sha256`) or trust the
service's `cert.pem` (`<data>/api-tls/cert.pem`; its names are `localhost`, the computer name and its addresses).

## Writing an integration

1. Read the token file, call `GET /api/state` once, then either poll `GET /api/monitor` or hold `GET /api/events` open.
2. Honour `capabilities` — do not assume every laptop has a GPU fan or a liquid cooler.
3. Examples: [`examples/zabbix_exporter.py`](../examples/zabbix_exporter.py) (Zabbix / any agent that runs a
   command), `uwccctl --json status` for shell scripts.

Python example:

```python
import json, urllib.request
TOKEN = open("/run/uwcc/token").read().strip()        # Windows: %ProgramData%\UWCC\run\token
req = urllib.request.Request("http://127.0.0.1:47321/api/monitor", headers={"X-UWCC-Token": TOKEN})
m = json.load(urllib.request.urlopen(req, timeout=5))
print(m["cpu"]["temp"], m["fans"]["cpu_rpm"])
```
