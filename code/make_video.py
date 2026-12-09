"""RSB-1 promo video, 1080x1350 @30 fps, rendered scene by scene with PIL + ffmpeg."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1350, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "video_build")
os.makedirs(OUT, exist_ok=True)
INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
F = lambda w, s: ImageFont.truetype(INTER.format(w), s)
AR = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
NAVY, NAVY2, SAND, YEL, RED, WHITE = (8, 33, 58), (12, 58, 92), (234, 246, 253), (244, 180, 0), (198, 40, 40), (255, 255, 255)
BLUE, ORANGE, MUTED = (51, 140, 237), (244, 114, 48), (160, 185, 205)

def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

def grad(top, bot, w=W, h=H):
    g = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top)[None, None] * (1 - g) + np.array(bot)[None, None] * g
    return Image.fromarray(np.repeat(arr, w, 1).astype(np.uint8))

def text(d, xy, s, font, fill, alpha=1.0, anchor="la"):
    c = tuple(int(v) for v in fill) + (int(255 * alpha),)
    d.text(xy, s, font=font, fill=c, anchor=anchor)

def encoder(name, n):
    tmp = os.path.join(OUT, f"_{name}.tmp.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    return p, tmp

def render_scene(name, dur, draw_fn, fade_in=0.35, fade_out=0.35):
    n = int(round(dur * FPS))
    p, tmp = encoder(name, n)
    for i in range(n):
        t = i / FPS
        img = draw_fn(t, dur).convert("RGB")
        a = min(1, t / fade_in if fade_in else 1, (dur - t) / fade_out if fade_out else 1)
        if a < 1:
            img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, max(a, 0))
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    assert p.returncode == 0
    os.replace(tmp, os.path.join(OUT, f"{name}.mp4"))

# ---------------------------------------------------------------- scene 1: title over hero render
hero = Image.open(os.path.join(ROOT, "render_hero_clean.png")).convert("RGB")
hero = hero.resize((W, int(hero.height * W / hero.width)), Image.LANCZOS)  # 1080x1350
def s1(t, dur):
    z = 1.0 + 0.06 * t / dur
    im = hero.resize((int(W * z), int(H * z)), Image.LANCZOS)
    ox, oy = (im.width - W) // 2, int((im.height - H) * 0.35)
    im = im.crop((ox, oy, ox + W, oy + H)).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # bottom darkening for text
    g = np.linspace(0, 1, 520)[:, None] ** 1.5
    band = Image.fromarray((np.repeat(g * 235, W, 1)).astype(np.uint8), "L")
    ov.paste(Image.new("RGBA", (W, 520), NAVY + (255,)), (0, H - 520), band)
    a1, a2 = ease((t - 0.4) / 0.8), ease((t - 1.1) / 0.8)
    text(d, (70, H - 300 + 20 * (1 - a1)), "RSB-1", F("Bold", 120), YEL, a1)
    text(d, (70, H - 165 + 20 * (1 - a1)), "Red Sea Smart Buoy", F("SemiBold", 62), WHITE, a1)
    text(d, (72, H - 85), "Autonomous water-quality monitoring", F("Regular", 36), MUTED, a2)
    return Image.alpha_composite(im, ov)

# ---------------------------------------------------------------- scene 2: the problem
bg2 = grad(NAVY, (4, 18, 34))
LINES2 = [("Coral reefs and fish farms in the", WHITE), ("Red Sea change by the hour.", WHITE), ("", WHITE),
          ("Water samples taken from a boat", MUTED), ("once a week miss most of it.", MUTED), ("", WHITE),
          ("RSB-1 measures every 30 minutes,", YEL), ("powered only by the sun.", YEL)]
def s2(t, dur):
    im = bg2.copy().convert("RGBA"); d = ImageDraw.Draw(im)
    y = 380
    for i, (s, c) in enumerate(LINES2):
        if s:
            a = ease((t - 0.25 - 0.32 * i) / 0.5)
            text(d, (80, y + 18 * (1 - a)), s, F("SemiBold", 54), c, a)
        y += 78
    return im

# ---------------------------------------------------------------- scene 3: buoy riding the waves (simulated)
r = json.load(open(os.path.join(ROOT, "results.json")))
G = 9.81
WN_H, WN_R, Z = 2 * np.pi / r["T_heave_s"], 2 * np.pi / r["T_roll_s"], 0.15
EXC = r["BM_m"] / r["GM_m"]
def jonswap(w, Hs=2.0, Tp=6.5, gamma=3.3):
    wp = 2 * np.pi / Tp; s = np.where(w <= wp, 0.07, 0.09)
    return (5/16) * Hs**2 * wp**4 * w**-5 * np.exp(-1.25 * (wp / w)**4) * gamma**np.exp(-((w - wp)**2) / (2 * s**2 * wp**2)) * (1 - 0.287*np.log(gamma))
wc = np.linspace(0.45, 2.4, 60); dw = wc[1] - wc[0]
amp = np.sqrt(2 * jonswap(wc) * dw); kc = wc**2 / G
rng = np.random.default_rng(3); ph = rng.uniform(0, 2*np.pi, wc.size)
dirs = rng.normal(0, 0.15, wc.size)  # slight spreading so the profile is not one sine
def rao(w, wn): rr = w / wn; return 1/np.sqrt((1-rr**2)**2 + (2*Z*rr)**2), -np.arctan2(2*Z*rr, 1-rr**2)
Hh, Ph = rao(wc, WN_H); Hr, Pr = rao(wc, WN_R)
PX = 150.0                      # pixels per metre
X0, Y0 = W / 2, 760             # buoy x, still-water line y
xs_m = (np.arange(0, W + 8, 8) - X0) / PX
T0 = 40.0                        # start time in the record
def surface(x, t): return (amp[:, None] * np.cos(kc[:, None] * x[None] * np.cos(dirs[:, None]) - wc[:, None] * t + ph[:, None])).sum(0)
def heave(t): return float((amp * Hh * np.cos(-wc * t + ph + Ph)).sum())
def roll(t): return float(EXC * (amp * kc * Hr * np.sin(-wc * t + ph + Pr)).sum())   # rad

# buoy parts in body coords (m), z up from hull bottom; drawn after rotation
HULL_BOTTOM_TO_WL = r["waterline_above_hull_bottom_m"]
PARTS = [  # (polygon in metres, colour)
    ([(-0.057, -1.5), (0.057, -1.5), (0.057, 0), (-0.057, 0)], (95, 107, 115)),
    ([(-0.18, -1.565), (0.18, -1.565), (0.18, -1.5), (-0.18, -1.5)], (38, 50, 56)),
    ([(-0.09, -1.0), (0.09, -1.0), (0.09, -0.8), (-0.09, -0.8)], (0, 172, 193)),
    ([(-0.5, 0), (0.5, 0), (0.5, 0.5), (-0.5, 0.5)], YEL),
    ([(-0.505, 0.36), (0.505, 0.36), (0.505, 0.42), (-0.505, 0.42)], RED),
    ([(-0.52, 0.46), (0.52, 0.46), (0.52, 0.5), (-0.52, 0.5)], (43, 43, 43)),
    ([(-0.15, 0.5), (0.15, 0.5), (0.15, 0.7), (-0.15, 0.7)], (233, 236, 239)),
    ([(-0.025, 0.7), (0.025, 0.7), (0.025, 1.7), (-0.025, 1.7)], (184, 190, 197)),
    ([(-0.16, 1.23), (0.18, 1.43), (0.16, 1.47), (-0.18, 1.27)], (19, 41, 75)),
    ([(-0.05, 1.7), (0.05, 1.7), (0.05, 1.78), (-0.05, 1.78)], (255, 179, 0)),
    ([(-0.008, 1.78), (0.008, 1.78), (0.008, 2.0), (-0.008, 2.0)], (33, 33, 33)),
]
def to_px(pts, z, th):
    c, s = np.cos(th), np.sin(th)
    out = []
    for x, y in pts:
        yy = y - HULL_BOTTOM_TO_WL                 # relative to waterline
        X = x * c - yy * s; Y = x * s + yy * c
        out.append((X0 + X * PX, Y0 - (Y + z) * PX))
    return out

sky = grad((214, 238, 251), (164, 214, 240), W, H)
sea = grad((24, 120, 170), (5, 30, 55), W, H)
def s3(t, dur):
    ts = T0 + t * 1.4
    surf = surface(xs_m, ts)
    z, th = heave(ts), roll(ts)
    im = sky.copy().convert("RGBA")
    d = ImageDraw.Draw(im)
    # mooring line
    bx, by = to_px([(0, -1.62)], z, th)[0]
    d.line([(bx, by), (bx + 60, H)], fill=(70, 70, 70, 255), width=3)
    for poly, col in PARTS:
        d.polygon(to_px(poly, z, th), fill=col + (255,))
    # sea (translucent over the submerged part)
    pts = [(x * PX + X0, Y0 - e * PX) for x, e in zip(xs_m, surf)] + [(W, H), (0, H)]
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
    water = sea.copy().convert("RGBA"); water.putalpha(mask.point(lambda v: int(v * 0.72)))
    im = Image.alpha_composite(im, water)
    d = ImageDraw.Draw(im)
    d.line([(x * PX + X0, Y0 - e * PX) for x, e in zip(xs_m, surf)], fill=(255, 255, 255, 230), width=4)
    # sensor marker
    sx, sy = to_px([(0.13, -0.9)], z, th)[0]
    d.ellipse([sx - 7, sy - 7, sx + 7, sy + 7], outline=(255, 255, 255, 255), width=3)
    depth = surface(np.array([(sx - X0) / PX]), ts)[0] - (Y0 - sy) / PX   # metres below the moving surface
    # HUD
    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0)); h = ImageDraw.Draw(hud)
    h.rounded_rectangle([50, 50, W - 50, 250], 24, fill=NAVY + (215,))
    text(h, (90, 80), "SIMULATED ROUGH SEA  ·  Hs 2.0 m  ·  Tp 6.5 s", F("SemiBold", 26), MUTED)
    for i, (lab, val) in enumerate([("Heave", f"{z:+.2f} m"), ("Roll", f"{np.degrees(th):+.1f}°"), ("Sensor depth", f"{depth:.2f} m")]):
        x = 90 + i * 320
        text(h, (x, 130), lab, F("Regular", 28), MUTED)
        text(h, (x, 168), val, F("Bold", 48), WHITE)
    a = ease((t - 0.5) / 0.6)
    h.rounded_rectangle([50, H - 210, W - 50, H - 60], 24, fill=NAVY + (int(200 * a),))
    text(h, (90, H - 185), "It rides the waves, so its sensors", F("SemiBold", 40), WHITE, a)
    text(h, (90, H - 130), "stay about 1 m below the surface.", F("SemiBold", 40), YEL, a)
    return Image.alpha_composite(im, hud)

# ---------------------------------------------------------------- generic chart helper
def chart(d, box, xs, ys, xr, yr, color, prog, width=6):
    x0, y0, x1, y1 = box
    n = max(2, int(len(xs) * prog))
    P = [(x0 + (x - xr[0]) / (xr[1] - xr[0]) * (x1 - x0), y1 - (y - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)) for x, y in zip(xs[:n], ys[:n])]
    d.line(P, fill=color + (255,), width=width, joint="curve")
    return P[-1]

def axes(d, box, yticks, yr, fmt, xlabels=None, xr=None):
    x0, y0, x1, y1 = box
    for v in yticks:
        y = y1 - (v - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)
        d.line([(x0, y), (x1, y)], fill=(255, 255, 255, 40), width=2)
        text(d, (x0 - 16, y), fmt(v), F("Regular", 26), MUTED, anchor="rm")
    if xlabels:
        for v, s in xlabels:
            x = x0 + (v - xr[0]) / (xr[1] - xr[0]) * (x1 - x0)
            text(d, (x, y1 + 22), s, F("Regular", 26), MUTED, anchor="ma")

# ---------------------------------------------------------------- scene 4: stability
gz = np.load(os.path.join(ROOT, "gz.npz")); ga, gg = gz["angles"], gz["GZ"]
bg4 = grad(NAVY, (4, 18, 34))
def s4(t, dur):
    im = bg4.copy().convert("RGBA"); d = ImageDraw.Draw(im)
    text(d, (80, 120), "Self-righting from any angle", F("Bold", 58), WHITE)
    text(d, (80, 200), "Righting lever GZ stays positive all the way to 180°", F("Regular", 32), MUTED)
    box = (160, 400, 1000, 1000)
    axes(d, box, [0, 0.2, 0.4, 0.6, 0.8], (0, 0.9), lambda v: f"{v:.1f} m",
         [(0, "0°"), (45, "45°"), (90, "90°"), (135, "135°"), (180, "180°")], (0, 180))
    p = ease((t - 0.3) / 2.6)
    end = chart(d, box, ga, gg, (0, 180), (0, 0.9), BLUE, p, 7)
    d.ellipse([end[0] - 10, end[1] - 10, end[0] + 10, end[1] + 10], fill=BLUE + (255,))
    a = ease((t - 2.6) / 0.6)
    for i, (lab, val) in enumerate([("GM", f"{r['GM_m']:.2f} m"), ("Max GZ", f"{r['max_GZ_m']:.2f} m"), ("Heel in 50-knot gust", f"{r['wind_heel_deg']:.1f}°")]):
        x = 80 + i * 330
        text(d, (x, 1110), lab, F("Regular", 30), MUTED, a)
        text(d, (x, 1155), val, F("Bold", 60), YEL, a)
    return im

# ---------------------------------------------------------------- scene 5: data story
tel = json.load(open(os.path.join(ROOT, "telemetry.json")))["rows"]
hours = np.arange(len(tel)) / 2.0
turb = np.array([x["turbidity_ntu"] for x in tel]); hs = np.array([x["wave_hs_m"] for x in tel])
def s5(t, dur):
    im = bg4.copy().convert("RGBA"); d = ImageDraw.Draw(im)
    text(d, (80, 120), "One week of live data", F("Bold", 58), WHITE)
    text(d, (80, 200), "Simulated readings off Jeddah, 1–7 December", F("Regular", 32), MUTED)
    p = ease((t - 0.3) / 3.0)
    days = [(24 * i, f"{i+1} Dec") for i in range(0, 7, 2)]
    b1, b2 = (170, 360, 1000, 640), (170, 800, 1000, 1080)
    text(d, (80, 300), "Wave height (m)", F("SemiBold", 32), WHITE)
    axes(d, b1, [0, 1, 2], (0, 2.4), lambda v: f"{v:g}", days, (0, 168))
    chart(d, b1, hours, hs, (0, 168), (0, 2.4), BLUE, p, 5)
    text(d, (80, 740), "Turbidity (NTU)", F("SemiBold", 32), WHITE)
    axes(d, b2, [0, 2, 4], (0, 4.4), lambda v: f"{v:g}", days, (0, 168))
    chart(d, b2, hours, turb, (0, 168), (0, 4.4), ORANGE, p, 5)
    a = ease((t - 3.2) / 0.6)
    text(d, (80, 1180), f"Storm on 4 Dec: turbidity up {turb.max() / np.median(turb):.0f}×", F("Bold", 46), YEL, a)
    return im

# ---------------------------------------------------------------- scene 6: key numbers
CARDS = [("153 kg", "total mass"), ("Ø 1.0 m", "foam-filled float"), ("5 sensors", "T · salinity · pH · DO · turbidity"),
         ("60 W", "solar panel"), ("~10 days", "on battery without sun"), ("LTE + GPS", "data every 30 min")]
def s6(t, dur):
    im = bg4.copy().convert("RGBA"); d = ImageDraw.Draw(im)
    text(d, (80, 120), "Specs at a glance", F("Bold", 58), WHITE)
    for i, (big, small) in enumerate(CARDS):
        a = ease((t - 0.3 - 0.25 * i) / 0.5)
        cx, cy = 80 + (i % 2) * 470, 280 + (i // 2) * 330
        d.rounded_rectangle([cx, cy + 20 * (1 - a), cx + 440, cy + 290 + 20 * (1 - a)], 28, fill=NAVY2 + (int(255 * a),))
        text(d, (cx + 36, cy + 70 + 20 * (1 - a)), big, F("Bold", 64), YEL, a)
        text(d, (cx + 36, cy + 170 + 20 * (1 - a)), small, F("Regular", 25 if len(small) > 22 else 32), WHITE, a)
    return im

# ---------------------------------------------------------------- scene 7: outro
def s7(t, dur):
    im = bg4.copy().convert("RGBA"); d = ImageDraw.Draw(im)
    a, b = ease((t - 0.2) / 0.6), ease((t - 0.8) / 0.6)
    text(d, (W / 2, 560), "RSB-1", F("Bold", 140), YEL, a, anchor="mm")
    text(d, (W / 2, 680), "Red Sea Smart Buoy", F("SemiBold", 56), WHITE, a, anchor="mm")
    text(d, (W / 2, 750), "Concept design · stability · motion · telemetry", F("Regular", 32), MUTED, a, anchor="mm")
    return im

SCENES = [("s1", 4.0, s1), ("s2", 5.0, s2), ("s3", 9.0, s3), ("s4", 5.0, s4), ("s5", 5.0, s5), ("s6", 4.5, s6), ("s7", 4.0, s7)]

if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "stills":
        for name, dur, fn in SCENES:
            fn(dur * 0.8, dur).convert("RGB").save(os.path.join(OUT, f"still_{name}.jpg"), quality=88)
        sys.exit()
    for name, dur, fn in SCENES:
        render_scene(name, dur, fn, fade_in=0.0 if name == "s1" else 0.35)
        print("rendered", name, flush=True)
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", "-movflags", "+faststart", os.path.join(OUT, "_RSB-1 Smart Buoy.tmp.mp4")], check=True)
    os.replace(os.path.join(OUT, "_RSB-1 Smart Buoy.tmp.mp4"), os.path.join(OUT, "RSB-1 Smart Buoy.mp4"))
    print("done")
