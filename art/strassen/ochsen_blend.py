"""Игровая сцена в координатах макета, без подмены старой учебной сцены."""
import sys
from pathlib import Path
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import build

build.CACHE /= 'ochsen'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Ochsengasse'
build.init(scene)
build.play(scene, scene.name)
details = bpy.data.scenes.new('Spuren')
build.init(details)
build.play(details, details.name)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(build.HERE/'Ochsengasse.blend'), compress=True)
