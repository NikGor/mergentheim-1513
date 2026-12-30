"""Изолированное окно для tools/gpu.sh, на том же экране X11, что и у пробы света."""
import os
import fcntl
import subprocess
import sys
import tkinter
engine,dest=sys.argv[1:]
# Пока команда ждёт видеокарту, в том же стенде может идти повторный импорт.
trial=open(os.path.join(dest,'.bridge-test'),'rb')
fcntl.flock(trial,fcntl.LOCK_SH)
host=tkinter.Tk()
host.overrideredirect(True)
host.geometry("1536x864+-4000+0")
host.update()
try:
    proc=subprocess.run([engine,'--path',dest,'--display-driver','x11','--wid',str(host.winfo_id()),
                         '--resolution','1536x864','--disable-vsync','--fixed-fps','60',
                         '--script','res://probe.gd','--','--views'],
                        env=dict(os.environ,__NV_PRIME_RENDER_OFFLOAD="1",__VK_LAYER_NV_optimus="NVIDIA_only"),
                        text=True,stderr=subprocess.STDOUT,stdout=subprocess.PIPE,timeout=420)
    print(proc.stdout)
    assert not proc.returncode and 'ERROR:' not in proc.stdout and 'errors 0' in proc.stdout
finally:
    host.destroy()
    trial.close()
