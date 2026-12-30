extends "res://tests/measure.gd"

## Используется только во временной копии. Камера, физика, отсчёты и прогрев взяты из прогулки.
const Light = preload("light.gd")
const Geometry = preload("geometry.gd")
const Buildings = preload("res://world/buildings.gd")
const BLOCK := 48.0
const COUNT := 430
var lighting: Light
var clothes := Buildings.new()
var street: Node3D
var plots: Array[MeshInstance3D] = []
var poses: Array[Transform3D] = []
var blocks := {}
var template: Node3D
var source: Array[ArrayMesh]
var unique: Array[ArrayMesh] = []
var automatic: ArrayMesh
var split: Array[ArrayMesh] = []
var shot_variant := "manual"
var env: Environment


func _ready() -> void:
    template = (load("res://probe.glb") as PackedScene).instantiate()
    source = Geometry.levels(template)
    for mesh in source:
        for i in mesh.get_surface_count():
            mesh.surface_set_material(i,Buildings.flat(mesh.surface_get_material(i)))
    env = world.get_node("Day").environment
    var street_line := Curve2D.new()
    for i in Route.GATE_INDEX+1:
        street_line.add_point(Route.BRIDGE[i])
    var closeness := {}
    for p: MeshInstance3D in world.placeholders.values():
        if String(p.name).begins_with("SM_Haus_"):
            var at := Vector2(p.position.x,p.position.z)
            closeness[p] = at.distance_to(street_line.get_closest_point(at))
            plots.append(p)
    plots.sort_custom(func(a,b): return closeness[a] < closeness[b])
    if plots.size() < COUNT:
        fail("В сцене не хватает домов")
        return
    plots.resize(COUNT)
    for i in COUNT:
        var p := plots[i]
        var key := Vector2i(floori(p.position.x / BLOCK),floori(p.position.z / BLOCK))
        if not blocks.has(key):
            blocks[key] = []
        blocks[key].append(i)
        var at := Vector2(p.position.x,p.position.z)
        var target := street_line.get_closest_point(at)
        var side := (p.transform.affine_inverse() * Vector3(target.x,0,target.y)).x
        var facing := p.basis.x * (1.0 if side >= 0 else -1.0)
        var axes := Basis(Vector3.UP.cross(facing), Vector3.UP, facing)
        poses.append(Transform3D(axes, p.position + facing * p.get_aabb().size.x * .5))
    print("Улица ",COUNT," мест, ", blocks.size()," кварталов, 30 ближайших до ",closeness[plots[29]]," м")
    if OS.has_environment("STREET_SHOTS"):
        shot_variant = OS.get_environment("STREET_SHOTS")
    super._ready()


func _exit_tree() -> void:
    template.free()


func cycles() -> void:
    sequence.assign(OS.get_environment("STREET_MODES").split(",",false))
    if OS.get_environment("STREET_SHORT") == "1":
        route_end = 19 # От рынка за ров. За городом ни одного дополнительного дома.
    if sequence.is_empty():
        fail("Не выбраны варианты улицы")


func plot_scale(index: int) -> Vector3:
    return Geometry.proportions(plots[index])


func apply_variant() -> void:
    if shots:
        variant = shot_variant
    if street:
        street.free()
    street = Node3D.new()
    add_child(street)
    viewport.use_occlusion_culling = variant == "occlusion"
    env.sdfgi_enabled = variant == "sdfgi"
    for p in plots:
        p.visible = variant == "grey"
    if variant == "grey":
        return
    if variant == "auto" and not automatic:
        var imp := ImporterMesh.from_mesh(source[0])
        imp.generate_lods(60,25,[])
        var lods := []
        for i in imp.get_surface_count():
            lods.append(imp.get_surface_lod_count(i))
        automatic = imp.get_mesh()
        print("Автоуровни поверхностей ",lods)
        if lods.max() == 0:
            fail("Godot не создал уровни")
            return
    if variant == "split" and split.is_empty():
        slice_near()
    if variant in ["unique","city","ceiling"] and unique.is_empty():
        for i in COUNT:
            for level in 3:
                unique.append(Geometry.vary(source[level],plot_scale(i),i))
    if variant == "multimesh":
        batches()
        return
    if variant in ["vertex","lightmap"] and not lighting:
        lighting = Light.new()
        lighting.prepare(source)
    if variant in ["library","city","ceiling"] and not clothes.library:
        clothes.library = load(Buildings.LIBRARY).new()
    if variant in ["stone","wall","city","ceiling"]:
        fortification()
    var lit: Array[MeshInstance3D] = []
    var merged := {}
    if variant == "hlod":
        for key in blocks:
            var combined := block_mesh(blocks[key])
            var parent := piece(combined,Transform3D.IDENTITY)
            Buildings.ranges(parent,2)
            for i in blocks[key]:
                merged[i] = parent
    for i in COUNT:
        var scale := Geometry.proportions(plots[i])
        var pose := poses[i].scaled_local(scale)
        if variant == "occlusion":
            var occ := OccluderInstance3D.new()
            var box := BoxOccluder3D.new()
            box.size = Vector3(7.1,5.25,12.15)*scale
            occ.occluder = box
            occ.transform = poses[i].translated_local(Vector3(0,2.65,-6.475)*scale)
            street.add_child(occ)
        if variant == "fixed":
            piece(source[fixed_level(i)],pose)
        elif variant == "auto":
            piece(automatic,pose)
        else:
            var stack := [[],[],[]]
            for level in 3:
                if variant == "hlod" and level == 2:
                    continue
                if variant == "split" and level == 0:
                    for part in split:
                        var sub := piece(part,pose)
                        sub.custom_aabb = source[0].get_aabb()
                        Buildings.ranges(sub,0)
                    continue
                var node: MeshInstance3D
                if variant in ["unique","city","ceiling"]:
                    node = piece(unique[3*i+level],poses[i])
                    node.custom_aabb = unique[3*i].get_aabb()
                elif variant == "vertex" or variant == "lightmap":
                    var mesh := lighting.vertices[level] if variant == "vertex" else lighting.maps[level]
                    node = piece(mesh,pose)
                    node.custom_aabb = source[0].get_aabb()
                    lit.append(node)
                else:
                    node = piece(source[level],pose)
                    node.custom_aabb = source[0].get_aabb()
                if variant in ["library","city","ceiling"]:
                    if not clothes.dress(node,sin(float(i)),pose.origin.y):
                        fail("Не найдена замена материала дома")
                        return
                Buildings.ranges(node,level)
                stack[level].append(node)
                if variant == "hlod" and level == 1:
                    node.visibility_range_end = 0
                    node.visibility_parent = node.get_path_to(merged[i])
            if variant in ["blend","city","ceiling"]:
                Buildings.blend(stack)
    if variant == "lightmap":
        lighting.bind(street,lit)


func piece(mesh: Mesh, pose: Transform3D) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    node.mesh = mesh
    node.transform = pose
    street.add_child(node)
    return node


func fixed_level(index: int) -> int:
    return 0 if index < 30 else 1 if index < 130 else 2


func batches() -> void:
    # Специально благоприятный случай для повторов. Вся оболочка общая.
    for cell: Array in blocks.values():
        for level in 3:
            var batch := MultiMesh.new()
            batch.transform_format = MultiMesh.TRANSFORM_3D
            batch.mesh = source[level]
            var matching := cell.filter(func(i): return fixed_level(i)==level)
            if matching.is_empty():
                continue
            batch.instance_count = matching.size()
            for j in matching.size():
                var i: int = matching[j]
                batch.set_instance_transform(j,poses[i].scaled_local(Geometry.proportions(plots[i])))
            var item := MultiMeshInstance3D.new()
            item.multimesh = batch
            street.add_child(item)


func block_mesh(cell: Array) -> ArrayMesh:
    # Только дальние три поверхности. Вблизи каждый дом по-прежнему отдельный.
    var result := ArrayMesh.new()
    for slot in source[2].get_surface_count():
        var surface := SurfaceTool.new()
        surface.begin(Mesh.PRIMITIVE_TRIANGLES)
        for i in cell:
            surface.append_from(source[2],slot,poses[i].scaled_local(Geometry.proportions(plots[i])))
        surface.set_material(source[2].surface_get_material(slot))
        surface.commit(result)
    return result


func slice_near() -> void:
    # Контроль цены разбиения: те же индексы и материалы, до 80 рисуемых частей.
    for slot in source[0].get_surface_count():
        var arrays := source[0].surface_get_arrays(slot)
        var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
        var step := ceili(indices.size()/30.0)*3
        for start in range(0,indices.size(),step):
            arrays[Mesh.ARRAY_INDEX] = indices.slice(start,start+step)
            var one := ArrayMesh.new()
            one.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
            one.surface_set_material(0,source[0].surface_get_material(slot))
            split.append(one)
    print("Частей на ближнем уровне ",split.size())

func fortification() -> void:
    # Дополнительная нагрузка поверх прежней стены. Не источник исторической планировки.
    var sites: Array[Transform3D] = []
    for part in world.town.get_children():
        if String(part.name).begins_with("SM_turm-") or String(part.name).ends_with("tor"):
            sites.append(part.transform)
    sites.sort_custom(func(a,b): return atan2(a.origin.x,a.origin.z) < atan2(b.origin.x,b.origin.z))
    if sites.size() < 20:
        fail("У стены не хватает башен или ворот")
        return
    print("Особых зданий в нагрузочной пробе ",sites.size())
    if variant != "wall":
        stone_module("Hadertor",sites)
    if variant != "stone":
        var ring := Curve3D.new()
        for pose in sites:
            ring.add_point(pose.origin)
        ring.add_point(sites[0].origin)
        var sections: Array[Transform3D] = []
        var length := ring.get_baked_length()
        for i in 50:
            var a := ring.sample_baked(i*length/50)
            var b := ring.sample_baked((i+1)*length/50)
            var tangent := Vector3(b.x-a.x,0,b.z-a.z).normalized()
            sections.append(Transform3D(Basis(tangent,Vector3.UP,tangent.cross(Vector3.UP)),(a+b)*.5))
        stone_module("Curtain",sections)


func stone_file(key: String) -> String:
    return key+"Limit" if variant == "ceiling" else key


func stone_module(key: String, sites: Array[Transform3D]) -> void:
    var filename := stone_file(key)
    var model := (load("res://"+filename+".glb") as PackedScene).instantiate()
    var levels: Array[MeshInstance3D] = []
    for level in 3:
        var matches := model.find_children("SM_*_LOD"+str(level),"MeshInstance3D",true,false)
        if matches.size()!=1:
            fail(filename + " нужен один неподвижный меш на уровень")
            model.free()
            return
        levels.append(matches[0])
    for level in 3:
        var mesh: ArrayMesh = levels[level].mesh
        var center := mesh.get_aabb().get_center()
        var bounds: AABB = levels[0].mesh.get_aabb()
        for slot in mesh.get_surface_count():
            var mat := mesh.surface_get_material(slot)
            if mat.vertex_color_use_as_albedo:
                mesh.surface_set_material(slot,Buildings.flat(mat))
        for index in sites.size():
            var site := sites[index]
            var model_mesh := mesh
            if variant == "ceiling":
                # Сохраняем план и проезд, меняем только высоту и возраст. Свои буферы на каждое здание.
                var scale := Vector3(1,1+index*.0005,1)
                model_mesh = Geometry.vary(mesh,scale,index)
            var node := piece(model_mesh,site.translated_local(-Vector3(center.x,0,center.z)))
            node.custom_aabb = bounds
            Buildings.ranges(node,level)
            if variant in ["city","ceiling"] and not clothes.dress(node,.1,site.origin.y):
                fail("Не найдена замена материала стены")
                return
    model.free()
