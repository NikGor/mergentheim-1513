"""Проба нагрузки из наружных граней Ochsengasse 13 III. Ничего не пишет в исходную сцену.

Запуск через tools/spielreife/run.py. Это тестовый ассет временного проекта.
"""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector

MATERIALS = {
    "Lime": (.72, .59, .43), "Oak_Old": (.128, .078, .041), "Tile": (.36, .116, .063),
    "Board": (.217, .14, .085), "Rubble": (.327, .262, .20), "Iron": (.042, .04, .039),
    "Dark": (.009, .008, .007), "Oak_Fresh": (.33, .164, .084),
}
TARGETS = (15000, 3000, 300)
OUT = Path(sys.argv[-1])
W, D, EAVES = 3.78, 12.95, 5.59


def exterior():
    """В приоритете видимые с улицы и со двора плоскости. Подкладка проёмов тёмная."""
    faces = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        category = obj.users_collection[0].name.split("_")[-1]
        if category not in ("Frame", "Shutters", "Openings", "Bearings", "Ties", "Fittings"):
            continue
        mesh = obj.data
        for poly in mesh.polygons:
            p = obj.matrix_world @ poly.center
            n = obj.matrix_world.to_3x3() @ poly.normal
            x, y, z = p
            if z < -.12 or z > 12.2:
                continue
            depths = [x - 3.54, -3.54 - x, y - 12.66, .29 - y]
            i = depths.index(max(depths))
            if depths[i] < 0:
                continue
            dot = (n.x, -n.x, n.y, -n.y)[i]
            if dot < -.55 or poly.area < .00004:
                continue
            mat = mesh.materials[poly.material_index].name
            name = {"MAT_Rubble": "Rubble", "MAT_Forged": "Iron", "MAT_Hewn_oak": "Oak_Fresh"}.get(
                mat, "Board" if category == "Shutters" else "Oak_Old")
            weight = poly.area * (1 if dot > .35 else .09)
            if category in ("Openings", "Shutters"):
                weight *= 1.8
            if category == "Fittings":
                weight *= 1.4
            faces.append((weight, name, [obj.matrix_world @ mesh.vertices[j].co for j in poly.vertices]))
    faces.sort(key=lambda f: -f[0])
    return faces


def block(x1, x2, y1, y2, z1, z2):
    vs = [(x, y, z) for z in (z1, z2) for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2))]
    fs = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    return vs, fs


def shell(level):
    vs, fs = block(-W, W, 0, D, -1.65, .49)
    faces = [("Rubble", [Vector(vs[i]) for i in f]) for f in fs]

    def add(mat, *pts):
        faces.append((mat, list(map(Vector, pts))))

    def front(x1, x2, y, z1, z2, mat="Dark"):
        pts = [(x1,y,z1), (x2,y,z1), (x2,y,z2), (x1,y,z2)]
        if y > 6:
            pts.reverse()
        add(mat, *pts)

    # Те же полувальма, вынос и конёк для трёх уровней.
    front(-3.693, 3.693, .071, .45, EAVES, "Lime")
    front(-3.693, 3.693, D-.071, .45, EAVES, "Lime")
    add("Lime", (-3.72,-.188,EAVES), (3.72,-.188,EAVES), (0,-.188,12.09))
    add("Lime", (-3.72,12.875,EAVES), (-1.35,12.875,9.81), (1.35,12.875,9.81), (3.72,12.875,EAVES))
    add("Lime", (-3.72,-.188,EAVES), (-3.72,.071,EAVES), (3.72,.071,EAVES), (3.72,-.188,EAVES))
    for sign in (-1, 1):
        x = sign * 3.698
        side = [(x,0,.45), (x,D,.45), (x,D,5.75), (x,0,5.75)]
        roof = [(sign*4.15,-.49,5.31), (sign*4.15,13.37,5.31),
                (sign*1.62,13.37,9.59), (0,11.50,12.42), (0,-.49,12.42)]
        add("Lime", *side[::sign])
        add("Tile", *roof[::sign])
        add("Oak_Old", (sign*4.15,-.49,5.31), (0,-.49,12.42), (0,-.47,12.14), (sign*4.15,-.47,5.12))
        # Ниши и тень под свесом.
        for center, y, z, width, height in [(1.81,.003,4.11,1.52,1.0), (1.24,-.25,6.83,.91,1.10),
                                             (1.81,12.943,4.11,1.32,1.), (1.24,12.945,6.83,.91,1.1)]:
            front(sign*center-width/2, sign*center+width/2, y, z, z+height)
    add("Tile", (-1.62,13.37,9.59), (0,11.50,12.42), (1.62,13.37,9.59))
    for x1,x2,y,z1,z2 in ((-2.95,-.82,.01,.81,2.25), (.82,2.43,.045,.18,2.38),
                            (-.47,-.25,-.25,9.41,10.36), (.93,2.33,12.94,.18,2.32)):
        front(x1,x2,y,z1,z2)
    if level == 0:
        add("Iron", (.9,-.03,1.4), (1.24,-.03,1.4), (1.24,-.03,1.47), (.9,-.03,1.47))
    return faces


def lod(level, source, mats):
    faces = shell(level)
    count = sum(len(v)-2 for _,v in faces)
    for weight, key, vertices in source:
        if count + len(vertices)-2 <= TARGETS[level]:
            faces.append((key,vertices))
            count += len(vertices)-2
        if count == TARGETS[level]:
            break
    if TARGETS[level] - count == 1:
        faces.append(("Oak_Old", [Vector(p) for p in ((-.12,-.49,12.12),(.12,-.49,12.12),(0,-.49,12.49))]))
        count += 1
    assert count == TARGETS[level], (count, level, len(source))
    verts, polys, keys = [], [], []
    for key, polygon in faces:
        if level and key in ("Oak_Fresh","Iron","Dark"):
            key = "Oak_Old"
        if level == 2 and key in ("Board","Rubble"):
            key = "Oak_Old"
        polys.append(tuple(range(len(verts),len(verts)+len(polygon))))
        verts.extend(polygon)
        keys.append(key)
    obj = make_mesh("SM_Probe_Main_LOD%d" % level, verts, polys)
    mesh = obj.data
    names = sorted(set(keys))
    for name in names:
        mesh.materials.append(mats[name])
    uv = mesh.uv_layers.new()
    wear = mesh.color_attributes.new(name="Wear", type='FLOAT_COLOR', domain='CORNER')
    for poly, name in zip(mesh.polygons, keys):
        poly.material_index = names.index(name)
        edges = [verts[b]-verts[a] for a,b in poly.edge_keys]
        u = max(edges, key=lambda a:a.length_squared).normalized()
        v = poly.normal.cross(u).normalized()
        for i in poly.loop_indices:
            p = verts[mesh.loops[i].vertex_index]
            uv.data[i].uv = p.dot(u), p.dot(v)
            wear.data[i].color = (min(1,max(0, .68-p.z)), .04, .15+.08*math.sin(p.x), .58)
    mesh.color_attributes.active_color = wear
    print("Проба", obj.name, len(mesh.loop_triangles), names)


def make_mesh(name, verts, polys):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], polys)
    ob = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main():
    source = exterior()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {}
    for key, color in MATERIALS.items():
        m = bpy.data.materials.new("MAT_"+key)
        m.diffuse_color = (*color,1)
        m.roughness = .89
        mats[key] = m
    for level in range(3):
        lod(level, source, mats)
    make_mesh("COL_Probe", *block(-W,W,0,D,-1.65,EAVES))
    for key, x in (("hero_home",1.3), ("cooper",1.9)):
        node = bpy.data.objects.new("ANCHOR_place__"+key, None)
        node.location = (x,0,0)
        bpy.context.scene.collection.objects.link(node)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)


if __name__ == "__main__":
    main()
