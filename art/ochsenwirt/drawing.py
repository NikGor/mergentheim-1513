"""Раскрой пролётов в Python проекта. Blender читает только контуры в метрах."""
from pathlib import Path
import json
import sys
import frame as inn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from buergerhaeuser.konstruktor.frame import Frame, box, Polygon, outline


class Drawing:
    lod = 0
    omit_hidden = False

    def __init__(self):
        self.mesh = self
        self.parts = []

    def solid(self, name, mat, shape, d, back, grain, bevel, inside):
        ring = outline(shape)
        self.parts.append((name, mat, ring.tolist(), list(grain)))


def wall(level, face):
    side = face in "WE"
    front, low, top = [(0,.34,2.52),(-.24,3.14,5.34)][level]
    axes = [front+.10]+[inn.Y[j] for j in inn.BAYS[1:]] if side else inn.X
    wall = Drawing()
    for i, (l,r) in enumerate(zip(axes,axes[1:])):
        u,v = l+.1,r-.1
        cell = box(u,low,v,top)
        f = Frame(wall,cell)
        tag = f"{level}{face}{i}"
        if i in ((0,3,4,7) if side else (0,4)):
            sign = 1 if i==0 or side and i==4 else -1
            x = u if sign==1 else v
            run,rise = v-u-.11,top-low-.32
            half = .0675*(run**2+rise**2)**.5
            f.brace("Brace",cell,(x,low+rise-half/run),(x+sign*(run-half/rise),low),.135)
        elif side:
            f.beam("Bar",u,v,low+.87,low+1.01)
        else:
            lo,hi = inn.window(level,face,i)
            if lo:
                f.beam("Sill",u,v,lo-.14,lo)
            f.beam("Opening",u,v,lo or low,hi,mat=None)
            f.beam("Lintel",u,v,hi,hi+.14)
        wall.parts.clear()
        f.close()
        for name,mat,ring,grain in wall.parts:
            yield tag+name,mat,ring,grain


def gable():
    # Стропило и воротник задают границы боковых полей и верхнего треугольника.
    out = Drawing()
    h = inn.FOOT
    w = inn.INNER-(inn.COLLAR-h)/inn.PITCH
    cell = Polygon([(.695,h),(inn.INNER,h),(w,inn.COLLAR),(.695,inn.COLLAR)])
    f = Frame(out,cell)
    f.brace("Knee",cell,(.695,7.69),(1.87,h),.15)
    f.close()
    return out.parts


if __name__ == "__main__":
    plan = {str(k)+s:list(wall(k,s)) for k in range(2) for s in "WEFB"}
    plan["gable"] = gable()
    print(json.dumps(plan))
