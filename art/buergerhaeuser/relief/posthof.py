"""Почтовый двор. Уличный въезд для воза, коновязь, крюк у двери."""

from section import BOARD, IRON, door
from fixtures import hitch


def passage(p, f, a, b, z, t):
    # Две створки над низкой въездной плитой. Закрыто, как у прочих дворов.
    head = 2.835
    f.beam("clear_stable", a, b, z, head, mat=None)
    f.beam("jamb_rail", a, b, head, t)
    door(p, a, b, head, double=True, workshop=True, step=-0.041)
    if p.lod:
        return
    # Отбойники из твёрдой доски и два нижних навеса.
    mid = (a + b) * 0.5
    for j, (u, v) in enumerate([(a + 0.044, mid - 0.036), (mid + 0.036, b - 0.044)]):
        p.block("kick" + str(j), BOARD, u, v, 0.111, 0.287, 0.086, 0.136)
        x = v if j else u
        p.block("shoe" + str(j), IRON, x - 0.048, x + 0.048, 0.06, 0.36, 0.069, 0.086, grain=(0, 1))


def tether(p):
    hitch(p, 3.54, 12)
    p.block("pin", IRON, 2.117, 2.159, 2.126, 2.169, -0.170, 0.018)
    p.block("hook", IRON, 2.117, 2.159, 2.169, 2.214, -0.170, -0.137, grain=(0, 1))
