"""Liquid cooler curves (1.6.8): a fan curve and pump steps, one common set plus an optional set per laptop mode,
and named cooler profiles.

    fan curve   [[°C, %], ...]   2..17 points, temperatures rising, duty not falling; linear between points, flat
                                 before the first and after the last point
    pump steps  [[°C, V], ...]   1..4 steps "from this temperature on": 0 (off) / 7 / 8 / 11 V, not falling; below
                                 the first step the pump runs at the first voltage. 0 (off) only as the first level:
                                 e.g. [[0, 0], [40, 7], [70, 11]] starts the pump at 40 °C (it then runs at least the
                                 "pump idle" minimum run time). No 12 V on a curve.

    curves = {"common": {"fan": [...], "pump": [...]}, "office": None | {...}, "gaming": ..., "turbo": ..., "custom": ...}

"Automatic" uses "common"; "Follow the laptop" uses the set of the laptop's mode, or "common" when the mode has none.
"""
import copy
import re

MODE_KEYS = ("office", "gaming", "turbo", "custom")
LAPTOP_MODE_KEY = {0: "office", 1: "gaming", 2: "turbo", 3: "custom"}      # EC operating mode -> key
CURVE_KEYS = ("common",) + MODE_KEYS
PUMP_LEVELS = (0, 7, 8, 11)          # 0 = off (only below the first running step); the default running levels
ALL_VOLTAGES = (7, 8, 11, 12)        # all the cooler firmware knows (pump selector 2, 3, 0, 1); it cannot be asked
DEFAULT_RUNNING = (7, 8, 11)         # without "own pump limits": 12 V is not used (the OEM software never does)


def levels(running=None):
    """Pump levels allowed on a curve: off + the running voltages."""
    return (0,) + tuple(sorted(running or DEFAULT_RUNNING))


def clamp_voltage(v, running=None):
    """A running voltage outside the allowed ones -> the nearest allowed (the next higher one first)."""
    run = sorted(running or DEFAULT_RUNNING)
    if not v or v in run:
        return v
    higher = [x for x in run if x >= v]
    return higher[0] if higher else run[-1]


def clamp_set(cs, running=None):
    """A curve set with every pump step moved into the allowed voltages (steps that become equal are merged)."""
    out, last = [], None
    for t, v in cs["pump"]:
        v = clamp_voltage(v, running)
        if last is not None and v < last:
            v = last
        if out and out[-1][1] == v:
            continue
        out.append([t, v])
        last = v
    return {**cs, "pump": out}


def clamp_curves(curves, running=None):
    c = full(curves)
    return {k: (clamp_set(v, running) if v else v) for k, v in c.items()}
MAX_FAN_POINTS = 17
MAX_PUMP_STEPS = 4

BUILTIN_PROFILES = {
    # Default: the factory steps (the temperature tiers of 1.6.7 and older, as in the original software)
    "default": {"name": "Default", "curves": {
        "common": {"fan": [[20, 25], [54, 25], [55, 50], [69, 50], [70, 75], [84, 75], [85, 90], [100, 90]],
                   "pump": [[0, 8], [70, 11]]}}},
    "quiet": {"name": "Quiet", "curves": {
        "common": {"fan": [[45, 20], [60, 25], [70, 40], [80, 60], [90, 85], [100, 100]],
                   "pump": [[0, 8], [80, 11]]}}},
    "balanced": {"name": "Balanced", "curves": {
        "common": {"fan": [[40, 25], [55, 30], [65, 45], [75, 65], [85, 85], [95, 100]],
                   "pump": [[0, 8], [70, 11]]}}},
    "performance": {"name": "Performance", "curves": {
        "common": {"fan": [[35, 40], [50, 50], [60, 65], [70, 80], [80, 100]],
                   "pump": [[0, 11]]}}},
}
DEFAULT_PROFILE = "default"
# "Behaviour" (Automatic / Follow the laptop / Controller): kept in a cooler profile with the curves since 1.6.11
BEHAVIOUR_KEYS = ("temp_source", "delay_up", "delay_down", "smooth", "pump_idle", "cwc_timing")
TEMP_SOURCES = ("max", "cpu", "gpu")
PUMP_IDLE = {"enabled": False, "off_below": 50, "off_after": 60, "on_above": 55, "on_after": 10, "min_run": 120}


CWC_TIMING = dict(min_on=180, min_off=180, fan_min_on=180, fan_min_off=180,
                  pump_on_delay=30, pump_off_delay=30, fan_on_delay=30, fan_off_delay=30,
                  periodic=False, interval=60, duration=1, pwm=50, pump_full=False, fan_full=False)


def check_timing(values):
    if not isinstance(values, dict):
        raise ValueError("CWC timing")
    out = {**CWC_TIMING, **values}
    if out.keys() != CWC_TIMING.keys() or any(type(out[k]) is not bool for k in ("periodic", "pump_full", "fan_full")):
        raise ValueError("CWC timing")
    for key, low, high in (("min_on", 0, 1800), ("min_off", 0, 1800),
                           ("fan_min_on", 0, 1800), ("fan_min_off", 0, 1800),
                           ("pump_on_delay", 0, 300), ("pump_off_delay", 0, 300),
                           ("fan_on_delay", 0, 300), ("fan_off_delay", 0, 300),
                           ("interval", 2, 60), ("duration", 1, 59), ("pwm", 1, 100)):
        if type(out[key]) is not int or not low <= out[key] <= high:
            raise ValueError(f"{key}: {low}..{high}")
    if out["duration"] >= out["interval"]:
        raise ValueError("CWC duration must be shorter than the interval")
    return out


def _beh(up, down):
    return {"temp_source": "max", "delay_up": up, "delay_down": down, "smooth": True, "pump_idle": dict(PUMP_IDLE), "cwc_timing": dict(CWC_TIMING)}


BUILTIN_BEHAVIOUR = {"default": _beh(10, 30), "quiet": _beh(20, 60), "balanced": _beh(10, 30), "performance": _beh(5, 60)}


def check_idle(pi):
    out = {"enabled": bool(pi["enabled"])}
    for k, lo, hi in (("off_below", 30, 85), ("on_above", 32, 95), ("off_after", 10, 900), ("on_after", 0, 120),
                      ("min_run", 0, 1800)):
        v = int(pi[k])
        if not lo <= v <= hi:
            raise ValueError(f"pump idle {k}: {lo}..{hi}")
        out[k] = v
    if out["on_above"] < out["off_below"] + 2:
        raise ValueError("the pump must restart at least 2 °C above the temperature it stops at")
    return out


def check_behaviour(b, base=None):
    """A (partial) behaviour -> a full, checked one (missing keys from `base`, else the Default profile's)."""
    if not isinstance(b, dict):
        raise ValueError("behaviour: an object expected")
    out = copy.deepcopy(base or BUILTIN_BEHAVIOUR[DEFAULT_PROFILE])
    if "temp_source" in b:
        if b["temp_source"] not in TEMP_SOURCES:
            raise ValueError("temperature source: max / cpu / gpu")
        out["temp_source"] = b["temp_source"]
    for k in ("delay_up", "delay_down"):
        if k in b:
            v = int(b[k])
            if not 0 <= v <= 300:
                raise ValueError("delay 0..300 s")
            out[k] = v
    if "smooth" in b:
        out["smooth"] = bool(b["smooth"])
    if "cwc_timing" in b:
        out["cwc_timing"] = check_timing(b["cwc_timing"])
    if "pump_idle" in b:
        out["pump_idle"] = check_idle({**out["pump_idle"], **(b["pump_idle"] or {})})
    return out


def behaviour_of(cfg):
    return {k: copy.deepcopy(cfg.get(k, BUILTIN_BEHAVIOUR[DEFAULT_PROFILE][k])) for k in BEHAVIOUR_KEYS}
# "Follow the laptop" before 1.6.8: a fixed duty per laptop mode and the pump at 11 V — kept as flat per-mode curves
OLD_LAPTOP_FAN = {"office": 40, "gaming": 60, "turbo": 90, "custom": 90}


def flat(fan, pump=11):
    return {"fan": [[20, int(fan)], [100, int(fan)]], "pump": [[0, int(pump)]]}


def full(curves):
    """All keys present; missing per-mode sets are None."""
    out = {k: None for k in CURVE_KEYS}
    out.update(copy.deepcopy(curves or {}))
    for k, v in out.items():
        if v and v.get("pump") and v["pump"][0][1] == 0 and len(v["pump"]) > 1:
            v["pump"] = drop_off(v["pump"])
    if not out.get("common"):
        out["common"] = copy.deepcopy(BUILTIN_PROFILES[DEFAULT_PROFILE]["curves"]["common"])
    return out


def check_set(s, where="curve", running=None):
    if not isinstance(s, dict):
        raise ValueError(f"{where}: an object with fan and pump expected")
    fan = s.get("fan")
    if not isinstance(fan, list) or not 2 <= len(fan) <= MAX_FAN_POINTS:
        raise ValueError(f"{where}: fan curve needs 2..{MAX_FAN_POINTS} points")
    out_f, last_t, last_d = [], -1, -1
    for p in fan:
        t, d = int(p[0]), int(p[1])
        if not 0 <= t <= 100 or not 0 <= d <= 100:
            raise ValueError(f"{where}: fan point {t} °C / {d} %: 0..100 °C, 0..100 %")
        if t <= last_t:
            raise ValueError(f"{where}: fan curve temperatures must rise")
        if d < last_d:
            raise ValueError(f"{where}: fan duty must not fall with the temperature")
        out_f.append([t, d])
        last_t, last_d = t, d
    pump = s.get("pump")
    if not isinstance(pump, list) or not 1 <= len(pump) <= MAX_PUMP_STEPS:
        raise ValueError(f"{where}: pump curve needs 1..{MAX_PUMP_STEPS} steps")
    out_p, last_t, last_v = [], -1, 0
    for p in pump:
        t, v = int(p[0]), int(p[1])
        if not 0 <= t <= 100:
            raise ValueError(f"{where}: pump step at {t} °C: 0..100 °C")
        allowed = levels(running)
        if v not in allowed:
            raise ValueError(f"{where}: pump voltage " + " / ".join("off (0)" if x == 0 else f"{x}" for x in allowed)
                             + " V (own pump limits change the list)")
        if t <= last_t:
            raise ValueError(f"{where}: pump step temperatures must rise")
        if v < last_v:
            raise ValueError(f"{where}: pump voltage must not fall with the temperature")
        if v == 0 and out_p:
            raise ValueError(f"{where}: the pump can be off only below its first running step")
        out_p.append([t, v])
        last_t, last_v = t, v
    checked = {"fan": out_f, "pump": drop_off(out_p, where)}
    if "pump_pwm" in s:
        points = s["pump_pwm"]
        if not isinstance(points, list) or not 2 <= len(points) <= MAX_FAN_POINTS:
            raise ValueError(f"{where}: pump PWM needs 2..{MAX_FAN_POINTS} points")
        previous_temp, previous_duty = -1, 0
        checked["pump_pwm"] = []
        for point in points:
            if not isinstance(point, (list, tuple)) or len(point) != 2 or any(type(v) is not int for v in point):
                raise ValueError(f"{where}: pump PWM expects integer temperature and duty")
            temp, duty = point
            if not previous_temp < temp <= 100 or not previous_duty <= duty <= 100:
                raise ValueError(f"{where}: pump PWM requires rising temperatures and nondecreasing duty 0..100%")
            checked["pump_pwm"].append([temp, duty])
            previous_temp, previous_duty = temp, duty
    return checked


def drop_off(pump, where="curve"):
    """1.6.8: the pump is switched off by "Stop the pump when it is cool" (the Off point on the chart), not by the
    curve. A leading off step of an older curve is dropped: the first running voltage starts from the beginning."""
    if pump and pump[0][1] == 0:
        if len(pump) == 1:
            raise ValueError(f"{where}: the pump curve needs a running voltage")
        pump = [[0, pump[1][1]]] + [list(p) for p in pump[2:]]
    return pump


def check_curves(curves, base=None, running=None):
    """Merge a partial {key: set | None} into base (validated). "common" cannot be None."""
    out = full(base)
    if not isinstance(curves, dict):
        raise ValueError("curves: an object expected")
    for k, v in curves.items():
        if k not in CURVE_KEYS:
            raise ValueError(f"curves: unknown key {k} ({', '.join(CURVE_KEYS)})")
        if v is None:
            if k == "common":
                raise ValueError("the common curve cannot be removed")
            out[k] = None
        else:
            out[k] = check_set(v, k, running)
    return out


def fan_at(curve, t):
    pts = curve["fan"]
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, d0), (t1, d1) in zip(pts, pts[1:]):
        if t <= t1:
            return round(d0 + (d1 - d0) * (t - t0) / (t1 - t0))
    return pts[-1][1]


def pump_index(curve, t):
    """Index of the pump step for temperature t (0 below the first step)."""
    i = 0
    for k, (t0, _v) in enumerate(curve["pump"]):
        if t >= t0:
            i = k
    return i


def is_flat(curve):
    return len({d for _t, d in curve["fan"]}) == 1 and len({v for _t, v in curve["pump"]}) == 1


def for_mode(curves, laptop_mode):
    """(key, set) used in "Follow the laptop" for the laptop's operating mode."""
    key = LAPTOP_MODE_KEY.get(laptop_mode)
    c = full(curves)
    if key and c.get(key):
        return key, c[key]
    return "common", c["common"]


def from_tiers(tiers):
    """Tiers of 1.6.7 and older -> a curve set that behaves the same (steps become 1 °C ramps)."""
    fan, pump, start = [], [], 0
    for i, tr in enumerate(tiers):
        below = min(int(tr["below"]), 101)
        f = int(tr["fan"])
        p = int(tr["pump"]) or 7                 # "off" is not on a curve (pump idle stops it)
        p = 11 if p == 12 else p                 # 12 V is not on a curve
        lo = max(start, 20)
        hi = min(below - 1, 100)
        if hi < lo:
            continue
        if not fan or fan[-1][0] < lo:
            fan.append([lo, f])
        if hi > lo:
            fan.append([hi, f])
        if not pump or pump[-1][1] != p:
            pump.append([lo, p])
        start = below
    fan = fan[:MAX_FAN_POINTS]
    for k in range(1, len(fan)):                 # the duty may not fall on a curve
        fan[k][1] = max(fan[k][1], fan[k - 1][1])
    for k in range(1, len(pump)):
        pump[k][1] = max(pump[k][1], pump[k - 1][1], key=PUMP_LEVELS.index)
    pump = [p for k, p in enumerate(pump) if k == 0 or p[1] != pump[k - 1][1]][:MAX_PUMP_STEPS]
    if len(fan) < 2:
        fan = [[20, fan[0][1] if fan else 50], [100, fan[0][1] if fan else 50]]
    return check_set({"fan": fan, "pump": pump or [[0, 8]]}, "tiers")


def migrate(cfg, default_tiers, stored=True):
    """liquid.json of 1.6.7 or older (stored): tiers -> common curve; the old "Follow the laptop" duties -> flat
    per-mode curves, so nothing changes after the update. A new install (no liquid.json) starts with the Balanced
    profile and no per-mode curves."""
    if cfg.get("curves"):
        cfg["curves"] = full(cfg["curves"])
        return False
    tiers = cfg.get("tiers")
    if not stored or not tiers:
        common = copy.deepcopy(BUILTIN_PROFILES[DEFAULT_PROFILE]["curves"]["common"])
        cfg["profile"] = DEFAULT_PROFILE
    else:
        try:
            common = from_tiers(tiers)
        except (ValueError, KeyError, TypeError):
            common = copy.deepcopy(BUILTIN_PROFILES[DEFAULT_PROFILE]["curves"]["common"])
        cfg["profile"] = None
    curves = {"common": common}
    if stored:
        for k, f in OLD_LAPTOP_FAN.items():
            curves[k] = flat(f, 11)
        cfg["profile"] = None
    cfg["curves"] = full(curves)
    return True


# -- named cooler profiles -------------------------------------------------------------------------------
ID_RE = re.compile(r"[^a-z0-9]+")


def give_behaviour(cfg):
    """Own profiles saved by 1.6.8–1.6.10 have curves only: they get the Behaviour in use now (it was the one for every
    profile then), so each profile carries its own from here on. Returns how many were changed."""
    n = 0
    for p in cfg.get("profiles") or []:
        if p.get("behaviour"):
            p["behaviour"]["cwc_timing"] = {**CWC_TIMING, **p["behaviour"].get("cwc_timing", {})}
        if not p.get("behaviour"):
            p["behaviour"] = behaviour_of(cfg)
            n += 1
    return n


def bind_behaviour(cfg):
    """The Behaviour was changed: an own profile in use keeps it (it is part of the profile). Returns its id or None."""
    pid = cfg.get("profile")
    if not pid or pid in BUILTIN_PROFILES:
        return None
    p = next((x for x in cfg.get("profiles") or [] if x["id"] == pid), None)
    if p is None or p["curves"] != full(cfg.get("curves")):
        return None                       # curves changed and not saved: the Behaviour waits for Save too
    p["behaviour"] = behaviour_of(cfg)
    return pid


def profiles(cfg):
    """Built-in and user profiles, built-in first."""
    out = [{"id": k, "name": v["name"], "builtin": True, "curves": full(v["curves"]),
            "behaviour": copy.deepcopy(BUILTIN_BEHAVIOUR[k])} for k, v in BUILTIN_PROFILES.items()]
    out += [{"id": p["id"], "name": p["name"], "builtin": False, "curves": full(p["curves"]),
             "behaviour": copy.deepcopy(p.get("behaviour"))}          # None: a profile of 1.6.8 / 1.6.10 (curves only)
            for p in cfg.get("profiles") or []]
    return out


def find(cfg, pid):
    for p in profiles(cfg):
        if p["id"] == pid:
            return p
    raise KeyError(f"cooler profile {pid}")


def modified(cfg):
    pid = cfg.get("profile")
    if not pid:
        return True
    try:
        p = find(cfg, pid)
    except KeyError:
        return True
    return p["curves"] != full(cfg.get("curves")) or bool(p["behaviour"] and p["behaviour"] != behaviour_of(cfg))


def profile_action(cfg, b):
    """apply / save / copy / import / remove / rename -> changes cfg in place, returns the profile id concerned."""
    a = str(b.get("action", ""))
    user = cfg.setdefault("profiles", [])
    if a == "apply":
        p = find(cfg, str(b["id"]))
        cfg["curves"] = copy.deepcopy(p["curves"])
        if p["behaviour"]:                         # the profile's Behaviour comes with its curves
            cfg.update(copy.deepcopy(p["behaviour"]))
        cfg["profile"] = p["id"]
        return p["id"]
    if a in ("copy", "import"):
        name = str(b.get("name") or "").strip()[:40]
        if not name:
            raise ValueError("a name is needed")
        if len(user) >= 20:
            raise ValueError("at most 20 own cooler profiles")
        base = ID_RE.sub("-", name.lower()).strip("-") or "profile"
        pid, n = base, 2
        ids = {p["id"] for p in profiles(cfg)}
        while pid in ids:
            pid, n = f"{base}-{n}", n + 1
        if a == "import":                         # a profile file: {"name": ..., "curves": {"common": ..., ...}}
            cs = b.get("curves")
            if not isinstance(cs, dict) or not cs.get("common"):
                raise ValueError("a cooler profile needs curves with a common curve")
            curves = check_curves(cs, None, ALL_VOLTAGES)
            beh = check_behaviour(b["behaviour"]) if b.get("behaviour") else None
        else:
            curves = full(cfg.get("curves"))
            beh = behaviour_of(cfg)
        user.append({"id": pid, "name": name, "curves": curves, "behaviour": beh})
        if a == "copy":                           # the current curves now are this profile; an import is only added
            cfg["profile"] = pid
        return pid
    pid = str(b.get("id", ""))
    if pid in BUILTIN_PROFILES:
        raise ValueError("a built-in profile cannot be changed — copy it")
    p = next((x for x in user if x["id"] == pid), None)
    if p is None:
        raise KeyError(f"cooler profile {pid}")
    if a == "save":
        p["curves"] = full(cfg.get("curves"))
        p["behaviour"] = behaviour_of(cfg)
        cfg["profile"] = pid
    elif a == "remove":
        user.remove(p)
        if cfg.get("profile") == pid:
            cfg["profile"] = None
    elif a == "rename":
        name = str(b.get("name") or "").strip()[:40]
        if not name:
            raise ValueError("a name is needed")
        p["name"] = name
    else:
        raise KeyError(f"action {a}")
    return pid
