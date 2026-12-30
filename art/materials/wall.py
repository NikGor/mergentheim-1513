"""One 4×5 m workshop facade. Coordinates in metres, street on -Y."""

from math import cos, exp, pi, sin
from random import Random

import bpy
import bmesh
from mathutils import Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
STATES = ("Kept", "Used", "Worn")
TONES = (0., 0., 0.)


def wear(p, state, mat, tag):
    """The owner paints the causes. The shader adds grain, height and orientation."""
    x, y, z = p
    age = (.045, .56, .865)[state]
    rain = (.07, .69, .99)[state]
    lower = max(0, min(1, (.77 - z)/.78))
    spatter = (.25, .75, .99)[state] * lower * (.88 + .12*cos(17*x + 5*z))
    # Smoke from the open work hatch, strongest against the underside of the beam.
    rise = max(0, z-1.78)
    plume = exp(-((x-1.09+.19*rise)/(.41+.40*rise))**2 - (rise/.53)**2)
    soot = (.05, .72, .99)[state] * plume if z >= 1.75 else 0
    # Water escapes under one damaged tile, then runs down the right post.
    leak = exp(-((x-1.88)/.14)**2) * max(0, min(1, (z-2.1)*.52))
    damp = rain*(.57*lower + leak + .22*(y > .12))
    if mat == "Lime":
        # Old infill loses its coat first next to joints. A thumbed patch
        # on the pier between door and hatch records one recent lime repair.
        edge = max(0, 1-min(abs(z-k) for k in (.54, 2.15, 2.68, 3.23, 4.78))/.16)
        age += rain*.18*edge
        if -.21 < x < .275 and 1.25 < z < 1.88 and state == 1:
            patch = ((x-.021)/.218)**2 + ((z-1.51)/.24)**2
            age *= min(1, max(0, 2*patch-.45))
    if tag == "road":
        drip = exp(-((y+.79)/.14)**2) * (abs(x) < 2.14)
        damp, spatter = rain*(.12 + .8*drip), .05
    if tag == "repair":
        age, spatter, damp, soot = .025, 0, 0, 0
    if tag == "latch":
        # Repeated hands expose lighter fibres next to the handle.
        rub = exp(-((z-1.06)/.22)**2 - ((x+.59)/.22)**2)
        age *= 1 - .98*rub
    if tag == "scuff":
        age *= .06
        spatter *= .07
    if mat in ("Dark", "Glass"):
        return (0, 0, 0, age*.25)
    return tuple(min(1., max(0., a)) for a in (spatter, soot, damp, age))


class Part:
    """Closed solids batched by pivot. Keep per-corner grain across merged pieces."""
    def __init__(self, state, name, pivot=(0, 0, 0)):
        self.state, self.name, self.pivot = state, name, Vector(pivot)
        self.rng = Random(1513)
        self.vertices, self.faces, self.data = [], [], []

    def start(self, mat, tag, axis):
        self.mat, self.tag, self.axis = mat, tag, Vector(axis).normalized()
        self.shift = (0., 0.) if mat in ("Rubble", "Tile", "Cobble") else (
            self.rng.uniform(-1, 1), self.rng.uniform(-.45, .45))

    def face(self, ids):
        ids = tuple(ids)
        points = [self.vertices[i] for i in ids]
        n = (points[1]-points[0]).cross(points[2]-points[0]).normalized()
        u = self.axis - n*self.axis.dot(n)
        if u.length < .001:
            u = points[1]-points[0]
        u.normalize()
        v = n.cross(u)
        a, b = self.shift
        coords = [(p.dot(u)+a, p.dot(v)+b) for p in points]
        if self.mat == "Earth":
            # The shallow drip channel has non-planar quads. Unfold both halves
            # around the exported 0–2 diagonal, anchored in the street grid.
            origin = points[0]
            diagonal = (points[2] - origin).normalized()
            direction = diagonal.xy.normalized()
            across = Vector((-direction.y, direction.x))
            coords = []
            for point, sign in zip(points, (0, -1, 0, 1)):
                delta = point-origin
                q = origin.xy + direction*delta.dot(diagonal)
                q += across*(sign*delta.cross(diagonal).length)
                coords.append((q.x+a, q.y+b))
        colors = [wear(p, self.state, self.mat, self.tag) for p in points]
        self.faces.append(ids)
        self.data.append((self.mat, coords, colors))

    def join(self, start, stride):
        for j in range(stride):
            a, b = start+j, start+(j+1) % stride
            self.face((a, b, b+stride, a+stride))

    def beam(self, a, b, width, depth, mat="Oak_Old", tag="", bevel=.007, steps=1, sides=0):
        """Longitudinal U. Width is in the facade plane, depth along the other axis."""
        a, b = Vector(a), Vector(b)
        d = (b-a).normalized()
        self.start(mat, tag, d)
        side = Y if abs(d.y) < .999 else Z
        normal = d.cross(side).normalized()
        side = normal.cross(d)
        w, h = depth*.5, width*.5
        r = min(bevel, w*.45, h*.45)
        if sides:
            section = [(w*cos(2*pi*i/sides), h*sin(2*pi*i/sides)) for i in range(sides)]
        elif r:
            section = [(-w+r,-h),(w-r,-h),(w,-h+r),(w,h-r),
                       (w-r,h),(-w+r,h),(-w,h-r),(-w,-h+r)]
        else:
            section = [(-w,-h),(w,-h),(w,h),(-w,h)]
        size = len(section)
        for k in range(steps+1):
            t = k/steps
            origin = a.lerp(b, t)
            offset = len(self.vertices)
            self.vertices.extend(origin + side*s + normal*q for s, q in section)
            if k == 0:
                self.face(reversed(range(offset, offset+size)))
            else:
                self.join(offset-size, size)
        self.face(range(offset, offset+size))

    def panel(self, x0, x1, z0, z1, mat="Lime", front=.006, back=.17,
              cols=1, rows=1, tag=""):
        """Gridded exposed face, matching edges and a closed back."""
        self.start(mat, tag, X)
        start = len(self.vertices)
        for j in range(rows+1):
            for i in range(cols+1):
                x = x0 + (x1-x0)*i/cols
                z = z0 + (z1-z0)*j/rows
                self.vertices.append(Vector((x, front, z)))
                if i*j:
                    a = len(self.vertices)-1
                    self.face((a-cols-2, a-cols-1, a, a-1))
        count = (rows+1)*(cols+1)
        edge = ([start+i for i in range(cols)]
                + [start+cols+j*(cols+1) for j in range(rows)]
                + [start+count-1-i for i in range(cols)]
                + [start+j*(cols+1) for j in range(rows, 0, -1)])
        # Only four corners on the back. Split each side as a fan so no T joints.
        corners = len(self.vertices)
        self.vertices.extend(Vector((x, back, z)) for x,z in
                             ((x0,z0), (x1,z0), (x1,z1), (x0,z1)))
        self.face(reversed(range(corners, corners+4)))
        pos = 0
        for k, length in enumerate((cols, rows, cols, rows)):
            i, j = corners+k, corners+(k+1)%4
            self.face((edge[pos], i, j))
            for _ in range(length):
                self.face((edge[pos], j, edge[(pos+1) % len(edge)]))
                pos += 1

    def shape(self, polygon, front, back, mat, axis=X, tag=""):
        """Cut profile in XZ, counterclockwise from the street."""
        self.start(mat, tag, axis)
        size = len(polygon)
        start = len(self.vertices)
        self.vertices.extend(Vector((x, y, z)) for y in (front, back) for x,z in polygon)
        self.face(range(start, start+size))
        self.face(reversed(range(start+size, start+2*size)))
        for k in range(size):
            a, b = start+k, start+(k+1)%size
            self.face((a, a+size, b+size, b))

    def pin(self, x, z, y=-.006, iron=False, diameter=.027):
        self.beam((x, y, z), (x, y+.014, z), diameter, diameter,
                  "Iron" if iron else "Oak_Old", sides=7)

    def publish(self, collection, materials):
        suffix = STATES[self.state] + "_" + self.name + "_LOD0"
        mesh = bpy.data.meshes.new(suffix)
        mesh.from_pydata([p-self.pivot for p in self.vertices], [], self.faces)
        mesh.update()
        keys = sorted({m for m,_,_ in self.data})
        for key in keys:
            mesh.materials.append(materials[key])
        uv = mesh.uv_layers.new(name="UVMap")
        colors = mesh.color_attributes.new(name="Wear", type="FLOAT_COLOR", domain="CORNER")
        for face, (mat, coords, rgba) in zip(mesh.polygons, self.data, strict=True):
            face.material_index = keys.index(mat)
            for i, t, v in zip(face.loop_indices, coords, rgba, strict=True):
                uv.data[i].uv = t
                colors.data[i].color = v
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(mesh)
        bm.free()
        mesh.color_attributes.active_color_index = 0
        obj = bpy.data.objects.new("SM_Wall_" + suffix, mesh)
        obj.location = self.pivot
        obj["house_tone"] = TONES[self.state]
        obj["floor_y"] = 0.
        collection.objects.link(obj)
        return obj


def entry(house, door):
    # The split sole rests on a plinth. The stone door sill goes to floor level.
    for a,b in ((-2,-1.62),(-.20,2)):
        house.panel(a,b,-1.56,0,"Rubble",-.068,.27)
        house.panel(a,b,0,.36,"Rubble",-.068,.27, max(2,round(10*(b-a))),3)
        house.beam((a,.1,.45),(b,.1,.45),.18,.2,steps=6)
    house.panel(-1.62,-.20,-1.56,0,"Rubble",-.165,.27,6,2)
    # Single dressed stone step belongs to the lane below.
    for x in (-1.53,-.29):
        house.beam((x,.1,0),(x,.1,2.15),.18,.2,steps=10)
        house.pin(x,2.059)
    house.beam((-1.44,.10,2.055),(-.38,.1,2.055),.19,.2)
    house.panel(-1.44,-.38,0,1.96,"Dark",.187,.20)
    for i in range(6):
        x = -1.435+(i+.5)*.175
        door.beam((x,.088,.012),(x,.088,1.951),.172,.056,"Board",
                  "latch",bevel=.004,steps=11)
    for z in (.36,1.61):
        # Tapered iron straps, boss, pins and hinge barrel.
        door.shape([(-1.446,z-.036),(-.81,z-.018),(-.765,z-.04),(-.71,z),
                    (-.765,z+.04),(-.81,z+.018),(-1.446,z+.036)],.05,.06,"Iron")
        for x in (-1.36,-1.18,-.99,-.77):
            door.pin(x,z,.039,True,.022)
        door.beam((-1.441,.045,z-.037),(-1.441,.045,z+.037),.037,.037,"Iron",sides=9)
        house.beam((-1.48,-.012,z-.05),(-1.44,.045,z-.05),.026,.026,"Iron",sides=8)
        house.pin(-1.48,z-.05,-.015,True,.053)
    door.beam((-.59,.046,.99),(-.59,.046,1.15),.091,.028,"Iron")
    door.pin(-.59,1.096,.015,True,.044)
    def ring(a):
        return (-.59+.058*cos(a), .012, 1.036+.058*sin(a))
    for k in range(14):
        door.beam(ring(2*pi*k/14), ring(2*pi*(k+1)/14), .013,.013,"Iron",sides=5)
    # A sacrificial timber protects the corner from cart rims.
    house.beam((-1.81,-.19,-.14),(-1.81,-.115,.81),.14,.16,steps=6)
    house.beam((-1.81,-.241,.31),(-1.81,-.220,.57),.107,.011,"Oak_Old","scuff")
    house.pin(-1.81,.68,-.215,True,.035)


def workshop(house):
    for x in (-1.91,1.91,.35,1.58):
        width = .18 if abs(x) > 1.8 else .16
        house.beam((x,.10,.54),(x,.10,2.15),width,.2,steps=7)
        for z in (.61,2.092):
            house.pin(x,z)
    for a,b in ((-1.82,-1.62),(-.2,.27),(1.66,1.82)):
        house.panel(a,b,.54,2.15,cols=7 if b == .27 else 2,rows=17)
    house.panel(.43,1.5,.54,.88,cols=5,rows=3)
    house.panel(.43,1.5,1.90,2.15,cols=10,rows=3)
    house.panel(.43,1.5,1,1.78,"Dark",.18,.20)
    for z in (.94,1.84):
        house.beam((.43,.10,z),(1.5,.10,z),.12,.2,steps=9)
        for x in (.35,1.58):
            house.pin(x,z)
    for x in (.59,1.34):
        house.beam((x,0,.62),(x,-.232,.936),.074,.070)
        house.beam((x,-.275,.934),(x,0,.934),.083,.062)
    house.beam((.32,-.153,.98),(1.61,-.153,.98),.04,.297,"Board",steps=4)
    for x in (.67,1.26):
        house.beam((x,.07,1),(x,.07,1.78),.027,.027,"Iron",sides=6)
    house.beam((.434,.078,1.57),(1.498,.078,1.57),.021,.025,"Iron",sides=5)
    for x in (.67,1.26):
        house.beam((x,.07,1.535),(x,.07,1.608),.043,.043,"Iron",sides=6)
    house.beam((-2,.102,2.24),(2,.102,2.24),.18,.21,steps=22)
    house.panel(-2,2,2.33,2.5,"Lime",.03,.22,cols=18)
    for i in range(8):
        x = -1.89 + .54*i
        house.beam((x,-.18,2.415),(x,.26,2.415),.18,.17)


def upper(house, shutter):
    house.beam((-2,-.06,2.59),(2,-.06,2.59),.18,.2,steps=17)
    house.beam((-2,-.06,4.89),(2,-.06,4.89),.22,.2,steps=19)
    for x, width in ((-1.91,.18),(-1.49,.12),(-.43,.12),(0,.18),(1.91,.18)):
        house.beam((x,-.06,2.68),(x,-.06,4.78),width,.2,steps=8)
        for z in (2.745,4.7):
            house.pin(x,z,-.167)
    for a,b in ((-1.82,-1.55),(-.37,-.09)):
        house.panel(a,b,2.68,4.78,"Lime",-.154,.015,2,7)
    for bottom, top in ((2.68,3.23),(4.43,4.78)):
        house.panel(-1.43,-.49,bottom,top,"Lime",-.154,.015,6,3)
    for z, h in ((3.295,.13),(4.37,.12)):
        house.beam((-1.43,-.06,z),(-.49,-.06,z),h,.2)
        for x in (-1.49,-.43):
            house.pin(x,z,-.167)
    # Opposite corners are cut to the same physical arris as the brace.
    a,b,c,d = .09,1.82,2.68,4.78
    dx = .195
    axis = Vector((b-a-dx, 0, d-c)).normalized()
    house.shape([(a,c),(a+dx,c),(b,d),(b-dx,d)],-.16,.04,"Oak_Old",axis)
    house.shape([(a,c),(b-dx,d),(a,d)],-.154,.015,"Lime")
    house.shape([(a+dx,c),(b,c),(b,d)],-.154,.015,"Lime")
    house.pin(a+dx*.79,c+.085,-.167)
    house.pin(b-dx*.79,d-.085,-.167)
    # Dark opening, unmortared wooden cross and one closed shutter.
    house.panel(-1.43,-.49,3.36,4.31,"Dark",.018,.04)
    house.beam((-.96,-.095,3.36),(-.96,-.095,4.31),.064,.113)
    house.beam((-1.43,-.095,3.99),(-.992,-.095,3.99),.051,.105)
    house.beam((-1.52,-.213,3.34),(-.40,-.213,3.34),.049,.106,"Board")
    for j in range(3):
        x = -.947 + (j+.5)*.151
        fresh = j == 1 and house.state != 2
        shutter.beam((x,-.19,3.372),(x,-.19,4.304),.148,.041,
                     "Oak_Fresh" if fresh else "Board", "repair" if fresh else "", bevel=.003)
    for z in (3.49,4.18):
        shutter.beam((-.85,-.217,z),(-.467,-.217,z),.039,.014,"Iron")
        shutter.beam((-.473,-.209,z-.045),(-.473,-.209,z+.045),.03,.03,"Iron",sides=7)
        house.beam((-.473,-.209,z-.062),(-.473,-.15,z-.062),.026,.026,"Iron",sides=7)
        for x in (-.81,-.56):
            shutter.pin(x,z,-.237,True,.02)


def roof(house):
    # Section through the first courses of a pitched roof. Slope U along eaves.
    pitch = Vector((0,.64,.768375)).normalized()
    up = X.cross(pitch)
    toe = Vector((0,-.806,4.607))
    for j in range(8):
        x = -1.89 + .54*j
        p = toe + x*X - .174*up
        house.beam(p+.113*pitch,p+1.48*pitch,.12,.143,steps=3)
    for k in range(10):
        p = toe + pitch*(.065+k/7) - .063*up
        house.beam(p-2.057*X,p+2.057*X,.057,.058,"Board",bevel=.004)
    # A thin solid sheet with a scalloped cut at the first exposed row.
    house.start("Tile", "", X)
    house.shift = (.0, -toe.dot(pitch))
    for i in range(-10,11):
        left = i*.20 - .10
        scallop = [(left+k*.05, .044*(1-k*.5)**2) for k in range(5)]
        outline = scallop + [(left+.20, 1.48), (left,1.48)]
        start, size = len(house.vertices), len(outline)
        for t in (0,-.023):
            house.vertices.extend(toe+x*X+v*pitch+t*up for x,v in outline)
        house.face(range(start,start+size))
        house.face(reversed(range(start+size,start+2*size)))
        for k in range(size):
            a, b = start+k, start+(k+1)%size
            house.face((a,a+size,b+size,b))


def street(road):
    road.beam((-1.47,-.25,-.11),(-.35,-.25,-.11),.15,.17,"Ashlar",bevel=.016)
    # Horizontal grid including the drainage channel beneath the eaves.
    road.start("Earth","road",X)
    xs = [-38,-6] + [i*.25 for i in range(-10,11)] + [6,38]
    ys = [-42,-6,-2,-1,-.93,-.82,-.73,-.64,-.42,-.19,0,4]
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            dip = exp(-((y+.79)/.14)**2) * (abs(x) < 2.14)
            road.vertices.append(Vector((x,y,-.126-.023*dip + .003*cos(33*x+25*y))))
            if i*j:
                a = len(road.vertices)-1
                road.face((a-len(xs)-1, a-len(xs), a, a-1))


def build(state, materials):
    label = STATES[state]
    group = bpy.data.collections.new("Wall_" + label)
    bpy.context.scene.collection.children.link(group)
    house = Part(state, "Frame")
    door = Part(state, "Door", (-1.441,.045,.36))
    shutter = Part(state, "Shutter", (-.473,-.209,3.49))
    road = Part(state, "Street")
    entry(house, door)
    workshop(house)
    upper(house, shutter)
    roof(house)
    street(road)
    for part in (house, door, shutter, road):
        part.publish(group, materials)
    return group
