"""CWC1.0 ESP32 Nordic UART session. All changes run on the cooler event loop."""
import asyncio
import hashlib
import hmac
import os
import subprocess
import sys

try:
    from pywintypes import error as CredentialError
except ImportError:
    CredentialError = OSError


def _windows_key(target, value):
    """Use service-account DPAPI when the Windows vault cannot persist a key."""
    import win32cred
    from . import store

    entropy = target.encode("ascii")
    path = store.path("cwc-" + hashlib.sha256(entropy).hexdigest() + ".dpapi")
    if value == "":
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        try:
            win32cred.CredDelete(target, 1)
        except CredentialError as exc:
            if exc.winerror != 1168:
                raise
        return True
    if value is None:
        if os.path.isfile(path):
            import win32crypt
            blob = bytes.fromhex(store.load_json(path, ""))
            return win32crypt.CryptUnprotectData(blob, entropy, None, None, 1)[1].decode("ascii")
        blob = win32cred.CredRead(target, 1)["CredentialBlob"]
        return blob.decode("utf-16-le") if isinstance(blob, bytes) else blob

    try:
        win32cred.CredWrite(dict(Type=1, TargetName=target, UserName="CWC",
                                 CredentialBlob=value, Persist=2), 0)
        if os.path.isfile(path):
            os.remove(path)
        if _windows_key(target, None) == value:
            return True
    except (CredentialError, OSError):
        pass
    import win32crypt
    blob = win32crypt.CryptProtectData(value.encode("ascii"), "CWC", entropy, None, None, 1)
    store.save_json(path, blob.hex())
    return _windows_key(target, None) == value


def credential(address, value=None):
    """None reads, empty string forgets. Never pass a secret on the command line."""
    target = "uwccd/CWC/" + address.upper()
    try:
        if sys.platform == "win32":
            return _windows_key(target, value)
        action = ["lookup"] if value is None else ["store", "--label=CWC"] if value else ["clear"]
        result = subprocess.run(["secret-tool", *action, "service", target], input=value or "",
                                capture_output=True, text=True, timeout=4, check=True)
        return result.stdout.rstrip("\n") if value is None else True
    except (CredentialError, OSError, subprocess.SubprocessError, ImportError, ValueError, TypeError):
        return None


def packet(cmd, enabled=0, a=0, b=0):
    return bytes([254, cmd, enabled, a, b, 0, 0, 239])


class LoginError(ValueError):
    pass


def wifi_profile(body):
    ssid, password = body.get("ssid"), body.get("password", "")
    if not isinstance(ssid, str) or not isinstance(password, str) or "\0" in ssid + password:
        raise ValueError("Invalid Wi-Fi credentials")
    name, secret = ssid.encode(), password.encode()
    if not 1 <= len(name) <= 32:
        raise ValueError("SSID: 1–32 UTF-8 bytes")
    if body.get("open") is True:
        if secret:
            raise ValueError("Open network requires an empty password")
    elif not 8 <= len(secret) <= 63:
        raise ValueError("Password: 8–63 UTF-8 bytes")
    return bytes([2 if body.get("keep_ap", True) else 1, len(name)]) + name + secret


class Session:
    def __init__(self, write):
        self.write = write
        self.login_key = None
        self.transfer = None
        self.lock = asyncio.Lock()
        self.pending = None
        self.closed = False
        self.ready = False
        self.flow_due = False
        self.fill_stop = None
        self.expected_pump = None
        self.hot = False
        self.cool_since = self.pump_since = self.last_pump = None
        self.vent_start = self.before_heat = None
        self.fan_since = self.last_fan = None
        self.before_full = None
        self.pending_switches = {}
        self.enclosure_pending = False

        self.state = dict(pumpAuto=False, pump=None, pumpDrive=None, mask=0, busy=False,
                          flow=None, flowUnmeasured=None, flowSimulation=None)
        self.state.update(firmware=None, capabilities=None, wifiMode=None, stationConnected=None,
                          apEnabled=None, hasProfile=None, testing=None, ssid=None, ipSource=None, ip=None)
        self.ssid_parts = {}
        self.ip_event = asyncio.Event()
        self.channels = {"radiator": 0x1B, "case": 0x40}

    def close(self):
        self.closed = True
        self.login_key = None
        if self.transfer is not None:
            self.transfer.put_nowait(None)
        self.ready = False
        if self.pending and not self.pending[2].done():
            self.pending[2].set_exception(ConnectionError("CWC offline"))

    @property
    def pump_available(self):
        drive = self.state["pumpDrive"]
        return not drive or drive["mode"] == "relay" or drive["ready"]

    @property
    def pump_pwm_available(self):
        drive = self.state["pumpDrive"]
        firmware = self.state.get("firmware") or "0.0.0"
        return (bool(drive and drive["mode"] != "relay" and drive["ready"])
                and tuple(map(int, firmware.split("."))) >= (1, 7, 0))

    def _pump_state(self, on):
        if on == self.state["pump"]:
            return
        if on != self.expected_pump:
            self.state["pumpAuto"] = False
            if self.fill_stop:
                self.fill_stop.set()
        self.flow_due = True
        self.state["pump"] = on

    def notify(self, data):
        if data and data[0] in (0xB0, 0xB3):
            if self.transfer is not None:
                self.transfer.put_nowait(data)
            return
        if data[:2] == b"\xfe\x49":
            if not self.pending or self.pending[0] != 0x49 or not 4 <= len(data) <= 20:
                return
            offset, total = data[2:4]
            if total > 32 or offset not in (0, 16) or (offset and offset >= total):
                return
            if len(data) - 4 != min(16, total - offset):
                return
            self.ssid_parts[offset, total] = data[4:]
            if (0, total) not in self.ssid_parts or (total > 16 and (16, total) not in self.ssid_parts):
                return
            raw = self.ssid_parts[0, total] + self.ssid_parts.get((16, total), b"")
            self.state["ssid"] = raw.decode("utf8", "replace")
            cmd = 0x49
        elif len(data) == 17 and data[0] == 160:
            cmd = 160
        elif len(data) in (5, 8) and data[0] == 254 and data[-1] == 239:
            cmd = data[1]
            if len(data) != (5 if cmd == 50 else 8):
                return
        else:
            return
        if cmd == 0x46 and data[2] <= 2:
            self.state.update(wifiMode=data[2], stationConnected=bool(data[3]), apEnabled=bool(data[4]),
                              hasProfile=bool(data[5]), testing=bool(data[6]))
        elif cmd == 0x47 and data[2] <= 2:
            self.state.update(ipSource=data[2], ip=".".join(map(str, data[3:7])) if data[2] else None)
            self.ip_event.set()
        elif cmd == 0x4C:
            if not (self.state["capabilities"] or 0) & 0x80 or data[2] != 1:
                return
            ranges = (data[3:5], data[5:7])
            if any(not (0 <= low <= high <= 100 and high > 0) for low, high in ranges):
                return
            for name, (low, high) in zip(self.channels, ranges):
                channel = self.state.get(name)
                if channel is None:
                    continue
                # Firmware clamps the target before publishing 0x43. This is
                # a range change, not a manual override of automatic control.
                if "target" in channel:
                    channel["target"] = min(high, max(low, channel["target"]))
                if "expected" in channel:
                    on, target = channel["expected"]
                    channel["expected"] = (on, min(high, max(low, target)))
                channel.update(minimum=low, maximum=high)
            self.state["rangesPending"] = False
        elif cmd == 0x4B:
            if not (self.state["capabilities"] or 0) & 0x40:
                return
            flags, minimum, maximum, target, applied = data[2:7]
            if not 1 <= minimum <= maximum <= 100 or target > 100 or applied > 100:
                return
            self._pump_state(bool(flags & 2))
            if flags & 0x30:
                simulation = bool(flags & 0x20)
                if simulation != self.state["flowSimulation"]:
                    self.flow_due = True
                self.state.update(flowUnmeasured=bool(flags & 0x10), flowSimulation=simulation)
            mode = "relay_mosfet" if flags & 8 else "mosfet" if flags & 1 else "relay"
            self.state["pumpDrive"] = dict(mode=mode,
                                           ready=bool(flags & 4), minimum=minimum, maximum=maximum,
                                           target=target, applied=applied)
        elif cmd == 0x4E:
            flags, lo, hi, start, full = data[2:7]
            mode = (flags >> 1) & 3
            if mode == 3:
                return
            raw = lo | hi << 8
            old = self.state.get("enclosureSensor") or {}
            if old.get("mode") != mode:
                self.state.pop("caseRequest", None)
            self.state["enclosureSensor"] = dict(mode=mode, temperature=raw / 10 if flags & 1 and raw != 0xffff else None,
                                                 start=start, full=full)
            self.enclosure_pending = False
        elif cmd == 0x43:
            flags = data[2]
            self._pump_state(bool(flags & 2))
            self.state.update(connected=bool(flags & 1), busy=bool(flags & 48))
            for name, bit, index in (("radiator", 4, 3), ("case", 8, 5)):
                channel = self.state.get(name)
                if channel is None:
                    continue
                on, target = bool(flags & bit), data[index]
                sensor_mode = name == "case" and self.enclosure_mode != 0
                if not sensor_mode and (on, target) != (channel.get("on"), channel.get("target")):
                    if (on, target) != channel.get("expected"):
                        channel["auto"] = False
                channel.update(on=on, target=target, applied=data[index+1])
        elif cmd == 0x45:
            self.state.update(mask=int.from_bytes(data[3:6], "little"), learning=data[6])
        elif cmd == 0x32:
            self.state["flow"] = data[3]
        if self.pending:
            sent, expected, future = self.pending
            if not future.done():
                if cmd == 127 and data[2] == sent:
                    future.set_exception(ValueError(f"CWC {sent:02X}: error {data[3]:02X}"))
                elif sent == 0x1C:
                    if cmd in (0x43, 0x4B) and self.state["pump"] == self.expected_pump:
                        future.set_result(data)
                elif cmd == expected:
                    future.set_result(data)

    async def request(self, data, expected=None):
        if self.closed:
            raise ConnectionError("CWC offline")
        cmd = data[1] if data[0] == 254 else data[0]
        future = asyncio.get_running_loop().create_future()
        self.pending = cmd, expected or cmd, future
        try:
            await self.write(data)
            return await asyncio.wait_for(future, 3)
        finally:
            self.pending = None

    async def login(self, key):
        if not isinstance(key, str) or len(key) != 16 or not key.isascii():
            raise LoginError("CWC1.0: enter the 16-character BLE key or Access key")
        nonce = await self.request(b"\xa0")
        auth = await self.request(b"\xa1" + hmac.digest(key.encode("ascii"), nonce[1:], "sha256")[:16])
        if auth[2] != 1:
            raise LoginError("CWC1.0: invalid BLE key or Access key")
        self.login_key = key.encode("ascii")
        caps = await self.request(packet(0x44))
        params = await self.request(packet(0x42))
        if caps[2] != 1 or params[2] != 1:
            raise ValueError("Unsupported CWC protocol")
        self.state["emulation"] = bool(caps[4])
        for i, name in enumerate(self.channels):
            self.state[name] = dict(minimum=params[3+i], maximum=100, available=bool(caps[5+i]), auto=False)
        await self.sync()
        if not self.state["connected"]:
            raise ConnectionError("CWC offline")
        await self.discover()
        self.ready = True

    async def discover(self):
        try:
            info = await self.request(packet(0x48))
        except asyncio.TimeoutError:
            return
        if info[2] == 1:
            self.state.update(firmware=".".join(map(str, info[3:6])), capabilities=info[6])
            if tuple(info[3:6]) >= (1, 9, 0):
                await self.read_enclosure()
            if info[6] & 0x40:
                try:
                    await self.request(packet(0x4B))
                except asyncio.TimeoutError:
                    pass  # The next unsolicited pump notification can supply the values.
            if info[6] & 0x80:
                try:
                    await self.request(packet(0x4C))
                except asyncio.TimeoutError:
                    # Keep pump control available and retry at the next sync.
                    self.state["rangesPending"] = True
            if info[6] & 1:
                await self.network()

    async def _wifi_reply(self, timeout=5):
        msg = await asyncio.wait_for(self.transfer.get(), timeout)
        if msg is None:
            raise ConnectionError("CWC disconnected")
        errors = {2: "Invalid or expired Wi-Fi transfer", 3: "Check BLE key", 4: "CWC busy or storage unavailable"}
        if len(msg) >= 2 and msg[0] == 0xB3 and msg[1] in errors:
            raise ValueError(errors[msg[1]])
        return msg

    async def _upload(self, profile):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        await self.write(bytes([0xB0]))
        challenge = await self._wifi_reply()
        if len(challenge) != 13 or challenge[0] != 0xB0:
            raise ValueError("Invalid CWC challenge")
        salt = os.urandom(16)
        cipher = AESGCM(hmac.digest(self.login_key, salt, "sha256"))
        body = salt + cipher.encrypt(challenge[1:], profile, b"CWC-WIFI-1")
        for offset in range(0, len(body), 18):
            chunk = body[offset:offset+18]
            await self.write(bytes([0xB1, offset]) + chunk)
            if await self._wifi_reply() != bytes([0xB3, 0, offset + len(chunk)]):
                raise ValueError("Invalid CWC fragment acknowledgement")
        await self.write(bytes([0xB2]))
        if await self._wifi_reply() != bytes([0xB3, 1, 0]):
            raise ValueError("CWC did not accept the profile")

    async def provision(self, body):
        profile = wifi_profile(body)
        if self.transfer is not None:
            raise ValueError("Wi-Fi setup in progress")
        async with self.lock:
            if self.closed or self.fill_stop or not (self.state["capabilities"] or 0) & 32:
                raise ValueError("CWC Wi-Fi setup unavailable")
            self.transfer = asyncio.Queue()
            try:
                await asyncio.wait_for(self._upload(profile), 15)
                result = await self._wifi_reply(35)
                if len(result) != 7 or result[0] != 0xB3 or result[1] not in (5, 6):
                    raise ValueError("Invalid CWC Wi-Fi result")
                return "saved" if result[1] == 5 else "restored"
            except (asyncio.TimeoutError, ConnectionError):
                return "unknown"
            finally:
                self.transfer = None
                if not self.closed:
                    await self.network()

    async def network(self, mode=None):
        caps = self.state["capabilities"]
        self.ip_event.clear()
        try:
            await self.request(packet(0x46, mode is not None, mode or 0))
            if caps & 2:
                await asyncio.wait_for(self.ip_event.wait(), 3)
        except asyncio.TimeoutError:
            self.state.update(wifiMode=None, stationConnected=None, apEnabled=None, hasProfile=None,
                              testing=None, ssid=None, ipSource=None, ip=None)
            if mode is not None:
                raise ValueError("CWC Wi-Fi timeout") from None
            return
        if caps & 8:
            for attempt in range(2):
                self.ssid_parts.clear()
                try:
                    await self.request(packet(0x49))
                    break
                except asyncio.TimeoutError:
                    self.state["ssid"] = None

    def check_heat(self, now, temp):
        if temp is not None and temp >= 95:
            self.hot = True
        if temp is None or temp >= 85 or not self.hot:
            self.cool_since = None
        elif self.cool_since is None:
            self.cool_since = now
        elif now - self.cool_since >= 30:
            self.hot = False
            self.cool_since = None
        return self.hot

    def radiator_hold(self, now, cfg):
        on = self.state["radiator"]["on"]
        if on != self.last_fan:
            self.fan_since = now if self.last_fan is not None or on else None
            self.last_fan = on
        limit = cfg["fan_min_on" if on else "fan_min_off"]
        left = max(0, limit - (now - self.fan_since)) if self.fan_since is not None else 0
        self.state["timing"]["fanLeft"] = round(left)
        return left

    @property
    def enclosure_mode(self):
        return (self.state.get("enclosureSensor") or {}).get("mode", 0)

    async def read_enclosure(self):
        self.enclosure_pending = True
        try:
            await self.request(packet(0x4E))
        except asyncio.TimeoutError:
            pass

    def timers(self, now, cfg):
        s = self.state
        if s["pump"] != self.last_pump:
            # An already idle device has no known stop time at login.
            self.pump_since = now if self.last_pump is not None or s["pump"] else None
            self.last_pump = s["pump"]
        limit = cfg["min_on" if s["pump"] else "min_off"]
        left = max(0, limit - (now - self.pump_since)) if self.pump_since is not None else 0
        timing = s["timing"] = dict(hot=self.hot, pumpLeft=round(left), ventLeft=None, running=False)
        self.radiator_hold(now, cfg)
        enabled = (cfg["periodic"] and s["case"]["available"] and self.enclosure_mode != 1
                   and (s["pumpAuto"] or s["radiator"]["auto"]))
        if not enabled:
            stop = self.vent_start is not None
            self.vent_start = None
            return left, False if stop and self.enclosure_mode != 1 else None
        if self.vent_start is None:
            self.vent_start = now
        interval, duration = cfg["interval"] * 60, cfg["duration"] * 60
        phase = (now - self.vent_start) % interval
        running = phase < duration
        timing.update(running=running, ventLeft=round((duration if running else interval) - phase))
        return left, running

    def crosses_fan_minimum(self, previous, current):
        for name in self.channels:
            fan = self.state[name]
            if fan["auto"] and (previous >= fan["minimum"]) != (current >= fan["minimum"]):
                return True
        return False

    def select_mode(self, mode):
        self.pending_switches.clear()
        if mode not in ("auto", "laptop"):
            self.state["controlMode"] = "manual"
            self.pause()
            return
        self.state["controlMode"] = mode
        self.state["radiator"]["auto"] = self.state["radiator"]["available"]
        self.state["pumpAuto"] = True

    def pause(self):
        self.pending_switches.clear()
        self.state["pumpAuto"] = False
        for name in self.channels:
            self.state[name]["auto"] = False

    def delayed_switch(self, channel, current, requested, now, cfg):
        if requested == current:
            self.pending_switches.pop(channel, None)
            return current
        direction, started = self.pending_switches.get(channel, (requested, now))
        if direction != requested:
            started = now
        self.pending_switches[channel] = (requested, started)
        delay = cfg.get(f"{channel}_{'on' if requested else 'off'}_delay", 0)
        return requested if now - started >= delay else current

    async def sync(self):
        if self.enclosure_pending:
            await self.read_enclosure()
        if self.state.get("rangesPending"):
            try:
                await self.request(packet(0x4C))
            except asyncio.TimeoutError:
                pass
        await self.request(packet(0x43))
        if "learning" not in self.state:
            await self.request(packet(0x45))
        if self.flow_due:
            self.flow_due = False
            try:
                await self.request(packet(0x32))
            except asyncio.TimeoutError:
                self.flow_due = True
                raise

    async def fill(self, progress):
        async with self.lock:
            original = self.state["pump"]
            self.fill_stop = asyncio.Event()
        try:
            for i in range(8):
                progress(i + 1)
                for on, seconds in ((False, 0.5), (True, 5.5), (False, 2.5)):
                    if self.fill_stop.is_set():
                        return
                    await self.control(dict(channel="pump", value=on), filling=True)
                    try:
                        await asyncio.wait_for(self.fill_stop.wait(), seconds)
                        return
                    except asyncio.TimeoutError:
                        pass
        finally:
            try:
                if not self.closed:
                    await self.control(dict(channel="pump", value=original), filling=True)
            finally:
                self.fill_stop = None

    async def control(self, body, automatic=False, filling=False, override=False):
        async with self.lock:
            name = body["channel"]
            value = body["value"]
            if self.hot and not override and (name in self.channels or name in ("pump", "pump_pwm")):
                if filling or automatic:
                    return
                raise ValueError("CWC overheating")
            if self.fill_stop and not filling and name != "network":
                if automatic:
                    return
                raise ValueError("Stop coolant filling first")
            caps = self.state["capabilities"] or 0
            if name == "network":
                if self.state["capabilities"] is None:
                    await self.discover()
                elif caps & 1:
                    await self.network()
                return
            if name == "wifi" and caps & 1 and type(value) is int and value in (0, 1, 2):
                await self.network(value)
                return
            if name == "settings" and caps & 4 and value and value == self.state["ip"]:
                self.pause()
                return
            if name == "restart" and caps & 16 and value is True and body.get("confirm") is True:
                self.pause()
                try:
                    ack = await self.request(packet(0x4A, 1, 0xA5))
                except asyncio.TimeoutError:
                    raise ValueError("CWC restart unconfirmed") from None
                if ack[2] != 1:
                    raise ValueError("CWC restart rejected")
                return
            if name == "pump_pwm":
                if not self.pump_pwm_available:
                    if automatic:
                        return
                    raise ValueError("CWC pump PWM control unavailable")
                if type(value) is not int or not 1 <= value <= 100:
                    raise ValueError("CWC pump PWM range")
                if automatic and not override and not self.state["pumpAuto"]:
                    return
                drive = self.state["pumpDrive"]
                target = max(drive["minimum"], min(drive["maximum"], value))
                if not automatic:
                    self.state["pumpAuto"] = body.get("auto") is True
                    if self.state["pumpAuto"] and self.state.get("controlMode") in ("off", "manual", "high", "medium", "low"):
                        self.state["controlMode"] = "auto"
                if not body.get("auto") and target != drive["target"]:
                    await self.request(packet(0x4D, 1, target), 0x4B)
                return
            channel = None
            if name in self.channels:
                channel = self.state[name]
                if name == "case" and self.enclosure_mode == 1:
                    if automatic:
                        return
                    raise ValueError("ESP32 enclosure fan is controlled by its temperature sensor")
                if name == "case" and body.get("auto"):
                    raise ValueError("Use periodic ventilation")
                if automatic and not override and not channel["auto"]:
                    return
                if self.state.get("rangesPending") and body.get("on"):
                    if automatic:
                        return
                    raise ValueError("Waiting for CWC PWM ranges")
                if body.get("auto") is True:
                    if self.state.get("controlMode") in ("off", "manual", "high", "medium", "low"):
                        self.state["controlMode"] = "auto"
                    channel["auto"] = True
                    return
                if type(value) is not int or not 0 <= value <= 100 or type(body.get("on")) is not bool:
                    raise ValueError("CWC fan range")
                low = channel["minimum"]
                high = channel["maximum"]
                # Curves specify PWM directly. Manual API values are slider positions.
                on = body["on"]
                if automatic:
                    on = on and value >= low
                    target = min(value, high)
                    if name != "case" or self.enclosure_mode != 2:
                        unchanged = channel["on"] == on and (not on or target == channel["target"])
                    else:
                        unchanged = self.state.get("caseRequest") == {"on": on, "target": target if on else 0}
                    if unchanged:
                        return
                else:
                    target = low + ((high - low) * value + 50) // 100
                if not override:
                    channel["auto"] = automatic
                channel["expected"] = (on, target if on else channel["target"])
                data = packet(self.channels[name], on, target if on else 0)
            elif name == "pump" and type(value) is bool:
                if automatic and ((not override and not self.state["pumpAuto"]) or self.state["pump"] == value):
                    return
                if value and not self.pump_available:
                    if automatic:
                        return
                    raise ValueError("CWC pump PWM unavailable")
                if not filling and not override:
                    self.state["pumpAuto"] = automatic
                if filling and self.state["pump"] == value:
                    return
                self.expected_pump = value
                data = packet(0x1c, value)
            elif name == "ir" and type(value) is int and 0 <= value <= 21:
                data = packet(0x41, bool(value), value, int(4 <= value <= 9))
            else:
                raise ValueError("Invalid CWC command")
            try:
                await self.request(data, 0x43)
                if name == "case" and self.enclosure_mode == 2:
                    self.state["caseRequest"] = {"on": on, "target": target if on else 0}
                if self.flow_due:
                    await self.sync()
            except ValueError as exc:
                if name != "case" or str(exc) != "CWC 40: error 08":
                    raise
                self.state.pop("caseRequest", None)
                await self.read_enclosure()
                if not automatic:
                    raise ValueError("ESP32 enclosure fan is controlled by its temperature sensor") from exc
            except asyncio.TimeoutError:
                await self.sync()
                if name == "pump" and self.state["pump"] == value:
                    return
                raise ValueError("CWC timeout, state refreshed") from None
            finally:
                self.expected_pump = None
                if channel:
                    channel.pop("expected", None)
