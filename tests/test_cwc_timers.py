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
            if data[1] == 0x4d:
                self.assertEqual(expected, 0x4b)
                self.assertEqual(data[2], 1)
                self.s["pumpDrive"]["target"] = data[3]
            elif data[1] == 0x1c:
                session._pump_state(bool(data[2]))
            else:
                name = {0x1B: "radiator", 0x40: "case"}[data[1]]
                fan = self.s[name]
                fan.update(on=bool(data[2]), target=data[3] or fan["target"])

        session.request = reply
        self.lc = lc = LiquidCooler.__new__(LiquidCooler)
        lc.cfg = {"cwc_timing": dict(lc_curves.CWC_TIMING, pump_on_delay=0, pump_off_delay=0,
                                     fan_on_delay=0, fan_off_delay=0)}
        lc._temps = []
        lc.cur = (0, 0)
        lc._sample_temp = lambda: None
        lc.target = lambda mode: (60, self.want)
        self.want = 7

    async def tick(self, now, temp=50):
        self.lc._now = lambda: now
        self.session.check_heat(now, temp)
        await self.lc._cwc_tick(self.session)

    async def test_independent_switch_delays_and_cancellation(self):
        cfg = self.lc.cfg["cwc_timing"]
        cfg.update(min_on=0, min_off=0, fan_min_on=0, fan_min_off=0,
                   pump_on_delay=4, pump_off_delay=6, fan_on_delay=2, fan_off_delay=3)
        demand = 60
        self.lc.target = lambda mode: (demand, self.want)
        await self.tick(0)
        await self.tick(2)
        self.assertTrue(self.s["radiator"]["on"])
        self.assertFalse(self.s["pump"])

        await self.tick(4)
        self.assertTrue(self.s["pump"])
        demand = self.want = 0
        await self.tick(5)
        demand, self.want = 60, 7
        await self.tick(7)
        demand = self.want = 0
        await self.tick(8)
        await self.tick(10)
        self.assertTrue(self.s["radiator"]["on"])
        await self.tick(11)
        self.assertFalse(self.s["radiator"]["on"])
        self.assertTrue(self.s["pump"])
        await self.tick(14)
        self.assertFalse(self.s["pump"])

    def test_default_switch_delays_for_old_profiles(self):
        cfg = lc_curves.check_timing({"fan_on_delay": 0})
        self.assertEqual(cfg["fan_on_delay"], 0)
        for key in ("fan_off_delay", "pump_on_delay", "pump_off_delay"):
            self.assertEqual(cfg[key], 30)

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
        self.lc.cfg["cwc_timing"].update(periodic=True, interval=15, duration=3)
        for now, on in ((1, True), (181, False), (901, True), (3601, True)):
            await self.tick(now)
            self.assertEqual(self.s["case"]["on"], on)
            self.assertEqual(self.s["case"]["target"], 50)
            self.assertEqual(self.s["radiator"]["target"], 60)
        self.lc.cfg["cwc_timing"]["periodic"] = False
        await self.tick(3602)
        self.assertFalse(self.s["case"]["on"])

    async def test_hourly_ventilation_without_radiator_demand(self):
        self.lc.cfg["cwc_timing"].update(periodic=True)
        self.lc.target = lambda mode: (0, 0)
        for now, on in ((0, True), (60, False), (3599, False), (3600, True)):
            await self.tick(now)
            self.assertEqual(self.s["case"]["on"], on)
            self.assertFalse(self.s["radiator"]["on"])

    async def test_radiator_hold(self):
        cfg = self.lc.cfg["cwc_timing"]
        cfg.update(fan_min_on=60, fan_min_off=90)
        fan = self.s["radiator"]
        await self.tick(0)
        self.lc.target = lambda mode: (75, 0)
        await self.tick(10)
        self.assertEqual(fan["target"], 75)
        self.lc.target = lambda mode: (0, 0)
        await self.tick(59)
        self.assertTrue(fan["on"])
        self.assertEqual(fan["target"], 30)
        await self.tick(60)
        self.assertFalse(fan["on"])
        self.lc.target = lambda mode: (70, 0)
        await self.tick(149)
        self.assertFalse(fan["on"])
        await self.tick(150)
        self.assertTrue(fan["on"])
        self.assertEqual(fan["target"], 70)
        self.lc.target = lambda mode: (0, 0)
        await self.tick(210)
        await self.tick(211, 95)
        self.assertTrue(fan["on"])
        self.assertEqual(fan["target"], 90)

    async def test_radiator_full_speed_preserves_threshold_and_timers(self):
        cfg = self.lc.cfg["cwc_timing"]
        cfg.update(fan_full=True, fan_min_on=10, fan_min_off=10)
        fan = self.s["radiator"]
        for now, pwm, on in ((0, 29, False), (1, 30, True), (10, 29, True),
                             (11, 29, False), (20, 50, False), (21, 50, True)):
            self.lc.target = lambda mode: (pwm, 0)
            await self.tick(now)
            self.assertEqual(fan["on"], on)
            if on:
                self.assertEqual(fan["target"], fan["maximum"])
        cfg["fan_full"] = False
        await self.tick(22)
        self.assertEqual(fan["target"], 50)

    async def test_pump_curve_and_full_speed(self):
        lc = self.lc
        self.s.update(firmware="1.8.0", pumpDrive=dict(mode="relay_mosfet", minimum=60,
                      maximum=85, ready=True, target=80, applied=0))
        drive = self.s["pumpDrive"]
        curve = lc_curves.check_set(dict(fan=[[20, 0], [100, 100]], pump=[[0, 7]],
                                         pump_pwm=[[20, 0], [60, 60], [100, 100]]))
        lc.cfg.update(curves={"common": curve}, smooth=False, boost_fan=False, boost_pump=False)
        lc.cfg["cwc_timing"].update(min_on=10, min_off=10)
        lc.guard = lc._idle = False
        lc._settled = lc.curve_key = lc._pending = None
        lc.no_temps = lambda: False
        lc.mode_fn = lambda: "office"
        lc.cwc = self.session
        lc.target = LiquidCooler.target.__get__(lc)
        lc._sample_temp = lambda: lc.temp_avg
        lc.temp_avg = 59
        await self.tick(0)
        self.assertFalse(self.s["pump"])
        lc.temp_avg = 60
        await self.tick(1)
        self.assertTrue(self.s["pump"])
        self.assertEqual(drive["target"], 60)
        lc.temp_avg = 72
        await self.tick(2)
        self.assertEqual(drive["target"], 72)
        lc.cfg["cwc_timing"]["pump_full"] = True
        await self.tick(3)
        self.assertEqual(drive["target"], 85)
        lc.temp_avg = 59
        await self.tick(4)
        self.assertTrue(self.s["pump"])
        await self.tick(11)
        self.assertFalse(self.s["pump"])
        lc.temp_avg = 72
        await self.tick(20)
        self.assertFalse(self.s["pump"])
        await self.tick(21)
        self.assertTrue(self.s["pump"])
        self.assertEqual(drive["target"], 85)
        lc.cfg["cwc_timing"]["pump_full"] = False
        await self.tick(22)
        self.assertEqual(drive["target"], 72)
        drive["mode"] = "mosfet"
        lc.cfg["cwc_timing"]["pump_full"] = True
        await self.tick(23)
        self.assertEqual(drive["target"], 72)

    def test_profile(self):
        timing = dict(lc_curves.CWC_TIMING, periodic=True, min_off=240)
        profile = lc_curves.check_behaviour({"cwc_timing": timing})
        self.assertEqual(lc_curves.behaviour_of(profile)["cwc_timing"], timing)
        with self.assertRaises(ValueError):
            lc_curves.check_timing(dict(timing, interval=3, duration=3))
