"""Приближённая высота семи существующих башен, включая современную кровлю.
Входные растры BVV и метод описаны в ../evidence.md. Сети и Blender не требуется.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


# EPSG:25832. Пики внутри контуров, местами сдвинуты от справочных подписей.
POINTS = {
    'Neuer Hundheimer': (569950,5484366),
    'Alter Hundheimer': (569963,5484358),
    'Schweinehirtenturm': (569958,5484670),
    'Jakobsturm': (570030,5484760),
    'Schneckenturm': (570099,5484800),
    'Rippacher Turm': (570154,5484750),
    'Mühlenturm': (570054,5484420),
}


def raster(path, size):
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if a is None or a.shape != (size, size) or a.dtype.kind != 'f':
        raise ValueError(f'Нужен исходный одноканальный GeoTIFF BVV {size} × {size} мозаики {path}')
    return a


def report(folder):
    cv2.setNumThreads(1)
    for tile in [569, 570]:
        ground = raster(folder / f'{tile}_5484.tif', 1000)
        heights = raster(folder / f'32{tile}_5484_20_DOM.tif', 5000)
        heights -= cv2.resize(ground, (5000, 5000), interpolation=cv2.INTER_LINEAR)
        for label, (x,y) in POINTS.items():
            if x // 1000 != tile:
                continue
            j = round((x % 1000)*5-.5)
            i = round((5485000-y)*5-.5)
            sample = heights[i-20:i+21, j-20:j+21]
            if sample.shape != (41,41) or not np.isfinite(sample).all():
                raise ValueError(label)
            p, top = np.percentile(sample, [99,100])
            print(f'{label:20} {x} {y}   p99 {p:5.2f} м   max {top:5.2f} м')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    report(parser.parse_args().folder)
