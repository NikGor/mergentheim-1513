"""Motion check from saved animation, with colours indicating materials."""

import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from disassemble import preview

out = Path(sys.argv[sys.argv.index("--") + 1])
out.mkdir(exist_ok=True, parents=True)
s = bpy.context.scene
assert s.camera.name == "CAM_Study"
preview(s)
for mat in bpy.data.materials:
    colour = {
        "MAT_Exposed_oak": (0.224, 0.135, 0.073),
        "MAT_Hewn_oak": (0.267, 0.177, 0.078),
        "MAT_Fired_clay": (0.46, 0.161, 0.08),
        "MAT_Lime_on_clay": (0.535, 0.467, 0.34),
        "MAT_Rubble": (0.29, 0.27, 0.24),
        "MAT_Forged": (0.049, 0.044, 0.039),
    }.get(mat.name)
    if colour:
        mat.diffuse_color = (*colour, 1)
s.render.resolution_x = 1400
s.render.resolution_y = 1800
s.render.resolution_percentage = 100
s.render.film_transparent = False
s.display.shading.background_type = "WORLD"
s.view_settings.exposure = 0.82
s.world.color = (0.533, 0.516, 0.478)
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 8
s.render.filepath = str(out / "part_")
bpy.ops.render.render(animation=True)
