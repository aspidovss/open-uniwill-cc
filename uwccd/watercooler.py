"""Liquid cooler over Bluetooth LE — XMG Oasis Mk1 (LCT21001) / Mk2 (LCT22002) and their OEM twins
(Eluktronics Liquid Pad Pro, PC Specialist Liquid Series, TUXEDO Aquaris).

Linux counterpart of GCUService.MyFan.BTCooling.LiquidCooling. The command set was taken from the
original service and cross-checked against two community projects (independent implementation,
no code copied): tomups/watercooler-manager (Windows tray app) and anvme/watercooler-xmg-neo-linux
(headless Linux daemon, source of the temperature-tier idea).

Transport: Nordic UART Service. Every command is an 8-byte frame
    FE <cmd> <enable> <p1> <p2> <p3> <p4> EF
written to 6e400002; replies (firmware string, flow meter) arrive as notifications on 6e400003.
"""
import asyncio
import collections
import copy
import logging
import re
import sys
import threading
import time

from . import cwc
from . import lc_curves as LCV
from . import regs as R
from . import store

log = logging.getLogger("uwccd.lc")

UART_TX = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
UART_RX = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"

SYSTEM, FAN, PUMP, RGB, METER_PUSH, METER_QUERY, RGB_FX, LINE_OFF = 0x19, 0x1B, 0x1C, 0x1E, 0x31, 0x32, 0x33, 0x38
PUMP_CODE = {11: 0, 12: 1, 7: 2, 8: 3}          # LiquidCooling.PumpControl voltage -> selector
VOLTAGES = (7, 8, 11, 12)
PUMP_DUTY = 60                                   # the OEM service always runs the pump at 60 %
RGB_MODES = {"static": 0, "breathe": 1, "rainbow": 2, "breathe_rainbow": 3,
             "spiral": 4, "rotating_rainbow": 5, "color_wave": 6}
MK2_ONLY = ("spiral", "rotating_rainbow", "color_wave")
MODELS = {"CWC1.0": "ESP32", "LCT21001": "Mk1", "LCT22002": "Mk2"}
FW_RE = re.compile(r"(?:CoolingSystem FW V|MCU F/W Version: )(\d+(?:\.\d+)+)")

NO_TEMPS_PRESET = "medium"          # "auto" while the monitoring is off (EC Manager)
MODES = ("auto", "laptop", "ec", "low", "medium", "high", "manual", "off")
PRESETS = {"low": (25, 7), "medium": (50, 8), "high": (90, 11)}
# 7 V is the quietest but on some units the flow does not hold and the cooler switches itself off;
# the OEM service never runs below 8 V, so the tiers start there.
DEFAULT_TIERS = [{"below": 55, "fan": 25, "pump": 8}, {"below": 70, "fan": 50, "pump": 8},
                 {"below": 85, "fan": 75, "pump": 11}, {"below": 999, "fan": 90, "pump": 11}]
# "laptop" mode: the cooler follows the laptop's operating mode (Control Center X V5 behaviour)
LAPTOP_MODE_FAN = {0: 40, 1: 60, 2: 90, 3: 90}
LAPTOP_MODE_PUMP = 11
GUARD_FAN, GUARD_PUMP = 60, 11   # flow guard: no coolant flow -> pump 11 V, fan >= 60 %
HYSTERESIS = 3          # °C: step down a tier only when this much below its threshold
# Calm control (auto / ec modes): the temperature is averaged, a change must hold for a while, speeds ramp.
SMOOTH_WINDOW = 10.0    # s of temperature samples averaged
EMERGENCY_T = 95        # °C (average): step up at once
EMERGENCY_OVER = 8      # °C above the current tier's threshold: step up at once
FAN_STEP = 10           # % per control step (3 s) when ramping
FAN_DEADBAND = 3        # % — a curve change smaller than this is not sent (no hunting around a point)
EMERGENCY_JUMP = 25     # % — the curve asks this much more at once: no waiting
TEMP_SOURCES = ("max", "cpu", "gpu")
PUMP_IDLE = {"enabled": False, "off_below": 50, "off_after": 60, "on_above": 55, "on_after": 10, "min_run": 120}
METER_INTERVAL = 15.0
METER_TIMEOUT = 5.0
FLOW_GRACE = 5.0        # pump needs a few seconds before the flow sensor reports
BOOST_FAN, BOOST_PUMP = 60, 8   # OEM values for the Fn boost keys (0xCD / 0xCE)

DEFAULTS = {
    "enabled": False,            # keep connected / reconnect automatically
    "address": None, "name": None,
    "mode": "auto", "fan": 50, "pump": 8,
    "tiers": DEFAULT_TIERS,
    "rgb": {"on": True, "mode": "static", "color": [0, 128, 0]},   # LCSavingSettings default
    "notify_flow": True,
    "flow_guard": True,
    "boost_fan": False, "boost_pump": False,
    "temp_source": "max",          # max | cpu | gpu (GPU falls back to the CPU while the GPU sleeps)
    "delay_up": 10, "delay_down": 30, "smooth": True,
    "pump_idle": PUMP_IDLE,
    "cwc_timing": LCV.CWC_TIMING,
    "cwc_display_flow_ok": False,
    "curves": None,                # 1.6.8: fan curve + pump steps, common and per laptop mode (lc_curves.py)
    "profile": None,               # cooler profile the curves came from
    "profiles": [],                # own cooler profiles
    "pump_custom": False,          # own pump voltage limits (after the risk warning)
    "pump_running": [7, 8, 11],    # running voltages allowed with own limits (of 7 / 8 / 11 / 12)
}


# Errors of the Bluetooth stack after which the cooler should be switched off and on and connected again (1.7.6.0)
POWER_CYCLE_ERRORS = ("callbacks are not working", "pythoncom", "could not get gatt", "unreachable", "was not found",
                      "not found", "timeout", "timed out", "disconnected", "device is not ready", "operation aborted")
# The Bluetooth adapter itself is missing or broken: power-cycling the cooler will not help (1.8.2.0)
ADAPTER_ERRORS = ("no bluetooth adapter", "bluetooth is not available", "no_bluetooth", "bluetooth device is turned off",
                  "bluetooth adapter", "org.bluez was not provided", "bluez")


def error_hint(err):
    """-> "bluetooth_off" when the Bluetooth adapter is missing / off (check the adapter, not the cooler);
    "power_cycle" when the error usually goes away after the cooler is switched off and on; else None."""
    e = str(err or "").lower()
    if e and any(x in e for x in ADAPTER_ERRORS):
        return "bluetooth_off"
    return "power_cycle" if e and any(x in e for x in POWER_CYCLE_ERRORS) else None


def model_of(name):
    for k in MODELS:
        if k.lower() in (name or "").lower():
            return k
    return None


def frame(cmd, en=0, p1=0, p2=0, p3=0, p4=0):
    return bytes([0xFE, cmd, en & 0xFF, p1 & 0xFF, p2 & 0xFF, p3 & 0xFF, p4 & 0xFF, 0xEF])


# ------------------------------------------------------------------------------------------- links
class BleakLink:
    """BlueZ through bleak (python3-bleak)."""

    def __init__(self):
        import bleak  # noqa: F401  (ImportError -> feature unavailable)
        self.cached = None
        self.bleak = bleak
        self.client = None

    async def scan(self, publish, devices, timeout=10):
        found = {}
        advertised = set()

        def observe(dev, adv):
            address = dev.address.upper()
            local = adv.local_name
            if model_of(local):
                advertised.add(address)
                name = local
            elif address in advertised:
                name = found[address]["name"]
            elif model_of(dev.name):
                name = dev.name
            elif address in found:
                name = found[address]["name"]
            else:
                return
            devices[address] = (time.monotonic(), dev, name)
            item = dict(address=address, name=name, model=model_of(name), rssi=adv.rssi)
            if found.get(address) != item:
                found[address] = item
                publish(sorted(found.values(), key=lambda d: -(d["rssi"] or -999)))

        for _ in range(2):
            async with self.bleak.BleakScanner(detection_callback=observe, scanning_mode="active"):
                await asyncio.sleep(timeout)
            if found:
                break
        return sorted(found.values(), key=lambda d: -(d["rssi"] or -999))

    async def connect(self, address, on_notify, on_lost):
        cached = self.cached
        for attempt in range(2):
            if cached and time.monotonic() - cached[0] < 45:
                _, dev, name = cached
                cached = None
            else:
                names = []
                def match(device, adv):
                    if device.address.upper() != address.upper():
                        return False
                    name = adv.local_name if model_of(adv.local_name) else device.name
                    if not model_of(name):
                        return False
                    names.append(name)
                    return True
                dev = await self.bleak.BleakScanner.find_device_by_filter(match, timeout=8, scanning_mode="active")
                if not dev:
                    raise LookupError("No matching cooler advertisement")
                name = names[-1]
            client = self.bleak.BleakClient(dev, disconnected_callback=lambda c: on_lost() if c is self.client else None, timeout=12)
            try:
                await asyncio.wait_for(client.connect(), 14)
                if not client.services.get_characteristic(UART_TX) or not client.services.get_characteristic(UART_RX):
                    raise LookupError("Cooler UART service missing")
                await client.start_notify(UART_RX, lambda _s, data: on_notify(bytes(data)))
                self.client = client
                return name
            except BaseException as exc:
                await client.disconnect()
                if not isinstance(exc, Exception) or attempt:
                    if isinstance(exc, asyncio.TimeoutError):
                        raise ConnectionError("Cooler GATT connection timeout") from exc
                    raise

    @property
    def connected(self):
        return bool(self.client and self.client.is_connected)

    async def write(self, data):
        await asyncio.wait_for(self.client.write_gatt_char(UART_TX, bytes(data), response=True if data[0] in (0xB0, 0xB1, 0xB2) else None), 5)

    async def disconnect(self):
        c, self.client = self.client, None
        if c and c.is_connected:
            await c.disconnect()


class MockLink:
    """Simulated LCT22002 for --mock and the tests."""

    DEVICES = [{"address": "C0:FF:EE:22:00:02", "name": "CoolingSystem LCT22002", "rssi": -48, "model": "LCT22002"}]
    last = None
    flow_ok = True

    def __init__(self):
        self.sent = []
        self.on_notify = self.on_lost = None
        self._conn = False
        self.pump_on = False
        MockLink.last = self

    async def scan(self, timeout=8.0):
        await asyncio.sleep(0.2)
        return copy.deepcopy(self.DEVICES)

    async def connect(self, address, on_notify, on_lost):
        d = next((d for d in self.DEVICES if d["address"].lower() == address.lower()), None)
        if not d:
            raise LookupError("cooler not found — is it powered on and within range?")
        self.on_notify, self.on_lost, self._conn = on_notify, on_lost, True
        return d["name"]

    @property
    def connected(self):
        return self._conn

    async def write(self, data):
        if not self._conn:
            raise ConnectionError("not connected")
        data = bytes(data)
        self.sent.append(data)
        loop = asyncio.get_running_loop()
        if data == b"sw":
            loop.call_later(0.02, self.on_notify, b"MCU F/W Version: 2.0.0.4")
        elif len(data) == 8 and data[1] == PUMP:
            self.pump_on = data[2] == 1 and data[3] > 0
        elif len(data) == 8 and data[1] == SYSTEM and data[3] == 1:
            self.pump_on = False
        elif len(data) == 8 and data[1] == METER_QUERY:
            ok = 2 if (self.pump_on and MockLink.flow_ok) else 0
            loop.call_later(0.02, self.on_notify, bytes([0xFE, METER_QUERY, 0x00, ok, 0xEF]))

    async def disconnect(self):
        self._conn = False


# ------------------------------------------------------------------------------------------ manager
class LiquidCooler:
    def __init__(self, ec, temp_fn, emit, mock=False, mode_fn=None):
        self.ec = ec
        self.temp_fn = temp_fn
        self.no_temps = lambda: False      # monitoring switched off completely (EC Manager): no temperatures
        self.mode_fn = mode_fn or (lambda: None)
        self.guard = False
        self._guard_mode = None
        self._lost_once = False
        self.emit = emit
        self.mock = mock
        self.path = store.path("liquid.json")
        self.cfg = copy.deepcopy(DEFAULTS)
        saved = store.load_json(self.path, {}) or {}
        self.cfg.update(saved)
        self.cfg["cwc_timing"] = {**LCV.CWC_TIMING, **self.cfg["cwc_timing"]}
        self.cfg["pump_idle"] = {**PUMP_IDLE, **(self.cfg.get("pump_idle") or {})}
        migrated = LCV.migrate(self.cfg, DEFAULT_TIERS, stored=bool(saved))   # 1.6.7 and older: tiers -> curves
        if migrated:
            log.info("liquid cooler: temperature tiers converted to curves")
        given = LCV.give_behaviour(self.cfg)                              # 1.6.8–1.6.10 profiles: curves only
        if given:
            log.info("liquid cooler: %d own profile(s) got the current Behaviour", given)
        if migrated or given:
            try:
                store.save_json(self.path, self.cfg)
            except OSError:
                pass
        self.lock = threading.Lock()
        self.factory = MockLink if mock else BleakLink
        self.reason = None
        try:
            self.factory()
        except ImportError:
            self.reason = "bleak"           # python3-bleak missing
        self.available = self.reason is None
        self.ec_support = bool(ec.read(R.LC_SUPPORT) & 0x80)
        self.ec_table = bool(ec.read(R.LC_TABLE_SUPPORT) & 0x20)
        self.loop = None
        self.thread = None
        self.link = None
        self._reset_runtime()
        self.status_ = "idle"
        self.error = None
        self.scan_result = []
        self._devices = {}
        self._scan_task = self._opening = None
        self._generation = 0
        self.suspended = False
        self._stop = False
        self._next_try = 0.0
        self._backoff = 10.0
        self._ready = threading.Event()

    @property
    def connected(self):
        session = self.cwc
        return self.link is not None and (session is None or session.ready and session.state["connected"])

    def _reset_runtime(self):
        self.cwc = None
        self.name = self.model = self.fw = self.fw_raw = None
        self.cur = (None, None)        # fan %, pump V actually sent
        self.pump_running = False
        self.meter = None
        self.flow = "idle"
        self.flow_deadline = 0.0
        self.priming = None
        self.tier = None
        self.curve_key = None          # which curve set drives the cooler now (common / office / ...)
        self.curve_raw = None          # what the curve asks for at the averaged temperature
        self.temp = None
        self.ec_target = None
        self.guard = False
        self.temp_avg = None
        self._temps = collections.deque()
        self._pending = None           # (direction, since) of a tier / EC target change waiting for its delay
        self._settled = None           # EC targets accepted so far
        self._emergency = False
        self._idle = False             # pump stopped because it is cool
        self._idle_mark = None         # since when the idle condition (cool / hot again) holds
        self._pump_on_since = 0.0

    # -- thread / loop plumbing -------------------------------------------------------------------
    def start(self):
        if not self.available or self.thread_running():
            return
        self._stop = False                       # restartable: the "liquid" module can switch it off and on (1.8.0.0)
        self.thread = threading.Thread(target=self._thread_main, daemon=True, name="liquid")
        self.thread.start()
        self._ready.wait(5)

    def _thread_main(self):
        if sys.platform == "win32" and not self.mock:
            try:                                  # bleak (WinRT) needs MTA: see winplat.com_mta
                from .win.winplat import com_mta
                com_mta()
            except Exception as e:  # noqa: BLE001
                log.info("cooler: COM init: %s", e)
        try:
            asyncio.run(self._main())
        finally:
            self.loop = None
            self.thread = None

    def stop(self):
        if not self.loop:
            return
        try:
            self.call(self._disconnect(), timeout=8)
        except Exception:  # noqa: BLE001
            pass
        self._stop = True
        self._wake_up()

    def thread_running(self):
        """The cooler thread is alive (the "liquid" module: on/off without a service restart, 1.8.0.0)."""
        t = self.thread
        return bool(t and t.is_alive())

    def call(self, coro, timeout=30):
        if not self.loop:
            coro.close()
            raise NotImplementedError("liquid cooling is unavailable: python3-bleak is not installed")
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(timeout)

    def _wake_up(self):
        if self.loop:
            self.loop.call_soon_threadsafe(self._wake.set)

    def _changed(self, event="state", **extra):
        try:
            self.emit("lc", {"event": event, **extra})
        except Exception:  # noqa: BLE001
            pass

    def _save(self):
        store.save_json(self.path, self.cfg)

    async def _main(self):
        self.loop = asyncio.get_running_loop()
        self._wake = asyncio.Event()
        self._connect_lock = asyncio.Lock()
        self._wlock = asyncio.Lock()
        self._fw_evt = asyncio.Event()
        self._meter_evt = asyncio.Event()
        self._monitor_task = None
        self._prime_task = None
        self._ready.set()
        while not self._stop:
            active_link = self.link
            try:
                if self.link is None:
                    if (not self._scan_task and not self._connect_lock.locked() and self.cfg["enabled"] and self.cfg["address"] and not self.suspended
                            and time.monotonic() >= self._next_try):
                        try:
                            generation = self._generation
                            await self._connect(self.cfg["address"])
                        except Exception as e:  # noqa: BLE001
                            if generation != self._generation:
                                continue
                            self.error = str(e) or type(e).__name__
                            self.status_ = "idle"
                            self._next_try = time.monotonic() + self._backoff
                            log.info("cooler connect failed (%s), next try in %.0f s", self.error, self._backoff)
                            self._backoff = min(self._backoff * 2, 120.0)
                            self._changed()
                elif self.cwc:
                    if self.cwc.ready:
                        session = self.cwc
                        session.check_heat(self._now(), self._read_temp("max"))
                        if session.hot and session.fill_stop:
                            session.fill_stop.set()
                        if self.priming is None:
                            await self._cwc_tick(session)
                elif self.priming is None:
                    await self._apply_speed()
            except Exception as e:  # noqa: BLE001
                if self.link is not active_link or self.link is None:
                    continue
                log.warning("cooler: %s", e)
                await self._lost_link(str(e))
            try:
                await asyncio.wait_for(self._wake.wait(), 3)
            except asyncio.TimeoutError:
                pass
            self._wake.clear()

    # -- connection ---------------------------------------------------------------------------------
    async def _cwc_tick(self, session):
        async with session.lock:
            try:
                await session.sync()
            except asyncio.TimeoutError:
                await session.sync()
        if not session.state["connected"]:
            raise ConnectionError("CWC offline")
        state = session.state
        if not session.ready:
            return
        cfg = self.cfg["cwc_timing"]
        now = self._now()
        left, vent = session.timers(now, cfg)
        if session.pump_since is not None and state["pump"]:
            self._pump_on_since = session.pump_since
        self.cur = (self.cur[0], 7 if state["pump"] else 0)

        async def force(name, value, on=True):
            await session.control(dict(channel=name, value=value, on=on), automatic=True, override=True)

        if session.hot:
            session.pending_switches.clear()
            if session.before_heat is None:
                session.before_heat = copy.deepcopy(state)
            if vent is False:
                session.before_heat["case"]["on"] = False
                session.before_heat.pop("caseRequest", None)
            await force("pump", True)
            await force("pump_pwm", 100)
            session.timers(self._now(), cfg)
            for name in session.channels:
                if state[name]["available"]:
                    await force(name, state[name]["maximum"])
            session.radiator_hold(self._now(), cfg)
            self._sample_temp()
            return

        old = session.before_heat
        if old:
            if old.get("pumpDrive"):
                await force("pump_pwm", old["pumpDrive"]["target"])
            if not state["pumpAuto"]:
                await force("pump", old["pump"])
            for name in session.channels:
                if state[name]["available"] and not state[name]["auto"] and not (name == "case" and vent is not None):
                    if name == "case" and session.enclosure_mode == 2:
                        prior = old.get("caseRequest") or {"on": False, "target": 0}
                    else:
                        prior = old[name]
                    await force(name, max(state[name]["minimum"], prior["target"]), prior["on"])
            session.before_heat = None
            self._settled = self._pending = None
            self._temps.clear()
        drive = state["pumpDrive"]
        full = session.pump_pwm_available and drive["mode"] == "relay_mosfet" and cfg.get("pump_full")
        if full:
            if session.before_full is None:
                session.before_full = drive["target"]
            await force("pump_pwm", drive["maximum"])
        elif session.before_full is not None:
            if session.pump_pwm_available:
                await force("pump_pwm", session.before_full)
            session.before_full = None
        if vent is not None and state["case"]["available"]:
            await force("case", max(cfg["pwm"], state["case"]["minimum"]), vent)
        if not state["pumpAuto"]:
            session.pending_switches.pop("pump", None)
        if not state["radiator"]["auto"]:
            session.pending_switches.pop("fan", None)
        if not (state["pumpAuto"] or state["radiator"]["auto"]):
            self._sample_temp()
            return
        self._cwc_duty = None
        self._cwc_fan_demand = None
        fan, pump = self.target(state.get("controlMode", "auto"))
        self.cur = (fan, self.cur[1])
        if state["pumpAuto"]:
            pump_on = session.delayed_switch("pump", state["pump"], bool(pump), now, cfg)
            if left:
                pump_on = state["pump"]
            if self._cwc_duty is not None and not full and pump_on:
                duty = max(drive["minimum"], self._cwc_duty)
                await session.control(dict(channel="pump_pwm", value=duty), automatic=True)
            if pump_on != state["pump"]:
                await session.control(dict(channel="pump", value=pump_on), True)
                session.timers(self._now(), cfg)
        if state["radiator"]["auto"]:
            radiator = state["radiator"]
            minimum = radiator["minimum"]
            demand = self._cwc_fan_demand if self._cwc_fan_demand is not None else fan
            fan_on = session.delayed_switch("fan", radiator["on"], demand >= minimum, now, cfg)
            if session.radiator_hold(self._now(), cfg):
                fan_on = radiator["on"]
            duty = radiator["maximum"] if cfg.get("fan_full") else max(fan, minimum)
            await session.control(dict(channel="radiator", value=duty, on=fan_on), True)
            session.radiator_hold(self._now(), cfg)

    def cwc_snapshot(self):
        session = self.cwc
        if not session or not session.ready:
            return None
        return session, copy.deepcopy(session.state)

    def cwc_mode(self, mode, restore=None):
        session = self.cwc
        if not session or not session.ready or (restore and restore[0] is not session):
            return

        async def apply():
            state = session.state
            if restore:
                old = restore[1]
                if state["pumpAuto"] and not old["pumpAuto"]:
                    await session.control(dict(channel="pump", value=old["pump"]))
                previous = old["radiator"]
                if state["radiator"]["auto"] and not previous["auto"]:
                    fan = state["radiator"]
                    span = fan["maximum"] - fan["minimum"]
                    position = round(100 * (previous["target"] - fan["minimum"]) / span) if span else 0
                    await session.control(dict(channel="radiator", on=previous["on"], value=max(0, min(100, position))))
                if state.get("controlMode") == "manual":
                    state["pumpAuto"] = old["pumpAuto"]
                    for name in session.channels:
                        state[name]["auto"] = old[name]["auto"]
                state["controlMode"] = old.get("controlMode", "auto")
            else:
                session.select_mode(mode)
            self._idle, self._idle_mark = False, None
            self._settled = self._pending = self.curve_key = None
            self._temps.clear()

        self.call(apply())
        self._wake_up()

    def provision_wifi(self, body):
        session = self.cwc
        if session is None or not self.connected:
            raise ValueError("CWC offline")
        if body.get("address") != self.cfg["address"]:
            raise ValueError("CWC selection changed")
        return self.call(session.provision(body), timeout=75)

    def cwc_control(self, body):
        session = self.cwc
        if session is None or not self.connected:
            raise ValueError("CWC offline")
        if session.transfer is not None:
            raise ValueError("Wi-Fi setup in progress")
        self.call(session.control(body))
        self._wake_up()

    async def _connect(self, address, key=None, remember=True):
        generation = self._generation
        async with self._connect_lock:
            if generation != self._generation:
                raise ConnectionError("Connection cancelled")
            if self.link is not None:
                await self._disconnect()
            if generation != self._generation:
                raise ConnectionError("Connection cancelled")
            self._opening = asyncio.create_task(self._open_link(address, key, remember))
            try:
                await self._opening
            except asyncio.CancelledError:
                raise ConnectionError("Connection cancelled") from None
            except cwc.LoginError:
                self.cfg["enabled"] = False
                self._save()
                if not key:
                    await asyncio.to_thread(cwc.credential, address, "")
                self.error = "Check BLE key or Access key"
                if not any(d["address"] == address for d in self.scan_result):
                    self.scan_result.append(dict(address=address, name="CWC1.0", model="CWC1.0", rssi=None))
                raise
            finally:
                self._opening = None

    async def _open_link(self, address, key, remember):
        self.status_ = "connecting"
        self.error = None
        self._changed()
        link = self.factory()
        if isinstance(link, BleakLink):
            link.cached = self._devices.pop(address.upper(), None)
        name = await link.connect(address, lambda data: self._notify_threadsafe(data, link),
                                  lambda: self._lost_threadsafe(link))
        self._reset_runtime()
        self.link = link
        self.name, self.model = name, model_of(name)
        if self.model == "CWC1.0":
            self.cwc = cwc.Session(link.write)
        try:
            self._fw_evt.clear()
            try:
                await self._write(b"sw")
                await asyncio.wait_for(self._fw_evt.wait(), 3)
            except asyncio.TimeoutError:
                if self.cwc:
                    raise ConnectionError("CWC firmware timeout") from None
            if self.cwc:
                secret = key or await asyncio.to_thread(cwc.credential, address)
                await self.cwc.login(secret)
                # Resume only the known board after its initial state has been read.
                if (model_of(self.cfg.get("name")) == "CWC1.0"
                        and (self.cfg.get("address") or "").upper() == address.upper()):
                    self.cwc.select_mode(self.cfg["mode"])
                if not remember:
                    self.cwc.state["saved"] = False
                elif key:
                    self.cwc.state["saved"] = bool(await asyncio.to_thread(cwc.credential, address, key))
                else:
                    self.cwc.state["saved"] = True
                self.cwc.state["saveFailed"] = remember and not self.cwc.state["saved"]
            if self.link is not link or not link.connected:
                raise ConnectionError("cooler disconnected")
            self.status_ = "connected"
            self._set_ec_flag(True)
            log.info("cooler connected: %s [%s] fw %s", name, address[-5:], self.fw or "?")
            if not self.cwc:
                await self._apply_rgb()
                await self._apply_speed(force=True)
        except BaseException:
            self.link = None
            self._set_ec_flag(False)
            self._reset_runtime()
            try:
                await link.disconnect()
            except Exception:  # noqa: BLE001
                pass
            raise
        self._backoff = 10.0
        if self.cfg["name"] != name:
            self.cfg["name"] = name
            self._save()
        if not self.cwc:
            self._monitor_task = asyncio.create_task(self._monitor())
        again, self._lost_once = self._lost_once, False
        self._changed("connected", name=name, again=again)

    def _set_ec_flag(self, on):
        """LiquidCooling.SetECSupport: bit1 of 0x7C7 — only on laptops that declare cooler support."""
        if self.ec_support:
            try:
                self.ec.set_bit(R.LC_CONNECTED, 1, on)
            except Exception as e:  # noqa: BLE001
                log.warning("EC 0x7C7: %s", e)

    def _lost_threadsafe(self, link):
        if self.loop and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(lambda: asyncio.ensure_future(self._lost_link("link lost", link)))

    async def _lost_link(self, why, source=None):
        if self.link is None or (source is not None and source is not self.link):
            return
        link, self.link = self.link, None
        self._cancel_tasks()
        try:
            await link.disconnect()
        except Exception:  # noqa: BLE001
            pass
        if self.link is not None:
            return
        self._set_ec_flag(False)
        self._reset_runtime()
        self.status_ = "idle"
        self.error = why
        self._lost_once = True
        self._next_try = time.monotonic() + 5
        log.warning("cooler disconnected: %s", why)
        self._changed("disconnected", unexpected=True)

    def _cancel_tasks(self):
        if self.cwc:
            self.cwc.close()
        for t in (self._monitor_task, self._prime_task):
            if t and not t.done():
                t.cancel()
        self._monitor_task = self._prime_task = None

    async def _disconnect(self):
        """User disconnect / shutdown / suspend. Sleep first unless the firmware is known not to need it
        (plain disconnect already stops all outputs on Mk2 2.0.0.4)."""
        if self.link is None:
            return
        link = self.link
        self._cancel_tasks()
        sleep = not (self.model == "LCT22002" and self.fw == "2.0.0.4")
        try:
            if not self.cwc and sleep and link.connected:
                await self._write(frame(SYSTEM, 0, 1))
                await asyncio.sleep(0.35)
        except Exception:  # noqa: BLE001
            pass
        self.link = None
        try:
            await link.disconnect()
        except Exception:  # noqa: BLE001
            pass
        self._set_ec_flag(False)
        self._reset_runtime()
        self.status_ = "idle"
        self._changed("disconnected")

    # -- I/O ---------------------------------------------------------------------------------------
    async def _write(self, data):
        async with self._wlock:
            if self.link is None or not self.link.connected:
                raise ConnectionError("cooler is not connected")
            await self.link.write(data)

    def _notify_threadsafe(self, data, link):
        if self.loop and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(lambda: self._on_notify(data) if self.link is link else None)

    def _on_notify(self, data):
        if not data:
            return
        if self.cwc and data[0] in (0xFE, 0xA0, 0xB0, 0xB3):
            self.cwc.notify(data)
            return
        if data[0] == 0xFE:
            if len(data) in (5, 8) and data[-1] == 0xEF and data[1] in (METER_PUSH, METER_QUERY):
                self.meter = data[3]
                self._meter_evt.set()
                self._update_flow()
            return
        try:
            txt = data.decode("utf-8").strip("\x00\r\n ")
        except UnicodeDecodeError:
            return
        m = FW_RE.fullmatch(txt)
        if m:
            self.fw, self.fw_raw = m.group(1), txt
            self._fw_evt.set()

    async def _fan(self, duty):
        await self._write(frame(FAN, 1, duty) if duty > 0 else frame(FAN))

    async def _pump(self, volt, duty=PUMP_DUTY):
        if volt and duty:
            await self._write(frame(PUMP, 1, duty, PUMP_CODE[volt]))
        else:
            await self._write(frame(PUMP))
        running = bool(volt and duty)
        if running and not self.pump_running:
            self.meter = None
            self.flow_deadline = time.monotonic() + FLOW_GRACE
            self.loop.call_later(FLOW_GRACE + 0.2, self._update_flow)
        self.pump_running = running
        self._update_flow()

    def _update_flow(self):
        if self.priming is not None:
            new = "priming"
        elif not self.pump_running:
            new = "idle"
        elif self.meter == 2:
            new = "ok"
        elif time.monotonic() < self.flow_deadline:
            new = "starting"
        elif self.meter is None:
            new = "unknown"
        else:
            new = "fault"
        if new != self.flow:
            self.flow = new
            if new == "fault":
                log.warning("cooler reports no coolant flow (meter state %s)", self.meter)
                if self.cfg.get("flow_guard", True) and not self.guard and self.link is not None:
                    self.guard = True
                    self._guard_mode = self.mode_fn()
                    log.warning("flow guard: pump %d V, fan >= %d %%", GUARD_PUMP, GUARD_FAN)
                    self._wake_up()
                if self.cfg["notify_flow"]:
                    self._changed("flow_fault")
                    return
            self._changed()

    async def _monitor(self):
        """Get_Meter_State every 15 s while the pump runs."""
        while self.link is not None:
            if self.pump_running and self.priming is None:
                self._meter_evt.clear()
                try:
                    await self._write(frame(METER_QUERY))
                    await asyncio.wait_for(self._meter_evt.wait(), METER_TIMEOUT)
                except asyncio.TimeoutError:
                    self.meter = None
                self._update_flow()
            await asyncio.sleep(METER_INTERVAL)

    # -- speed policy -------------------------------------------------------------------------------
    # -- calm control ----------------------------------------------------------------------------
    @staticmethod
    def _now():
        return time.monotonic()

    def _read_temp(self, source=None):
        try:
            return self.temp_fn(source or self.cfg.get("temp_source", "max"))
        except TypeError:                         # a plain temperature function (tests)
            return self.temp_fn()

    def _sample_temp(self):
        """Current temperature -> the value decisions use (average over SMOOTH_WINDOW when smoothing)."""
        t, now = self._read_temp(), self._now()
        if t is not None:
            self.temp = t
            self._temps.append((now, t))
        while self._temps and now - self._temps[0][0] > SMOOTH_WINDOW:
            self._temps.popleft()
        if not self._temps:
            self.temp_avg = None
        elif not self.cfg.get("smooth", True):
            self.temp_avg = self._temps[-1][1]
        else:
            self.temp_avg = round(sum(v for _, v in self._temps) / len(self._temps), 1)
        return self.temp_avg

    def _wait(self, direction, urgent=False):
        """True when a change in `direction` (up / down) has been wanted for its delay (or is urgent)."""
        if urgent:
            self._pending = None
            self._emergency = True
            return True
        now = self._now()
        if not self._pending or self._pending[0] != direction:
            self._pending = (direction, now)
        delay = int(self.cfg.get("delay_up" if direction == "up" else "delay_down", 0))
        if now - self._pending[1] >= delay:
            self._pending = None
            return True
        return False

    @staticmethod
    def _vidx(v):
        return VOLTAGES.index(v) if v in VOLTAGES else -1

    def _settle_pair(self, raw, avg):
        cur = self._settled
        if cur is None or raw == cur:
            self._pending = None
            self._settled = raw
            return raw
        up = raw[0] > cur[0] or self._vidx(raw[1]) > self._vidx(cur[1])
        if self._wait("up" if up else "down", up and avg is not None and avg >= EMERGENCY_T):
            self._settled = raw
        return self._settled

    def _pump_idle(self, pump, avg):
        """Stop the pump while it is cool (auto / ec modes, when enabled)."""
        pi = self.cfg.get("pump_idle") or PUMP_IDLE
        if not pi.get("enabled"):
            self._idle, self._idle_mark = False, None
            return pump
        if avg is None or not pump:
            return 0 if self._idle else pump
        now = self._now()
        if self._idle:
            if avg >= EMERGENCY_T:
                self._idle, self._idle_mark = False, None
            elif avg >= pi["on_above"]:
                self._idle_mark = self._idle_mark or now
                if now - self._idle_mark >= pi["on_after"]:
                    self._idle, self._idle_mark = False, None
            else:
                self._idle_mark = None
        elif avg < pi["off_below"]:
            self._idle_mark = self._idle_mark or now
            if now - self._idle_mark >= pi["off_after"] and (self.cwc or now - self._pump_on_since >= pi["min_run"]):
                self._idle, self._idle_mark = True, None
                log.info("cooler pump stopped: %.1f °C is below %d °C", avg, pi["off_below"])
        else:
            self._idle_mark = None
        return 0 if self._idle else pump

    def _ramp(self, fan, pump):
        """Move towards the target gradually: fan by FAN_STEP, pump one voltage step per control step."""
        cf, cp = self.cur
        if cf is not None and fan is not None and abs(fan - cf) > FAN_STEP:
            fan = cf + FAN_STEP if fan > cf else cf - FAN_STEP
        if cp and pump and cp in VOLTAGES and pump in VOLTAGES:
            i, j = VOLTAGES.index(cp), VOLTAGES.index(pump)
            if abs(i - j) > 1:
                pump = VOLTAGES[i + (1 if j > i else -1)]
        return fan, pump

    def running(self):
        """Running pump voltages allowed now: 7 / 8 / 11 V, or the user's own limits."""
        c = self.cfg
        if c.get("pump_custom") and c.get("pump_running"):
            return tuple(sorted(c["pump_running"]))
        return LCV.DEFAULT_RUNNING

    def _curve_for(self, mode, laptop_mode):
        curves = self.cfg.get("curves")
        if mode == "laptop":
            return LCV.for_mode(curves, laptop_mode)
        return "common", LCV.full(curves)["common"]

    def _curve_target(self, cs, avg):
        """(fan, pump) from the curve set at the averaged temperature, with deadband, hysteresis for the pump
        steps and the up / down delays."""
        cur = self._settled
        if avg is None:                           # no temperature yet: keep what runs, or the curve at 60 °C
            if cur is None:
                self._settled = (LCV.fan_at(cs, 60), cs["pump"][LCV.pump_index(cs, 60)][1])
            return self._settled
        raw_f = LCV.fan_at(cs, avg)
        raw_p = cs["pump"][LCV.pump_index(cs, avg)][1]
        if cur is not None and self._vidx(raw_p) < self._vidx(cur[1]):      # a pump step down needs HYSTERESIS
            raw_p = max(raw_p, cs["pump"][LCV.pump_index(cs, avg + HYSTERESIS)][1], key=self._vidx)
        self.curve_raw = (raw_f, raw_p)
        if cur is not None and raw_p == cur[1] and abs(raw_f - cur[0]) < FAN_DEADBAND:
            # Even a one-point change can switch a CWC channel on or off.
            crosses_minimum = self.cwc and self.cwc.crosses_fan_minimum(cur[0], raw_f)
            if not crosses_minimum:
                self._pending = None
                return cur
        if cur is None:
            self._settled = (raw_f, raw_p)
            return self._settled
        up = raw_f > cur[0] or self._vidx(raw_p) > self._vidx(cur[1])
        urgent = up and (avg >= EMERGENCY_T or raw_f - cur[0] >= EMERGENCY_JUMP)
        if self._wait("up" if up else "down", urgent):
            self._settled = (raw_f, raw_p)
        return self._settled

    def _curve_min_run(self, pump):
        """A curve may switch the pump off below its start temperature: not before it ran the minimum run time of
        "pump idle" (default 120 s), so it does not cycle around the threshold."""
        cp = self.cur[1]
        if pump == 0 and cp:
            min_run = int((self.cfg.get("pump_idle") or PUMP_IDLE).get("min_run", PUMP_IDLE["min_run"]))
            if self._now() - self._pump_on_since < min_run:
                return cp
        return pump

    def target(self, mode=None):
        """(fan %, pump V) for the current mode. Pump 0 = off."""
        c = self.cfg
        m = mode or c["mode"]
        self.ec_target = None
        laptop_mode = self.mode_fn()
        self._emergency = False
        calm = False
        if self.guard and laptop_mode != self._guard_mode:    # the laptop's mode changed -> guard ends
            self.guard = False
        if m not in ("auto", "laptop", "ec"):
            self.curve_key = self.curve_raw = None
        if m == "off":
            fan, pump = 0, 0
        elif m in PRESETS:
            fan, pump = PRESETS[m]
        elif m == "manual":
            fan, pump = int(c["fan"]), int(c["pump"])
        elif m in ("auto", "laptop") and self.no_temps():   # no temperatures: a flat curve, otherwise a preset
            key, cs = self._curve_for(m, laptop_mode)
            self.curve_key, self.curve_raw = key, None
            fan, pump = ((cs["fan"][0][1], cs["pump"][0][1]) if LCV.is_flat(cs) else PRESETS[NO_TEMPS_PRESET])
        else:
            fan = pump = None
            calm = True
            avg = self._sample_temp()
            if m == "ec" and self.ec_table:
                f, p = self.ec.read(R.LC_EC_FAN), self.ec.read(R.LC_EC_PUMP)
                if f & 0x80 and p & 0x80 and (p & 0x7F) in (0, *VOLTAGES):
                    self.ec_target = (min(100, f & 0x7F), p & 0x7F)
                    if self.curve_key is not None:
                        self._settled, self.curve_key, self.curve_raw = None, None, None
                    fan, pump = self._settle_pair(self.ec_target, avg)
            if fan is None:                       # "auto", "laptop", or the EC publishes nothing: the curves
                key, cs = self._curve_for(m, laptop_mode)
                if key != self.curve_key:         # another curve set (laptop mode changed): no waiting
                    self._settled, self._pending, self.curve_key = None, None, key
                fan, pump = self._curve_target(cs, avg)
                if self.cwc and avg is not None and any(
                    self.cfg["cwc_timing"].get(k) for k in ("fan_on_delay", "fan_off_delay")
                ):
                    self._cwc_fan_demand = LCV.fan_at(cs, avg)
                    if c["boost_fan"]:
                        self._cwc_fan_demand = max(self._cwc_fan_demand, BOOST_FAN)
                if not self.cwc:
                    pump = self._curve_min_run(pump)
            if (self.cwc and self.cwc.pump_pwm_available and m in ("auto", "laptop")
                    and "pump_pwm" in cs and avg is not None):
                self._cwc_duty = LCV.fan_at({"fan": cs["pump_pwm"]}, avg)
                pump = 7 if self._cwc_duty >= self.cwc.state["pumpDrive"]["minimum"] else 0
            pump = self._pump_idle(pump, avg)
        if calm and c.get("smooth", True) and not self._emergency and not self.guard:
            fan, pump = self._ramp(fan, pump)
        if m != "off":
            if c["boost_fan"]:
                fan = max(fan, BOOST_FAN)
            if c["boost_pump"] and pump:
                pump = max(pump, BOOST_PUMP, key=lambda v: VOLTAGES.index(v))
            if self.guard and pump:
                pump = max(pump, GUARD_PUMP, key=lambda v: VOLTAGES.index(v))
                fan = max(fan, GUARD_FAN)
        if pump:                                   # never outside the allowed voltages (own limits)
            pump = LCV.clamp_voltage(pump, self.running())
        return fan, pump

    async def _apply_speed(self, force=False):
        fan, pump = self.target()
        if force or fan != self.cur[0]:
            await self._fan(fan)
            self.cur = (fan, self.cur[1])
            log.info("cooler fan %d%% (mode %s)", fan, self.cfg["mode"])
            self._changed()
        if force or pump != self.cur[1]:
            if pump and not self.cur[1]:
                self._pump_on_since = self._now()
            await self._pump(pump)
            self.cur = (self.cur[0], pump)
            log.info("cooler pump %s (mode %s)", f"{pump} V" if pump else "off", self.cfg["mode"])
            self._changed()

    async def _apply_rgb(self):
        if self.cwc:
            return
        rgb = self.cfg["rgb"]
        mk2 = self.model == "LCT22002"
        if mk2:
            await self._write(frame(RGB_FX))       # an active Mk2 effect overrides the base colour
        if not rgb["on"]:
            await self._write(frame(RGB))
            return
        mode = rgb["mode"]
        if mode in MK2_ONLY and not mk2:
            mode = "static"
        r, g, b = rgb["color"]
        base = 0 if mode in MK2_ONLY else RGB_MODES[mode]
        await self._write(frame(RGB, 1, r, g, b, base))
        if mk2 and mode != "static":
            await self._write(frame(RGB_FX, 1, r, g, b, RGB_MODES[mode]))

    async def _prime_cwc(self, session):
        def progress(step):
            self.priming = step
            self._changed()

        try:
            await session.fill(progress)
        except Exception as exc:
            self.error = str(exc) or "CWC filling failed"
            log.warning("CWC filling: %s", self.error)
        finally:
            if self.cwc is session:
                self.priming = None
                self._prime_task = None
                self._wake.set()
                self._changed("prime_done")

    async def _prime(self):
        """InputWaterMode: 8 cycles of pump off 0.5 s / 100 % at 8 V 5.5 s / off 2.5 s, fan 50 %."""
        try:
            self.priming = 0
            self._update_flow()
            await self._write(frame(SYSTEM, 1, 4, 0x50))
            await self._fan(50)
            self.cur = (50, self.cur[1])
            for i in range(8):
                self.priming = i + 1
                self._changed()
                await self._pump(0)
                await asyncio.sleep(0.5)
                await self._pump(8, duty=100)
                await asyncio.sleep(5.5)
                await self._pump(0)
                await asyncio.sleep(2.5)
        finally:
            self.priming = None
            self.cur = (None, None)
            if self.link is not None:
                try:
                    await self._write(frame(SYSTEM, 0, 4, 0))
                finally:
                    self._prime_task = None
                    self._wake.set()
            self._changed("prime_done")

    # -- public API (called from HTTP threads) --------------------------------------------------------
    async def _stop_discovery(self):
        self._generation += 1
        for task in (self._scan_task, self._opening):
            if task and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    def scan(self):
        async def run():
            await self._stop_discovery()
            self._devices.clear()
            self.scan_result = []
            self.error = None
            if self.link is None:
                self.status_ = "scanning"
            self._changed()
            adapter = self.factory()
            def publish(results):
                if self._scan_task is task:
                    self.scan_result = results
                    self._changed()
            scan = adapter.scan(publish, self._devices) if isinstance(adapter, BleakLink) else adapter.scan()
            task = self._scan_task = asyncio.create_task(scan)
            try:
                results = await task
                if self._scan_task is task:
                    self.scan_result = results
                    self.error = None
                return results
            except asyncio.CancelledError:
                return self.scan_result
            except Exception as exc:
                self.error = str(exc) or type(exc).__name__
                raise
            finally:
                if self._scan_task is task:
                    self._scan_task = None
                    if self.status_ == "scanning":
                        self.status_ = "idle"
                    self._changed()
        return self.call(run(), timeout=30)

    def connect(self, address, key=None, remember=True):
        address = str(address).strip().upper()
        if not re.fullmatch(r"[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}", address):
            raise ValueError("bad Bluetooth address")

        async def run():
            await self._stop_discovery()
            self.suspended = False
            try:
                await self._connect(address, key, remember)
            except Exception as exc:
                self.status_ = "idle"
                self.error = str(exc) or type(exc).__name__
                self._changed()
                raise
            self.cfg.update(enabled=self.cwc is None or self.cwc.state["saved"], address=address)
            self._save()
        self.call(run(), timeout=90)

    def disconnect(self, forget=False):
        async def run():
            self.cfg["enabled"] = False
            await self._stop_discovery()
            address = self.cfg.get("address")
            try:
                if forget:
                    self.cfg["address"] = self.cfg["name"] = None
                    self.scan_result = []
                    self._devices.clear()
                    self.error = None
                    self.status_ = "idle"
                    self._next_try = 0
                    self._lost_once = False
                self._save()
            finally:
                await self._disconnect()
                if forget and address:
                    await asyncio.to_thread(cwc.credential, address, "")
                self._changed()
        self.call(run(), timeout=15)

    def configure(self, b, *, apply_cwc=True):
        c = copy.deepcopy(self.cfg)
        if "mode" in b:
            if self.cwc and apply_cwc and b["mode"] not in ("auto", "laptop", "manual"):
                raise ValueError("CWC supports Automatic, Follow the laptop and Manual")
            if b["mode"] not in MODES:
                raise ValueError("mode")
            if b["mode"] == "ec" and not self.ec_table:
                raise ValueError("this laptop's EC does not publish cooler targets")
            c["mode"] = b["mode"]
        if "fan" in b:
            f = int(b["fan"])
            if not 0 <= f <= 100:
                raise ValueError("fan 0..100")
            c["fan"] = f
        if "pump_limits" in b:                    # own pump voltage limits
            pl = b["pump_limits"]
            custom = bool(pl.get("custom", c.get("pump_custom")))
            if custom and not c.get("pump_custom") and not pl.get("accept_risks"):
                raise ValueError("own pump limits need accept_risks: a voltage outside 7..11 V can damage the pump")
            run = sorted({int(v) for v in pl.get("levels", c.get("pump_running") or LCV.DEFAULT_RUNNING)})
            if not run or any(v not in LCV.ALL_VOLTAGES for v in run):
                raise ValueError("pump voltages: some of 7 / 8 / 11 / 12 V (the cooler knows no others)")
            c["pump_custom"], c["pump_running"] = custom, run
            allowed = run if custom else LCV.DEFAULT_RUNNING
            c["curves"] = LCV.clamp_curves(c.get("curves"), allowed)
            if c.get("pump"):
                c["pump"] = LCV.clamp_voltage(int(c["pump"]), allowed)
            log.warning("liquid cooler: pump voltages %s%s", allowed, " (own limits)" if custom else "")
        allowed = tuple(c["pump_running"]) if c.get("pump_custom") else LCV.DEFAULT_RUNNING
        if "pump" in b:
            p = int(b["pump"])
            if p not in (0, *VOLTAGES):
                raise ValueError("pump voltage 0/7/8/11/12")
            if p and p not in allowed:
                raise ValueError(f"pump voltage {p} V is outside the allowed {'/'.join(map(str, allowed))} V "
                                 "(own pump limits)")
            c["pump"] = p
        if "tiers" in b:                          # 1.6.7 and older: tiers become the common curve
            c["tiers"] = self._check_tiers(b["tiers"])
            c["curves"] = LCV.full(c.get("curves"))
            c["curves"]["common"] = LCV.from_tiers(c["tiers"])
        if "curves" in b:
            c["curves"] = LCV.check_curves(b["curves"], c.get("curves"), allowed)
        if "temp_source" in b:
            if b["temp_source"] not in TEMP_SOURCES:
                raise ValueError("temperature source: max / cpu / gpu")
            c["temp_source"] = b["temp_source"]
        for k in ("delay_up", "delay_down"):
            if k in b:
                v = int(b[k])
                if not 0 <= v <= 300:
                    raise ValueError("delay 0..300 s")
                c[k] = v
        if "smooth" in b:
            c["smooth"] = bool(b["smooth"])
        if "cwc_timing" in b:
            c["cwc_timing"] = LCV.check_timing(b["cwc_timing"])
        if "pump_idle" in b:
            c["pump_idle"] = self._check_idle({**c["pump_idle"], **b["pump_idle"]})
        if any(k in b for k in LCV.BEHAVIOUR_KEYS):
            bound = LCV.bind_behaviour(c)            # the Behaviour belongs to the own profile in use
            if bound:
                log.info("liquid cooler: Behaviour saved in profile %s", bound)
        if any(k in b for k in ("mode", "fan", "pump")):
            self.guard = False                       # a choice by hand ends the flow guard
        for k in ("notify_flow", "flow_guard", "boost_fan", "boost_pump"):
            if k in b:
                c[k] = bool(b[k])
        if "cwc_display_flow_ok" in b:
            if type(b["cwc_display_flow_ok"]) is not bool:
                raise ValueError("cwc_display_flow_ok must be a boolean")
            c["cwc_display_flow_ok"] = b["cwc_display_flow_ok"]
        if "rgb" in b:
            r = b["rgb"]
            rgb = dict(c["rgb"])
            if "on" in r:
                rgb["on"] = bool(r["on"])
            if "mode" in r:
                if r["mode"] not in RGB_MODES:
                    raise ValueError("rgb mode")
                if r["mode"] in MK2_ONLY and self.model and self.model != "LCT22002":
                    raise ValueError("this lighting effect needs an Mk2 (LCT22002) cooler")
                rgb["mode"] = r["mode"]
            if "color" in r:
                col = [int(x) for x in r["color"]]
                if len(col) != 3 or not all(0 <= x <= 255 for x in col):
                    raise ValueError("color")
                rgb["color"] = col
            c["rgb"] = rgb
        with self.lock:
            rgb_changed = c["rgb"] != self.cfg["rgb"]
            self.cfg = c
            self._save()
        if self.loop and self.link is not None:
            if apply_cwc and self.cwc and "mode" in b:
                self.cwc_mode(c["mode"])
            if rgb_changed:
                self.call(self._apply_rgb(), timeout=10)
            self._wake_up()
        self._changed()

    def profile(self, b):
        """Cooler profiles: apply / save / copy / remove / rename."""
        with self.lock:
            c = copy.deepcopy(self.cfg)
            pid = LCV.profile_action(c, b)
            c["curves"] = LCV.clamp_curves(c.get("curves"),
                                           c["pump_running"] if c.get("pump_custom") else LCV.DEFAULT_RUNNING)
            self.cfg = c
            self._save()
        self._wake_up()
        self._changed()
        return pid

    def curves_snapshot(self):
        """The curves and the profile now (Automation: a rule puts them back when it ends)."""
        with self.lock:
            return copy.deepcopy(self.cfg.get("curves")), self.cfg.get("profile"), LCV.behaviour_of(self.cfg)

    def curves_restore(self, snap):
        curves, prof, behaviour = snap
        with self.lock:
            c = copy.deepcopy(self.cfg)
            c["curves"] = LCV.clamp_curves(curves, c["pump_running"] if c.get("pump_custom") else LCV.DEFAULT_RUNNING)
            c["profile"] = prof
            c.update(behaviour)
            self.cfg = c
            self._save()
        self._wake_up()
        self._changed()

    @staticmethod
    def _check_idle(pi):
        return LCV.check_idle(pi)

    @staticmethod
    def _check_tiers(tiers):
        if not isinstance(tiers, list) or not 1 <= len(tiers) <= 8:
            raise ValueError("1..8 tiers")
        out, last = [], -1
        for i, t in enumerate(tiers):
            below, fan, pump = int(t["below"]), int(t["fan"]), int(t["pump"])
            if i == len(tiers) - 1:
                below = 999
            if below <= last or not 20 <= below <= 999:
                raise ValueError("tier temperatures must increase (20..110 °C)")
            if not 0 <= fan <= 100 or pump not in (0, *VOLTAGES):
                raise ValueError("tier fan 0..100 %, pump off/7/8/11/12 V")
            out.append({"below": below, "fan": fan, "pump": pump})
            last = below
        return out

    def toggle_boost(self, which):
        key = "boost_fan" if which == "fan" else "boost_pump"
        self.cfg[key] = not self.cfg[key]
        self._save()
        self._wake_up()
        self._changed("boost", which=which, on=self.cfg[key])

    def prime(self, stop=False):
        async def run():
            if stop:
                if self.cwc and self.cwc.fill_stop:
                    self.cwc.fill_stop.set()
                elif self._prime_task:
                    self._prime_task.cancel()
                    self.priming = None
                return
            if not self.connected:
                raise ConnectionError("cooler is not connected")
            if self._prime_task and not self._prime_task.done():
                return
            if self.cwc:
                if self.cwc.hot:
                    raise ValueError("CWC overheating")
                if not self.cwc.pump_available:
                    raise ValueError("CWC pump PWM unavailable")
                self.priming = 0
                self.error = None
                self._prime_task = asyncio.create_task(self._prime_cwc(self.cwc))
            else:
                self._prime_task = asyncio.create_task(self._prime())
        self.call(run(), timeout=10)

    def suspend(self):
        """system-sleep pre: put the cooler to sleep and drop the link (reconnects on resume)."""
        if not self.loop:
            return

        async def run():
            self.suspended = True
            await self._disconnect()
        self.call(run(), timeout=10)

    def resume(self):
        if not self.loop:
            return
        self.suspended = False
        self._next_try = time.monotonic() + 3      # give BlueZ a moment after wake-up
        self._backoff = 10.0
        self._wake_up()

    def status(self):
        c = self.cfg
        session = self.cwc
        state = copy.deepcopy(session.state) if session and session.ready else None
        return {
            "available": self.available, "reason": self.reason,
            "status": "connected" if self.connected else self.status_,
            "connected": self.connected, "cwc": state,
            "error": self.error, "error_hint": error_hint(self.error),
            "name": self.name or c.get("name"), "model": self.model, "generation": MODELS.get(self.model),
            "fw": (state and state["firmware"]) or self.fw, "fw_raw": self.fw_raw,
            "fan": state["radiator"]["applied"] if state else self.cur[0], "pump": None if state else self.cur[1], "flow": self.flow, "priming": self.priming,
            "guard": self.guard, "laptop_mode_fan": LAPTOP_MODE_FAN,
            "temp": self.temp, "tier": self.tier, "ec_target": self.ec_target,
            "temp_avg": self.temp_avg, "pump_idle": self._idle,
            "pending": ({"dir": self._pending[0],
                         "left": max(0, round(int(c.get("delay_up" if self._pending[0] == "up" else "delay_down", 0))
                                              - (self._now() - self._pending[1])))} if self._pending else None),
            "ec_support": self.ec_support, "ec_table": self.ec_table, "suspended": self.suspended,
            "no_temps": bool(self.cfg.get("mode") == "auto" and self.no_temps()), "no_temps_preset": NO_TEMPS_PRESET,
            "config": copy.deepcopy(c), "scan": self.scan_result,
            "presets": {k: {"fan": v[0], "pump": v[1]} for k, v in PRESETS.items()},
            "rgb_modes": list(RGB_MODES), "mk2_only": list(MK2_ONLY), "voltages": list(VOLTAGES),
            "default_tiers": DEFAULT_TIERS,
            "curve_key": self.curve_key, "curve_raw": self.curve_raw,
            "curves": LCV.full(c.get("curves")), "curve_keys": list(LCV.CURVE_KEYS),
            "pump_levels": list(LCV.levels(self.running())), "pump_running": list(self.running()),
            "pump_custom": bool(c.get("pump_custom")), "all_voltages": list(LCV.ALL_VOLTAGES),
            "max_fan_points": LCV.MAX_FAN_POINTS,
            "max_pump_steps": LCV.MAX_PUMP_STEPS,
            "profiles": [{"id": p["id"], "name": p["name"], "builtin": p["builtin"], "curves": p["curves"],
                          "behaviour": p["behaviour"]} for p in LCV.profiles(c)],
            "profile": c.get("profile"), "profile_modified": LCV.modified(c),
        }
