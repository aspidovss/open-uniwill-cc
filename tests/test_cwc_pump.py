import asyncio
import unittest
from unittest.mock import AsyncMock

from uwccd.cwc import Session


class PumpTelemetry(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.session = Session(None)
        self.session.state.update(capabilities=64, pump=False)
        self.session.sync = AsyncMock()

    def test_sensorless_flow_simulation_flags(self):
        s = self.session
        s.notify(bytes.fromhex("FE 4B 3F 3C 64 50 50 EF"))
        s.notify(bytes.fromhex("FE 32 00 02 EF"))
        self.assertTrue(s.state["flowUnmeasured"])
        self.assertTrue(s.state["flowSimulation"])
        self.assertEqual(s.state["flow"], 2)
        s.flow_due = False
        s.notify(bytes.fromhex("FE 4B 1F 3C 64 50 50 EF"))
        self.assertTrue(s.flow_due)
        self.assertTrue(s.state["pump"])
        self.assertFalse(s.state["flowSimulation"])
        s.notify(bytes.fromhex("FE 32 00 FF EF"))
        self.assertEqual(s.state["flow"], 0xff)

    def test_combined_startup_and_live_limits(self):
        s = self.session
        for pwm in (0, 100, 92, 80):
            s.notify(bytes([254, 75, 15, 60, 100, 80, pwm, 239]))
            self.assertTrue(s.state["pump"])
            self.assertEqual(s.state["pumpDrive"], dict(mode="relay_mosfet", ready=True,
                             minimum=60, maximum=100, target=80, applied=pwm))
        s.notify(bytes.fromhex("FE 4B 0D 41 55 50 00 EF"))
        self.assertFalse(s.state["pump"])
        self.assertEqual(s.state["pumpDrive"]["maximum"], 85)
        self.assertEqual(s.state["pumpDrive"]["minimum"], 65)

    async def test_confirmation(self):
        s = self.session
        async def write(data):
            self.assertEqual(data, bytes.fromhex("FE 1C 01 00 00 00 00 EF"))
            s.notify(bytes.fromhex("FE 43 01 00 00 00 00 EF"))
            self.assertFalse(s.pending[2].done())
            s.notify(bytes.fromhex("FE 4B 0F 3C 64 50 00 EF"))
        s.write = write
        await s.control(dict(channel="pump", value=True))
        self.assertTrue(s.state["pump"])

    async def test_unavailable_can_stop(self):
        s = self.session
        s.notify(bytes.fromhex("FE 4B 0B 3C 64 50 00 EF"))
        with self.assertRaises(ValueError):
            await s.control(dict(channel="pump", value=True))
        async def write(data):
            s.notify(bytes.fromhex("FE 43 01 00 00 00 00 EF"))
        s.write = write
        await s.control(dict(channel="pump", value=False))
        self.assertFalse(s.state["pump"])

    async def test_timeout_readback_without_telemetry(self):
        s = self.session
        s.state["capabilities"] = 0
        s.notify(bytes.fromhex("FE 4B 0F 3C 64 50 00 EF"))
        self.assertIsNone(s.state["pumpDrive"])
        s.write = AsyncMock(side_effect=asyncio.TimeoutError)
        s.sync = AsyncMock(side_effect=lambda: s.notify(bytes.fromhex("FE 43 03 00 00 00 00 EF")))
        await s.control(dict(channel="pump", value=True))
        self.assertTrue(s.state["pump"])
