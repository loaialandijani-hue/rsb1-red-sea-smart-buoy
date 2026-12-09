# RSB-1 · Red Sea Smart Buoy

Concept design of a small, solar-powered buoy that monitors water quality in the Red Sea around the clock: temperature, salinity, pH, dissolved oxygen and turbidity at 1 m depth, sent over LTE every 30 minutes.

The project covers the naval-architecture side end to end: hydrostatics, large-angle stability, wind heel, motions in irregular waves and the energy budget. Every number comes from the Python scripts in [`code/`](code).

<p align="center">
  <img src="images/render_hero.png" width="420" alt="RSB-1 floating at its design waterline">
  <img src="images/render_studio_labeled.png" width="420" alt="RSB-1 general arrangement with labelled components">
</p>

> **Note.** This is a design study. Telemetry and wave-response data are **simulated**; no buoy has been built or deployed.

## Key results

| Quantity | Value |
|---|---|
| Total mass (incl. mooring pretension) | 153 kg |
| Float | Ø 1.0 m × 0.5 m, HDPE shell, PU foam filled |
| Draft at hull / freeboard | 0.165 m / 0.335 m |
| KG / KB / BM (from hull bottom) | −0.548 / −0.083 / 0.329 m |
| **Metacentric height GM** | **0.79 m** |
| Max GZ | 0.79 m at 92° |
| Range of positive stability | 0–180° (**self-righting**) |
| Static heel, 25 m/s (≈ 50 kn) gust | 19.5° |
| Natural periods, heave / roll | 1.27 s / 2.43 s |
| Reserve buoyancy | 179 % |
| Energy use / solar yield (clear December day) | ≈ 73 Wh / ≈ 240 Wh per day |
| Battery autonomy without sun | ≈ 10 days (12.8 V 60 Ah LiFePO4) |

## Design

![Side elevation with G, B and M](images/drawing_side_GBM.png)

A wide, shallow float gives a large waterplane (high BM). A 1.5 m steel stem with a 52 kg ballast disc pulls the centre of gravity G **below** the centre of buoyancy B, so the buoy is pendulum-stabilised:

```
GM = KB + BM − KG = −0.083 + 0.329 − (−0.548) = 0.79 m        BM = I_wp / ∇ = (π R⁴ / 4) / ∇
```

The ballast disc also acts as a heave/roll damping plate.

## Stability

![GZ curve](images/gz_curve.png)

The GZ curve comes from a 1 cm point-cloud model of the hull, stem and ballast. At each heel angle, the body is rotated and the waterline is found by bisection so that displacement equals weight. The righting arm is then the horizontal distance between G and the new B. GZ stays positive up to 180°, so the buoy rights itself even after a full capsize. The wind-heeling arm assumes a 25 m/s gust with a drag coefficient of 1.2 on the projected area above water.

## Motions in waves

The wave model is a JONSWAP spectrum (γ = 3.3) for three Red Sea sea states. Heave and roll are each solved as a linear damped oscillator (ζ = 0.15) driven by Froude–Krylov forcing, which is valid because the buoy diameter is much smaller than the wavelength.

| Sea state | Hs (m) | Tp (s) | Heave, significant (m) | Motion relative to surface (m) | Roll, significant (°) | Roll, 3 h max (°) |
|---|---|---|---|---|---|---|
| Moderate | 1.0 | 5.0 | 1.14 | 0.30 | 7.4 | 13.6 |
| Rough | 2.0 | 6.5 | 2.15 | 0.38 | 9.3 | 17.1 |
| Storm | 3.0 | 8.0 | 3.14 | 0.40 | 9.5 | 17.5 |

The heave natural period (1.3 s) is far below Red Sea wave periods (5–8 s). The buoy therefore follows the waves without resonance, and the sensors stay at a nearly constant depth.

## Telemetry & energy (simulated)

<p align="center">
  <img src="images/week-of-data.png" width="380" alt="Simulated week of wave height and turbidity">
  <img src="images/specs.png" width="380" alt="Specification summary">
</p>

`sim_telemetry.py` generates one week of 30-minute readings off Jeddah from typical winter values: daily cycles in dissolved oxygen and pH, plus a storm on 4 December that raises turbidity about five-fold. It also runs a solar/battery energy balance.

A promo video is in [`media/rsb1-promo.mp4`](media/rsb1-promo.mp4).

## Limitations & next steps

- **Slamming risk:** the significant relative motion in a rough sea (≈ 0.38 m) is larger than the hull draft (0.165 m), so the hull bottom will sometimes leave the water. The next iteration should test a deeper draft (more ballast or a taller float).
- **Model fidelity:** the motion model is linear and uncoupled. A panel code (e.g. Capytaine) for added mass and damping, plus a mooring model, would be the next step.
- **Large-angle buoyancy:** the GZ curve ignores the buoyancy of the electronics box and mast, which is conservative above about 34°.
- **Data:** all telemetry is synthetic. Field data from a prototype would replace it.

## Run it

```bash
pip install -r requirements.txt   # make_video.py also needs ffmpeg on your PATH
cd code
python run_all.py      # hydrostatics → renders → drawings → motions → telemetry → video
```

| Script | Output |
|---|---|
| `buoy_design.py` | masses, hydrostatics, GZ curve, wind heel, natural periods → `results.json`, `gz.npz`, `design.json` |
| `render.py` | 3D renders (shaded polygon mesh in matplotlib) |
| `drawings.py` | side elevation with G/B/M, GZ chart |
| `sim_motion.py` | RAOs, spectral statistics, 10-minute time series |
| `sim_telemetry.py` | 7 days of simulated sensor, solar and battery data |
| `make_video.py` | 36 s promo video (PIL + ffmpeg) |

The `data/` folder holds the outputs of the last run.
