"""Blender 5.3. В чистой сессии пишет только новую сцену в переданную папку."""
import sys
from collections import defaultdict
from pathlib import Path
from math import sin, cos, radians, exp
import bpy
from mathutils import Vector
from itertools import chain

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode = True
from frame import *
from measure import survey
from finish import atlas, key, centre

scene = None
palette = {}
colors = {OAK:(.18,.091,.045),BOARD:(.35,.2,.11),LIME:(.83,.72,.56),TILE:(.54,.145,.069),
          STONE:(.41,.36,.28),DARK:(.021,.016,.011),IRON:(.08,.06,.044),GLASS:(.108,.145,.15)}


def collection(name,parent=None,hide=False):
    col = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(col)
    col.hide_render = col.hide_viewport = hide
    return col


def init():
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'Ochsenwirt'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = 'BOTH'
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.shading.cavity_type = 'BOTH'
            v = space.region_3d
            v.view_distance = 21
            v.view_location = (0,4.7,4.5)
            v.view_rotation = Vector((-6,15,-5)).to_track_quat('-Z','Y')
    # Штатный граф из библиотеки. В файле ссылки на общие карты, без копий карт.
    sys.path.insert(0,str(HERE.parent/'materials'))
    import surfaces
    palette.update(surfaces.build())
    for key,c in colors.items():
        palette[key].diffuse_color = (*c,1)
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:
            im.filepath = '//../materials/maps/'+Path(im.filepath).name


def wear(p,co):
    x,y,z = co
    foot = max(0,1-abs(z)*1.5)
    dirt = foot*(.34+.23*(y>11)+.16*(abs(x)>3.36))
    wet = foot*(.13+.39*(abs(x)>3.34)+.18*(y>11))
    age = p.age
    if p.group=='door' and ('Ring' in p.name or 'Staple' in p.name):
        age = .085
    if y<.05 and .47<x<1.90 and .72<z<1.4:
        age *= .37 # ладонь у скобы
    if p.mat==LIME:
        # Сырость следует высоте цоколя, отливам и нижнему краю консоли.
        age = .414+.126*(key(p)%997)/997 if p.age>.30 else .32
        splash = max(0,min(1,(.83-z)/.64))
        drip = 0.
        if abs(x)<2.42 and (y<.1 or y>D-.1):
            drip = max(exp(-((z-h)/.20)**2) for h in (.78,3.77))
        if y<.1:
            drip = max(drip,exp(-((z-2.52)/.26)**2))
        dirt = .024+.21*splash+.068*drip
        wet = .018+.22*splash+.12*drip
        if "foot" in p.name:
            dirt,wet,age = .035,.25,.82
    if p.mat==IRON:
        age *= .5
    if p.mat==STONE:
        dirt = .63 if z<.18 else .21
        wet = .31+.27*(abs(x)>3.4)
    if p.group=='Glass':
        dirt,wet = 0.,.03
    if p.mat==OAK and abs(x)>3.4 and z<.4:
        wet += .12
    if p.mat==BOARD and p.group=='Street' and 'Trestle' in p.name:
        wet = .48*max(0.,1-z*2.35)
    plume = exp(-((x+1.65)/.86)**2-((z-2.46)/1.08)**2)
    soot = .89*plume if y>11.45 else 0
    if p.mat==LIME and "foot" in p.name:
        soot = .29
    if p.mat==TILE and z>5:
        wet = (.32 if x>0 else .094)*max(0,(8-z)/3)
    # На дальнем уровне G передаёт также постоянную тень внутри проёма.
    if p.group=="Far" and "light" in p.name:
        soot = .81
    return tuple(min(1.,max(0.,c)) for c in (dirt,soot,wet,age))


def directions(n,p):
    # Метрическая проекция на плоскость грани. На торцах волокно меняет ось.
    g = Vector(p.grain).normalized()
    u = g-n*g.dot(n)
    if u.length<1.e-4:
        g = Vector((0,1,0) if abs(n.y)<.9 else (1,0,0))
        u = g-n*g.dot(n)
    u.normalize()
    v = n.cross(u).normalized()
    if p.mat in (STONE,TILE,LIME,GLASS,DARK):
        if abs(n.z)<.999:
            u = Vector((-n.y,n.x,0)).normalized()
            v = n.cross(u).normalized()
    return u,v


def create(name,col,parts,visual=False):
    points,faces,owners,materials = [],[],[],[]
    base = Vector(parts[0].pivot or (0,0,0))
    for p in parts:
        if p.mat not in materials:
            materials.append(p.mat)
        idx = len(points)
        points.extend(Vector(v)-base for v in p.points)
        faces.extend([[idx+i for i in f] for f in p.faces])
        owners.extend([p]*len(p.faces))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    assert not mesh.validate(), name
    for m in materials:
        mesh.materials.append(palette[m])
    obj = bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    obj.location = base
    if visual:
        mesh.uv_layers.new(name='Metres')
        mesh.uv_layers.new(name='Piece')
        mesh.uv_layers.active_index = 0
        uv,piece = mesh.uv_layers
        uv.active_render = True
        paint = mesh.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
        mesh.color_attributes.active_color_index = mesh.color_attributes.find('Wear')
    for f,p in zip(mesh.polygons,owners):
        f.material_index = materials.index(p.mat)
        if not visual:
            continue
        u,v = directions(f.normal,p)
        # Разметка одинакова на всех гранях одной заготовки, в том числе
        # при сборке нескольких наружных поверхностей одного бруса.
        h = key(p)
        phase = (h%997)/997
        tone = .784+.406*((h//997)%1021)/1021
        cut = p.mat in (OAK,BOARD) and abs(f.normal.dot(Vector(p.grain).normalized()))>.998
        if p.group=="Far" and "light" in p.name:
            tone = .71
        if p.group=="Far" and ("post" in p.name or "mullion" in p.name):
            tone = 1.21
        if p.mat==OAK and p.name.startswith('Outrigger'):
            tone *= .90
        if p.group=='Iron' and p.name.startswith('Peg') or 'Board4' in p.name:
            tone = 1.22
        tagged = p.mat in (OAK,BOARD) or p.mat==TILE and not p.name.startswith('Skin')
        if p.mat==GLASS:
            tagged = True
        tint = (tone,(4 if cut else 2)+phase) if tagged else (0,0)
        origin = f.center+base if cut else Vector()
        # Не вращаем карту свинца вместе с наклоном маленького стёклышка.
        # Его середина сохраняет положение на общей сетке.
        su,sv = 0.,0.
        if p.mat==LIME:
            angle = radians(h%360)
            if max(max(a)-min(a) for a in zip(*p.points))>3.5:
                angle = .032*sin(angle)
            u,v = u*cos(angle)+v*sin(angle),v*cos(angle)-u*sin(angle)
            su,sv = 1.4*phase,1.4*((h//997)%1021)/1021
        if p.mat==GLASS:
            c = Vector(centre(p.points))
            su,sv = c.x-c.dot(u),c.z-c.dot(v)
        for j,i in enumerate(f.loop_indices):
            co = mesh.vertices[mesh.loops[i].vertex_index].co+base
            d = co-origin
            uv.data[i].uv = atlas(p)[j] if p.mat=='Sign' else (d.dot(u)+su,d.dot(v)+sv)
            piece.data[i].uv = tint
            paint.data[i].color = wear(p,co)
    if visual:
        obj['house_tone'] = TONE
        obj['floor_y'] = 0.
    if parts[0].pivot:
        obj['kind'] = parts[0].group
        obj['swing'] = parts[0].swing
        obj['axis'] = 'Z'
        obj['rest'] = 0.
    return obj


def study(parts,hide):
    root = collection('Workshop',hide=hide)
    groups = {}
    for p in parts:
        if p.group not in groups:
            groups[p.group] = collection(p.group,root)
        obj = create(p.group+'_'+p.name,groups[p.group],[p])
        obj['stock'] = p.name
        obj['layer'] = p.group
        obj['fibre'] = list(map(float,p.grain))
    return groups


def workshops(parts,groups):
    from samples import worksite,cellar,wattle,tiles,mortise,heel,guides,staging
    from exterior import cover,rod
    root = collection('Studies',hide=True)
    by_name = {}
    for p in chain(worksite(parts),cellar(),wattle(),tiles(),mortise(),heel(),guides(),staging(),cover(0)):
        if p.group not in groups:
            home = bpy.data.collections['Workshop'] if p.group in ('Hatch','Barrels','Hearth','Cover') else root
            groups[p.group] = collection(p.group,home,hide=home==root or p.group=='Cover')
        obj = create('Detail_'+p.group+'_'+p.name,groups[p.group],[p])
        by_name[(p.group,p.name)] = obj
    def cut(key,tool):
        m = by_name[key].modifiers.new(name='Выборка '+tool,type='BOOLEAN')
        m.operation = 'DIFFERENCE'
        m.solver = 'EXACT'
        m.object = by_name['Cutters',tool]
    cut(('Joint','Beam'),'Socket')
    cut(('Joint','Beam'),'Drill')
    cut(('Joint','Tongue'),'Drill')
    cut(('Heel','Tie'),'FootSocket')
    # Обе высоты заделки стержней различаются для набора заполнения снизу.
    for j in range(7):
        x = -.76+j*.166
        tool = 'Stake'+str(j)
        bore = rod('Cutters',tool,(x,.10,.3245),(x,.10,.815),.0141,BOARD,12)
        by_name['Cutters',tool] = create('Detail_Cutters_'+tool,groups['Cutters'],[bore])
        for key in ('Sill','Rail'):
            cut(('Wattle',key),tool)


def finish(parts,groups):
    from exterior import game_parts,proxy
    # В игровой копии каждая пара подвижных петель сохраняет собственную ось.
    for lod in range(3):
        col = collection(f'LOD{lod}',hide=lod!=0)
        batches = defaultdict(list)
        for p in game_parts(parts,lod):
            batches[p.pivot].append(p)
        for k,items in enumerate(batches.values()):
            key = 'Shell' if not k else items[0].group.capitalize()+str(k)
            obj = create(f'SM_Ochsenwirt_{key}_LOD{lod}',col,items,True)
            if items[0].group=='shutter':
                obj.rotation_euler.z = radians(items[0].swing)
                obj['rest'] = items[0].swing
    col = collection('Collision',hide=True)
    body,*props = list(proxy())
    create('COL_Ochsenwirt',col,[body],True)
    create('PropsCollision',col,props,True)
    guide = collection('Setting',hide=True)
    anchor = bpy.data.objects.new('ANCHOR_place__tavern_ox',None)
    guide.objects.link(anchor)
    anchor.location = (sum(DOOR)*.5,-.10,.035)
    anchor.empty_display_type = 'ARROWS'
    anchor.empty_display_size = .25


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    out = Path(args[0])
    draft = '--frame' in args
    if out.exists():
        raise FileExistsError(out)
    init()
    parts = list(frame(not draft))
    errors = survey(parts,True)
    if errors and not draft:
        raise ValueError('Остановлено до отделки')
    groups = study(parts,not draft)
    if not draft:
        workshops(parts,groups)
        finish(parts,groups)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)


if __name__=='__main__':
    main()
