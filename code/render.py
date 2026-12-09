"""3D renders of RSB-1 smart buoy using a shaded polygon mesh (matplotlib painter's algorithm)."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb

res = json.load(open("results.json"))
WL = res["waterline_above_hull_bottom_m"]

faces, cols, alphas = [], [], []

def add(poly, color, alpha=1.0):
    faces.append(np.asarray(poly)); cols.append(to_rgb(color)); alphas.append(alpha)

def cylinder(r, z0, z1, color, n=48, nz=1, caps=True, cx=0, cy=0, alpha=1.0):
    t = np.linspace(0, 2*np.pi, n+1)
    zs = np.linspace(z0, z1, nz+1)
    for k in range(nz):
        for i in range(n):
            p = [(cx+r*np.cos(t[i]), cy+r*np.sin(t[i]), zs[k]), (cx+r*np.cos(t[i+1]), cy+r*np.sin(t[i+1]), zs[k]),
                 (cx+r*np.cos(t[i+1]), cy+r*np.sin(t[i+1]), zs[k+1]), (cx+r*np.cos(t[i]), cy+r*np.sin(t[i]), zs[k+1])]
            add(p, color, alpha)
    if caps:
        for z in (z0, z1):
            for i in range(n):  # split cap into wedges for better depth sorting
                add([(cx, cy, z), (cx+r*np.cos(t[i]), cy+r*np.sin(t[i]), z), (cx+r*np.cos(t[i+1]), cy+r*np.sin(t[i+1]), z)], color, alpha)

def box(cx, cy, z0, lx, ly, lz, color):
    x0, x1, y0, y1, z1 = cx-lx/2, cx+lx/2, cy-ly/2, cy+ly/2, z0+lz
    V = np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]])
    for f in [[0,1,2,3],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]:
        add(V[f], color)

def panel(zc, w=0.55, h=0.40, tilt=30, color="#13294B"):
    # tilted toward +x (south), split into cells for a PV look
    tr = np.radians(tilt)
    nu, nv = 6, 4
    for i in range(nu):
        for j in range(nv):
            pts = []
            for (a, b) in [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]:
                u = -w/2 + w*a/nu; v = -h/2 + h*b/nv
                pts.append((v*np.cos(tr) + 0.04, u, zc + v*np.sin(tr)))
            add(pts, color if (i+j) % 2 else "#1B3A6B")
    # frame back
    add([(-h/2*np.cos(tr)+0.04, -w/2, zc-h/2*np.sin(tr)-0.005), (h/2*np.cos(tr)+0.04, -w/2, zc+h/2*np.sin(tr)-0.005),
         (h/2*np.cos(tr)+0.04, w/2, zc+h/2*np.sin(tr)-0.005), (-h/2*np.cos(tr)+0.04, w/2, zc-h/2*np.sin(tr)-0.005)], "#9AA3AD")

def build(with_sea=False):
    faces.clear(); cols.clear(); alphas.clear()
    # hull with fender band and red Red-Sea stripe
    cylinder(0.50, 0.00, 0.36, "#F4B400", nz=3)
    cylinder(0.505, 0.36, 0.42, "#C62828", caps=False)
    cylinder(0.50, 0.42, 0.50, "#F4B400")
    cylinder(0.52, 0.46, 0.50, "#2B2B2B", caps=False)           # rubber fender
    for a in np.linspace(0, 2*np.pi, 4, endpoint=False):          # lifting eyes
        cylinder(0.02, 0.50, 0.56, "#808890", n=10, cx=0.40*np.cos(a), cy=0.40*np.sin(a))
    box(0, 0, 0.50, 0.30, 0.30, 0.20, "#E9ECEF")                  # electronics enclosure
    box(0, 0, 0.70, 0.32, 0.32, 0.015, "#6C757D")
    cylinder(0.025, 0.715, 1.70, "#B8BEC5", n=16, nz=4)           # mast
    panel(1.35)
    cylinder(0.05, 1.70, 1.78, "#FFB300", n=20)                    # marine lantern
    cylinder(0.035, 1.78, 1.80, "#424242", n=20)
    cylinder(0.008, 1.80, 2.00, "#212121", n=8)                    # LTE/GPS antenna
    # underwater
    cylinder(0.057, -1.50, 0.0, "#5F6B73", n=24, nz=10)           # stem
    cylinder(0.092, -1.00, -0.98, "#90A4AE", n=24)                 # sensor cage rings
    cylinder(0.092, -0.82, -0.80, "#90A4AE", n=24)
    for k, c in enumerate(["#00ACC1", "#43A047", "#8E24AA", "#E53935", "#FB8C00"]):
        a = 2*np.pi*k/5
        cylinder(0.018, -0.98, -0.82, c, n=12, cx=0.075*np.cos(a), cy=0.075*np.sin(a))
    cylinder(0.18, -1.565, -1.50, "#263238", n=40)                 # ballast
    cylinder(0.02, -1.66, -1.565, "#757575", n=10)                 # mooring shackle
    if with_sea:
        L, n = 2.4, 26
        xs = np.linspace(-L, L, n+1)
        for i in range(n):
            for j in range(n):
                xc, yc = (xs[i]+xs[i+1])/2, (xs[j]+xs[j+1])/2
                if xc**2 + yc**2 < 0.52**2:
                    continue
                z = WL + 0.015*np.sin(3*xs[i]) * np.cos(2.5*xs[j])
                shade = 0.5 + 0.5*np.sin(2.2*xc + 1.7*yc)
                c = np.array(to_rgb("#0B6E99"))*(0.85+0.15*shade)
                add([(xs[i], xs[j], z), (xs[i+1], xs[j], z), (xs[i+1], xs[j+1], z), (xs[i], xs[j+1], z)], tuple(np.clip(c,0,1)), 0.55)

def shade_faces(light=np.array([0.5, -0.6, 0.8])):
    light = light/np.linalg.norm(light)
    out = []
    for f, c, a in zip(faces, cols, alphas):
        n = np.cross(f[1]-f[0], f[2]-f[0])
        nn = np.linalg.norm(n)
        n = n/nn if nn > 0 else np.array([0, 0, 1])
        lam = abs(np.dot(n, light))
        k = 0.45 + 0.55*lam
        spec = 0.25*lam**20
        rgb = np.clip(np.array(c)*k + spec, 0, 1)
        out.append((*rgb, a))
    return out

def render(fname, elev, azim, with_sea, bg="white", zlim=(-1.75, 2.05), labels=False, title=None, dpi=220, split=False, lim=1.0):
    build(with_sea)
    fig = plt.figure(figsize=(8, 10), dpi=dpi)
    if isinstance(bg, tuple):     # gradient background
        bax = fig.add_axes([0, 0, 1, 1]); bax.axis("off")
        g = np.linspace(0, 1, 256)[:, None]
        top, bot = np.array(to_rgb(bg[0])), np.array(to_rgb(bg[1]))
        img = top*(1-g[..., None]) + bot*g[..., None]
        bax.imshow(np.repeat(img, 2, axis=1), aspect="auto", extent=[0, 1, 0, 1])
    else:
        fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1], projection="3d")
    ax.set_facecolor((0, 0, 0, 0))
    fc = shade_faces()
    pc = Poly3DCollection(faces, facecolors=fc, edgecolors=fc, linewidths=0.4)
    ax.add_collection3d(pc)
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(*zlim)
    ax.set_box_aspect((2*lim, 2*lim, zlim[1]-zlim[0]))
    ax.view_init(elev=elev, azim=azim)
    ax.set_proj_type("persp", focal_length=0.6)
    ax.axis("off")
    if split:
        from mpl_toolkits.mplot3d import proj3d
        fig.canvas.draw()
        X, Y, _ = proj3d.proj_transform(0, 0, WL, ax.get_proj())
        _, ywl = fig.transFigure.inverted().transform(ax.transData.transform((X, Y)))
        bax = fig.add_axes([0, 0, 1, 1], zorder=-1); bax.axis("off"); bax.set_xlim(0, 1); bax.set_ylim(0, 1)
        g = np.linspace(0, 1, 200)
        sky = [np.array(to_rgb("#EAF6FD"))*(1-t) + np.array(to_rgb("#9FD3EE"))*t for t in g]
        sea = [np.array(to_rgb("#1C7FB0"))*(1-t) + np.array(to_rgb("#06213A"))*t for t in g]
        bax.imshow(np.array(sky)[::-1, None, :].repeat(2, 1), extent=[0, 1, ywl, 1], aspect="auto")
        bax.imshow(np.array(sea)[:, None, :].repeat(2, 1), extent=[0, 1, 0, ywl], aspect="auto")
        ov = fig.add_axes([0, 0, 1, 1], zorder=5, facecolor="none"); ov.axis("off"); ov.set_xlim(0, 1); ov.set_ylim(0, 1)
        xx = np.linspace(0, 1, 600)
        wave = ywl + 0.004*np.sin(xx*60) + 0.002*np.sin(xx*137 + 1)
        ov.fill_between(xx, 0, wave, color="#0E6A99", alpha=0.42, lw=0)
        ov.plot(xx, wave, color="white", lw=1.6, alpha=0.9)
        for k in range(14):   # light caustic streaks
            x0 = np.random.RandomState(k).rand()
            ov.plot([x0, x0 + 0.12], [ywl - 0.01, 0], color="white", alpha=0.05, lw=12)
        ov.text(0.05, ywl + 0.012, "Waterline", color="#0A2540", fontsize=10, alpha=0.8)
        ov.text(0.05, ywl - 0.03, "Red Sea  ρ = 1027 kg/m³", color="white", fontsize=10, alpha=0.85)
    if labels:
        items = [("Marine lantern + LTE/GPS antenna", (0, 0, 1.85)),
                 ("60 W solar panel", (0.1, 0.2, 1.42)),
                 ("IP68 electronics & data logger", (0, 0.15, 0.62)),
                 ("Ø1.0 m HDPE foam-filled float", (0, 0.5, 0.25)),
                 ("Steel stem Ø114 mm", (0, 0.06, -0.45)),
                 ("Sensor cage (T, S, pH, DO, turbidity)", (0, 0.09, -0.90)),
                 ("52 kg ballast disc", (0, 0.18, -1.53)),
                 ("Mooring shackle", (0, 0.02, -1.62))]
        from mpl_toolkits.mplot3d import proj3d
        fig.canvas.draw()
        for txt, (x, y, z) in items:
            X, Y, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
            px, py = ax.transData.transform((X, Y))
            fx, fy = fig.transFigure.inverted().transform((px, py))
            ax2 = fig.add_axes([0, 0, 1, 1], facecolor="none"); ax2.axis("off")
            ax2.set_xlim(0, 1); ax2.set_ylim(0, 1)
            ax2.annotate(txt, xy=(fx, fy), xytext=(0.65, fy), fontsize=12, color="#1A1A1A", va="center",
                         arrowprops=dict(arrowstyle="-", color="#555", lw=0.8))
    if title:
        fig.text(0.05, 0.965, title[0], fontsize=22, weight="bold", color=title[2])
        fig.text(0.05, 0.94, title[1], fontsize=12, color=title[2])
    fig.savefig(fname, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)

if __name__ == "__main__":
    render("render_hero.png", elev=5, azim=-55, with_sea=False, bg="white", split=True, lim=0.75,
           zlim=(-1.75, 2.05), title=("RSB-1  Red Sea Smart Buoy", "Autonomous water-quality monitoring  |  solar powered  |  self-righting", "#0A2540"))

    render("render_studio_labeled.png", elev=8, azim=-35, with_sea=False, bg="white", labels=True,
           title=("RSB-1  General Arrangement", "Total mass 153 kg  |  Ø1.0 m float  |  overall height 3.66 m", "#0A2540"))
    render("render_hero_clean.png", elev=5, azim=-55, with_sea=False, bg="white", split=True, lim=0.75,
           zlim=(-1.75, 2.05), title=None)
