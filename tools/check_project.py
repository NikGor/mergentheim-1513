"""Проверка чистоты проекта: мусор, крупные файлы, битые ссылки, личные пути. Правила: docs/dev/structure.md.

    python3 tools/check_project.py [папка ...]     # без аргументов весь проект
"""

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
TOP = {"AGENTS.md", "archiv", "README.md", "CLAUDE.md", ".env", ".gitignore", ".gitattributes", ".git", ".agents", ".claude", "art", "docs", "game", "tools"}
SKIP = {".git", ".godot", "quellen"}  # quellen: сканы вне Git, archiv/README.md
JUNK = re.compile(r"(\.blend\d+|\.log|\.tmp|\.bak|\.orig|\.pyc|~)$|^(__pycache__|\.DS_Store|Thumbs\.db)$")
OLD = re.compile(r"[_-](v\d+|old|alt|copy|kopie|neu|final|test)(?=[._]|$)", re.I)
TEXT = {".md", ".py", ".gd", ".tscn", ".tres", ".sh", ".json", ".html", ".js", ".css", ".godot"}
BIG = 40 * 2 ** 20
LINK = re.compile(r"(?<!\\)\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)|(?:src|href)=\"([^\"]+)\"")


def files(base):
    for p in sorted(base.iterdir()):
        if p.name in SKIP or p.is_symlink():
            continue
        yield p
        if p.is_dir():
            yield from files(p)


def main():
    bases = [Path(a).resolve() for a in sys.argv[1:]] or [ROOT]
    bad, warn, size = [], [], {}
    if bases == [ROOT]:
        bad += [f"лишнее в корне: {p.name}" for p in ROOT.iterdir() if p.name not in TOP]
    for base in bases:
        for p in files(base):
            r = p.relative_to(ROOT)
            if JUNK.search(p.name):
                bad.append(f"мусор: {r}")
            if OLD.search(p.name) and r.parts[0] in ("art", "tools", "game"):
                warn.append(f"похоже на старую версию: {r}")
            if p.is_dir():
                if not any(p.iterdir()):
                    bad.append(f"пустая папка: {r}")
                continue
            n = p.stat().st_size
            key = "/".join(r.parts[:2])
            size[key] = size.get(key, 0) + n
            if n > BIG:
                warn.append(f"крупный файл {n / 2 ** 20:.0f} МБ: {r}")
            if p.suffix not in TEXT or p.name == ".env" or n > 3 * 2 ** 20:
                continue
            s = p.read_text(encoding="utf-8", errors="replace")
            if re.search(r"/home/[a-z]+/|/tmp/\w", s) and p != Path(__file__).resolve():
                bad.append(f"личный или временный путь: {r}")
            if p.suffix == ".md":
                s = re.sub(r"```.*?```|~~~.*?~~~", "", s, flags=re.S)
                for a, b in LINK.findall(s):
                    t = unquote((a or b).split("#")[0].split("?")[0])
                    # README открытой копии ложится в её корень, ссылки считаются оттуда.
                    base = ROOT if r.as_posix() == "tools/publish/README.md" and not t.startswith(("bilder/", "LICENSE")) else p.parent
                    if t and not re.match(r"[a-z]+:", t) and not (base / t).exists():
                        bad.append(f"битая ссылка: {r} -> {t}")
    for k, v in sorted(size.items(), key=lambda q: -q[1])[:8]:
        print(f"{v / 2 ** 20:7.0f} МБ  {k}")
    print(*[f"ВНИМАНИЕ {w}" for w in warn], *[f"ОШИБКА {b}" for b in bad], sep="\n")
    print(f"ошибок {len(bad)}, предупреждений {len(warn)}")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
