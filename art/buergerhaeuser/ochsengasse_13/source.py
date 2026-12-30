"""Данные версии III в мировых осях. Упрощение отдельно по назначению деталей."""
from dataclasses import dataclass
from zlib import crc32

import bpy
import numpy as np


def array(items, key, width=1, dtype=np.float32):
    buf = np.empty(len(items)*width, dtype=dtype)
    items.foreach_get(key, buf)
    return buf if width == 1 else buf.reshape(-1, width)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1.e-12)


def pieces(n, edges):
    """Плотник собрал многие несвязные детали в один меш. Находим их по рёбрам."""
    labels = np.arange(n, dtype=np.int32)
    a, b = edges.T
    while True:
        other = np.minimum(labels[a], labels[b])
        old = labels.copy()
        np.minimum.at(labels, a, other)
        np.minimum.at(labels, b, other)
        labels = labels[labels]
        if np.array_equal(old, labels):
            return np.unique(labels, return_inverse=True)[1]


def triangles(mesh):
    return array(mesh.loop_triangles, 'vertices', 3, np.int32)


@dataclass
class Batch:
    points: np.ndarray
    faces: np.ndarray
    # Для каждой грани: материал, тон, семя, продольная ось, середина заготовки, торец.
    info: np.ndarray

    def select(self, mask):
        ids, inv = np.unique(self.faces[mask], return_inverse=True)
        return Batch(self.points[ids], inv.reshape(-1, 3), self.info[mask])

    def append(self, other):
        return Batch(np.vstack((self.points, other.points)),
                     np.vstack((self.faces, other.faces + len(self.points))),
                     np.vstack((self.info, other.info)))


MATS = ('Oak_Old','Rubble','Lime','Tile','Board','Iron','Dark','Oak_Fresh',
        'Earth','Grass','Water','Clay','Sackcloth')
IDS = {name:i for i,name in enumerate(MATS)}
REMAP = dict(Exposed_oak='Oak_Old', Hewn_oak='Board', Rubble='Rubble',
             Lime_on_clay='Lime', Forged='Iron', Lane='Earth', Fired_clay='Tile',
             Herbs='Grass', Puddle='Water', Linen='Sackcloth')


def read(ob):
    me = ob.data
    world = np.asarray(ob.matrix_world)
    points = array(me.vertices, 'co', 3) @ world[:3,:3].T + world[:3,3]
    tri = triangles(me)
    ix = array(me.loop_triangles, 'polygon_index', dtype=np.int32)
    m = np.array([IDS[REMAP[mat.name[4:]]] for mat in me.materials])
    slots = m[array(me.polygons, 'material_index', dtype=np.int32)[ix]]
    ids = pieces(len(points), array(me.edges, 'vertices', 2, np.int32))
    n = ids.max()+1
    count = np.bincount(ids)
    center = np.stack([np.bincount(ids, p) / count for p in points.T], axis=1)
    local = points-center[ids]
    # Продольная ось каждой заготовки. Длина, ширина и толщина не берутся из имени.
    cov = np.empty((n,3,3))
    for j in range(3):
        for k in range(j+1):
            cov[:,k,j] = cov[:,j,k] = np.bincount(ids, local[:,j]*local[:,k])
    grain = np.linalg.eigh(cov)[1][:,:,-1]
    grain *= np.sign(grain[np.arange(n),np.argmax(abs(grain),axis=1)])[:,None]
    tint = me.color_attributes.get('Tint')
    colour = np.ones(n)
    if tint and tint.domain=='POINT':
        v = array(tint.data, 'color', 4)[:,:3].mean(axis=1)
        colour = np.bincount(ids, v) / count
    seed = ((np.arange(n)*40503 + crc32(ob.name.encode())) % 65521)/65521
    key = ids[tri[:,0]]
    end = me.attributes.get('Endgrain')
    cut = array(end.data,'value')[ix] if end else np.zeros(len(tri))
    info = np.column_stack((slots,colour[key],seed[key],grain[key],center[key],cut))
    return Batch(points, tri, info)


def combine(items):
    items = list(items)
    starts = np.cumsum([0]+[len(q.points) for q in items[:-1]])
    return Batch(np.vstack([q.points for q in items]),
                 np.vstack([q.faces+i for q,i in zip(items, starts)]),
                 np.vstack([q.info for q in items]))


def simplify(src, cap):
    """Blender Collapse. Сохраняем номер исходной грани, чтобы не смешать материалы."""
    if len(src.faces)<=cap:
        return src
    mesh = bpy.data.meshes.new('Reduction')
    mesh.from_pydata(src.points.tolist(), [], src.faces.tolist())
    index = mesh.attributes.new('origin', 'INT', 'FACE')
    index.data.foreach_set('value', np.arange(len(src.faces), dtype=np.int32))
    inst = bpy.data.objects.new('Reduction', mesh)
    bpy.context.scene.collection.objects.link(inst)
    mod = inst.modifiers.new('Edges','DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = cap/len(src.faces)
    mod.use_collapse_triangulate = True
    graph = bpy.context.evaluated_depsgraph_get()
    target = inst.evaluated_get(graph).data
    xyz = array(target.vertices, 'co', 3).astype(float)
    ids = array(target.attributes['origin'].data, 'value', dtype=np.int32)
    result = Batch(xyz, triangles(target), src.info[ids])
    bpy.data.objects.remove(inst, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return result
