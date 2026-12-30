extends RefCounted

## Цену двух способов хранения сравниваем на одной локальной видимости неба.
## Восемь направлений на вершину, радиус 2 м. Только оболочка этого дома.
const SIDE := 384
var vertices: Array[ArrayMesh] = []
var maps: Array[ArrayMesh] = []
var texture := Texture2DArray.new()
var data := LightmapGIData.new()


func accessibility(tree: TriangleMesh, point: Vector3, normal: Vector3) -> float:
    var origin := point + normal*.012
    var u := normal.cross(Vector3.UP if absf(normal.y)<.9 else Vector3.RIGHT).normalized()
    var v := u.cross(normal)
    var visible := 0.0
    for i in 8:
        var angle := i*TAU/8
        var dir := (normal*(.55 if i%2 else 1.45) + u*cos(angle)+v*sin(angle)).normalized()
        if tree.intersect_segment(origin,origin+dir*2.0).is_empty():
            visible += .125
    return visible


func paint(image: Image, a: Vector2, b: Vector2, c: Vector2, factors: Vector3) -> void:
    var lo := Vector2i(a.min(b).min(c).floor()).max(Vector2i.ZERO)
    var hi := Vector2i(a.max(b).max(c).ceil()).min(Vector2i.ONE*(SIDE-1))
    var den := (b-a).cross(c-a)
    if absf(den)<1e-6:
        return
    for y in range(lo.y,hi.y+1):
        for x in range(lo.x,hi.x+1):
            var q := Vector2(x+.5,y+.5)-a
            var s := q.cross(c-a)/den
            var t := (b-a).cross(q)/den
            if minf(minf(s,t),1-s-t) >= -.03:
                var light := .35+.65*Vector3(1-s-t,s,t).dot(factors)
                image.set_pixel(x,y,Color(.35,.37,.40,1)*light)


func prepare(source: Array[ArrayMesh]) -> void:
    var images: Array[Image] = []
    var shader := Shader.new()
    shader.code = """shader_type spatial;
        uniform vec4 base : source_color;
        void fragment() { ALBEDO = base.rgb; ROUGHNESS = .89; AO = UV2.x; }"""
    for mesh in source:
        var mapped := mesh.duplicate() as ArrayMesh
        var status := mapped.lightmap_unwrap(Transform3D.IDENTITY,.2)
        print("UV2 ",mapped.lightmap_size_hint," результат ",status)
        if status != OK or mapped.lightmap_size_hint.x > SIDE or mapped.lightmap_size_hint.y > SIDE:
            push_error("Нужен больший атлас")
            return
        var tree := mapped.generate_triangle_mesh()
        var image := Image.create_empty(SIDE,SIDE,false,Image.FORMAT_RGBAH)
        image.fill(Color(.35,.37,.40))
        var shaded := ArrayMesh.new()
        for i in mapped.get_surface_count():
            var arrays := mapped.surface_get_arrays(i)
            var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
            var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
            var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
            var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
            var ao := PackedVector2Array()
            for j in points.size():
                var f := accessibility(tree,points[j],normals[j])
                ao.append(Vector2(f,0))
            for j in range(0,ids.size(),3):
                var a := ids[j]
                var b := ids[j+1]
                var c := ids[j+2]
                paint(image,uv[a]*SIDE,uv[b]*SIDE,uv[c]*SIDE,Vector3(ao[a].x,ao[b].x,ao[c].x))
            arrays[Mesh.ARRAY_TEX_UV2] = ao
            shaded.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
            var m := ShaderMaterial.new()
            m.shader = shader
            m.set_shader_parameter("base",mapped.surface_get_material(i).albedo_color)
            shaded.surface_set_material(i,m)
        images.append(image)
        maps.append(mapped)
        vertices.append(shaded)
    var error := texture.create_from_images(images)
    print("Три карты RGBAH ",SIDE," × ",SIDE,", код ",error)
    var textures: Array[TextureLayered] = [texture]
    data.lightmap_textures = textures


func bind(parent: Node3D, houses: Array[MeshInstance3D]) -> void:
    var map := LightmapGI.new()
    var info := LightmapGIData.new()
    parent.add_child(map)
    info.lightmap_textures = data.lightmap_textures
    for i in houses.size():
        info.add_user(map.get_path_to(houses[i]), Rect2(0,0,1,1), i%3, -1)
    map.light_data = info
    print("Пользователей LightmapGI ",info.get_user_count())
