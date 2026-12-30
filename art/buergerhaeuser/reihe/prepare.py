from row import ROOT, PLAN, House, read, plans, unit, floor
import numpy as np
import sys, json
from pathlib import Path
from stadtaufbau.assemble import Model

out = Path(sys.argv[1])
batch = sys.argv[2]
ground = Model(out / "Ochsengasse.glb").floor("COL_Ochsengasse")
objects = [r for r in read(out / "stage.json") if r["asset"] in ("Ochsengasse", "Ochsengasse45", "Spuren")]
objects[-1]["origin"] = objects[-1]["points"][0][:3]
for key, name in [
    ("house_-1414_614", "Turn"),
    ("house_-1264_634", "Rope"),
    ("house_-1270_410", "Ochsenwirt"),
]:
    q = np.array(plans[key]["outline"])
    o = q[:2].mean(0)
    x, y = unit(q[1] - q[0])
    objects.append(dict(asset=name, origin=[*o, floor(o)], front=[-y, x]))
for i in range(5 if batch == "first" else len(PLAN)):
    obj = read(out / (PLAN[i][1] + ".pose"))
    obj["origin"][2] = ground.height(obj["origin"][:2]) + 0.004
    objects.append(obj)
lane = np.array(read(ROOT / "art/stadtmodell/lanes.json")["streets"]["12"])[::-1]


def point(x, offset, eye):
    y = np.interp(x, *lane.T) + offset
    return [x, ground.height([x, y]) + eye, y]


cameras = []


def frame(label, x, end, side=0, aim=0, h=3.45, angle=62):
    cameras.append([label, point(x, side, 1.65), point(end, aim, h), angle])


if batch == "first":
    frame("firstEast", -138, -120, -0.9, 1, 3.8, 62)
    frame("firstWest", -106, -124, 0.25, -0.2, 3.65, 60)
elif batch in ("full", "street", "repair"):
    frame("east", -137, -118, -1.0, 1.1, 3.83)
    frame("west", -78, -101, 1, -1.15, 3.55)
    frame("middle", -116, -101, -1.6, 2.1, 4.27, 66)
    near, far = np.array(House(12).drive["path"])
    for i, factor in enumerate([-0.108, 0.06, 0.36]):
        a = near + (far - near) * factor
        b = near + (far - near) * (factor + 0.32)
        cameras.append(
            [
                f"drive{i}",
                [*a[:1], ground.height(a) + 1.65, a[1]],
                [*b[:1], ground.height(b) + 1.89, b[1]],
                65,
            ]
        )
    for i, x in enumerate(np.linspace(-141, -79, 10)):
        for j, s in enumerate((-1, 1)):
            direction = 1 if i < 5 else -1
            frame(f"pair{i}{j}", x, x + direction * 8, -s * 1.35, s * 4.85, 4.8, 73)
if batch in ("full", "repair"):
    cameras.append(["neighbours", [-89.95, 2.26, 54.9], [-91.25, 5.66, 63.18], 70])
    gate = House(12)

    def local(x, y, z):
        a, b = gate.origin + gate.axes @ [x, y]
        return [a, ground.height(gate.origin) + z + 0.004, b]

    for i, (x, y, tx, ty, height, angle) in enumerate(
        [
            (-0.62, -4.1, -0.25, 3.8, 2.1, 62),
            (-0.37, 0.45, 1.65, 5.6, 1.74, 64),
            (-1.84, 6.26, 2.81, 6.26, 1.51, 72),
            (0.25, 5.58, 2.65, 3.77, 2.36, 47),
            (-0.71, 9.91, 2.77, 6.46, 1.75, 64),
        ]
    ):
        cameras.append([f"support{i}", local(x, y, 1.65), local(tx, ty, height), angle])
if batch == "threshold":
    cameras.append(["turn", [-111.55, 2.38, 53.42], [-106.98, 1.98, 50.48], 56])
if batch in ("full", "street"):
    if batch == "street":
        cameras = cameras[:3]
    cameras.extend(
        [
            ["turn", [-111.55, 2.38, 53.42], [-106.98, 1.98, 50.48], 56],
            ["spout", [-124.5, 6.6, 55.8], [-124.26, 6.21, 58.13], 39],
            ["towers", [-106.0, 13.0, 47.0], [-106.45, 10.96, 45.21], 64],
            ["sideDoor", [-103.55, 2.3, 65.66], [-107.33, 2.51, 67.1], 70],
            ["entry", [-102.49, 2.30, 56.86], [-103.7, 2.83, 63.53], 65],
            ["entryInside", [-103.13, 2.33, 60.9], [-104.27, 2.79, 67.49], 69],
        ]
    )
track = [point(x, 0, 1.65) for x in np.linspace(-144, -76, 180)]
active = sys.argv[3:]
masks = active if batch == "masks" else []
limits = (
    dict(Vine=[0, 1], Corn=[0, 1])
    if batch == "details"
    else dict(Store=[0, 1])
    if batch == "threshold"
    else {}
)
(out / "scene.json").write_text(
    json.dumps(
        dict(
            objects=objects,
            cameras=cameras,
            track=track,
            active=active,
            masks_only=masks,
            limits=limits,
            batch=batch,
        )
    )
)
