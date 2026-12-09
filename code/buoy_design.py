"""
RSB-1 : Red Sea Smart Buoy - design & hydrostatic stability calculations
Body coordinates: z = 0 at hull bottom, z up (metres, kg, SI units).
"""
import json
import numpy as np
from scipy.optimize import brentq

RHO_SW = 1027.0      # Red Sea surface water density (saltier than open ocean)
RHO_AIR = 1.225
G = 9.81

# ------------------------------------------------------------------
# 1. Components  (name, mass kg, solid shape for buoyancy or None)
#    shape: ("cyl", radius, z_bottom, z_top)  | ("box", lx, ly, z_bottom, z_top)
# ------------------------------------------------------------------
HULL_D, HULL_H = 1.00, 0.50
components = [
    # name,                         mass,  CG z,   displacing shape
    ("Hull - HDPE shell + PU foam",  45.0, 0.250, ("cyl", HULL_D/2, 0.0, HULL_H)),
    ("Battery LiFePO4 12V 60Ah",      7.5, 0.20,  None),   # inside hull well
    ("Electronics enclosure (IP68)",  8.0, 0.60,  None),   # above deck
    ("Mast - aluminium 50 mm",        4.0, 1.20,  None),
    ("Solar panel 60 W",              3.5, 1.35,  None),
    ("LED light + GPS/LTE antenna",   1.0, 1.70,  None),
    ("Stem - steel pipe 114 mm",     17.0, -0.75, ("cyl", 0.057, -1.50, 0.0)),
    ("Sensor cage + 5 sensors",       5.0, -0.90, None),   # open cage, buoyancy neglected (conservative)
    ("Ballast - steel disc 360 mm",  52.0, -1.533,("cyl", 0.18, -1.565, -1.50)),
    ("Mooring pretension (equiv.)",  10.0, -1.57, None),
]

masses = np.array([c[1] for c in components])
zcg = np.array([c[2] for c in components])
M = masses.sum()
KG = (masses * zcg).sum() / M          # measured from hull bottom (can be negative => below hull)

# ------------------------------------------------------------------
# 2. Point-cloud model of all displacing solids (for exact heeled B)
# ------------------------------------------------------------------
def cyl_points(r, z0, z1, h=0.01):
    xs = np.arange(-r + h/2, r, h)
    zs = np.arange(z0 + h/2, z1, h)
    X, Y = np.meshgrid(xs, xs)
    m = X**2 + Y**2 <= r**2
    X, Y = X[m], Y[m]
    pts = np.array([(x, y, z) for z in zs for x, y in zip(X, Y)]) if len(zs) else np.empty((0, 3))
    return pts, h**3

clouds = []
for name, m, z, shp in components:
    if shp is None:
        continue
    _, r, z0, z1 = shp
    h = 0.01 if r > 0.1 else 0.004
    p, dv = cyl_points(r, z0, z1, h)
    clouds.append((p, np.full(len(p), dv)))
P = np.vstack([c[0] for c in clouds])
DV = np.concatenate([c[1] for c in clouds])
V_solid_total = DV.sum()

V_req = M / RHO_SW   # required displaced volume

def submerged(phi_deg, d):
    """Rotate body by heel phi about x-axis, waterline at z_world = d (relative to rotated hull-bottom origin)."""
    phi = np.radians(phi_deg)
    c, s = np.cos(phi), np.sin(phi)
    y = P[:, 1] * c - P[:, 2] * s
    z = P[:, 1] * s + P[:, 2] * c
    mask = z < d
    V = DV[mask].sum()
    if V == 0:
        return 0, 0, 0
    yb = (y[mask] * DV[mask]).sum() / V
    zb = (z[mask] * DV[mask]).sum() / V
    return V, yb, zb

def equilibrium(phi):
    f = lambda d: submerged(phi, d)[0] - V_req
    d = brentq(f, -2.0, 2.0, xtol=1e-5)
    V, yb, zb = submerged(phi, d)
    phi_r = np.radians(phi)
    yg = -KG * np.sin(phi_r)     # G rotated
    GZ = yg - yb                  # righting lever (positive = restoring): B lies on the immersed side
    return d, V, yb, zb, GZ

d0, V0, yb0, KB, _ = equilibrium(0.0)

# ------------------------------------------------------------------
# 3. Upright hydrostatics
# ------------------------------------------------------------------
R = HULL_D / 2
Awp = np.pi * R**2
I_wp = np.pi * R**4 / 4
BM = I_wp / V_req
GM = KB + BM - KG
draft_hull = d0                           # waterline height above hull bottom
freeboard = HULL_H - d0
V_hull_total = Awp * HULL_H
V_app = V_solid_total - V_hull_total
reserve = (V_solid_total - V_req) / V_req * 100
TPC = RHO_SW * Awp / 100                  # kg per cm immersion

# ------------------------------------------------------------------
# 4. GZ curve
# ------------------------------------------------------------------
angles = np.arange(0, 180.1, 2.5)
GZ = np.array([equilibrium(a)[4] for a in angles])
i_max = GZ.argmax()
# area under GZ 0-30 deg (m.rad)
mask30 = angles <= 30
area30 = np.trapezoid(GZ[mask30], np.radians(angles[mask30]))

# ------------------------------------------------------------------
# 5. Wind heeling (storm: 30 m/s gust)
# ------------------------------------------------------------------
U = 25.0   # design storm gust (~50 knots)
Cd = 1.2
z_wl = d0
wind_parts = [  # projected area m2, centroid z (body)
    (HULL_D * freeboard, (HULL_H + d0) / 2),
    (0.30 * 0.20, 0.60),
    (0.05 * 1.00, 1.20),
    (0.55 * 0.40 * np.cos(np.radians(30)), 1.35),   # panel tilted 30 deg
    (0.10 * 0.15, 1.70),
]
A_wind = sum(a for a, _ in wind_parts)
z_wind = sum(a * z for a, z in wind_parts) / A_wind
F_wind = 0.5 * RHO_AIR * Cd * A_wind * U**2
z_lat = (-1.565 + d0) / 2   # centre of lateral resistance ~ mid underwater length
arm = z_wind - z_lat

def wind_heel():
    f = lambda a: RHO_SW * V_req * G * np.interp(a, angles, GZ) - F_wind * arm * np.cos(np.radians(a))
    return brentq(f, 0.0, angles[i_max])
phi_wind = wind_heel()

# ------------------------------------------------------------------
# 6. Motions: natural periods
# ------------------------------------------------------------------
added_heave = (4 / 3) * RHO_SW * R**3          # floating disc approximation
C33 = RHO_SW * G * Awp
T_heave = 2 * np.pi * np.sqrt((M + added_heave) / C33)

# roll inertia about G (point masses + hull/stem distributed approx.)
I_roll = (masses * (zcg - KG)**2).sum()
I_roll += 45.0 * (3 * R**2 + HULL_H**2) / 12     # hull own inertia
I_roll += 17.0 * (1.5**2) / 12                   # stem own inertia
I_roll *= 1.25                                   # +25 % added inertia (typical)
T_roll = 2 * np.pi * np.sqrt(I_roll / (M * G * GM))

results = {
    "total_mass_kg": M,
    "displacement_m3": V_req,
    "waterline_above_hull_bottom_m": d0,
    "freeboard_m": freeboard,
    "KG_m": KG, "KB_m": KB, "BM_m": BM, "GM_m": GM,
    "reserve_buoyancy_pct": reserve,
    "TPC_kg_per_cm": TPC,
    "max_GZ_m": GZ[i_max], "angle_max_GZ_deg": angles[i_max],
    "GZ_area_0_30_mrad": area30,
    "GZ_at_90_m": float(np.interp(90, angles, GZ)),
    "GZ_at_175_m": float(np.interp(175, angles, GZ)),
    "wind_U_ms": U, "wind_area_m2": A_wind, "wind_force_N": F_wind, "wind_heel_deg": phi_wind, "wind_lever_m": arm,
    "wind_heeling_arm0_m": F_wind * arm / (M * G),
    "T_heave_s": T_heave, "T_roll_s": T_roll,
    "payload_capacity_kg_to_half_freeboard": RHO_SW * Awp * freeboard / 2,
}

if __name__ == "__main__":
    print("COMPONENTS")
    for n, m, z, _ in components:
        print(f"  {n:34s} {m:6.1f} kg   zG = {z:+.3f} m")
    print()
    for k, v in results.items():
        print(f"  {k:40s} {v:10.4f}")
    np.savez("gz.npz", angles=angles, GZ=GZ)
    json.dump({k: float(v) for k, v in results.items()}, open("results.json", "w"), indent=2)
    # compact table used by the dashboard
    spec = [("Total mass", "total_mass_kg", "kg", 0), ("Displacement", "displacement_m3", "m³", 3), ("Freeboard", "freeboard_m", "m", 3),
            ("KG (from hull bottom)", "KG_m", "m", 3), ("KB", "KB_m", "m", 3), ("BM", "BM_m", "m", 3), ("GM", "GM_m", "m", 2),
            ("Reserve buoyancy", "reserve_buoyancy_pct", "%", 0), ("Max GZ", "max_GZ_m", "m", 2), ("Angle of max GZ", "angle_max_GZ_deg", "deg", 0),
            ("Wind heel at 25 m/s gust", "wind_heel_deg", "deg", 1), ("Heave natural period", "T_heave_s", "s", 2),
            ("Roll natural period", "T_roll_s", "s", 2), ("Immersion per cm", "TPC_kg_per_cm", "kg/cm", 1)]
    rows = [{"metric": a, "key": b, "value": round(float(results[b]), d) if d else int(round(float(results[b]))), "unit": u} for a, b, u, d in spec]
    meta = [{"label": "buoy_design.py", "value": open(__file__).read(), "type": "code", "lang": "python"}]
    json.dump({"rows": rows, "meta": meta}, open("design.json", "w"))
