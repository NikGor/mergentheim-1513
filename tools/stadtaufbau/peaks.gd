extends "res://street.gd"

var timing := preload("timing.gd").new()


func apply_variant() -> void:
    var requested := variant
    if requested == "pinned":
        variant = "ceiling"
    super.apply_variant()
    variant = requested
    if requested != "pinned":
        return
    # Для контроля замораживаем выбор уровней относительно одной точки, маршрут тот же.
    for node: MeshInstance3D in street.find_children("*","MeshInstance3D",true,false):
        var bounds := node.get_aabb() if node.custom_aabb.size == Vector3.ZERO else node.custom_aabb
        var distance := (node.global_transform * bounds.get_center()).distance_to(Vector3(15,1,-120))
        var start := node.visibility_range_begin
        var stop := node.visibility_range_end
        if not stop:
            stop = Buildings.NEAR if start == 0 else Buildings.FAR if start == Buildings.NEAR else 0.0
        node.visibility_parent = NodePath()
        node.visibility_range_begin = 0
        node.visibility_range_end = 0
        node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
        node.visible = distance >= start and (stop == 0 or distance < stop)


func record(now: int, index: int) -> void:
    timing.sample(now)
    super.record(now,index)


func flush_pass() -> void:
    super.flush_pass()
    timing.flush()
