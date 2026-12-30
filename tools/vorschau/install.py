"""Значок в меню приложений GNOME и на рабочем столе. Файлы с путями создаются на месте, не в Git."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common  # noqa: E402

NAME = "mergentheim1513"
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
ENTRY = DATA / "applications" / f"{NAME}.desktop"
ICON = DATA / "icons/hicolor/scalable/apps" / f"{NAME}.svg"


def desktop_folder():
    if shutil.which("xdg-user-dir"):
        result = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True)
        path = Path(result.stdout.strip())
        if result.returncode == 0 and path.is_dir() and path != Path.home():
            return path
    return None


def quoted(path):
    """Кавычки по правилам поля Exec."""
    text = str(path)
    for char in ('\\', '"', '`', '$'):
        text = text.replace(char, "\\" + char)
    return '"' + text.replace("%", "%%") + '"'


def entry():
    script = quoted(common.ROOT / "tools/vorschau.sh")
    return f"""[Desktop Entry]
Type=Application
Version=1.0
Name={common.TITLE}
GenericName=Прогулка по городу
Comment=Черновая прогулка по городу 1513 года
Exec={script}
Icon={NAME}
Terminal=false
Categories=Game;
StartupNotify=true
StartupWMClass=Mergentheim 1513
Actions=Update;

[Desktop Action Update]
Name=Обновить город
Exec={script} update --window
"""


def refresh():
    for command in (["update-desktop-database", ENTRY.parent],
                    ["gtk-update-icon-cache", "-f", "-t", DATA / "icons/hicolor"]):
        if shutil.which(command[0]):
            subprocess.run(command, check=False, capture_output=True)


def install():
    ENTRY.parent.mkdir(parents=True, exist_ok=True)
    ICON.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "icon.svg", ICON)
    text = entry()
    ENTRY.write_text(text, encoding="utf-8")
    ENTRY.chmod(0o755)
    print("Меню приложений:", ENTRY)
    desktop = desktop_folder()
    if desktop:
        target = desktop / ENTRY.name
        # На рабочем столе значок берётся по полному пути: тема значков может ещё не обновиться.
        target.write_text(text.replace(f"Icon={NAME}", f"Icon={ICON}"), encoding="utf-8")
        target.chmod(0o755)
        trust = subprocess.run(["gio", "set", target, "metadata::trusted", "true"], capture_output=True, text=True)
        if trust.returncode:
            print("Не удалось отметить значок доверенным: щёлкни по нему правой кнопкой, "
                  "«Разрешить запуск».", trust.stderr.strip())
        target.touch()
        print("Рабочий стол:", target)
    refresh()


def uninstall():
    desktop = desktop_folder()
    for path in [ENTRY, ICON] + ([desktop / ENTRY.name] if desktop else []):
        if path.exists():
            path.unlink()
            print("Убрано:", path)
    refresh()
    print("Готовая сборка осталась в", common.HOME)


if __name__ == "__main__":
    install() if sys.argv[1:] == ["install"] else uninstall() if sys.argv[1:] == ["uninstall"] else sys.exit(
        "install | uninstall")
