"""Повторный обмер сохранённой сцены западных ворот."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent), str(here)]
from west import site, verify

verify(site())
