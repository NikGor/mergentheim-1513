"""Линии чертежа на плоскости уличной стены. Фотография остаётся в местном альбоме."""

from math import cos, sin, pi
from pathlib import Path
import sys
from dimensions import R, GATE, RADIUS, SPRING, EAVE


# Проективная привязка. U от западного угла вдоль фасада. Z вверх от отметки земли.
# Вертикали выправлены. Углы улицы 70 и 891 px. Сход продольных линий около (1270,1180).
def project(x, z):
    t = (x + R) / (2 * R) * 821 / 379
    return (70 + 1270 * t) / (1 + t), 1180 + (280 - z * 1410 / 8.05) / (1 + t)


def stroke(points, colour, dash=""):
    path = " ".join("%.2f,%.2f" % project(*p) for p in points)
    return "".join(
        f'<polyline points="{path}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" {dash}/>'
        for c, w in [("#fffaf3", 7), (colour, 4)]
    )


def guides():
    a = "#00736f"
    s = '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="1438" viewBox="0 0 960 1438">'
    s += stroke([(-R, 8.05), (R, 8.05)], "#bd5627", 'stroke-dasharray="17 10"')
    s += stroke([(-R, 0.323), (-R, EAVE), (R, EAVE), (R, 0.323)], a)
    s += stroke([(-R, 0.323), (R, 0.323)], a, 'stroke-dasharray="10 9"')
    for x, r, z in [(GATE, RADIUS, SPRING), (-2.31, 0.434, 0.776)]:
        path = [(x - r, 0.081)]
        path.extend((x - r * cos(i * pi / 40), z + r * sin(i * pi / 40)) for i in range(41))
        path.append((x + r, 0.081))
        s += stroke(path, a)
    for x, z in [(-R, 0.323), (R, 0.323), (-R, EAVE), (R, EAVE), (GATE, SPRING + RADIUS)]:
        u, v = project(x, z)
        s += f'<circle cx="{u}" cy="{v}" r="7" stroke="white" stroke-width="2.5" fill="{a}"/>'
    return s + "</svg>"


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(guides())
