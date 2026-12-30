"""Площадки перед готовыми ступенями. Отсчёты совпадают с check_threshold."""

import json
import numpy as np
from plan_roads import ROOT
from platz import ost

RELIEF = ROOT / "art/buergerhaeuser/relief"
BATH = json.loads((ROOT / "art/badstuben/city.json").read_text())[0]
POTTER = json.loads((ROOT / "art/hafner/city.json").read_text())
PLOTS = json.loads((RELIEF / "plots.json").read_text())
WEST = [r for r in PLOTS if r["asset"] in ("Last", "Apron")]
MARKET = [r for r in PLOTS if r.get("origin") and -40 < r["origin"][0] < 20 and 78 < r["origin"][1] < 179]


def profiles(rows):
    for row in rows:
        card = json.loads((ROOT / row["source"]).with_suffix(".json").read_text())
        for door in [card, card["service"]] if "service" in card else [card]:
            sill = np.array(door.get("sill", row["sill"]))
            frame = ost.face(row)
            target = row["origin"][2] + door["step"] - 0.001 * np.array(door["approach_mm"])
            yield sill, frame, target


def grid(p, rng, rows, extra=()):
    # Сохраняем шум старой земли вне местных вставок, в том числе посев щебня.
    speck = rng.uniform(-1, 1, len(p))
    points = list(extra)
    for sill, frame, _ in profiles(rows):
        for d in (0.595, 0.29, 0.88, 1.15, 1.45):
            for u in np.linspace(-0.32, 0.32, 17) if d == 0.595 else np.linspace(-0.87, 0.87, 9):
                points.append(sill + frame @ [u, d])
    points = np.array(points)
    keep = np.ones(len(p), bool)
    for q in points:
        keep &= np.square(p - q).sum(axis=1) > 0.029**2
    return np.vstack([p[keep], points]), np.r_[speck[keep], np.zeros(len(points))]


def shape(p, h, top, rows):
    for sill, frame, target in profiles(rows):
        u, d = ((p - sill) @ frame).T
        radius = np.hypot(np.maximum(abs(u) - 0.42, 0), d - 0.595)
        weight = np.clip((0.91 - radius) / 0.72, 0, 1)
        weight = weight**2 * (3 - 2 * weight)
        y = np.interp(u, np.linspace(-0.32, 0.32, 17), target)
        for surface in (h, top):
            surface += (y - surface) * weight


def verify(layers, rows):
    for sill, frame, target in profiles(rows):
        for layer in layers:
            heights = np.array(
                [layer.height(sill + frame @ [u, 0.595]) for u in np.linspace(-0.32, 0.32, 17)]
            )
            error = max(abs(heights - target))
            print("step", sill, "error mm", 1000 * error)
            assert error < 0.0005
