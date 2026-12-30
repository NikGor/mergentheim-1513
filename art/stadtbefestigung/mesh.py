"""Метровые примитивы в локальных координатах. Один пакет = один подвижный или статический узел."""
import math
import random

import bpy
from mathutils import Matrix, Vector as V, geometry

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
OAK, NEW, BOARD = 'Oak_Old', 'Oak_Fresh', 'Board'
STONE, CUT, TILE, BLACK, IRON = 'Rubble', 'Ashlar', 'Tile', 'Dark', 'Iron'

# Только однотонные заглушки. Имена для подмены сохраняются и в glTF.
SWATCH = {'Lime_Rubble':'c3baae','Rustica':'ad9675','Boss':'a28e71','Limestone':'a6997f','Sign':'8c7358',STONE: 'a69d88', CUT: 'c5ad89', OAK: '69513d', NEW: 'b98b59', BOARD: '88735b',
          TILE: '944a34', BLACK: '161310', IRON: '393633', 'Lime': 'dacfb9',
          'Cobble': '8e8676', 'Earth': '99876a', 'Grass': '78784d', 'Foliage': '6c8044'}


def material(key):
    name = 'MAT_' + key
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.diffuse_color = [((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(SWATCH[key])] + [1]
        m.roughness = .56 if key == IRON else .87
        m.metallic = .74 if key == IRON else 0
    return m


def put(ob, collection):
    col = bpy.data.collections.get(collection)
    if not col:
        col = bpy.data.collections.new(collection)
        bpy.context.scene.collection.children.link(col)
    col.objects.link(ob)
    return ob


def frame(at, angle=0):
    return Matrix.Translation(at) @ Matrix.Rotation(angle, 4, 'Z')


def axes(n, grain=None):
    """U вдоль заготовки, для крутой грани V вверх. Торец использует обычную проекцию."""
    u = Z.cross(n)
    if u.length < .0001:
        u = X.copy()
    if grain is not None:
        along = grain - n * n.dot(grain)
        if along.length > .001:
            u = along
    return u.normalized(), n.cross(u).normalized()


class Batch:
    def __init__(self, name, collection, matrix=None):
        self.name, self.col = name, collection
        self.mat = matrix if matrix is not None else Matrix.Identity(4)
        self.pts, self.faces, self.tags = [], [], []
        self.age = .63
        self.pieces = []
        self.tone = None
        self.wet = 0.
        self.soot = 0.
        self.tiles = {}
        self.paints = {}
        # Собственное зерно пакета, последовательность не зависит от порядка создания соседних узлов.
        self.rng = random.Random(sum((i+17)*ord(c) for i,c in enumerate(name)))

    def add(self, pts, faces, key, grain=None, age=None):
        off = len(self.pts)
        self.pts.extend(self.mat @ V(p) for p in pts)
        along = None if grain is None else (self.mat.to_3x3() @ V(grain)).normalized()
        tone = self.tone
        if tone is None:
            tone = self.rng.uniform(.78,1.14) if key in (OAK,BOARD,NEW) else (
                   self.rng.uniform(.967,1.063) if key == CUT else 0.)
        stamp=(tone, self.rng.random(), self.wet, self.soot)
        for f in faces:
            self.pieces.append(stamp)
            if self.mat.to_3x3().determinant() < 0:
                f = reversed(f)
            self.faces.append(tuple(i + off for i in f))
            self.tags.append((key, along, age if age is not None else self.age))

    def solid(self, lo, hi, key, grain=None, age=None):
        """Две согласованные грани, каждая без повторения первой вершины в конце."""
        a, b = [V(p) for p in lo], [V(p) for p in hi]
        if geometry.normal(a).dot(b[0] - a[0]) < 0:
            a.reverse()
            b.reverse()
        k = len(a)
        faces = [tuple(reversed(range(k))), tuple(range(k, 2 * k))]
        for i in range(k):
            j = (i + 1) % k
            faces.append((i, j, j + k, i + k))
        self.add(a + b, faces, key, grain, age)

    def box(self, x, y, z, key, grain=None, age=None):
        if min(t[1] - t[0] for t in (x, y, z)) < .00001:
            raise ValueError((self.name, x, y, z))
        if grain is None and key in (BOARD, NEW, OAK):
            grain = (X, Y, Z)[max(range(3), key=lambda k: (x, y, z)[k][1] - (x, y, z)[k][0])]
        def ring(h):
            return [(x[i], y[j], h) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
        # Длинная кромка гуляет в плоскости лица, концы и плоскость посадки сохраняются.
        if key in (OAK,BOARD) and grain==Z and z[1]-z[0]>1.35 and x[1]-x[0]<.35:
            low,high=ring(z[0]),ring(z[1])
            delta=.001+.0025*abs(math.sin(13*x[0]+7*y[0]+z[0]))
            mid=[(u+(-delta if u==x[0] else delta),v,sum(z)/2) for u,v,_ in low]
            self.solid(low,mid,key,grain,age)
            self.solid(mid,high,key,grain,age)
        else:
            self.solid(ring(z[0]), ring(z[1]), key, grain, age)

    def profile(self, xz, y, key, grain=None, age=None):
        self.solid(*[[(x, d, z) for x, z in xz] for d in y], key, grain, age)

    def beam(self, a, b, width, height, key=OAK, side=None, age=None):
        a, b = V(a), V(b)
        chord = (b - a).normalized()
        u = chord.cross(Z) if side is None else V(side)
        if u.length < .0001:
            u = X
        u = u.normalized() * (width / 2)
        v = chord.cross(u).normalized() * (height / 2)
        self.solid(*[[p - u - v, p + u - v, p + u + v, p - u + v] for p in (a, b)], key, chord, age)

    def rod(self, a, b, radius, key=IRON, sides=8, end=None):
        a, b = V(a), V(b)
        d = (b - a).normalized()
        u, v = axes(d)
        ring = [u * math.cos(i * math.tau / sides) + v * math.sin(i * math.tau / sides) for i in range(sides)]
        self.solid([a + z * radius for z in ring], [b + z * (end or radius) for z in ring], key, d)

    def eye(self, ctr, outer, inner, width, axis=Z, sides=12, key=IRON):
        """Замкнутая проушина со сквозным отверстием."""
        u, v = axes(axis)
        pts, faces = [], []
        for i in range(sides):
            ang = math.tau * i / sides
            direct = math.cos(ang) * u + math.sin(ang) * v
            for r, dz in ((inner, -1), (outer, -1), (outer, 1), (inner, 1)):
                pts.append(V(ctr) + r * direct + dz * width * .5 * axis)
            for k in range(4):
                j = (k + 1) % 4
                a, b = 4 * i, 4 * ((i + 1) % sides)
                faces.append((a + k, a + j, b + j, b + k))
        self.add(pts, faces, key)

    def stain(self,quad,cell=13):
        # Одна накладка из утверждённого атласа. Порядок от нижнего левого угла по лицу.
        self.tiles[len(self.faces)]=cell
        self.add(quad,[(0,1,2,3)],'Sign',age=.72)

    def finish(self, origin=(0, 0, 0)):
        name = 'SM_' + self.name
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([p - V(origin) for p in self.pts], [], self.faces)
        if mesh.validate():
            raise ValueError('Некорректная геометрия ' + name)
        keys = list(dict.fromkeys(t[0] for t in self.tags))
        for key in keys:
            mesh.materials.append(material(key))
        mesh.uv_layers.new(name='UVMap')
        mesh.uv_layers.new(name='Piece')
        mesh.uv_layers.active_index = 0
        uv, piece = mesh.uv_layers
        uv.active_render = True
        wear = mesh.color_attributes.new(name='Wear', type='FLOAT_COLOR', domain='CORNER')
        mesh.color_attributes.active_color_index = 0
        mesh.color_attributes.render_color_index = 0
        for f, (key, grain, age) in zip(mesh.polygons, self.tags):
            f.material_index = keys.index(key)
            u, v = axes(f.normal, grain)
            tone, shift, wet, soot = self.pieces[f.index]
            end = grain is not None and key in (OAK,NEW,BOARD) and abs(grain.dot(f.normal)) > .999
            origin_uv = f.center+V(origin) if end else V()
            for vi, li in zip(f.vertices, f.loop_indices):
                p = self.pts[vi]
                q = p-origin_uv
                uv.data[li].uv = q.dot(u), q.dot(v)
                if key==STONE and abs(f.normal.z)<.1:
                    # Разные захватки начинаются с разных мест карты, постели горизонтальны.
                    uv.data[li].uv += V((shift*4.3,0))
                if key=='Boss':
                    uv.data[li].uv += V((shift*.75,(shift*11%1)*.75))
                if key=='Lime':
                    uv.data[li].uv += V((shift*3.73,shift*2.15))
                if f.index in self.tiles:
                    cell=self.tiles[f.index]
                    x,y=((0,0),(1,0),(1,1),(0,1))[li-f.loop_start]
                    uv.data[li].uv=((cell%4)/4+.0078125+x*.234375,
                                    .7578125-(cell//4)/4+y*.234375)
                if key=='Foliage':
                    # Ячейка 7, узкая часть атласа сада. Piece.V несёт степень выгорания.
                    x,y=((0,0),(1,0),(1,1),(0,1))[li-f.loop_start]
                    uv.data[li].uv=((208+32*x)/256,.50+(1+62*y)/256)
                    piece.data[li].uv=(.83+.18*shift,4.06+.20*shift)
                    wear.data[li].color=(0.,0.,0.,0.)
                    continue
                piece.data[li].uv = (tone,(4. if end else 2.)+shift) if tone else (0.,0.)
                # Брызги у дороги. Северная сторона и низ у водостока сырее, открытого огня нет.
                foot = max(0, min(1, 1-max(p.z,0)/(.72+.23*math.cos(2.4*p.x+1.3*p.y)+.11*math.sin(5.3*p.x-3*p.y))))
                damp = .16*max(0,f.normal.y)+.65*foot+wet
                dirt = (.71+.19*math.sin(4.7*p.x+2.6*p.y))*foot + .17*wet
                if f.index in self.paints:
                    dirt,damp,*mask=self.paints[f.index](p)
                    if mask:piece.data[li].uv=(1.,2.+.98*mask[0])
                wear.data[li].color = (min(1,dirt), soot, min(1,damp), .075 if key==NEW else age)
        ob = put(bpy.data.objects.new(name, mesh), self.col)
        ob.location = origin
        return ob
