"""Учебный пролёт из деталей эталонной мельницы. Запуск из корня проекта в Blender."""
from math import tau
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "art/muehlen"))
import build as B
import layout as L


def exercise():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    B.asset = "Pfaffenmuehle"
    scene = B.active = B.scene("01_Exercise", True)
    scene.frame_end = L.TURN
    B.race()
    B.bearings()
    B.wheel()
    B.lantern()
    B.joinery.machine(scene, B.asset)
    B.camera(scene, (-.7, 1.0, -2.14), (12, -20, 8), 18, 1.46)

    axle, gate = scene.objects["AXLE_Wheel"], scene.objects["GATE_Lift"]
    board = scene.objects["SM_Pfaffenmuehle_GateBoard_0"]
    for gap in (0, L.GATE_TRAVEL, L.OPEN):
        gate.location.z = L.BED + gap
        bpy.context.view_layer.update()
        lower = min((board.matrix_world @ v.co).z for v in board.data.vertices)
        assert abs(lower - L.BED - gap) < 1e-5
    tip = scene.objects["SM_Pfaffenmuehle_Float_12"]
    assert abs(L.WZ - L.RADIUS - L.BED - .07) < 1e-6
    for frame in (1, 1 + L.TURN // 4, 1 + L.TURN):
        scene.frame_set(frame)
        assert abs(axle.rotation_euler.x - tau * (frame - 1) / L.TURN) < 1e-5
        if frame == 1:
            origin = tip.matrix_world.translation.copy()
        elif frame == 1 + L.TURN // 4:
            assert tip.matrix_world.translation.y > origin.y + 1.8
        else:
            assert (tip.matrix_world.translation - origin).length < 1e-5
    scene.frame_set(1)
    print("PASS", L.FLOATS, "paddles,", L.TURN, "frames, gate", L.GATE_TRAVEL, "m")


if __name__ == "__main__":
    path = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    if path.exists() or path.suffix != ".blend":
        raise SystemExit("Укажите новое имя файла .blend")
    path.parent.mkdir(parents=True, exist_ok=True)
    exercise()
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
