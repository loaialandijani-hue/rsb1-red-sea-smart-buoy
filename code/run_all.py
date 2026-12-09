"""Rebuild every result, figure, dataset and the video from scratch (run from this folder)."""
import subprocess, sys
for step in ["buoy_design.py", "render.py", "drawings.py", "sim_motion.py", "sim_telemetry.py", "make_video.py"]:
    print(f"--> {step}", flush=True)
    subprocess.run([sys.executable, step], check=True)
