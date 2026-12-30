"""Лист 43. Подготовка стенда из той же кладки и того же контура утраты."""
import json
from pathlib import Path
import sys
import numpy as np

MATERIALS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MATERIALS), str(MATERIALS.parent/"schloss")]


def relief(folder):
    """Те же ложбины в миллиметрах, что scan.surface('rubble'), без нового пигмента."""
    from scan import Image, blur, darker
    rgb = np.asarray(Image.open(MATERIALS/"maps/rubble_color.png").convert("RGB"), np.float32)
    light = rgb @ np.array([.213,.715,.072], np.float32)
    joints = darker(blur(light,1.15), (15,15), 12)
    bed = darker(blur(light,(1.4,3.5)), (20,1), 7)
    depth = 2.4*blur(joints,1.3)+3.4*blur(bed,2.1)
    # Усреднение на 6 мм убирает мелкое зерно внутри выступающего камня.
    height = np.clip(1.-blur(depth,3)/3.2,0.,1.)
    Image.fromarray(np.rint(height*255).astype('uint8')).save(folder/"height.png")


class Reference:
    """Panel.finish даёт реальные границы и торец текущей толщины на LOD0."""
    def __init__(self):
        self.parts = {"Lime":[], "Rubble":[]}

    @staticmethod
    def unit(v):
        return v/np.linalg.norm(v)

    def add(self, mat, points, faces, lod, tag):
        from core_wear import wear
        t = np.zeros((len(points),11))
        t[:,7:9] = points[:,[0,2]]
        t[:,3:7] = wear(tag,mat,points,t,0,4)
        # Координаты в системе Godot, V после glTF. Порядок индексов обратный.
        a = np.column_stack((points[:,0],points[:,2],-points[:,1],t[:,7],
                             1-t[:,8],t[:,3:7],t[:,0]))
        for f in faces:
            for i in range(1,len(f)-1):
                self.parts[mat].extend(a[[f[0],f[i+1],f[i]]].tolist())


def walls(folder):
    import shapely as sh
    from core_wall import Panel, layers
    base, seed = 1.8, 682
    bare = layers(6,base,seed)
    data = []
    for level, step in enumerate([.25,.5,1.]):
        old = Reference()
        Panel(old,np.array([0.,0.]),np.array([6.,0.]),1,str(level)).finish(sh.box(0,0,6,4),base,seed)
        # Piece.V = 2 + 0.98 × доля укрытия. Для строителя это несколько мазков по вершинам.
        x,h = np.meshgrid(np.arange(0,6.01,step),np.arange(0,4.01,step))
        pts = sh.points(x,h)
        d = sh.distance(pts,bare.boundary)*np.where(sh.contains(bare,pts),-1,1)
        mask = np.clip(.5+d*.82,0,1)
        wet = np.clip(1-h/1.1,0,1)
        a = np.stack((x,h,x*0,x,1-h,.25*wet,0*x,.67*wet,.41+x*0,mask),axis=-1)
        triangles = []
        for j in range(len(h)-1):
            for i in range(x.shape[1]-1):
                cell = a[j:j+2,i:i+2].reshape(4,-1)
                triangles.extend(cell[[0,2,1,1,2,3]].tolist())
        data.append(dict(old=old.parts, single={"Skin":triangles}))
        print(level, sum(map(len,old.parts.values()))//3, len(triangles)//3)
    (folder/"wall.json").write_text(json.dumps(data))


if __name__ == "__main__":
    (relief if sys.argv[1]=="height" else walls)(Path(sys.argv[2]))
