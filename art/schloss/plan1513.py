"""Проверка plan-1513.json и два листа наложения. Запуск из корня с -B.

По умолчанию только обмер. --sheets [фрагмент.tif] записывает оба листа.
Без имени файла DOP20 читается по адресу из JSON. Остальные данные локальные.
"""
import argparse
import io
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import abgleich as mapcheck
import stadtplan as city

PLAN = json.loads((HERE / "plan-1513.json").read_text())
C = PLAN["contours"]
R = PLAN["routes"]
G = {key: (Polygon(row["outline"], row.get("holes", [])) if "outline" in row
           else LineString(row["path"])) for key, row in C.items()}
WALLS = [key for key, row in C.items() if row["role"] == "wall"]
EAST = "schloss-east"
OUTER = "schlosstor"
INNER = "inneres-tor"


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def buildings():
    if not (city.CACHE / "v_al_gebaeude.gml").is_file():
        raise FileNotFoundError("Нужен локальный кеш ALKIS от tools/stadtplan.py")
    modern = {a["gml_id"][11:]: polys[0] for a, polys in city.features("v_al_gebaeude")}
    svg = city.OUT.read_text()
    layers = {k: list(mapcheck.ringe(svg, k)) for k in ("L50", "L70")}
    area = box(20, -112, 155, 20)
    old = [p for k, p in layers["L50"] + layers["L70"]
           if p.intersects(area) and k not in {*C, "schlosskapelle", "innerer-schlosshof"}]
    return modern, old


def wall_strip(key):
    return G[key].buffer(C[key]["width"] / 2, cap_style="flat", join_style="mitre")


def clearance(key):
    a, b = np.array(C[key]["axis"])
    t = unit(b - a)
    return LineString([a - 1.0*t, b + 1.0*t]).buffer(C[key]["width"]/2, cap_style="flat")


def topology(modern):
    for key, row in C.items():
        assert G[key].is_valid and G[key].is_simple, key
        vertices = row.get("outline", row.get("path"))
        assert len(set(map(tuple, vertices))) == len(vertices), key
        assert row["level"] in ("A", "B", "C", "F") and row["basis"] and row["excluded"]
        assert row["refs"] and set(row["refs"]) <= PLAN["sources"].keys()
    parts = [G[k] for k in C["schloss"]["parts"]]
    ring = unary_union(parts)
    assert ring.equals(G["schloss"]) and len(ring.interiors) == 1
    assert Polygon(ring.interiors[0]).equals(G["innerer-schlosshof"])
    assert abs(sum(p.area for p in parts) - ring.area) < 1e-6
    assert G["west"].contains(G["blaeserturm"])
    assert G["innerer-schlosshof"].contains(G["bergfried"])
    assert G[INNER].intersection(ring.difference(G["northeast"])).area == 0
    assert len(sh.get_parts(ring.difference(G[INNER]))) == 1
    assert G[INNER].intersects(G["innerer-schlosshof"])
    assert G["burggraben"].disjoint(ring)
    assert G["burggraben"].intersection(G[OUTER]).area < .001
    assert G["burggraben"].buffer(.001).covers(G["burgbruecke"])
    assert G[OUTER].hausdorff_distance(modern["fkpaK"]) < .02  # четыре угла, фасады спрямлены
    print(f"Кольцо {ring.area:.1f} м², двор {G['innerer-schlosshof'].area:.1f} м²")
    for n, ids in enumerate([["fkpaU"], ["fkpb1", "fkpb2"], ["fkpaY"]], 1):
        p = G[f"wirtschaft-{n}"]
        fraction = p.intersection(unary_union([modern[k] for k in ids])).area / p.area
        assert fraction > .95
        print(f"Хоздвор {n} на следе ALKIS {fraction:.1%}")
    # Две наружные стены приходят к разным граням Burggassentor.
    data = ROOT / "art/stadtbefestigung/construction/towers.json"
    registry = json.loads(data.read_text())
    towers = {r["id"]: Polygon(r["outline"]) for r in registry["towers"] + registry["gates"]}
    bur = towers["burggassentor"]
    city_axis = LineString(city.WALL[2:6])
    start = Point(C["schlossmauer"]["path"][0])
    assert start.distance(city_axis) < .001
    assert C["stadtmauer-16"]["path"][0] == list(city.WALL[2])
    assert C["schlossmauer-nordwest"]["path"][0] == C["stadtmauer-16"]["path"][-1]
    assert C["schlossmauer-nordwest"]["path"][-1] == C["schlosswehrgang"]["path"][0]
    assert C["schlossmauer-stadt"]["path"][0] == C["schied-bank"]["path"][-1]
    wall = unary_union([wall_strip(k) for k in WALLS])
    assert wall.intersection(G["burggraben"]).area < .00001
    bank_end = LineString(wall_strip("schlossmauer-stadt").exterior.coords)
    assert bank_end.intersection(G["burggraben"].boundary.buffer(.00001)).length > 1.199
    assert wall.disjoint(wall_strip("graben-schloss"))
    shared = LineString([*city.WALL[8:1:-1], C["stadtmauer-16"]["path"][-1]])
    stone = shared.buffer(.8, cap_style="flat", join_style="mitre")
    for key in ("turm-1", "turm-16"):
        face = towers[key]
        contact = face.boundary.intersection(stone.boundary.buffer(.00001)).length
        print(f"{key} примыкание к городской стене {contact:.3f} м")
        assert contact > 4.49 and face.intersection(stone).area < .00001
    for key, end, face in [
        ("schlossmauer", -1, G[EAST]), ("schlossmauer-ost-sued", 0, G[EAST]),
        ("schlosswehrgang", -1, G[OUTER]), ("schlossmauer-tor", 0, G[OUTER]),
        ("schlossmauer-tor", -1, ring), ("schlossmauer-stadt", -1, bur),
        ("schlossmauer-ost-sued", -1, bur)]:
        p = Point(G[key].coords[end])
        gap = face.boundary.distance(p)
        print(f"{key} стык {1000*gap:.2f} мм")
        assert gap < .01
    assert wall.disjoint(clearance(OUTER)) and wall.disjoint(clearance(EAST))
    # Сечение из расчёта каменной стены, до края проёма 1,55 от оси.
    t = np.array(PLAN["connections"]["burggassentor"]["east_cut"])
    assert wall.disjoint(LineString([np.array(bur.centroid.coords[0]) + t*i
                                     for i in (-6, 6)]).buffer(1.55, cap_style="flat"))
    for key in ("wirtschaft-1", "wirtschaft-2", "wirtschaft-3"):
        assert wall.disjoint(G[key]) and wall_strip("graben-schloss").disjoint(G[key])
    return towers


def route(keys):
    segments = []
    for key in keys:
        for nodes in R["segments"][key]:
            p = np.array(nodes)
            if segments:
                assert np.allclose(segments[-1][-1], p[0])
            if len(p) == 4:
                t = np.linspace(0, 1, 501)[:, None]
                p = ((1-t)**3*p[0] + 3*t*(1-t)**2*p[1] + 3*t*t*(1-t)*p[2] + t**3*p[3])
            segments.append(p)
    return LineString(np.vstack(segments))


def cart(old, modern):
    solid = [G[OUTER] - clearance(OUTER), G[EAST] - clearance(EAST),
             G["schloss"] - G[INNER], G["bergfried"], *[wall_strip(k) for k in WALLS]]
    solid.extend(G[f"wirtschaft-{i}"] for i in range(1, 4))
    for water, key in [("burggraben", "burgbruecke"), ("graben-schloss", "schloss-footbridge")]:
        deck = G[key]
        ditch = G[water] if water == "burggraben" else wall_strip(water)
        solid.append(ditch - deck.buffer(.00001))  # округление координат на линии устоя
        # Парапеты по длинным кромкам. Проезд открыт с обоих торцов.
        for a, b in [(0, 1), (2, 3)]:
            edge = LineString([deck.exterior.coords[a], deck.exterior.coords[b]])
            solid.append(edge.buffer((C[key]["width"] - C[key]["clear_width"])/2, cap_style="flat"))
    solid.extend(old)
    solid.extend(p for p in modern.values() if p.centroid.x < 148 and p.intersects(box(22,-106,153,15)))
    obstacles = unary_union(solid)
    for key in ("burgbruecke", INNER, "schloss-footbridge"):
        pad = Polygon(C[key]["clear_area"])
        assert abs(pad.area - 64) < .001 and pad.disjoint(obstacles), key
    print("Три площадки 8 × 8 м свободны")
    for k in (OUTER, INNER, EAST):
        a, b = np.array(C[k]["axis"])
        u = unit(b-a)
        if k == EAST:
            a, u = b, -u
        approach = LineString([a-.01*u, a-8.01*u]).buffer(1.2, cap_style="flat")
        assert approach.disjoint(obstacles), k
        print(f"{k} свободно 8 × 2,4 м перед порогом")
    print(f"Deutschordenplatz 5 до ворот {modern['fkp2J'].distance(G[OUTER]):.2f} м")
    for name, keys in R["itinerary"].items():
        trace = route(keys)
        assert trace.is_simple
        spec = R["cart"]
        s = np.linspace(0, trace.length, int(np.ceil(trace.length/.05))+1)
        def at(ds):
            return sh.get_coordinates(sh.line_interpolate_point(trace, np.clip(s+ds, 0, trace.length)))
        u = unit(at(spec["chord"]/2) - at(-spec["chord"]/2))
        v = u[:, ::-1]*[-1, 1]
        a, b = spec["length"]/2*u, spec["width"]/2*v
        corners = np.stack([-a-b, a-b, a+b, -a+b], axis=1) + at(0)[:,None,:]
        carts = sh.polygons(corners)
        distances = sh.distance(carts, obstacles)
        worst = np.argmin(distances)
        print(f"{name} путь {trace.length:.2f} м, {len(s)} поз, запас {distances[worst]:.3f} м",
              at(0)[worst].round(2))
        assert distances.min() > .1
        for key in ([OUTER, INNER] if name == "burgstrasse" else [EAST, INNER]):
            assert all(trace.distance(Point(p)) < .001 for p in C[key]["axis"])


def visibility(old, modern):
    # Доля западной грани, лучи к которой не задевают дома. Башня встроена в крыло.
    a, b = np.array(C["blaeserturm"]["outline"])[[2, 3]]
    target = np.linspace(a, b, 201)
    axis = np.array(R["axis_burgstrasse"])
    xs = np.arange(30, 148.01, .5)
    eyes = np.column_stack([xs, np.interp(xs, *axis.T)])
    rays = sh.linestrings(np.stack(np.broadcast_arrays(eyes[:,None,:], target[None,:,:]), axis=2))
    for name, houses in [("L50 + L70", old), ("ALKIS", modern.values())]:
        block = unary_union([p for p in houses if p.intersects(box(25,-38,165,14))]
                            + [wall_strip(k) for k in WALLS])
        sh.prepare(block)
        free = 1 - sh.intersects(block, rays).mean(axis=1)
        print(f"{name} с x=30 {free[0]:.1%}, минимум {free.min():.1%} при x={xs[free.argmin()]}")
        assert free.min() >= .66


INK, PAPER = "#182c37", "#f7f4ed"
RED, WATER, ROUTE, GOLD, DARK = "#ad352b", "#147893", "#ffcb4b", "#f29d39", "#1a363c"


def label(draw, pos, text, size, color=INK, bold=False, anchor="lt", halo=None):
    face = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    draw.text(pos, text, font=ImageFont.truetype(face, size), fill=color, anchor=anchor,
              stroke_width=2 if halo else 0, stroke_fill=halo)


def overlay(base, bounds, scale, towers, detail=False):
    x0, z0, x1, z1 = bounds
    w, h = round((x1-x0)*scale), round((z1-z0)*scale)
    tile = base.transform((w, h), Image.Transform.EXTENT,
                          ((x0-109)*5, (z0+260)*5, (x1-109)*5, (z1+260)*5), Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(tile, "RGBA")

    def xy(p):
        return (round((p[0]-x0)*scale), round((p[1]-z0)*scale))

    def line(points, color, width):
        d.line([xy(p) for p in points], fill=color, width=width, joint="curve")

    def shape(poly, color, width=3, opacity=45):
        outline = list(poly.exterior.coords)
        d.polygon([xy(p) for p in outline], fill=color+f"{opacity:02x}")
        line(outline, "#ffffffce", width+2)
        line(outline, color, width)

    shape(G["burggraben"], WATER, 3, 85)
    shape(wall_strip("graben-schloss"), WATER, 2, 45)
    line(city.WALL[2:10], INK, round(scale*1.6))
    line([*city.WALL[-5:-1], (227.22932,64.03979)], INK, round(scale*1.6))
    for k in ("turm-1", "turm-16", "burggassentor"):
        shape(towers[k], INK, 2, 100)
    for k in WALLS:
        line(C[k]["path"], "#ffffffdf", round(scale*C[k]["width"])+2)
        line(C[k]["path"], DARK, round(scale*C[k]["width"]))
    line(C["schlosswehrgang"]["path"], GOLD, max(3, round(scale*.65)))
    for k, row in C.items():
        if row["role"] in ("part", "building", "gate", "tower", "bridge", "overlay"):
            color = RED if row["role"] != "bridge" else DARK
            shape(G[k], color, 3, 140 if k in ["palas","blaeserturm"] else 58)
        if "clear_area" in row:
            shape(Polygon(row["clear_area"]), "#388257", 2, 32)
    shape(G[INNER], DARK, 2, 85)
    for key in ("city", "east", "core"):
        p = route([key]).simplify(.025).coords
        line(p, DARK, 7 if detail else 6)
        line(p, ROUTE, 4 if detail else 3)
    if detail:
        for i, p in enumerate(C["burgbruecke"]["axis"]):
            x, y = xy(p)
            d.ellipse((x-6, y-6, x+6, y+6), fill=ROUTE, outline=INK, width=2)
            label(d, (x+3,y-17), "AB"[i], 18, INK, True, "mm", PAPER)
        label(d, xy((141.5,-81)), "№ 5", 16, INK, True, "mm", PAPER)
        return tile
    for i, p in enumerate([(162,-86),(191,-21),(213,-9),(245,-52),(228,-60),
                           (221,-171),(329,-127),(298,-81),(323,-192),(204.5,-48)], 1):
        x, y = xy(p)
        d.ellipse((x-15,y-15,x+15,y+15), fill=INK, outline=PAPER, width=2)
        label(d,(x,y),str(i),15,PAPER,True,"mm")
    for x,z,t in [(131,-33,"Schied"), (229,39,"Burggassentor"), (206,-126,"Внешний двор")]:
        label(d,xy((x,z)),t,17,INK,True,"mm",PAPER)
    for x in range(150, 360, 50):
        label(d, xy((x,z0+4)),f"x {x}",14,INK,True,"mt",PAPER)
    for z in range(-200, 80, 50):
        label(d,xy((x0+2,z)),f"z {z}",14,INK,True,"lm",PAPER)
    d.rectangle((w-238,h-59,w-12,h-12),fill="#f7f4edec")
    line([(x1-53,z1-6),(x1-13,z1-6)],INK,5)
    line([(x1-33,z1-6),(x1-13,z1-6)],RED,5)
    for length in (0,20,40):
        label(d, (w-212+4*length,h-47),str(length)+(" м" if length == 40 else ""),15,INK,True,"mt")
    return tile


def sight_inset(old):
    """Фасады L50 и L70 и крайние лучи с начала улицы в тех же осях."""
    inset = Image.new("RGB", (380, 125), "#e8e4d8")
    d = ImageDraw.Draw(inset)
    def xy(p):
        return (round((p[0] - 23) * 2.2), round((p[1] + 35) * 2.2))
    for p in old:
        d.polygon([xy(v) for v in p.exterior.coords], fill="#bcb8af", outline="#928f86")
    d.polygon([xy(v) for v in G["west"].exterior.coords], fill="#bb9583")
    d.polygon([xy(v) for v in G["blaeserturm"].exterior.coords], fill=RED)
    a = xy(R["axis_burgstrasse"][0])
    d.polygon([a, *[xy(v) for v in C["blaeserturm"]["outline"][2:]]], fill=WATER)
    d.line([xy(p) for p in R["axis_burgstrasse"]], fill=GOLD, width=3)
    d.ellipse((a[0]-5,a[1]-5,a[0]+5,a[1]+5), fill=INK)
    label(d,(8,91),"x = 30",15,INK,True,halo=PAPER)
    label(d,(363,10),"Bläserturm",15,INK,True,"rt",PAPER)
    return inset


def sheets(source, towers, old):
    if source == "wcs":
        req = urllib.request.Request(PLAN["sources"]["DOP"]["resource"],
                                     headers={"User-Agent":"Cartography/1.0"})
        with urllib.request.urlopen(req, timeout=60) as response:
            source = io.BytesIO(response.read())
    ortho = Image.open(source)
    assert ortho.size == (1350,1750)
    assert np.allclose(ortho.tag_v2[33922][3:5], (556100,5482570), rtol=0, atol=.01)
    assert np.allclose(ortho.tag_v2[33550][:2], (.2,.2))
    flur = Image.open(mapcheck.KARTE).convert("L")
    bounds = (109,-260,379,90)
    crop = tuple(round((x-o)*mapcheck.PX) for x,o in zip(bounds,[mapcheck.X0,mapcheck.Z0]*2))
    flur = flur.crop(crop).resize(ortho.size,Image.Resampling.NEAREST).point(lambda v: 125+v*130//255)
    for n, (key, title, raw) in enumerate([("dop20","Ортофото DOP20",ortho),
                                          ("h16","Флурная карта XIX века",flur)],1):
        base = raw.convert("RGB")
        sheet = Image.new("RGB",(1510,1580),PAPER)
        d = ImageDraw.Draw(sheet)
        d.rectangle((0,0,1510,109), fill=INK)
        label(d,(30,19),"МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     /     ПЛАН ЗАМКА",17,ROUTE,True)
        label(d,(28,49),title,37,PAPER,True)
        label(d,(1475,55),f"0{n}   /   02",22,PAPER,True,"rm")
        sheet.paste(overlay(base,bounds,4,towers),(0,110))
        x = 1104
        label(d,(x,137),"Городской вход",26,INK,True)
        sheet.paste(overlay(base,(138,-95,185,-63),8,towers,True),(x,182))
        for j,t in enumerate(["A    159,48   −74,36     берег","B    169,21   −79,90     порог",
                              "Настил 11,20 × 4,80 м","Подход без стены через площадь"]):
            label(d,(x,460+28*j),t,17,INK,j<2)
        d.line((x,580,1480,580),fill="#acc1c2",width=2)
        for j,t in enumerate(["Мост и Schloßthor","Bläserturm без проезда","Главный дом на юге","Капелла","Въезд в ядро",
                              "Северный корпус","Восточный амбар","Малый корпус","Выход в поле","Bergfried во дворе"]):
            y = 614+j*37
            d.ellipse((x,y-13,x+26,y+13),fill=INK)
            label(d,(x+13,y),str(j+1),14,PAPER,True,"mm")
            label(d,(x+38,y),t,18,INK,anchor="lm")
        d.line((x,987,1480,987), fill="#acc1c2",width=2)
        for j,(color,t) in enumerate([(RED,"Корпуса и башни"),(WATER,"Ров и берег"),
                                      (DARK,"Ограда"),(GOLD,"Боевой ход у ворот"),
                                      (ROUTE,"Путь воза шириной 2,40 м"),("#388257","Свободно 8 × 8 м")]):
            y = 1020+j*34
            d.line((x,y,x+28,y),fill=color,width=7)
            label(d,(x+38,y),t,17,anchor="lm")
        d.line((x,1227,1480,1227),fill="#acc1c2",width=2)
        label(d,(x,1248),"Вид по Burgstraße   /   L50 + L70",18,INK,True)
        sheet.paste(sight_inset(old),(x,1282))
        for j,t in enumerate(["Метры от Milchling-Brunnen. +x восток,",
                              "+z юг. Север вверху. Границы 1513 г.",
                              "условны. См. plan-1513.json."]):
            label(d,(x,1427+j*25),t,16,INK)
        label(d,(26,1544),PLAN["attribution"],15,INK,anchor="lm")
        path = HERE / "views" / f"plan-{key}.jpg"
        for q in range(90, 50, -3):
            sheet.save(path, quality=q, optimize=True)
            if path.stat().st_size <= 600000:
                break
        print(path.name, path.stat().st_size, "байт")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheets", nargs="?", const="wcs")
    args = parser.parse_args()
    modern, old = buildings()
    towers = topology(modern)
    cart(old, modern)
    visibility(old, modern)
    if args.sheets:
        sheets(args.sheets, towers, old)


if __name__ == "__main__":
    main()

