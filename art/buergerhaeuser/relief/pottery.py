"""Предметы с исходными UV и Wear из мастерской утвари, без новой коллизии."""


def dress(scene, spec):
    import bpy
    from math import radians
    from pathlib import Path

    ROOT = Path(__file__).resolve().parents[3]
    assets = spec["pottery"]
    with bpy.data.libraries.load(str(ROOT / "art/geraete/Geraete.blend"), link=False) as (source, target):
        target.objects = ["SM_" + item[0] + "_LOD0" for item in assets]
    for obj, (name, x, y, z, angle) in zip(target.objects, assets):
        assert obj is not None, name
        obj.parent = None
        obj.name = "SM_" + spec["asset"] + "_" + name + "_LOD0"
        data = obj.data
        data.uv_layers[0].name = "Metres"
        for i, slot in enumerate(data.materials):
            assert slot.name.split(".")[0] == "MAT_Clay"
            data.materials[i] = bpy.data.materials[slot.name.split(".")[0]]
        scene.collection.objects.link(obj)
        obj.hide_viewport = False
        obj.hide_render = False
        obj.hide_set(False)
        obj.rotation_euler.z = radians(angle)
        obj.location = (x, y, z)
