"""Черновой город для осмотра: все пробные модели с местом на плане, в отдельной копии игры.

Новая копия собирается рядом с прежней, проверяется запуском и только потом заменяет её.
Неудачная сборка прежнюю не трогает. Запуск: tools/vorschau.sh update
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402
import export_to_game  # noqa: E402

ROOT = common.ROOT
OVERLAY = HERE / "overlay"
LIMIT = 1024 ** 3          # вся черновая прогулка на диске
NEEDED_FREE = 1200 * 2 ** 20


class Progress:
    """Ход сборки: окно с бегущей полосой или строки в терминале."""

    def __init__(self, window):
        self.process = None
        if window and os.environ.get("DISPLAY") and shutil.which("zenity"):
            self.process = subprocess.Popen(
                ["zenity", "--progress", "--title=Обновление города", "--width=520", "--no-cancel",
                 "--no-markup", "--auto-close", "--text=Готовлю сборку…"],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)

    def __call__(self, percent, text):
        print(f"[{percent:3d}%] {text}", flush=True)
        if self.process and self.process.poll() is None:
            try:
                self.process.stdin.write(f"# {text}\n{min(percent, 99)}\n")
                self.process.stdin.flush()
            except OSError:
                self.process = None

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
        self.process = None


# ---------- черновики ----------

def collect():
    """Строки всех черновиков. Плохой источник не останавливает сборку, а попадает в отчёт."""
    rows, seen, broken = [], set(), []

    def add(data):
        for item in data.get("items", [data]) if isinstance(data, dict) else data:
            if not isinstance(item, dict):
                continue
            row = dict(item)
            row.setdefault("source", row.get("blend"))
            if not all(row.get(k) for k in ("id", "asset", "kind", "source")):
                continue
            if (row["source"].startswith("art/steinhaus_") or row["id"] == "friedhofskapelle") \
                    and row.get("status") != "accepted":
                continue
            row["status"] = "accepted"
            if row["source"].startswith("art/buergerhaeuser/markt/"):
                continue
            # На горизонте нужны окна и проёмы. Малые ворота дворов и амбары
            # сохраняют обычную дальность, даже если у них общий исходник с башнями.
            if row["kind"] == "church" or row["id"] in {
                "altes-rathaus", "gate_north", "gate_south", "gate_east", "gate_west",
                "schlosstor", "schloss", "blaeserturm", "palas", "southeast",
                "schlosskapelle", "northeast", "north", "bergfried",
            }:
                row["landmark"] = True
            if row["id"] == "st-johannes" and row["source"] == "art/kirchen/StJohannes.blend":
                # Ограда со своей коллизией и могилы уже есть в комплекте церкви.
                row["replaces"] = [*row["replaces"], *(f"SM_kirchhof-mauer_{i}" for i in range(1, 6)),
                                   *(f"SM_Grab_{i:02}" for i in range(1, 40))]
            # У Oberes Tor пробный жёлоб пересекает настил и оставляет яму за мостом.
            if row["id"] in {"mill_reach", "stadt_feed", "intake_trestles"}:
                continue
            if row["id"] == "ochsengasse_markt" or row["source"] == "art/haeuser/Ochsengasse.blend":
                continue
            # Привязка старой мастерской указывает на чужой участок нового плана.
            if row["id"] == "engineer" and row.get("plot") == [-212.642883, 8.244502]:
                continue
            if row["id"] == "yard_wall":
                row["passage"] = False  # глухая ограда с отдельной коллизией
            if row["id"] == "gear_schandkorb":
                row["moving_part"] = "Basket"
            if row["id"] not in seen:
                seen.add(row["id"])
                rows.append(row)

    def take(path, action):
        try:
            action((ROOT / path).read_text(encoding="utf-8"), path)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            broken.append((path, f"{type(exc).__name__}: {exc}"))

    def relief(text, path):
        # Первые три дома приняты отдельно, в старых паспортах ещё стоит trial.
        first = {"o13_detail", "house_-1197_427", "house_-1189_659"}
        add([r for r in json.loads(text) if r["id"] in first or r["status"] == "accepted"])

    def variants(text, path):
        add([r for r in json.loads(text) if r["id"] == "o13_detail"])

    def document(text, path):
        for block in re.findall(r"```json\n(.*?)```", text, re.S):
            try:
                add(json.loads(block))
            except ValueError:
                pass  # в записях задач бывают блоки с примерами, не строками города

    def listing(text, path):
        add(json.loads(text))

    def accepted(text, path):
        data = json.loads(text)
        rows = data.get("items", [data]) if isinstance(data, dict) else data
        add([r for r in rows if r["status"] == "accepted"])

    def furnishings(text, path):
        # placement.json хранит исходную расстановку макета. Принятые фасады
        # заменяют только свой набор предметов, включая их физические тела.
        changes = {}
        for rule in json.loads((ROOT / "art/geraete/facades.json").read_text(encoding="utf-8")):
            if rule["house"] in seen:
                for asset, points in rule["items"].items():
                    changes[asset, rule["place"]] = points
        for row in json.loads(text)["items"]:
            points = []
            for point in row["points"]:
                key = row["asset"], point["place"]
                if key not in changes:
                    points.append(point)
                else:
                    points.extend(dict(p, place=point["place"]) for p in changes[key])
                    changes[key] = []  # заменить весь ряд (например, ясли во дворе) один раз
            if points:
                add([dict(row, points=points)])

    def constructor(text, path):
        plans = json.loads((ROOT / "docs/history/maps/grundriss-west.json").read_text())["buildings"]
        plans = {p["id"]: p for p in plans}
        sills = json.loads((ROOT / "art/strassen/ochsen.json").read_text())[0]["sills"]
        for row in json.loads(text):
            if row["asset"] not in ("Turn", "Rope"):
                continue
            a, b = plans[row["id"]]["outline"][:2]
            x, z = [(u + v) / 2 for u, v in zip(a, b)]
            height = next((h for u, v, h in sills if abs(x-u) + abs(z-v) < .001), None)
            if height is None:
                raise ValueError(f"{row['id']}: нет порога в ochsen.json")
            add([dict(row, kind="complex", replaces=[row["plot"]], origin=[x, z, height])])

    take("art/buergerhaeuser/relief/plots.json", relief)
    # Новые башни вместе с примыканиями занимают место старых отрезков.
    # Одинаковые id берутся из первого списка (светлые ворота и новый двор).
    # У D44 оба берега в zwinger.json освобождают тропу, поэтому идут раньше graben.json.
    for name in ("west_lime", "torzwinger", "zwinger", "placement", "west", "sanzen", "brunnen",
                 "tower08", "tower10", "tower07", "tower18", "tower06",
                 "tower19", "tower11", "tower12", "tower13",
                 "tower05", "tower04", "tower17", "kreuzrain",
                 "tower14", "tower15", "tower02", "tower01", "luecken", "vorburg",
                 "tower16", "pfarrstieg", "wachbach"):
        take(f"art/stadtbefestigung/{name}.json", accepted)
    for name in ("markt", "burg", "anschluss", "torweg", "weikersheim", "muehlwehr", "hader", "funken"):
        take(f"art/strassen/{name}/city.json", accepted)
    if (ROOT / "art/strassen/rammel/city.json").is_file():
        take("art/strassen/rammel/city.json", accepted)
    for name in ("graben", "baeume"):
        take(f"art/gruen/{name}.json", accepted)
    take("art/buergerhaeuser/reihe/plots.json", listing)
    take("art/buergerhaeuser/konstruktor/plots.json", constructor)
    for folder in ("strassen/dinge", "strassen/ograda", "geraete/korb"):
        take(f"art/{folder}/placement.json", listing)
    take("art/strassen/ochsen.json", listing)
    take("art/buergerhaeuser/ochsengasse_13/variants.json", variants)
    reviewed = {"dominikaner", "spital", "schloss", "schoental", "krone", "schwertfeger",
                "hafner", "badstuben", "marktkreuz", "berlichingen"}
    for path in sorted(ROOT.glob("art/*/city.json")):
        if path.parent.name == "gruen":
            # Переносит посадки дворов с учебного плана на действующий.
            script = path.with_name("west_list.py")
            try:
                add(json.loads(subprocess.check_output([sys.executable, "-B", script])))
            except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
                broken.append((script.relative_to(ROOT).as_posix(), f"{type(exc).__name__}: {exc}"))
                take(path.relative_to(ROOT).as_posix(), listing)
            continue
        take(path.relative_to(ROOT).as_posix(), accepted if path.parent.name in reviewed else listing)
    for path in sorted((ROOT / "docs/handoffs/tasks").glob("*.md")):
        take(path.relative_to(ROOT).as_posix(), document)
    for name in ("placement", "wette", "upper"):
        take(f"art/strassen/{name}.json", listing)
    # Расстановки, которые ещё никто не принимал: идут последними и уступают при конфликте.
    take("art/geraete/placement.json", furnishings)
    for name in ("handwerk", "outskirts"):
        take(f"art/geraete/{name}.json", listing)
    take("art/geraete/market.json", accepted)
    take("art/geraete/courts.json", accepted)
    take("art/strassen/winkel/placement.json", accepted)
    age_ochsengasse(rows)
    return rows, broken


def age_ochsengasse(rows):
    """Паспорт D31 общий для трёх уровней одного дома."""
    town = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    buildings = {item["id"]: item for item in town["buildings"]}
    dates = {item["id"]: item["years"] for item in town["fixed_dates"]}
    for row in rows:
        key = row["id"]
        if key == "o13_detail":
            row["house_age"] = dict(years=dates["ochsengasse-13"], means=1, trade="cooper")
        elif key == "ochsenwirt" or row["source"].startswith(("art/buergerhaeuser/reihe/",
                                                            "art/buergerhaeuser/konstruktor/")):
            # В паспортах ряда уточнены даты и ремесло. Turn и Rope берём из ведомости.
            plot = row if "/reihe/" in row["source"] else buildings.get(
                "house_-1270_410" if key == "ochsenwirt" else key)
            if plot:
                row["house_age"] = {field: plot[field] for field in ("years", "means", "trade", "seed")}
                if key == "ochsenwirt":
                    row["house_age"]["mixed_joinery"] = True


# ---------- экспорт и проверка строк ----------

class Cache:
    """Экспорт .blend в GLB с общим кешем: неизменный исходник не переэкспортируется."""

    def __init__(self, assemble, years=None):
        self.assemble = assemble
        # Дома, чей .blend экспортируется здесь: источник → год сруба для мягких кромок.
        self.years = years or {}
        self.edges = [assemble.digest(ROOT / "tools" / name) for name in ("kanten.py", "kanten_joints.py")]
        self.folder = common.HOME / "glb"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.real = assemble.export
        self.used = set()
        self.errors = {}
        self.locks = {}
        self.guard = threading.Lock()
        self.versions = [assemble.digest(assemble.TOOLS / "asset.py"),
                         assemble.digest(ROOT / "art/materials/palette.json")]
        self.sources = {}

    def key(self, source, spec):
        with self.guard:
            if source not in self.sources:
                self.sources[source] = self.assemble.digest(source)
        parts = [self.sources[source], spec, self.versions]
        if Path(source) in self.years:
            parts.append([self.years[Path(source)], self.edges])
        text = self.assemble.dump(parts)
        return sha256(text.encode()).hexdigest()[:24]

    def export(self, source, path, spec):
        key = self.key(source, spec)
        with self.guard:
            own = self.locks.setdefault(key, threading.Lock())
        with own:
            target = self.folder / (key + ".glb")
            if key in self.errors:
                raise ValueError(self.errors[key])
            if not target.exists():
                partial = self.folder / (key + ".part.glb")
                try:
                    self.real(source, partial, spec)
                    if Path(source) in self.years:
                        soft = self.folder / (key + ".soft.part.glb")
                        export_to_game.soften(partial, soft, self.years[Path(source)])
                        soft.rename(partial)
                    partial.rename(target)
                except Exception as exc:
                    # Только в пределах этого запуска: нехватка места или занятая очередь
                    # не должны навсегда вычёркивать модель.
                    self.errors[key] = f"{type(exc).__name__}: {str(exc)[-600:]}"
                    raise ValueError(self.errors[key]) from exc
                finally:
                    partial.unlink(missing_ok=True)
            self.used.add(target.name)
        shutil.copyfile(target, path)

    def soften(self, source, year):
        """Готовая модель с мягкими кромками: копия в кеше, исходник строителя не меняется."""
        text = self.assemble.dump([self.assemble.digest(source), year, self.edges])
        target = self.folder / (sha256(text.encode()).hexdigest()[:24] + ".glb")
        if not target.exists():
            partial = target.with_suffix(".part.glb")
            try:
                export_to_game.soften(source, partial, year)
                partial.rename(target)
            finally:
                partial.unlink(missing_ok=True)
        self.used.add(target.name)
        return target

    def prune(self):
        for path in self.folder.iterdir():
            if path.name not in self.used:
                path.unlink(missing_ok=True)


def reason(exc):
    """Короткая причина для окна пользователя: сообщение исключения без обрывков трассировки."""
    lines = [s.strip() for s in str(exc).splitlines() if s.strip() and not set(s.strip()) <= set("^~ ")]
    for line in reversed(lines):
        found = re.search(r"(?:ValueError|KeyError|RuntimeError|TypeError|FileNotFoundError|AssertionError): (.*[0-9A-Za-zА-Яа-я].*)", line)
        if found and not set(found.group(1).strip()) <= set("^~ "):
            return found.group(1)[-160:]
    return lines[0][-160:] if lines else type(exc).__name__


def ready_models(rows, work):
    """Используем готовые сетки, чтобы подпись сборки учитывала замену GLB."""
    result = {}
    for row in rows:
        source = ROOT / row["source"]
        if source.parent.name == "konstruktor":
            path = work / (row["asset"] + ".glb")
        elif source.parent.name in ("reihe", "ochsenwirt", "rathaus", "relief"):
            path = source.with_suffix(".glb")
        else:
            continue
        if path.is_file():
            result[row["source"]] = path
    return result


def select(assemble, game, rows, work, progress, models):
    """Отсеивает строки, которые не собираются по одной или конфликтуют друг с другом."""
    empty = dict(items=[], files={})
    failed = {}
    by_id = {r["id"]: r for r in rows}

    def attempt(subset):
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            assemble.prepare(game, Path(tmp), subset, empty, models)

    def alone(row):
        try:
            need = [by_id[row["shared_threshold"]]] if row.get("shared_threshold") in by_id else []
            attempt([*need, row])
            return row["id"], None
        except Exception as exc:
            return row["id"], reason(exc)

    done = 0
    with ThreadPoolExecutor(4) as pool:
        for key, error in pool.map(alone, rows):
            done += 1
            if error:
                failed[key] = error
            progress(5 + 55 * done // len(rows), f"Проверяю модели: {done} из {len(rows)}")

    def fits(subset):
        try:
            attempt(subset)
            return None
        except Exception as exc:
            return reason(exc)

    # Сначала те, от кого зависят другие; земля и улицы в конце.
    pending = sorted((r for r in rows if r["id"] not in failed),
                     key=lambda r: (bool(r.get("shared_threshold")), r["kind"] in ("terrain", "street")))
    good = []
    while pending:
        progress(62, f"Сверяю соседство моделей: осталось {len(pending)}")
        orphans = [r for r in pending if r.get("shared_threshold") in failed]
        for row in orphans:
            failed[row["id"]] = f"не встала опорная постройка {row['shared_threshold']}"
        pending = [r for r in pending if r["id"] not in failed]
        if fits(good + pending) is None:
            good += pending
            break
        low, high = 0, len(pending)
        while high - low > 1:
            middle = (low + high) // 2
            if fits(good + pending[:middle]) is None:
                low = middle
            else:
                high = middle
        bad = pending[low]
        failed[bad["id"]] = fits(good + pending[:low] + [bad]) or "конфликт с соседями"
        good += pending[:low]
        pending = pending[low + 1:]
    # У нижних ворот замка мост заменяет обе рампы. При любом отказе
    # оставляем прежний переход целиком, в том числе при неполной ведомости.
    crossing = {"schloss-east", "schloss-footbridge"}
    installed = crossing.intersection(r["id"] for r in good)
    if installed and installed != crossing:
        missing = (crossing - installed).pop()
        failed[installed.pop()] = f"нижние ворота и мост ставятся вместе, нет {missing}"
        good = [r for r in good if r["id"] not in crossing]
    return good, failed


# ---------- копия игры ----------

def copy_game(target, previous):
    shutil.copytree(ROOT / "game", target, ignore=shutil.ignore_patterns(".godot", "vorschau"))
    for folder in ("buildings", "city", "materials"):
        shutil.rmtree(target / "assets" / folder, ignore_errors=True)
    # Кеш импорта прежней копии: Godot переделает только изменившееся.
    if previous and (previous / "game/.godot").is_dir():
        shutil.copytree(previous / "game/.godot", target / ".godot")


def overlay(game, info):
    """Свет, раскраска земли и серые коробки осмотра. В основную игру не идут."""
    folder = game / "vorschau"
    shutil.copytree(OVERLAY, folder)
    shutil.copyfile(ROOT / "art/geraete/korb/sway.gd", folder / "sway.gd")
    shutil.copyfile(ROOT / "art/strassen/lehm.gd", folder / "lehm.gd")
    shutil.copyfile(ROOT / "art/strassen/markt/finish.gd", folder / "finish.gd")
    shutil.copyfile(ROOT / "art/stadtbefestigung/construction/wachbach_drive.gd", game / "world/wachbach_drive.gd")
    for name in ("summer.gd", "gardens.png"):
        shutil.copyfile(ROOT / "art/gruen" / name, folder / name)
    for name in ("bread.png", "notice.gd"):
        shutil.copyfile(ROOT / "art/rathaus" / name, folder / name)
    for name in ("day.tscn", "summer.tres", "cloudy.tres", "clouds.jpg"):
        shutil.copyfile(ROOT / "art/light" / name, folder / name)
    (folder / "build.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    project = (game / "project.godot").read_text(encoding="utf-8")
    # Все дворы и погост вместе исчерпывают штатный буфер параметров материалов.
    project = project.replace("[rendering]", "[rendering]\n\nlimits/global_shader_variables/buffer_size=131072", 1)
    project += '\n[autoload]\n\nVorschau="*res://vorschau/overlay.gd"\n'
    (game / "project.godot").write_text(project, encoding="utf-8")


def godot(assemble, game, *arguments, token=None):
    assemble.run([assemble.engine(), "--headless", "--path", game, *arguments], token)


def dedupe(build, previous):
    """Одинаковые файлы двух копий занимают место один раз. Копии никогда не правятся на месте."""
    if not previous:
        return
    for path in build.rglob("*"):
        other = previous / path.relative_to(build)
        if (path.is_symlink() or not path.is_file() or path.name in ("project.godot", "build.json")
                or not other.is_file() or other.is_symlink() or other.stat().st_size != path.stat().st_size
                or other.stat().st_ino == path.stat().st_ino):
            continue
        with open(path, "rb") as a, open(other, "rb") as b:
            same = a.read() == b.read()
        if same:
            partial = path.with_name(path.name + ".link")
            os.link(other, partial)
            os.replace(partial, path)


def share_exports(build, cache):
    """GLB в кеше экспорта и в готовой копии - один файл на диске."""
    by_size = {}
    for path in (build / "game/assets/city").glob("*.glb"):
        by_size.setdefault(path.stat().st_size, []).append(path)
    for name in cache.used:
        source = cache.folder / name
        for path in by_size.get(source.stat().st_size, []):
            if source.read_bytes() == path.read_bytes() and source.stat().st_ino != path.stat().st_ino:
                partial = path.with_name(path.name + ".link")
                os.link(source, partial)
                os.replace(partial, path)


def size_of(folder):
    seen, total = set(), 0
    for path in folder.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        stat = path.stat()
        if stat.st_ino not in seen:
            seen.add(stat.st_ino)
            total += stat.st_blocks * 512
    return total


def switch(build):
    partial = common.HOME / "current.new"
    partial.unlink(missing_ok=True)
    partial.symlink_to(build.relative_to(common.HOME))
    os.replace(partial, common.CURRENT)


def clean(keep):
    used = {common.current_build(), common.running_build(), keep}
    for path in common.BUILDS.iterdir() if common.BUILDS.is_dir() else []:
        if path.resolve() not in used:
            shutil.rmtree(path, ignore_errors=True)


def assemble_build(progress, work):
    from stadtaufbau import assemble

    previous = common.current_build()
    progress(1, "Собираю список черновиков")
    rows, broken = collect()
    if not rows:
        raise ValueError("Не найдено ни одной строки черновиков")
    import teile
    teile.prepare(work)
    game = work / "game"
    copy_game(game, previous)
    models = ready_models(rows, work)
    # Мягкие кромки получают дома с паспортным годом; ворота, церковь, рынок и ратуша идут как есть.
    years = {r["source"]: r["house_age"]["years"]["frame"] for r in rows
             if r.get("house_age") and r["source"].startswith(("art/buergerhaeuser/", "art/ochsenwirt/"))}
    cache = Cache(assemble, {ROOT / s: year for s, year in years.items() if s not in models})
    assemble.export = cache.export
    progress(3, "Смягчаю кромки домов")
    with ThreadPoolExecutor(2) as pool:
        ready = [s for s in years if s in models]
        models.update(zip(ready, pool.map(lambda s: cache.soften(models[s], years[s]), ready)))
    good, failed = select(assemble, game, rows, work, progress, models)
    if not good:
        raise ValueError("Ни одна модель не прошла проверку: " + "; ".join(list(failed.values())[:3]))

    progress(70, f"Собираю город: {len(good)} частей")
    assemble.verify = lambda g: assemble.run([assemble.engine(), "--headless", "--path", g, "--import"])
    assemble.build(game, good, models)

    for label in ("Rope", "Turn"):
        (work / (label + ".glb")).unlink()
    progress(82, "Готовлю карту по плану")
    subprocess.run([sys.executable, HERE / "map.py", "--output", game / "ui/map"],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    info = dict(stamp=time.strftime("%Y-%m-%d %H:%M"), rows=len(good), total=len(rows),
                failed=failed, broken=broken, launcher=str(ROOT / "tools/vorschau.sh"),
                engine=assemble.engine())
    overlay(game, info)

    progress(88, "Импортирую копию игры")
    godot(assemble, game, "--import")
    progress(93, "Проверяю запуском")
    godot(assemble, game, "--fixed-fps", "60", "--", "--smoke", token="ПРОВЕРКА ПРОЙДЕНА")
    (work / "build.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info, cache


def update(window):
    """Возвращает код выхода. Всё, что должен увидеть пользователь, показывает сама."""
    common.prepare_environment()
    common.BUILDS.mkdir(parents=True, exist_ok=True)
    handle = common.lock(common.UPDATE_LOCK)
    if not handle:
        if window:
            common.dialog("info", "Город уже обновляется. Дождись окна с итогом.")
        return 1
    started = time.monotonic()
    progress = Progress(window)
    work = common.BUILDS / ".new"
    try:
        clean(None)
        free = shutil.disk_usage(common.HOME).free
        if free < NEEDED_FREE:
            raise ValueError(f"На диске свободно {free / 2 ** 30:.1f} ГБ, для сборки нужно "
                             f"{NEEDED_FREE / 2 ** 30:.1f} ГБ")
        work.mkdir()
        info, cache = assemble_build(progress, work)
        previous = common.current_build()
        final = common.BUILDS / time.strftime("%Y%m%d-%H%M%S")
        work.rename(final)
        share_exports(final, cache)
        dedupe(final, previous)
        switch(final)
        cache.prune()
        clean(final)
    except BaseException as exc:
        progress.close()
        shutil.rmtree(work, ignore_errors=True)
        detail = str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            # Команду с путями пользователю не показываем: её вывод или то, что именно не запустилось.
            detail = exc.stdout[-900:] if exc.stdout else f"Не запустился Godot (код {exc.returncode})."
        text = "Город не обновлён, прежняя сборка осталась на месте.\n\n" + detail[:900]
        common.notify("Город не обновлён, прежняя сборка на месте", urgent=True)
        common.dialog("error", text) if window else print(text, file=sys.stderr)
        return 1
    progress.close()
    minutes = (time.monotonic() - started) / 60
    lines = [f"Встало частей: {info['rows']} из {info['total']}. Заняло {minutes:.1f} мин."]
    if info["failed"]:
        lines.append(f"\nНе встали ({len(info['failed'])}), на их месте серые коробки:")
        lines += [f"• {k}: {v.removeprefix(k + ': ')[:110]}" for k, v in list(info["failed"].items())[:12]]
        if len(info["failed"]) > 12:
            lines.append(f"…и ещё {len(info['failed']) - 12}")
    lines += [f"• не прочитан список {p}: {v[:90]}" for p, v in info["broken"]]
    used = size_of(common.HOME)
    if used > LIMIT:
        lines.append(f"\nЧерновая прогулка занимает {used / 2 ** 30:.2f} ГБ, это больше отведённого 1 ГБ.")
    if common.running_build() and common.running_build() != common.current_build():
        lines.append("\nОткрытое окно показывает прежнюю сборку. Закрой его и открой ярлык снова.")
    text = "\n".join(lines)
    common.notify(f"Город обновлён: {info['rows']} из {info['total']} частей")
    if window:
        common.dialog("info", text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    # Запущенная из меню игры сборка получает её замок по наследству: без этого после закрытия
    # игры ярлык до конца сборки отвечал бы «Прогулка уже открыта».
    os.closerange(3, 256)
    # Геометрии нужны NumPy и Shapely из окружения инструментов. Переходим в него до окон и замков.
    common.prepare_environment()
    import build_city
    try:
        build_city.geometry_python()
    except SystemExit as exc:
        common.dialog("error", f"Город не обновлён. {exc}")
        sys.exit(1)
    sys.exit(update("--window" in sys.argv[1:]))
