import unittest
from unittest.mock import AsyncMock

from uwccd import cwc, lc_curves
from uwccd.watercooler import LiquidCooler


class CwcTimers(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.session = session = cwc.Session(None)
        session.ready = True
        session.sync = AsyncMock()
        self.s = session.state
        self.s.update(connected=True, pump=False)
        for name, maximum in (("case", 80), ("radiator", 90)):
            self.s[name] = dict(minimum=30, maximum=maximum, auto=False,
                                on=False, available=True, target=50)
        session.select_mode("auto")

        async def reply(data, expected):
            if data[1] == 0x1c:
                session._pump_state(bool(data[2]))
            else:
                name = {0x1B: "radiator", 0x40: "case"}[data[1]]
                fan = self.s[name]
                fan.update(on=bool(data[2]), target=data[3] or fan["target"])

        session.request = reply
        self.lc = lc = LiquidCooler.__new__(LiquidCooler)
        lc.cfg = {"cwc_timing": dict(lc_curves.CWC_TIMING)}
        lc._temps = []
        lc.cur = (0, 0)
        lc._sample_temp = lambda: None
        lc.target = lambda mode: (60, self.want)
        self.want = 7

    async def tick(self, now, temp=50):
        self.lc._now = lambda: now
        self.session.check_heat(now, temp)
        await self.lc._cwc_tick(self.session)

    async def test_pump_limits_and_heat(self):
        await self.tick(0)
        self.want = 0
        await self.tick(179)
        self.assertTrue(self.s["pump"])
        await self.tick(180)
        self.assertFalse(self.s["pump"])
        self.want = 7
        await self.tick(359)
        self.assertFalse(self.s["pump"])
        await self.tick(360)
        self.assertTrue(self.s["pump"])
        self.want = 0
        await self.tick(540)
        self.assertFalse(self.s["pump"])
        await self.tick(541, 95)
        self.assertTrue(self.s["pump"])
        self.assertEqual(self.s["case"]["target"], 80)
        self.assertEqual(self.s["radiator"]["target"], 90)

    async def test_manual_restore_and_hysteresis(self):
        self.session.select_mode("manual")
        self.s["case"].update(on=True, target=45)
        await self.tick(0, 96)
        await self.tick(1, 84)
        await self.tick(30, 85)
        await self.tick(31, 83)
        await self.tick(60, 83)
        self.assertTrue(self.s["pump"])
        await self.tick(61, 83)
        self.assertFalse(self.s["pump"])
        self.assertFalse(self.s["radiator"]["on"])
        self.assertEqual(self.s["case"]["target"], 45)
        self.assertTrue(self.s["case"]["on"])

    async def test_periodic_independent(self):
        await self.tick(0)
        self.assertFalse(self.s["case"]["on"])
        self.lc.cfg["cwc_timing"].update(periodic=True)
        for now, on in ((1, True), (181, False), (901, True), (3601, True)):
            await self.tick(now)
            self.assertEqual(self.s["case"]["on"], on)
            self.assertEqual(self.s["case"]["target"], 50)
            self.assertEqual(self.s["radiator"]["target"], 60)
        self.lc.cfg["cwc_timing"]["periodic"] = False
        await self.tick(3602)
        self.assertFalse(self.s["case"]["on"])

    def test_profile(self):
        timing = dict(lc_curves.CWC_TIMING, periodic=True, min_off=240)
        profile = lc_curves.check_behaviour({"cwc_timing": timing})
        self.assertEqual(lc_curves.behaviour_of(profile)["cwc_timing"], timing)
        with self.assertRaises(ValueError):
            lc_curves.check_timing(dict(timing, interval=3, duration=3))
