"""Каждая строка имеет отдельную сцену, фасады остаются в своих файлах."""

from pathlib import Path
import json
import sys
import bpy

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "markt"))
from source import materialize

bpy.ops.wm.read_factory_settings(use_empty=True)
for j, row in enumerate(json.loads((here / "city.json").read_text())):
    name = row["asset"]
    scene = bpy.data.scenes.new(name) if j else bpy.context.scene
    materialize(scene, name, name)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(here / "Weikersheim.blend"), compress=True)
