"""Три сцены. У подхода к мосту своя физика уже есть в SchlossCourt."""

import sys
from pathlib import Path
import bpy

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "markt"))
from source import materialize

bpy.ops.wm.read_factory_settings(use_empty=True)
materialize(bpy.context.scene, "Burgstrasse", "Burgstrasse")
materialize(bpy.data.scenes.new("BurgSpuren"), "BurgSpuren", "BurgSpuren")
materialize(bpy.data.scenes.new("BurgKies"), "BurgKies", "BurgKies")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(here / "Burgstrasse.blend"), compress=True)
