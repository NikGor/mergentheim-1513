"""Внешняя стена из смежных многоугольников. Оси фасада X, Z. Внутрь идёт +Y."""
from math import hypot
from mathutils import Vector as V
from surface import X,Y,Z,OAK,LIME

THICK=.20
LIP=.004


def clipped(loop,a,b,c):
    """Пересечение выпуклого поля с a*x+b*z <= c. Рез общий для соседей."""
    result=[]
    for p,q in zip(loop,loop[1:]+loop[:1]):
        d=a*p[0]+b*p[1]-c
        e=a*q[0]+b*q[1]-c
        if d<1.e-7:
            result.append(p)
        if (d< -1.e-7 and e>1.e-7) or (e< -1.e-7 and d>1.e-7):
            t=d/(d-e)
            result.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return result


def area(loop):
    return sum(x*t-u*z for (x,z),(u,t) in zip(loop,loop[1:]+loop[:1]))*.5


def rect(l,r,lo,hi):
    return [(l,lo),(r,lo),(r,hi),(l,hi)]


class Frame:
    def __init__(self,b,front):
        self.b=b
        self.front=front
        self.covered=0.

    def fill(self,loop,grain=None):
        """Кромка извести на 4 мм глубже бруса. В разрезе нет общей стены позади."""
        if len(loop)<3:
            return
        size=area(loop)
        if size<1.e-7:
            assert size>=-1.e-7
            return
        self.covered+=size
        n=len(loop)
        wood=grain is not None
        m=OAK if wood else LIME
        f=self.front
        section=[V((x,f,z)) for x,z in loop]
        b=self.b
        if b.level:
            # Те же отдельные поля на среднем уровне, без невидимой глубины.
            b.face([p+(0. if wood else LIP)*Y for p in section],m,grain if wood else X)
            return
        # Один замкнутый объём на каждый брус и отдельно на каждую ячейку.
        # Небольшая фаска по передней кромке. На острых вершинах держим
        # врезку в пределах соседних рёбер, чтобы грани не пересекались.
        verts=[]
        if wood:
            for i,p in enumerate(section):
                a=section[i-1]-p
                c=section[(i+1)%n]-p
                bevel=min(.16*a.length,.16*c.length,b.rng.uniform(.003,.007))
                verts.append(p+(a.normalized()+c.normalized())*bevel)
            verts.extend(p+.007*Y for p in section)
            faces=[tuple(range(n))]
            faces.extend((i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n))
        else:
            grain=X
            # Небольшая выпуклость обмазки внутри границ поля.
            verts.append(sum(section,V())+V())
            verts[0]=verts[0]/n-Y*b.rng.uniform(.001,.008)
            verts.extend(p+LIP*Y for p in section)
            faces=[(0,i+1,1+(i+1)%n) for i in range(n)]
        j=len(verts)-n
        verts.extend(p+THICK*Y for p in section)
        faces.extend((j+i,j+n+i,j+n+(i+1)%n,j+(i+1)%n) for i in range(n))
        faces.append(tuple(range(j+2*n-1,j+n-1,-1)))
        b.add(verts,faces,m,grain)

    def bar(self,l,r,lo,hi,grain=None):
        if r-l>.0001 and hi-lo>.0001:
            self.fill(rect(l,r,lo,hi),grain)

    def diagonal(self,l,r,lo,hi,hand):
        """Плечо входит между стойками. Обе щеки раскоса режут соседние поля."""
        x=r-l
        z=(hi-lo-.36)*hand
        run=hypot(x,z)
        a,b=-z/run,x/run
        c=a*l+b*((lo+hi-z)*.5)
        half=.083
        cell=rect(l,r,lo,hi)
        self.fill(clipped(cell,a,b,c-half))
        self.fill(clipped(clipped(cell,a,b,c+half),-a,-b,-c+half),V((x,0,z)).normalized())
        self.fill(clipped(cell,-a,-b,-c-half))

    def opening(self,l,r,lo,hi,z,width,height,jamb=True):
        """Поперечины стоят между стойками, к ним вплотную подходят поля."""
        x=(l+r)/2
        a,c=x-width/2,x+width/2
        if jamb:
            self.bar(l,a-.14,lo,hi)
            self.bar(a-.14,a,lo,hi,Z)
            self.bar(c,c+.14,lo,hi,Z)
            self.bar(c+.14,r,lo,hi)
        else:
            assert abs(a-l)+abs(c-r)<.00001
        low,high=z-height/2,z+height/2
        assert lo<=low-.125 and high+.125<=hi
        self.bar(a,c,lo,low-.125)
        self.bar(a,c,low-.125,low,X)
        self.bar(a,c,high,high+.125,X)
        self.bar(a,c,high+.125,hi)
        self.covered+=width*height

    def verify(self,area):
        assert abs(self.covered-area)<.0001,(self.b.name,self.covered,area)
