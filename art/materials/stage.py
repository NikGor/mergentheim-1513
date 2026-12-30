"""Install read-only source assets into a private preview project before --import."""
from pathlib import Path
import shutil
import sys
import tempfile
from foliage import pack

HERE = Path(__file__).resolve().parent


def install(target, preview=True):
    target = target.resolve()
    if preview and not (target / ".surface-preview").exists():
        raise ValueError("use the private preview directory from run.sh")
    (target / "maps").mkdir(exist_ok=True)
    names = ["palette.json", "library.gd", "surface.gdshader"]
    if preview:
        names += ["lighting.json", "preview.gd", "preview.cfg"]
    for name in names:
        shutil.copyfile(HERE / name, target / ("project.godot" if name == "preview.cfg" else name))
    shutil.copyfile(HERE / "spuren/peel.gdshader", target / "peel.gdshader")
    pack(target / "maps/foliage.bin")
    # MAT_Foliage, cell 16. Keep the original atlas and all its mip levels intact.
    from PIL import Image
    with Image.open(HERE.parent / "strassen/winkel/elder.png") as branch:
        (target / "maps/elder.bin").write_bytes(
            branch.convert("RGBA").resize((256,256), Image.Resampling.LANCZOS).tobytes())
    for p in (HERE / "maps").glob("*.png"):
        if p.name == "foliage.png":
            continue
        dst = target / "maps" / p.name
        shutil.copy2(p, dst)
        # Import preferences of the preview only. Leave .godot to the importer.
        normal = 1 if p.stem.endswith("_normal") else 2
        (dst.parent / (p.name + ".import")).write_text(f'''[remap]
importer="texture"
type="CompressedTexture2D"

[params]
compress/mode=2
compress/high_quality=true
compress/normal_map={normal}
mipmaps/generate=true
process/fix_alpha_border=false
detect_3d/compress_to=0
''')


if __name__ == "__main__":
    if sys.argv[1] == "--install":
        project = Path(sys.argv[2]).resolve()
        repo = HERE.parents[1]
        if project == repo or repo in project.parents or not project.is_dir():
            raise SystemExit("Нужен существующий каталог временного проекта за пределами репозитория")
        target = project / "materials"
        if target.is_symlink() or (target.exists() and (not target.is_dir() or any(target.iterdir()))):
            raise SystemExit("Каталог materials занят. Сохрани ручные правки и выбери чистую папку")
        # A failed packing/import preparation must not leave a partial library.
        with tempfile.TemporaryDirectory(dir=project,prefix=".install-") as work:
            staged = Path(work)/"materials"
            staged.mkdir()
            install(staged, preview=False)
            staged.rename(target)
        print("PASS install", target)
    else:
        install(Path(sys.argv[1]))
