"""CWC1.0 ESP32 Nordic UART session. All changes run on the cooler event loop."""
import asyncio
import hmac
import subprocess
import sys

try:
    from pywintypes import error as CredentialError
except ImportError:
    CredentialError = OSError


def credential(address, value=None):
    """None reads, empty string forgets. Never pass a secret on the command line."""
    target = "uwccd/CWC/" + address.upper()
    try:
        if sys.platform == "win32":
            import win32cred
            if value is None:
                blob = win32cred.CredRead(target, 1)["CredentialBlob"]
                return blob.decode("utf-16-le") if isinstance(blob, bytes) else blob
            if value:
                win32cred.CredWrite(dict(Type=1, TargetName=target, UserName="CWC",
                                         CredentialBlob=value, Persist=2), 0)
            else:
                win32cred.CredDelete(target, 1)
        else:
            action = ["lookup"] if value is None else ["store", "--label=CWC"] if value else ["clear"]
            result = subprocess.run(["secret-tool", *action, "service", target], input=value or "",
                                    capture_output=True, text=True, timeout=4, check=True)
            return result.stdout.rstrip("\n")
    except (CredentialError, OSError, subprocess.SubprocessError, ImportError, UnicodeError):
        return None
    return True


def packet(cmd, enabled=0, a=0, b=0):
    return bytes([254, cmd, enabled, a, b, 0, 0, 239])


class Session:
    def __init__(self, write):
        self.write = write
        self.lock = asyncio.Lock()
        self.pending = None
        self.closed = False
        self.ready = False
        self.flow_due = False
        self.state = dict(pump=None, mask=0, busy=False, flow=None)
        self.state.update(firmware=None, capabilities=None, wifiMode=None, stationConnected=None,
                          apEnabled=None, hasProfile=None, testing=None, ssid=None, ipSource=None, ip=None)
        self.ssid_parts = {}
        self.ip_event = asyncio.Event()
        self.channels = {"radiator": 0x1B, "case": 0x40}

    def close(self):
        self.closed = True
        self.ready = False
        if self.pending and not self.pending[2].done():
            self.pending[2].set_exception(ConnectionError("CWC offline"))

    def notify(self, data):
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
        elif cmd == 0x43:
            flags = data[2]
            pump = bool(flags & 2)
            self.flow_due |= pump != self.state["pump"]
            self.state.update(pump=pump, connected=bool(flags & 1), busy=bool(flags & 48))
            for name, bit, index in (("radiator", 4, 3), ("case", 8, 5)):
                channel = self.state.get(name)
                if channel is None:
                    continue
                on, target = bool(flags & bit), data[index]
                if (on, target) != (channel.get("on"), channel.get("target")):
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
            raise ValueError("CWC1.0: enter the 16-character Access key")
        nonce = await self.request(b"\xa0")
        auth = await self.request(b"\xa1" + hmac.digest(key.encode("ascii"), nonce[1:], "sha256")[:16])
        if auth[2] != 1:
            raise ValueError("CWC1.0: invalid Access key")
        caps = await self.request(packet(0x44))
        params = await self.request(packet(0x42))
        if caps[2] != 1 or params[2] != 1:
            raise ValueError("Unsupported CWC protocol")
        self.state["emulation"] = bool(caps[4])
        for i, name in enumerate(self.channels):
            self.state[name] = dict(minimum=params[3+i], available=bool(caps[5+i]), auto=False)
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
            if info[6] & 1:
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

    def pause(self):
        for name in self.channels:
            self.state[name]["auto"] = False

    async def sync(self):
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

    async def control(self, body, automatic=False):
        async with self.lock:
            name = body["channel"]
            value = body["value"]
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
            channel = None
            if name in self.channels:
                channel = self.state[name]
                if automatic and not channel["auto"]:
                    return
                if body.get("auto") is True:
                    channel["auto"] = True
                    return
                if type(value) is not int or not 0 <= value <= 100 or type(body.get("on")) is not bool:
                    raise ValueError("CWC fan range")
                low = channel["minimum"]
                target = low + ((100-low)*value + 50)//100
                if automatic and channel["on"] and target == channel["target"]:
                    return
                channel["auto"] = automatic
                channel["expected"] = (body["on"], target)
                data = packet(self.channels[name], body["on"], target)
            elif name == "pump" and type(value) is bool:
                data = packet(0x1c, value)
            elif name == "ir" and type(value) is int and 0 <= value <= 21:
                data = packet(0x41, bool(value), value, int(4 <= value <= 9))
            else:
                raise ValueError("Invalid CWC command")
            try:
                await self.request(data, 0x43)
                if self.flow_due:
                    await self.sync()
            except asyncio.TimeoutError:
                await self.sync()
                raise ValueError("CWC timeout, state refreshed") from None
            finally:
                if channel:
                    channel.pop("expected", None)
