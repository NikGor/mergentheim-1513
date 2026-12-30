extends "res://tests/measure.gd"

var timing := preload("timing.gd").new()


func cycles() -> void:
    sequence.assign(OS.get_environment("STREET_MODES").split(","))
    route_end = 19


func apply_variant() -> void:
    for row: Dictionary in world.city.rows:
        if row.kind in ["prop","tree"]:
            world.city.roots[row.id].visible = variant == "both" or variant == row.kind+"s"


func record(now: int, index: int) -> void:
    timing.sample(now)
    super.record(now,index)


func flush_pass() -> void:
    super.flush_pass()
    timing.flush()
