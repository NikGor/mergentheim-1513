"""Child of gpu.sh. A private off-screen X11 host fixes the real window at Full HD."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tkinter

engine, project, dest, mode, *options = sys.argv[1:]
env = dict(os.environ, __NV_PRIME_RENDER_OFFLOAD="1", __VK_LAYER_NV_optimus="NVIDIA_only")
monitor = ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"]


def launch(name):
    host = tkinter.Tk()
    host.overrideredirect(True)
    host.geometry("1920x1080+-4000+0")
    host.update()
    args = [mode, dest]
    if mode == "measure":
        args = [mode, str(Path(dest)/(name+".csv")), name]
        print("Measure", name, flush=True)
    cmd = [engine, "--path", project, "--wid", str(host.winfo_id()), "--display-driver", "x11",
           "--resolution", "1920x1080", "--disable-vsync", "--max-fps", "0", "--fixed-fps", "30",
           "--", *args]
    if mode == "reference":
        cmd[cmd.index("--"):cmd.index("--")] = ["--script","res://reference.gd"]
    proc = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    host.destroy()
    if (proc.returncode or "ERROR:" in proc.stdout or "PASS light" not in proc.stdout
            or "(1920, 1080)" not in proc.stdout):
        raise SystemExit(proc.stdout)
    print(*(s for s in proc.stdout.splitlines() if s.startswith(("First frame", "PASS", "NVIDIA"))),
          sep="\n", flush=True)


for option in options or [""]:
    if mode != "measure" or not shutil.which("nvidia-smi"):
        launch(option)
        continue
    with (Path(dest)/("gpu_"+option+".csv")).open("w") as log:
        sensor = subprocess.Popen([*monitor, "-l", "3"], stdout=log)
        try:
            launch(option)
        finally:
            sensor.terminate()
            sensor.wait()
