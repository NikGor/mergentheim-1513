"""Schöntal. Оси L70 и двора оставлены на месте, разбивка корпусов условна (F)."""

import sys, json
from pathlib import Path
from shapely import Polygon, box, LineString, Point

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stadtmodell"))
from plan import read_plan as load_plan

data = json.loads((HERE.parent / "haeuser/stadt.json").read_text())
drive = data["drives"]["schoental"]
yard = next(y for y in data["yards"] if y["id"] == "yard_schoental_1")
pressure = next(f for f in yard["fixtures"] if f["type"] == "press")
site = Polygon(
    next(row for row in load_plan()["L70"] if row.get("id") == "schoental")["subs"][0][0]
).buffer(0)
court = Polygon(yard["polygon"][0])
road = LineString(drive["path"])
carriage = road.buffer(drive["width"] / 2, join_style="mitre", cap_style="flat")
tower = site.intersection(box(-138, -55, -128.6, -40))
chapel = site.intersection(box(-110, -50.5, -95, -40))
cellar = site.intersection(box(-106, -64, -95, -50.5))
bay = box(-129.4, -66.55, -124.56, -57.45)
press = site.intersection(box(-138, -64, -127.6, -55)).union(bay)
gateway = site.difference(tower.union(chapel).union(cellar).union(press)).difference(carriage)
branch = LineString([(-117.5, -63.9), (-126.624, -63.9)])
views = [
    ((-139, -33.5), (-130, -44), 1.995755, 6.45, 69),
    ((-115, -73), (-118.4, -53), 1.765276, 5.75, 66),
]
if __name__ == "__main__":
    print(site.area, court.area, drive)
    print("gate", site.intersection(road).length, "height clearance F 3.65")
    assert not carriage.intersects(tower.union(press).union(chapel).union(cellar))
    assert bay.covers(Point(pressure["at"]).buffer(pressure["radius"]))
    assert court.covers(road.interpolate(1.0, normalized=True))
    for f in yard["fixtures"]:
        assert road.distance(Point(f["at"])) > 1.4 + f["radius"]
        if f["type"] != "press":
            assert branch.distance(Point(f["at"])) > 1.4 + f["radius"]
    print("PASS")
