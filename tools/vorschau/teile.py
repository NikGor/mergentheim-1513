"""Две сборки конструктора с деталями и штатными коллизиями, только для прогулки."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HOUSES = ROOT / "art/buergerhaeuser"


def prepare(folder):
    import numpy as np
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        heavy = ROOT / "tools/heavy.sh"
        subprocess.run([heavy, sys.executable, HOUSES / "teile/parts.py", temp], check=True)
        for label in ("Rope", "Turn"):
            for level in range(3):
                path = Path(temp) / f"{label}{level}.npz"
                with np.load(path) as arrays:
                    data = dict(arrays)
                # У нескольких деталей тон доходит до 1,28. Меняем только экспортную копию.
                tone = data["Piece"][..., 0]
                np.minimum(tone, 1.23, out=tone)
                np.savez(path, **data)
        subprocess.run([heavy, "blender", "-b", "--factory-startup", "-t", "3", "--python-exit-code",
                        "1", "-P", HOUSES / "konstruktor/export.py", "--", temp, "Turn", "Rope"], check=True)
        for label in ("Rope", "Turn"):
            (Path(temp) / (label + ".glb")).replace(folder / (label + ".glb"))
