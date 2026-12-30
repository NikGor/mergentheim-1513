"""Сверка лучей по всему выпуску и на копии с двором."""
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys

out, city = map(lambda q: Path(q).resolve(), sys.argv[1:3])
old = city.parents[1]
baseline = out / "before"
baseline.mkdir(exist_ok=True)
for path in old.iterdir():
    target = baseline / path.name
    if not target.exists():
        target.symlink_to(path, target_is_directory=path.is_dir())


def check(game):
    command = [os.environ["GODOT"], "--headless", "--path", str(game),
               "--fixed-fps", "60", "--script", "res://tests/city.gd"]
    result = subprocess.run(command, stderr=subprocess.STDOUT, stdout=subprocess.PIPE, text=True)
    (out / (game.name + ".log")).write_text(result.stdout)
    lines = result.stdout.splitlines()
    report = [line for line in lines if line.startswith("Сборка проверена.")]
    errors = Counter(s for s in lines if s.startswith("ERROR:"))
    if not report or "SCRIPT ERROR" in result.stdout or result.returncode != int(bool(errors)):
        raise RuntimeError(result.stdout[-1200:])
    print(game.name, report[-1])
    return errors


before = check(baseline)
after = check(out / "game")
introduced = after - before
if introduced or any("196_436" in line for line in after):
    raise ValueError(f"Новые ошибки или замечания по Короне: {introduced}, {after}")
print("Ошибок сверх исходного выпуска 0, общих", sum((after & before).values()))
