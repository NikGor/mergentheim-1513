extends "res://peaks.gd"
## Изолированный процесс на вариант, один прогрев и три прохода. Игровую сцену не меняем.
var mode := OS.get_environment("QUALITY_MODE")
var configured := false
var source_model: Node3D
var library: RefCounted
var surface_code := ""
var light_data: LightmapGIData
var real := false
var sign_enabled := false
var near_limit := 18.0
var single := mode.begins_with("one")
var dimensions: Array[Vector3] = []
const STONE := ["MAT_Rubble","MAT_Ashlar"]
const PAVING := ["MAT_Cobble"]
const ROOF := ["MAT_Tile"]
const LANE := [Vector2(0,0),Vector2(0,42),Vector2(0,60),Vector2(-5,69),Vector2(-23,70),
    Vector2(-35,67),Vector2(-46,66),Vector2(-64,63),Vector2(-76,61),Vector2(-84,59),
    Vector2(-95,57),Vector2(-104,56),Vector2(-108,55),Vector2(-110,55),Vector2(-115,54),
    Vector2(-122,53),Vector2(-130,51),Vector2(-140,49),Vector2(-149,48)]


func _ready() -> void:
    var season := "day" if mode=="morning" else "afternoon"
    var day := (load("res://"+season+".tscn") as PackedScene).instantiate() as WorldEnvironment
    world.get_node("Day").environment = day.environment
    world.sun.hide()
    world.sun = day.get_node("Sun")
    world.sun.owner = null
    world.sun.reparent(world,false)
    day.free()
    var asset := OS.get_environment("QUALITY_HOUSE")
    real = asset.begins_with("House")
    sign_enabled = mode in ["sign","max","combined","balanced","chosen"] or mode.ends_with("_all")
    if mode.begins_with("lane") or single:
        path_points = LANE
        route_end = LANE.size()
    if mode in ["base","morning"]:
        near_limit = Buildings.NEAR
    if mode == "fifteen":
        near_limit = 15
    super._ready()


func _exit_tree() -> void:
    if source_model:
        source_model.free()
    super._exit_tree()


func _physics_process(delta: float) -> void:
    var before := walker.rotation.y
    var pitch := walker.eyes.rotation.x
    super._physics_process(delta)
    if (mode.begins_with("lane") or single) and point>=10 and point<=16:
        var aim := Vector3(-110.5,4.0,59.9)-walker.position
        walker.rotation.y = lerp_angle(before,atan2(-aim.x,-aim.z),.14)
        walker.eyes.rotation.x = lerpf(pitch,.24,.09)


func cycles() -> void:
    route_end = 19
    sequence.assign([mode,mode,mode,mode])


func stone_file(key: String) -> String:
    if key=="Hadertor" and (mode in ["special","max","combined","balanced","chosen"] or mode.ends_with("_all")):
        return "Hadertor120"
    return super.stone_file(key)


func stone_module(key: String, sites: Array[Transform3D]) -> void:
    # У испытательных повторов нет географической привязки. На пути камера должна видеть
    # настоящий проезд. Оба исходных меша камня даны от порога ворот со стороны города.
    var gate := world.town.get_node("SM_hadertor") as MeshInstance3D
    var start := street.get_child_count()
    super.stone_module(key,sites)
    # fill_budget делит крупную поверхность на несколько вызовов. У дроблёного камня
    # должны остаться его шейдер и карты, даже если свободные имена в палитре кончились.
    var replacements := {}
    for i in range(start,street.get_child_count()):
        var part := street.get_child(i) as MeshInstance3D
        for slot in part.mesh.get_surface_count():
            var name_ := part.mesh.surface_get_material(slot).resource_name
            if name_ in ["MAT_Water","MAT_Straw"]:
                if not replacements.has(name_):
                    var stone := "MAT_Ashlar" if key=="Hadertor" else "MAT_Rubble"
                    replacements[name_] = library.materials[stone].duplicate()
                part.set_surface_override_material(slot,replacements[name_])
    var nearest := 0
    for i in sites.size():
        if sites[i].origin.distance_to(gate.position)<sites[nearest].origin.distance_to(gate.position):
            nearest = i
    for level in 3:
        var node := street.get_child(start+level*sites.size()+nearest) as MeshInstance3D
        node.transform = gate.transform.translated_local(Vector3(0,0,gate.get_aabb().end.z))
    gate.hide()


func plot_scale(index: int) -> Vector3:
    return dimensions[index]


func align_facades() -> void:
    var plans: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://facades.json"))
    for i in COUNT:
        var lot: Array = plans[plots[i].name]
        var face := Vector3(lot[3],0,lot[4])
        poses[i] = Transform3D(Basis(Vector3.UP.cross(face),Vector3.UP,face),Vector3(lot[0],lot[2],lot[1]))
        dimensions.append(Vector3(lot[5]/7.56,plots[i].get_aabb().end.y/12.49,lot[6]/12.95))


func apply_variant() -> void:
    if configured:
        return
    configured = true
    clothes.library = load(Buildings.LIBRARY).new()
    library = clothes.library
    var asset := OS.get_environment("QUALITY_HOUSE")
    if asset:
        source_model = (load("res://"+asset+".glb") as PackedScene).instantiate()
        for level in 3:
            var parts := source_model.find_children("SM_*_LOD"+str(level),"MeshInstance3D",true,false)
            if parts.size()!=1:
                fail("На уровне нужен один статичный меш")
                return
            source[level] = parts[0].mesh
    if mode == "bake":
        # На отдельной копии. Авторазвёртка использует UV2 вместо Piece.
        lighting = Light.new()
        lighting.prepare(source)
        source = lighting.maps
    for i in source[0].get_surface_count():
        if source[0].surface_get_material(i).resource_name=="MAT_Sign":
            sign_enabled = false
    if sign_enabled:
        add_signs()
    var pom: Array = []
    var package := mode in ["pom","max","combined","balanced","chosen"] or mode.ends_with("_all")
    if mode == "stone" or package:
        pom.append_array(STONE)
    if mode == "tile" or package:
        pom.append_array(ROOF)
    if mode == "cobble" or package:
        pom.append_array(PAVING)
    if pom:
        configure_depth(pom)
    pave()
    var request := mode
    align_facades()
    variant = "grey" if single else "ceiling"
    shot_variant = variant
    super.apply_variant()
    variant = request
    env.sdfgi_enabled = mode == "sdfgi"
    env.ssao_enabled = mode != "no_ao"
    if mode in ["ssil","max"]:
        env.ssil_enabled = true
        env.ssil_radius = 3.5
        env.ssil_intensity = 1.35
    if mode in ["soft","max","combined"] or mode.ends_with("_all"):
        world.sun.light_angular_distance = .54
    var lit: Array[MeshInstance3D] = []
    var nodes := street.get_children()
    # В конце списка стенда по одному узлу на каждый уровень каждого дома.
    var start := nodes.size()-COUNT*3
    for i in (0 if single else COUNT):
        for level in 3:
            var node := nodes[start+i*3+level] as MeshInstance3D
            if node.mesh != unique[i*3+level]:
                fail("Сбился порядок уровней")
                return
            if level==1:
                node.visibility_range_begin = near_limit
                node.visibility_range_begin_margin = 3.0 if near_limit==Buildings.NEAR else 2.0
            lit.append(node)
    if mode == "bake":
        bind_maps(lit)
    if real:
        var anchor := source_model.duplicate() as Node3D
        var issue := clothes.install(world,anchor,world.placeholders)
        if issue or not clothes.installed.has("SM_ochsengasse-13"):
            fail("Дом 13 не установлен "+issue)
            return
        world.set_placeholder_enabled("SM_ochsengasse-13",false)
        for node: MeshInstance3D in anchor.find_children("SM_*_LOD1","MeshInstance3D",true,false):
            node.visibility_range_begin = near_limit
            node.visibility_range_begin_margin = 2
        print("Дом 13 установлен на своём участке ",anchor.position)
    var counts := []
    for mesh in source:
        var indices := 0
        for slot in mesh.get_surface_count():
            indices += mesh.surface_get_array_index_len(slot)
        counts.append([indices/3,mesh.get_surface_count()])
    print("Стенд ",mode," домов ",unique.size()/3,", уровни ",counts," порог ",near_limit,
          " тени ",world.sun.light_angular_distance," SSAO ",env.ssao_enabled," SSIL ",env.ssil_enabled,
          " SDFGI ",env.sdfgi_enabled," освещение ",env.tonemap_exposure," счётчик ",OS.get_process_id())


func add_signs() -> void:
    var mesh := source[0]
    var verts := PackedVector3Array()
    var indices := PackedInt32Array()
    var uv := PackedVector2Array()
    var colors := PackedColorArray()
    var normals := PackedVector3Array()
    # Четыре участка одной поверхности, одна общая карта с порогом и сглаживанием края.
    for rect: Rect2 in [Rect2(-.66,3.8,1.32,1.12),Rect2(-3.65,.53,.48,2.1),
                        Rect2(2.55,.47,.86,1.84),Rect2(-.61,6.6,1.22,1.26)]:
        var id := verts.size()
        indices.append_array([id,id+2,id+1,id,id+3,id+2])
        for pos: Vector2 in [Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0,1)]:
            var p := rect.position+rect.size*pos
            verts.append(Vector3(p.x,p.y,.23 if p.y>6 else -.035))
            uv.append((Vector2(id/4,0)+Vector2(pos.x,1-pos.y))*.25)
            normals.append(Vector3.BACK)
            colors.append(Color(.18,.05,.22,.38))
    var arrays := []
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX] = verts
    arrays[Mesh.ARRAY_NORMAL] = normals
    arrays[Mesh.ARRAY_INDEX] = indices
    arrays[Mesh.ARRAY_TEX_UV] = uv
    arrays[Mesh.ARRAY_COLOR] = colors
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    mesh.surface_set_material(mesh.get_surface_count()-1,library.materials["MAT_Sign"])


func pave() -> void:
    var piece := world.town.get_node("SM_Boden_Stadt") as MeshInstance3D
    var new_mesh := ArrayMesh.new()
    var paths := 0
    for slot in piece.mesh.get_surface_count():
        var mat := piece.mesh.surface_get_material(slot)
        var arrays := piece.mesh.surface_get_arrays(slot)
        if mat.resource_name in ["M_Weg","M_Hof"]:
            var uv := PackedVector2Array()
            var tangents := PackedFloat32Array()
            var wear := PackedColorArray()
            for v: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
                uv.append(Vector2(v.x,v.z+1))
                tangents.append_array([1.,0.,0.,-1.])
                wear.append(Color(.28,.03,.45,.53))
            arrays[Mesh.ARRAY_TEX_UV] = uv
            arrays[Mesh.ARRAY_TANGENT] = tangents
            arrays[Mesh.ARRAY_COLOR] = wear
            mat = library.materials["MAT_Cobble"]
            paths += 1
        new_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
        new_mesh.surface_set_material(slot,mat)
    if paths!=2:
        fail("Не найдены дороги и дворы")
    piece.mesh = new_mesh


func configure_depth(names: Array) -> void:
    var shader := Shader.new()
    shader.code = load("res://assets/materials/surface.gdshader").code.replace(
        "void fragment() {",FileAccess.get_file_as_string("res://depth.txt")+"\nvoid fragment() {").replace(
        "cover(st, paint, relief_sample);","st = relief_uv(st, VIEW, TANGENT, BINORMAL, NORMAL, length(VERTEX));\n    cover(st, paint, relief_sample);")
    if "st = relief_uv" not in shader.code:
        fail("Изменилась точка подстановки рельефа")
    for key in names:
        var mat: ShaderMaterial = library.materials[key]
        var stream := FileAccess.open("res://"+key+".bin",FileAccess.READ)
        var width := stream.get_32()
        var height := stream.get_32()
        var image := Image.create_from_data(width,height,false,Image.FORMAT_R8,stream.get_buffer(width*height))
        image.generate_mipmaps()
        var params := {}
        for uniform in mat.shader.get_shader_uniform_list():
            params[uniform.name] = mat.get_shader_parameter(uniform.name)
        mat.shader = shader
        for param in params:
            if params[param]!=null:
                mat.set_shader_parameter(param,params[param])
        mat.set_shader_parameter("layer_height",ImageTexture.create_from_image(image))
        mat.set_shader_parameter("thickness",.018 if key=="MAT_Tile" else .029)


func bind_maps(users: Array[MeshInstance3D]) -> void:
    var map := LightmapGI.new()
    street.add_child(map)
    var atlas := Image.create_empty(384,384,false,Image.FORMAT_RGBAH)
    atlas.fill(Color(.35,.37,.40))
    var rects := [Rect2i(0,0,256,256),Rect2i(256,0,128,128),Rect2i(256,128,64,64)]
    for level in 3:
        var image := lighting.texture.get_layer_data(level)
        image.resize(rects[level].size.x,rects[level].size.y,Image.INTERPOLATE_BILINEAR)
        atlas.blit_rect(image,Rect2i(Vector2i.ZERO,image.get_size()),rects[level].position)
    var layers: Array[Image] = []
    for i in COUNT:
        layers.append(atlas)
    var texture := Texture2DArray.new()
    if texture.create_from_images(layers)!=OK:
        fail("Не созданы слои запечённого света")
        return
    var textures: Array[TextureLayered] = [texture]
    light_data = LightmapGIData.new()
    light_data.lightmap_textures = textures
    for i in users.size():
        var rect: Rect2i = rects[i%3]
        var box := Rect2(Vector2(rect.position)/384,Vector2(rect.size)/384)
        light_data.add_user(map.get_path_to(users[i]),box,i/3,-1)
    map.light_data = light_data
    print("Запечённый свет ",texture.get_layers()," слоёв, ",light_data.get_user_count()," узлов")

