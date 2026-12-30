extends SceneTree

const Geometry = preload("geometry.gd")
var held: Array[ArrayMesh] = []
var roots: Array[MeshInstance3D] = []


func _initialize() -> void:
    run.call_deferred()


func snapshot(label: String) -> void:
    for i in 12:
        await RenderingServer.frame_post_draw
    var gpu: Array = []
    OS.execute("nvidia-smi", ["--query-gpu=memory.used", "--format=csv,noheader,nounits"], gpu)
    var rss := 0
    var f := FileAccess.open("/proc/self/status", FileAccess.READ)
    if f:
        for i in 60:
            var row := f.get_line()
            if row.begins_with("VmRSS:"):
                rss = row.trim_prefix("VmRSS:").strip_edges().to_int()
                break
    print("RAM ",label, " буферы ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED),
        " текстуры ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED),
        " итого ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED),
        " RSS КиБ ",rss, " GPU МиБ ",str(gpu[0]).strip_edges() if gpu else "-")


func run() -> void:
    var town := (load("res://assets/stadt.glb") as PackedScene).instantiate()
    var template := (load("res://probe.glb") as PackedScene).instantiate() as Node3D
    var source := Geometry.levels(template)
    var plots: Array[MeshInstance3D] = []
    for p in town.get_children():
        if String(p.name).begins_with("SM_Haus_"):
            plots.append(p)
    for mesh in source:
        var vc := 0
        var tc := 0
        for i in mesh.get_surface_count():
            vc += mesh.surface_get_array_len(i)
            tc += int(mesh.surface_get_array_index_len(i)/3.0)
            var format := mesh.surface_get_format(i)
            for flag in [Mesh.ARRAY_FORMAT_TEX_UV, Mesh.ARRAY_FORMAT_NORMAL, Mesh.ARRAY_FORMAT_TANGENT, Mesh.ARRAY_FORMAT_COLOR]:
                if not format & flag:
                    push_error("Неполный набор каналов")
                    quit(1)
                    return
        print("LOD ", tc, " тр., ", vc, " вершин, ", mesh.get_surface_count(), " поверхностей, сетка тени ", mesh.shadow_mesh != null)
    if plots.size() != 437:
        push_error("Изменилось число участков")
        quit(1)
        return
    await snapshot("start")
    for p in plots:
        for i in 3:
            var part := MeshInstance3D.new()
            part.mesh = source[i]
            part.visible = false
            root.add_child(part)
            roots.append(part)
    await snapshot("shared_437")
    for i in [2,1,0]:
        for j in plots.size():
            var mesh := Geometry.vary(source[i], Geometry.proportions(plots[j]), j)
            roots[3*j+i].mesh = mesh
            held.append(mesh)
            if j % 32 == 31:
                await process_frame
        await snapshot("plus_LOD%d" % i)
    var rids := {}
    for mesh in held:
        rids[mesh.get_rid()] = true
    print("Разных сеток ",rids.size())
    town.free()
    template.free()
    quit(0 if rids.size() == 437*3 else 1)
