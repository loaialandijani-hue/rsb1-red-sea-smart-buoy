"""Engineering side drawing (G, B, M) and GZ stability curve for RSB-1."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

r = json.load(open("results.json"))
gz = np.load("gz.npz")
WL, KG, KB, BM, GM = (r[k] for k in ["waterline_above_hull_bottom_m", "KG_m", "KB_m", "BM_m", "GM_m"])
KM = KB + BM
INK, INK2, GRID = "#1A1A1A", "#5C5C5C", "#E3E3E3"
BLUE, ORANGE = "#257de0", "#f47230"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})

# ---------------------------------------------------------------- side drawing
fig, ax = plt.subplots(figsize=(8, 10), dpi=200)
line = dict(fc="none", ec=INK, lw=1.4)
ax.add_patch(Rectangle((-0.5, 0), 1.0, 0.5, **line))                # hull
ax.add_patch(Rectangle((-0.15, 0.5), 0.30, 0.20, **line))           # enclosure
ax.add_patch(Rectangle((-0.025, 0.715), 0.05, 0.985, **line))       # mast
ax.plot([-0.13, 0.22], [1.27, 1.43], color=INK, lw=3)               # panel (side)
ax.add_patch(Rectangle((-0.05, 1.70), 0.10, 0.08, **line))          # lantern
ax.plot([0, 0], [1.80, 2.00], color=INK, lw=1.4)                    # antenna
ax.add_patch(Rectangle((-0.057, -1.50), 0.114, 1.50, **line))       # stem
ax.add_patch(Rectangle((-0.09, -1.00), 0.18, 0.20, fc="#EEF4FB", ec=INK, lw=1.2, hatch="////"))  # sensors
ax.add_patch(Rectangle((-0.18, -1.565), 0.36, 0.065, fc="#4A4A4A", ec=INK, lw=1.2))  # ballast
ax.plot([0, 0], [-1.66, -1.565], color=INK, lw=2)
# water
ax.axhspan(-1.9, WL, color="#DCEBF7", zorder=-2)
ax.plot([-1.25, 1.6], [WL, WL], color=BLUE, lw=1.6)
ax.text(0.95, WL + 0.03, "DWL", color=BLUE, fontsize=11, weight="bold")
ax.plot([-1.25, 1.6], [0, 0], color=INK2, lw=0.8, ls=(0, (6, 3)))
ax.text(0.55, -0.07, "Ref. line (hull bottom)", color=INK2, fontsize=9)
ax.plot([0, 0], [-1.9, 2.1], color=INK2, lw=0.6, ls=(0, (12, 3, 2, 3)))  # centreline
# G, B, M markers
for name, z, c, txt in [("M", KM, ORANGE, f"M  metacentre  (KM = {KM:+.3f} m)"),
                        ("B", KB, BLUE, f"B  centre of buoyancy  (KB = {KB:+.3f} m)"),
                        ("G", KG, INK, f"G  centre of gravity  (KG = {KG:+.3f} m)")]:
    ax.add_patch(Circle((0, z), 0.035, fc="white", ec=c, lw=2, zorder=5))
    ax.text(0, z, name, ha="center", va="center", fontsize=8, weight="bold", color=c, zorder=6)
    ax.annotate(txt, xy=(0.04, z), xytext=(0.30, z + (0.12 if name == "M" else 0)), va="center", fontsize=10, color=INK,
                ha="left", arrowprops=dict(arrowstyle="-", color=c, lw=1, relpos=(0, 0.5)))
# GM dimension
ax.annotate("", xy=(-0.30, KM), xytext=(-0.30, KG), arrowprops=dict(arrowstyle="<->", color=ORANGE, lw=1.5))
ax.text(-0.33, (KM + KG) / 2, f"GM = {GM:.2f} m", rotation=90, ha="right", va="center", color=ORANGE, weight="bold")
# overall dimensions
def dim_v(x, z0, z1, label):
    ax.annotate("", xy=(x, z0), xytext=(x, z1), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.9))
    ax.text(x - 0.03, (z0 + z1) / 2, label, va="center", ha="right", fontsize=9, color=INK2, rotation=90)
dim_v(-1.05, -1.66, 2.00, "3.66 m overall")
dim_v(-0.70, WL, 0.5, f"freeboard\n{0.5 - WL:.3f} m")
ax.annotate("", xy=(-0.5, 0.62), xytext=(0.5, 0.62), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.9))
ax.text(-0.48, 0.64, "Ø 1.00 m", fontsize=9, color=INK2)
ax.set_xlim(-1.25, 1.6); ax.set_ylim(-1.8, 2.1); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("RSB-1  Side elevation & stability points", loc="left", fontsize=15, weight="bold", color=INK, pad=12)
fig.text(0.06, 0.02, f"Δ = {r['total_mass_kg']:.0f} kg   ∇ = {r['displacement_m3']:.3f} m³   ρ = 1027 kg/m³   "
         f"BM = I/∇ = {BM:.3f} m   GM = KB + BM − KG", fontsize=9, color=INK2)
fig.savefig("drawing_side_GBM.png", bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---------------------------------------------------------------- GZ curve
a, g = gz["angles"], gz["GZ"]
# wind heeling arm (cos law), 25 m/s
arm = r["wind_heeling_arm0_m"]
heel_arm = arm * np.cos(np.radians(a))
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
ax.plot(a, g, color=BLUE, lw=2.2)
ax.plot(a, heel_arm, color=ORANGE, lw=2.0)
ax.plot(a, GM * np.radians(a), color=INK2, lw=1, ls=(0, (4, 3)))
ax.set_ylim(-0.05, 0.95)
ax.text(15, 0.62, "GM·φ (initial slope)", color=INK2, fontsize=9)
ax.text(120, np.interp(120, a, g) + 0.05, "Righting arm GZ", color=BLUE, weight="bold")
ax.text(118, -0.0 + 0.02, "Wind heeling arm, 25 m/s gust", color=ORANGE, weight="bold", ha="left")
ph = r["wind_heel_deg"]
ax.plot([ph], [np.interp(ph, a, g)], "o", ms=8, mfc="white", mec=INK, mew=1.5)
ax.annotate(f"Static heel in storm gust: {ph:.1f}°", xy=(ph, np.interp(ph, a, g)), xytext=(ph + 8, 0.12),
            fontsize=10, arrowprops=dict(arrowstyle="-", color=INK2))
im = int(np.argmax(g))
ax.plot([a[im]], [g[im]], "o", ms=8, mfc="white", mec=BLUE, mew=1.5)
ax.annotate(f"GZmax = {g[im]:.2f} m at {a[im]:.0f}°", xy=(a[im], g[im]), xytext=(a[im] + 6, g[im] + 0.07), fontsize=10,
            arrowprops=dict(arrowstyle="-", color=INK2))
ax.text(158, 0.56, "GZ > 0 up to 180°\n→ self-righting", fontsize=10, color=INK, ha="center")
ax.set_xlim(0, 180); ax.set_xticks(range(0, 181, 30))
ax.set_xlabel("Heel angle φ (deg)"); ax.set_ylabel("Lever arm (m)")
ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
ax.set_title("RSB-1  Static stability curve", loc="left", fontsize=15, weight="bold", color=INK)
fig.text(0.06, -0.02, "Model: hull + stem + ballast as buoyant solids, enclosure and mast neglected. Deck edge immerses at ~35°.", fontsize=8.5, color=INK2)
fig.savefig("gz_curve.png", bbox_inches="tight", facecolor="white"); plt.close(fig)
print("done")
