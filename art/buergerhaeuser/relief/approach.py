"""Земля в стенде. У границы улицы проверяем каждую пробу по месту."""

from functools import lru_cache
import sys, json, os
import numpy as np
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "tools"))
from stadtaufbau import assemble


LANE_ROADS = {
    8: "muehlwehr",
    28: "weikersheim",
    5: "hader",
    23: "rammel",
    25: "funken",
    16: "hader",
}


def road_card(s, card):
    # В прежних пробах на этих улицах высота снята по земле города.
    # Новые получают готовое дорожное полотно из своей записи.
    return s.get("lane_road", 0 if card in (5, 8, 28) else card)


def roads(work, street):
    if street in LANE_ROADS:
        folder = root / "art/strassen" / LANE_ROADS[street]
        return [
            work / "road" / (entry["asset"] + ".glb")
            for entry in json.loads((folder / "city.json").read_text())
        ]
    return [
        work / "road" / (key + ".glb")
        for key in (
            ["Burgstrasse", "BurgKies", "BurgSpuren"]
            if street == 6
            else ["Marktplatz"]
            if street == 1
            else ["OchsenWest", "OchsenKies"]
            if street == 12
            else ["Hafner", "HafnerTor", "HafnerKies", "HafnerBach", "HafnerStand"]
            if street == 2
            else []
        )
    ]


def export_road(work, district):
    folder = work / "road"
    folder.mkdir(exist_ok=True)
    file = root / "art/strassen" / district / "city.json"
    picks = [
        s
        for s in json.loads(file.read_text())
        if district != "anschluss" or s["id"] in ("ochsen_west", "ochsen_kies")
    ]
    for s in assemble.accepted([dict(s, status="accepted") for s in picks]):
        out = folder / (s["asset"] + ".glb")
        source = root / s["source"]
        if out.exists() and out.stat().st_mtime > max(file.stat().st_mtime, source.stat().st_mtime):
            continue
        spec = dict(
            asset=s["asset"],
            kind=s["kind"],
            freeze=True,
            city=True,
            anchors=[],
            collision=s.get("collision", True),
            frame=1,
            scene=s.get("scene", s["asset"]),
        )
        assemble.export(source, out, spec)


@lru_cache
def floor(path):
    return assemble.Model(path).floor("COL_" + path.stem)


def surfaces(work, s, earth):
    local = roads(
        work,
        1
        if s["asset"] in ("Candle", "Herbs")
        else 16
        if s["asset"] in ("Rushlight", "Rawhide")
        else road_card(s, s["street_card"]),
    )
    skins = [floor(local[0])] if local else []
    if s["street_card"] == 12:
        source = work / "road/Ochsengasse.glb"
        if source.exists():
            skins.append(floor(source))
    return [*skins, earth]


def at(skins, pt):
    for surface in skins:
        if len(surface.tree.query(assemble.geo.Point(pt), predicate="dwithin", distance=0.0001)):
            return surface.height(pt)
    raise ValueError(f"Нет земли у порога {pt}")


def entrance(s, axis, work, ground):
    threshold = np.array(s["origin"][:2]) + axis[:, 0] * s["offset"]
    s["door"]["path"][0] = threshold.round(6).tolist()
    s["door"]["path"][1] = (threshold - axis[:, 1] * 1.6).round(6).tolist()
    s["sill"] = s["door"]["path"][0]
    skins = surfaces(work, s, ground)
    delta = s["origin"][2] - np.array(
        [at(skins, threshold + axis @ [x, -0.595]) for x in np.linspace(-0.32, 0.32, 17)]
    )
    if s["asset"] == "Parsley" or ("door_fraction" in s and abs(np.median(delta)) > 0.045):
        # На повороте порог следует отметке проезжей части.
        correction = float(np.median(delta))
        s["origin"][2] -= correction
        delta -= correction
    s["step"] = min(0.068, np.floor((0.089 - delta.max()) * 1000) / 1000)
    assert min(delta) + s["step"] > 0 and s["step"] > 0.015
    s["approach_mm"] = np.round((delta + s["step"]) * 1000, 1).tolist()


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve().parent
    if work.is_relative_to(root):
        raise ValueError("Нужна рабочая папка вне проекта")
    from quarter import LOTS

    plots = {
        entry["id"]: entry["street_card"]
        for entry in json.loads((root / "art/haeuser/stadt.json").read_text())["buildings"]
    }
    plots["ledermarkt-6"] = 16  # Шаг перед лавкой на срезе Hadergasse.
    plots["lateinschule"] = 0  # Погост, за пределами дорожных карт.
    cards = {road_card(LOTS[key], plots[LOTS[key]["id"]]) for key in sys.argv[2:] if key in LOTS}
    if {"BurgAcht", "BurgSechs", "Posthof", "Whorl"} & set(sys.argv[2:]):
        cards.add(6)
    if {"Rushlight", "Rawhide"} & set(sys.argv[2:]):
        cards.add(16)
    districts = dict(LANE_ROADS)
    if {"DrayBarn", "Hayloft", "Haydoor", "Oatstore", "Stanchion"} & set(sys.argv[2:]):
        districts.update({2: "torweg", 12: "anschluss"})
    # Отдельная проба амбаров. Дорогу уже собрали для прогулки,
    # берём её вместе с соседними домами из той же версии города.
    if 6 in cards and all(LOTS.get(k, {}).get("id", "").startswith("barn_") for k in sys.argv[2:]):
        districts[6] = "burg"
    if "LederSechs" in sys.argv[2:] or ("Herbs" in sys.argv[2:] and "abut" in LOTS["Herbs"]):
        cards.add(1)
        districts[1] = "markt"
    for card in cards & districts.keys():
        city = Path(
            os.getenv(
                "VORSCHAU_CITY", Path.home() / ".cache/hohenlohe1380/vorschau/current/game/assets/city"
            )
        )
        folder = root / "art/strassen" / districts[card]
        for entry in json.loads((folder / "city.json").read_text()):
            path = work / "road" / (entry["asset"] + ".glb")
            path.parent.mkdir(exist_ok=True)
            if path.is_symlink():
                path.unlink()
            if not path.exists():
                path.symlink_to((city / (entry["id"] + ".glb")).resolve(strict=True))
    if 25 in cards and any(k in ("Herbs", "Candle") for k in sys.argv[2:]):
        cards.add(1)
    for card, district in ((6, "burg"), (1, "markt"), (2, "torweg"), (12, "anschluss")):
        if card in cards and card not in districts:
            export_road(work, district)
    if 12 in cards:
        path = work / "road/Ochsengasse.glb"
        path.parent.mkdir(exist_ok=True)
        if path.is_symlink():
            path.unlink()
        city = Path(
            os.getenv(
                "VORSCHAU_CITY",
                Path(os.getenv("XDG_CACHE_HOME", Path.home() / ".cache"))
                / "hohenlohe1380/vorschau/current/game/assets/city",
            )
        )
        path.symlink_to((city / "ochsengasse.glb").resolve(strict=True))
