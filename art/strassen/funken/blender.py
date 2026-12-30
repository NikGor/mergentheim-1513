"""Сборка только в рабочей папке до проверки готового GLB."""

from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "markt"))
from source import cache, materialize

bpy.ops.wm.read_factory_settings(use_empty=True)
materialize(bpy.context.scene, "Funkengasse", "Funkengasse")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(cache / "funken/Funkengasse.blend"), compress=True)
