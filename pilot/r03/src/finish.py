"""Build the offline player and transfer diagnostic stills, after both renders have completed."""

from pathlib import Path
import sys, subprocess

D = Path(__file__).resolve().parents[1]
for f in [138, 168]:
    (D / "proof" / f"Gioco-{f}-Fit.png").write_bytes(
        (D / "fit_frames" / f"f{f:04d}.png").read_bytes()
    )
for name in ["encode", "review"]:
    subprocess.run([sys.executable, str(D / "src" / (name + ".py"))], check=True)
