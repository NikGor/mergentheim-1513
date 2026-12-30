extends Node

## Динамика наружного привода. Подключать после загрузки GLB и назначения общей палитры.
## Q в м³/с. При открытии 0,32 м принято Q = 0,62 × 1,6 × 0,32 × 4,95.
const NOMINAL := 1.571328
const AXIS := Vector3(-9.10, -2.30, -3.1)
const OMEGA := TAU / 6.0
const RELAX := 1.20
var discharge := NOMINAL
var ratio := 1.0
var phase := 0.0
var wheels: Array[MeshInstance3D] = []
var gates: Array[MeshInstance3D] = []
var current: Array[MeshInstance3D] = []


func set_flow(rate: float) -> void:
    discharge = clampf(rate, 0.0, NOMINAL * 0.49 / 0.32)


func attach(mill: Node3D, reach: Node3D) -> void:
    if mill.has_node("WaterDrive"):
        push_error("WaterDrive already attached")
        return
    name = "WaterDrive"
    mill.add_child(self)
    var floors := mill.find_children("SM_Pfaffenmuehle_*", "MeshInstance3D", true, false)
    # Отвязываем дальние уровни до замены базовой сетки. Godot удаляет её
    # экземпляр при смене Mesh, зависимость прежнего экземпляра не переносится.
    var links: Dictionary[MeshInstance3D,NodePath] = {}
    for part: MeshInstance3D in floors:
        links[part]=part.visibility_parent
        part.visibility_parent=NodePath()
    for part: MeshInstance3D in floors:
        split(part)
    for part: MeshInstance3D in floors:
        part.visibility_parent=links[part]
        if not part.visibility_parent.is_empty():
            for child: Node in part.get_children():
                if child is MeshInstance3D:
                    child.visibility_parent=child.get_path_to(part.get_node(part.visibility_parent))
    current=channel(reach,4.95)
    if current.size()!=1:
        push_error("Use exactly one wet surface per reach")
        return
    if wheels.size() != 3 or gates.size() != 2:
        push_error("Check mill surface names or missing LOD")
        return
    split_flows(mill, current[0])
    advance(0.0)


func split_flows(mill: Node3D, wet: MeshInstance3D) -> void:
    # Рабочий жёлоб, боковой сброс и оба бьефа имеют общую кромку,
    # но разные скорости. Группируем исходные треугольники один раз.
    var arrays := wet.mesh.surface_get_arrays(0)
    var material := wet.get_active_material(0)
    var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
    var to_mill := mill.global_transform.affine_inverse() * wet.global_transform
    var zones: Array[PackedInt32Array] = [PackedInt32Array(),PackedInt32Array(),PackedInt32Array(),PackedInt32Array()]
    for i in range(0,indices.size(),3):
        var p := to_mill * ((positions[indices[i]] + positions[indices[i+1]] + positions[indices[i+2]])/3.0)
        var lane := 0 if absf(p.x-AXIS.x)<1.0 else 1
        if p.z>5.95:
            lane=2
        elif p.z<AXIS.z:
            lane=3
        zones[lane].append_array(indices.slice(i,i+3))
    var labels := ["Jet","Bypass","Upstream","Tail"]
    for lane in zones.size():
        if zones[lane].is_empty():
            push_error("Missing water reach "+str(labels[lane]))
            return
        var part := wet
        if lane:
            part=MeshInstance3D.new()
            wet.add_child(part)
            current.append(part)
        part.name=labels[lane]
        var mesh := ArrayMesh.new()
        arrays[Mesh.ARRAY_INDEX]=zones[lane]
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
        mesh.surface_set_material(0,material)
        part.mesh=mesh
        part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func channel(reach: Node3D,speed: float) -> Array[MeshInstance3D]:
    # Экспортёр соединяет землю и воду в один уровень по материалам. Восстанавливаем
    # независимую отбраковку тени воды без изменения общей сетки и карты берега.
    var result: Array[MeshInstance3D] = []
    for part: MeshInstance3D in reach.find_children("SM_*","MeshInstance3D",true,false):
        var original := part.mesh
        var bed := ArrayMesh.new()
        var surface := -1
        for i in original.get_surface_count():
            if original.surface_get_material(i).resource_name=="MAT_Water":
                surface=i
                break
        if surface<0:
            continue
        var wet := part
        if original.get_surface_count()>1:
            wet = MeshInstance3D.new()
            var water := ArrayMesh.new()
            wet.name = "Current"
            part.add_child(wet)
            for i in original.get_surface_count():
                var target := water if i==surface else bed
                target.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, original.surface_get_arrays(i))
                target.surface_set_material(target.get_surface_count()-1, part.get_active_material(i))
                part.set_surface_override_material(i,null)
            part.mesh=bed
            wet.mesh=water
        wet.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        wet.set_instance_shader_parameter("flow_speed",speed)
        result.append(wet)
    return result


func split(part: MeshInstance3D) -> void:
    # Сборщик сохраняет одну сетку на уровень. Отделяем два материала один раз,
    # не меняя общий Mesh или шейдер. Плоскость щита на дальнем уровне опущена.
    var original := part.mesh
    var shell := ArrayMesh.new()
    var fixed: Array[Material] = []
    for i in original.get_surface_count():
        var m := original.surface_get_material(i)
        var active := part.get_active_material(i)
        if m.resource_name in ["MAT_Oak_Fresh", "MAT_Board"]:
            var moving := MeshInstance3D.new()
            var mesh := ArrayMesh.new()
            mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, original.surface_get_arrays(i))
            mesh.surface_set_material(0, active)
            moving.mesh = mesh
            part.add_child(moving)
            moving.visibility_range_begin = part.visibility_range_begin
            moving.visibility_range_end = part.visibility_range_end
            moving.visibility_range_begin_margin = part.visibility_range_begin_margin
            moving.visibility_range_end_margin = part.visibility_range_end_margin
            moving.visibility_range_fade_mode = part.visibility_range_fade_mode
            for param in ["floor_y","house_tone"]:
                var value: Variant = part.get_instance_shader_parameter(param)
                if value != null:
                    moving.set_instance_shader_parameter(param,value)
            if m.resource_name == "MAT_Oak_Fresh":
                wheels.append(moving)
                moving.name = "Waterwheel"
            else:
                gates.append(moving)
                moving.name = "Gate"
        else:
            shell.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, original.surface_get_arrays(i))
            shell.surface_set_material(fixed.size(), active)
            fixed.append(active)
    for i in original.get_surface_count():
        part.set_surface_override_material(i, null)
    part.mesh = shell


func advance(delta: float) -> void:
    var target := discharge / NOMINAL
    var decay := exp(-delta / RELAX)
    # Точный интеграл первого порядка. Последний угол и первый разделяет обычный шаг.
    var rotation_step := OMEGA * (target * delta + (ratio - target) * RELAX * (1.0 - decay))
    phase = fposmod(phase + rotation_step, TAU)
    ratio = target + (ratio - target) * decay
    var pose := Basis(Vector3.RIGHT, phase)
    for part in wheels:
        part.transform = Transform3D(pose, AXIS - pose * AXIS)
        var shell := part.get_parent() as MeshInstance3D
        part.custom_aabb = part.transform.inverse() * shell.custom_aabb
    for part in gates:
        part.position.y = 0.32 * (ratio - 1.0)
        var shell := part.get_parent() as MeshInstance3D
        part.custom_aabb = part.transform.inverse() * shell.custom_aabb
    if current.size()==4:
        # При закрытии щита боковой поток сохраняется.
        var relief := clampf(1.0 - ratio, -0.5, 1.0)
        current[0].set_instance_shader_parameter("flow_speed", 4.95 * ratio)
        current[1].set_instance_shader_parameter("flow_speed", 1.60 + .82 * relief)
        current[2].set_instance_shader_parameter("flow_speed", .36)
        current[3].set_instance_shader_parameter("flow_speed", .72)


func _process(delta: float) -> void:
    advance(delta)
