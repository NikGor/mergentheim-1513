"""Разнесение без масштабирования, положение камеры по границам выбранных сеток."""
from mathutils import Vector

import build as B
import layout as L


def offset(ob):
    g=ob["order"]
    name=ob.name.split("Pfaffenmuehle_")[-1]
    x,y,z=ob.matrix_world.translation
    if g==1:
        return (0,0,-3.3)
    if g==2:
        return (0,-1.7,-3.05)
    if g==3:
        return (0,-3.7,.45)
    if g==4:
        return (-2.85 if x<0 else 2.82,0,-1.34)
    if g==5:
        return (0,0,.26)
    if g==6:
        if name.startswith(("Float_00","Bracket_00")):
            return (-2.22,0,2.52)
        return (-2.22,0,.73)
    if g==7:
        return (1.38,0,.26)
    if g==8:
        return (2.82,0,1.30)
    if g==9:
        return (0,0,5.1 if name.startswith(("Joist","Hatch")) else 4)
    if g==10:
        return (2.82,0, 3.06 if name=="Runner" else 2.53 if name=="Rynd" else 1.84)
    if g==11:
        return (0,0,7.5+(1.75 if z>L.EAVES/2 else 0))
    if g==12:
        return (0,0,12.25)
    raise ValueError(name)


def staging():
    # Наглядный фрагмент временных лесов на берегу у левой рамы.
    left,right=-11.80,-7.10
    for i,x in enumerate((left,right)):
        B.box(f"Shoe_{i}",13,(x,-2,-3.19),(.43,2.15,.22),B.CREW)
        for j,y in enumerate((-2.66,-1.34)):
            B.post(f"Standard_{i}_{j}",13,x,y,-3.08,14.4,.155,.155,B.CREW)
        for k,z in enumerate((-.4,3.8,7.9,12.0,14.48)):
            B.box(f"Ledger_{i}_{k}",13,(x,-2,z),(.16,1.75,.16),B.CREW)
    for k,z in enumerate((-.4,3.8,7.9,12.0)):
        for j,y in enumerate((-2.36,-2.12,-1.88,-1.64)):
            B.box(f"Stage_{k}_{j}",13,(-9.45,y,z+.12),(5.14,.238,.08),B.CREW)
        x1,x2=(left,right) if k%2==0 else (right,left)
        B.strut(f"Scissor_{k}",13,(x1,-2.79,z+.06),(x2,-2.79,z+3.99),.106,.108,B.CREW)
    B.box("Gantry",13,(-9.45,-2,14.66),(5.19,.25,.20),B.CREW)
    B.post("Hanger",13,-9.45,-2,14.06,14.56,.09,.13,B.DARK)
    B.roundpart("LiftPulley",13,(-9.45,-2.09,14.08),1,.10,.19,B.KEY)
    for s in (-1,1):
        B.post(f"Fall_{s}",13,-9.45+s*.19,-2.09,12.65,14.08,.026,.026,B.DARK)


def fit(sc,offset_vec,aspect,margin=1.07):
    cam=B.camera(sc,(0,0,0),offset_vec,20,aspect)
    sc.view_layers[0].update()
    r=cam.rotation_euler.to_matrix()
    pts=[r.transposed()@(ob.matrix_world@Vector(p)) for ob in sc.objects
         if ob.type=="MESH" for p in ob.bound_box]
    low=Vector(map(min,zip(*pts)))
    high=Vector(map(max,zip(*pts)))
    size=high-low
    cam.data.ortho_scale=max(size.x,size.y*aspect)*margin/min(1,aspect)
    cam.location=r@((low+high)*.5+Vector((0,0,size.z+40)))
    return cam


def explode(mill):
    B.asset="Pfaffenmuehle"
    mill.frame_set(1)
    mill.view_layers[0].update()
    B.active=ex=B.scene("06_Assembly")
    for src in mill.objects:
        if src.type!="MESH":
            continue
        copy=src.copy()
        copy.parent=None
        copy.animation_data_clear()
        copy.name="EX_"+src.name.removeprefix("SM_")
        B.col(ex,src["order"]).objects.link(copy)
        copy.matrix_world=src.matrix_world.copy()
        delta=Vector(offset(src))
        copy.location+=delta
        copy["source"]=src.name
        copy["delta"]=delta
    staging()
    fit(ex,(10,-20,8),.79,1.08)
    ex["note"]="01–12 follow assembly. Group 13 contains temporary scaffolding."
    detail=B.scene("07_Mechanism")
    for g in (2,3,4,5,6,7,8,10):
        detail.collection.children.link(B.col(ex,g))
    fit(detail,(13,-23,10.5),1.32,1.05)
    return ex
