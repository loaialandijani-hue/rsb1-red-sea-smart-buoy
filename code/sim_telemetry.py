"""
RSB-1 simulated telemetry: 7 days of 30-minute readings off Jeddah (Dec 2026).
SIMULATED DATA for demonstration, built from typical Red Sea winter values;
not measurements. Includes a solar/battery energy balance.
"""
import json
from datetime import datetime, timedelta, timezone
import numpy as np

rng = np.random.default_rng(42)
TZ = timezone(timedelta(hours=3))
t0 = datetime(2026, 12, 1, 0, 0, tzinfo=TZ)
n = 7 * 48
times = [t0 + timedelta(minutes=30 * i) for i in range(n)]
h = np.array([t.hour + t.minute / 60 for t in times])
day = np.arange(n) / 48.0

# --- sea state: calm, rough northerly event on day 4 (Dec 4) ---
event = np.exp(-((day - 3.6) / 0.35) ** 2)
hs = 0.55 + 0.15 * np.sin(2 * np.pi * day / 1.0 - 1) + 1.5 * event + rng.normal(0, 0.04, n)
hs = np.clip(hs, 0.2, None)

# --- water quality at 1 m depth ---
diurnal = lambda peak, width=24: np.cos(2 * np.pi * (h - peak) / width)
temp = 26.6 - 0.08 * day + 0.35 * diurnal(15) - 0.5 * event + rng.normal(0, 0.04, n)
sal = 39.35 + 0.03 * np.sin(2 * np.pi * day / 3) + 0.08 * event + rng.normal(0, 0.015, n)
do = 6.35 + 0.35 * diurnal(16) + 0.25 * event + rng.normal(0, 0.05, n)
ph = 8.07 + 0.025 * diurnal(16) + rng.normal(0, 0.006, n)
turb = 0.7 + 3.0 * event + np.abs(rng.normal(0, 0.12, n))

# --- energy balance: 60 W panel, 12.8 V 60 Ah LiFePO4 (768 Wh) ---
sun = np.clip(np.sin(np.pi * (h - 6.5) / 11.2), 0, None)       # sunrise ~06:30, sunset ~17:40
cloud = np.ones(7); cloud[3] = 0.35; cloud[4] = 0.8              # overcast during the event
solar_w = 60 * 0.60 * sun ** 1.2 * cloud[(day).astype(int)] * (1 + rng.normal(0, 0.03, n))
solar_w = np.clip(solar_w, 0, None)
night = sun == 0
load_w = 1.8 + 0.6 + 1.2 * night + rng.normal(0, 0.05, n)       # logger+sensors, LTE average, lantern at night
cap_wh = 768.0
soc = np.empty(n); e = 0.80 * cap_wh
for i in range(n):
    e += (0.92 * solar_w[i] - load_w[i]) * 0.5
    e = min(e, cap_wh)
    soc[i] = e / cap_wh * 100

rows = [{
    "time": t.isoformat(timespec="minutes"),
    "temp_c": round(float(a), 2), "salinity_psu": round(float(b), 2), "ph": round(float(c), 3),
    "do_mg_l": round(float(d), 2), "turbidity_ntu": round(float(e_), 2), "wave_hs_m": round(float(f), 2),
    "solar_w": round(float(g), 1), "load_w": round(float(l), 2), "battery_soc_pct": round(float(s), 1),
} for t, a, b, c, d, e_, f, g, l, s in zip(times, temp, sal, ph, do, turb, hs, solar_w, load_w, soc)]

meta = [{"label": "sim_telemetry.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
        {"label": "Data", "value": "SIMULATED, not measured: typical Red Sea winter values off Jeddah, 1-7 Dec 2026, seed 42."}]
json.dump({"rows": rows, "meta": meta}, open("telemetry.json", "w"))

if __name__ == "__main__":
    daily_solar = solar_w.reshape(7, 48).sum(1) * 0.5
    daily_load = load_w.reshape(7, 48).sum(1) * 0.5
    print("daily solar Wh", daily_solar.round(0), "daily load Wh", daily_load.round(0))
    print("SOC min/max", soc.min().round(1), soc.max().round(1), "autonomy days (no sun)", round(cap_wh / daily_load.mean(), 1))
    print("turb max", turb.max().round(2), "hs max", hs.max().round(2))
