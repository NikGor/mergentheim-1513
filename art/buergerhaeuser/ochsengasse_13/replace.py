"""Обновить только общие дальние меши в копии, без пересборки принятых ближних."""

from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "konstruktor"))
sys.path.insert(0, str(HERE))
from export import mesh
from build import export


def distant(folder):
    return [mesh(np.load(folder / f"Body{i}.npz"), f"Body_LOD{i}") for i in (1, 2)]


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1])
    target = folder / "Ochsengasse13.blend"
    assert target.resolve() != Path(bpy.data.filepath).resolve()
    for i, body in enumerate(distant(folder), 1):
        objects = [ob for ob in bpy.data.objects if ob.name.endswith(f"_LOD{i}")]
        assert len(objects) == 2 and objects[0].data == objects[1].data
        old = objects[0].data
        old.user_remap(body)
        bpy.data.meshes.remove(old)
        body.name = f"Body_LOD{i}"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    export(folder, target)
