"""
RSB-1 wave-response simulation (linear, frequency + time domain).
Sea state: Red Sea wind sea, JONSWAP spectrum. Heave and roll treated as
1-DOF linear oscillators excited by the local wave (long-wave / Froude-Krylov
approximation, valid because buoy D = 1 m << wavelength 40-100 m).
Roll excitation = waterplane Froude-Krylov moment (rho g I_wp x wave slope).
"""
import json
import numpy as np

r = json.load(open("results.json"))
G, RHO = 9.81, 1027.0
M = r["total_mass_kg"]
R = 0.5
AWP = np.pi * R**2
GM = r["GM_m"]
T_HEAVE, T_ROLL = r["T_heave_s"], r["T_roll_s"]
WN_H, WN_R = 2 * np.pi / T_HEAVE, 2 * np.pi / T_ROLL
ZETA_H, ZETA_R = 0.15, 0.15          # damping ratios: radiation + drag of the 360 mm ballast disc acting as a damping plate
BM = r["BM_m"]
ROLL_EXC = BM / GM                   # Froude-Krylov waterplane moment rho*g*I*slope -> quasi-static roll = slope*BM/GM

def jonswap(w, Hs, Tp, gamma=3.3):
    wp = 2 * np.pi / Tp
    s = np.where(w <= wp, 0.07, 0.09)
    a = np.exp(-((w - wp) ** 2) / (2 * s**2 * wp**2))
    S = (5 / 16) * Hs**2 * wp**4 * w**-5 * np.exp(-1.25 * (wp / w) ** 4) * gamma**a
    S *= (1 - 0.287 * np.log(gamma))  # normalisation
    return S

def rao(w, wn, zeta):
    rr = w / wn
    return 1 / np.sqrt((1 - rr**2) ** 2 + (2 * zeta * rr) ** 2), -np.arctan2(2 * zeta * rr, 1 - rr**2)

SEAS = {"moderate": dict(Hs=1.0, Tp=5.0), "rough": dict(Hs=2.0, Tp=6.5), "storm": dict(Hs=3.0, Tp=8.0)}
w = np.linspace(0.3, 6.0, 400)
k = w**2 / G
Hh, Ph = rao(w, WN_H, ZETA_H)                 # heave per wave amplitude
Hr, Pr = rao(w, WN_R, ZETA_R)                 # roll per wave slope (k*a)
rows_rao = [{"omega_rad_s": round(float(a), 4), "period_s": round(float(2*np.pi/a), 3),
             "heave_RAO_m_per_m": round(float(b), 4), "roll_RAO_deg_per_m": round(float(np.degrees(ROLL_EXC * c * kk)), 3),
             "S_moderate_m2s": round(float(jonswap(a, **SEAS["moderate"])), 5),
             "S_rough_m2s": round(float(jonswap(a, **SEAS["rough"])), 5),
             "S_storm_m2s": round(float(jonswap(a, **SEAS["storm"])), 5)}
            for a, b, c, kk in zip(w, Hh, Hr, k)]

# ---------------- statistics per sea state (spectral) ----------------
dw = w[1] - w[0]
stats = []
for name, p in SEAS.items():
    S = jonswap(w, **p)
    m0_eta = np.sum(S) * dw
    m0_h = np.sum(S * Hh**2) * dw
    m0_rel = np.sum(S * np.abs(Hh * np.exp(1j*Ph) - 1) ** 2) * dw  # heave relative to surface
    m0_r = np.sum(S * (ROLL_EXC * Hr * k) ** 2) * dw
    stats.append({"sea_state": name, "Hs_m": p["Hs"], "Tp_s": p["Tp"],
                  "Hs_check_m": round(4*np.sqrt(m0_eta), 2),
                  "heave_sig_m": round(4*np.sqrt(m0_h), 2),
                  "relative_motion_sig_m": round(4*np.sqrt(m0_rel), 3),
                  "roll_sig_deg": round(float(np.degrees(4*np.sqrt(m0_r)) / 2), 1),   # significant single amplitude
                  "roll_max_3h_deg": round(float(np.degrees(np.sqrt(m0_r)) * 3.7), 1)})

# ---------------- time domain, 10 minutes of the rough sea ----------------
rng = np.random.default_rng(7)
p = SEAS["rough"]
wc = np.linspace(0.35, 5.0, 300)
S = jonswap(wc, **p)
amp = np.sqrt(2 * S * (wc[1] - wc[0]))
ph = rng.uniform(0, 2*np.pi, wc.size)
Hhc, Phc = rao(wc, WN_H, ZETA_H)
Hrc, Prc = rao(wc, WN_R, ZETA_R)
kc = wc**2 / G
t = np.arange(0, 600.01, 0.5)
eta = (amp[None] * np.cos(wc[None] * t[:, None] + ph[None])).sum(1)
heave = (amp[None] * Hhc[None] * np.cos(wc[None] * t[:, None] + ph[None] + Phc[None])).sum(1)
roll = np.degrees(ROLL_EXC * (amp[None] * kc[None] * Hrc[None] * np.sin(wc[None] * t[:, None] + ph[None] + Prc[None])).sum(1))
sensor_depth = 1.07 + (eta - heave)          # sensor 1.07 m below still water line follows the buoy
rows_ts = [{"t_s": float(a), "wave_m": round(float(b), 3), "heave_m": round(float(c), 3),
            "roll_deg": round(float(d), 2), "sensor_depth_m": round(float(e), 3)}
           for a, b, c, d, e in zip(t, eta, heave, roll, sensor_depth)]

code = {"label": "sim_motion.py", "value": open(__file__).read(), "type": "code", "lang": "python"}
note = {"label": "Data", "value": "Simulated with a linear model, not measured. Rough sea Hs 2.0 m, Tp 6.5 s, JONSWAP gamma 3.3, seed 7."}
json.dump({"rows": rows_rao, "meta": [code, {"label": "Input", "value": "results.json (hydrostatics)"}]}, open("rao.json", "w"))
json.dump({"rows": stats, "meta": [code, note]}, open("motion_stats.json", "w"))
json.dump({"rows": rows_ts, "meta": [code, note]}, open("motion_ts.json", "w"))

if __name__ == "__main__":
    for s in stats: print(s)
    print("ts: wave std", eta.std().round(3), "Hs~", (4*eta.std()).round(2), "heave std", heave.std().round(3),
          "roll max", np.abs(roll).max().round(1), "sensor depth range", sensor_depth.min().round(3), sensor_depth.max().round(3))
