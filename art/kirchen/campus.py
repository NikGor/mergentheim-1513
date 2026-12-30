"""Приёмы для церкви с двором и госпиталя. Объекты и сборочные группы остаются раздельными."""
import json
from math import hypot, sin, cos, pi, ceil
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
import parts
from parts import Wall, box, prism, slab, strut, section
from siting import Site

SOLE='01_Base'
TEMP='12_Centering'


def begin(c):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name=c.ID+' | 1513'
    s.unit_settings.system='METRIC'
    s['asset']=c.ID
    s['orientation']=c.TURN
    s['threshold']=c.DOOR
    s.frame_start,s.frame_end=1,61
    s.timeline_markers.new('01 · Остов',frame=1)
    parts.ENTRY,parts.HALF=0,0
    parts.PREFIX='SM_'+c.ID+'_'
    parts.GROUPS.clear()
    return Site(c)


def wall_run(key,g,wall,level,top,holes,seat=-1.85,under=True,role='masonry'):
    """Ряд проёмов от начала стены. Для арки задан подъём, для окна с перемычкой — ноль."""
    if under:
        wall.rect(key+'_Base',SOLE,'foot',0,seat,wall.n,level,0,wall.t+.24)
    last=0.
    for i,(u,w,base,z,rise,kind) in enumerate(holes):
        code=f'{key}_{i:02}'
        trim=.20 if w>1.3 else .145
        a,b=u-w/2,u+w/2
        l,r=a-trim,b+trim
        if l<last-1e-5 or r>wall.n+.0001:raise ValueError((key,u,l,r,last,wall.n))
        if l>last+.0001:wall.rect(code+'_Pier',g,role,last,level,l,top)
        if rise:
            wall.opening(code,g,u,w,base,z,rise,top,trim,kind=='portal',wall=role,bottom=level)
            if kind in ('light','rose'):wall.tracery(code,g,u,w,z,rise,base,count=2 if kind=='light' else 3)
        else:
            if base>level:wall.rect(code+'_Apron',g,role,l,level,r,base)
            wall.rect(code+'_Left',g,'cut',l,base,a,z)
            wall.rect(code+'_Right',g,'cut',b,base,r,z)
            wall.rect(code+'_Lintel',g,'cut',l,z,r,z+.22)
            if z+.22<top:wall.rect(code+'_Head',g,role,l,z+.22,r,top)
            if kind=='cross':
                wall.rect(code+'_Bar',g,'cut',u-.061,base,u+.061,z,0,.20)
                for side in (-1,1):
                    p,q=sorted((u+side*.061,u+side*w/2))
                    wall.rect(code+f'_Transom{side}',g,'cut',p,z-.49,q,z-.385,0,.20)
        if base>level:
            wall.rect(code+'_Lip',g,'cut',l,base-.135,r,base,-wall.t/2-.078,.156)
        last=r
    if last<wall.n-1e-5:wall.rect(key+'_End',g,role,last,level,wall.n,top)


def lights(length,count,start,end,width=.98,bottom=.93,head=2.40,kind='cross'):
    return [(start+(length-end-start)*(i+.5)/count,width,bottom,head,0,kind) for i in range(count)]


def braces(key,group,wall,u,ground,h,depth=1.36,width=.70):
    for suffix,z1,z2,ext in [('Foot',-1.84,ground,depth+.12),('Spur',ground,h*.46,depth),
                              ('Middle',h*.46,h*.76,depth*.72),('Upper',h*.76,h,depth*.43)]:
        wall.rect(key+'_'+suffix,SOLE if suffix=='Foot' else group,'foot' if suffix=='Foot' else 'masonry',
                  u-width/2,z1,u+width/2,z2,-wall.t/2-ext/2,ext)
    for i,(level,ext) in enumerate(((h*.46,depth),(h*.76,depth*.72),(h,depth*.43))):
        base=-wall.t/2-ext
        edge=-wall.t/2-(depth*.72,depth*.43,0)[i]
        prism(key+f'_Cap{i}',group,'cut',*[[wall.p(t,z,v) for v,z in
              [(base-.04,level-.08),(base-.04,level+.026),(edge,level+.224),(edge,level-.08)]]
              for t in (u-width/2-.036,u+width/2+.036)])


def pair(key,group,x,mid,half,eave,ridge,thick=.19):
    """Пара в поперечнике. Метка eave на опоре под торцом затяжки."""
    box(key+'_Tie',group,'oak',x-thick/2,mid-half,eave,x+thick/2,mid+half,eave+.25)
    for side in (-1,1):
        a,b=mid+side*(half-.19),mid+side*.035
        section(key+f'_Foot{side}',group,'fir',x,thick*.88,[(a-side*.185,eave+.25),(a+side*.09,eave+.25),
                (b+side*.112,ridge-.27),(b-side*.028,ridge-.27)])
        if half>3.1:
            strut(key+f'_Strut{side}',group,'oak',(x,mid+side*half*.43,eave+.25),
                  (x,mid+side*half*.662,eave+(ridge-eave)*.32),thick*.70,thick*.85)
    z=eave+.472*(ridge-eave)
    box(key+'_Collar',group,'fir',x-thick/2,mid-half*.49,z,x+thick/2,mid+half*.49,z+.148)


def cover(key,g,a,b,mid,half,eave,ridge):
    for side in (-1,1):
        y=mid+side*(half+.26)
        z=eave-.26*(ridge-eave)/half
        prism(key+str(side),g,'cover',*[[ (u,v,h) for v,h in
              [(y,z),(mid,ridge),(mid,ridge+.13),(y,z+.13)]] for u in (a,b)])


def jack(key,g,x,y,base,size,height):
    """Малая открытая звонница. Восемь опор, верхнее кольцо и пирамидальная шапка."""
    r=size*.5
    def p(i,h,d=1):return (x+r*d*cos((i+.5)*pi/4),y+r*d*sin((i+.5)*pi/4),base+h)
    for i in range(8):
        strut(key+f'_Post{i}',g,'oak',p(i,-.16),p(i,height),.126,.14)
        strut(key+f'_Ring{i}',g,'oak',p(i,height),p(i+1,height),.15,.146)
        strut(key+f'_Hip{i}',g,'fir',p(i,height+.04),p(i,height+size*1.35,.036),.094,.10)
        rim=[p(i,height+.08,1.22),p(i+1,height+.08,1.22),(x,y,base+height+size*1.42)]
        prism(key+f'_Skin{i}',g,'cover',rim,[(a,b,h+.084) for a,b,h in rim])
    slab(key+'_Sole',g,'oak',[p(i,0)[:2] for i in range(8)],base-.33,base-.16)


def works(x,y,width,spring,rise):
    """Два кружала, стойки, поперечины, клинья и рабочий ярус лесов."""
    from parts import arc
    for side in (-1,1):
        a=x+side*(width/2-.18)
        for i,v in enumerate((y-.21,y+.21)):
            arm=arc(x,width/2,rise,spring,side,0)
            inner=arc(x,width/2,rise,spring,side,-.16)
            prism(f'Form{side}_{i}',TEMP,'temporary',*[[ (u,v+d,h) for u,h in arm+inner[::-1]] for d in (-.052,.052)])
            box(f'Post{side}_{i}',TEMP,'temporary',a-.07,v-.083,0,a+.07,v+.083,spring-.21)
            box(f'Wedge{side}_{i}',TEMP,'temporary',a-.09,v-.09,spring-.21,a+.09,v+.09,spring-.14)
        box(f'Header{side}',TEMP,'temporary',a-.24,y-.39,spring-.14,a+.24,y+.39,spring)
    for j in (0,1):
        for i in (-1,1):
            u=x+i*(width/2+.31)
            v=y+1.12+j*.89
            box(f'Pole{i}_{j}',TEMP,'temporary',u-.064,v-.064,-.6,u+.064,v+.064,spring+rise+.55)
        box(f'Rail{j}',TEMP,'temporary',x-width/2-.46,v-.06,spring-.51,x+width/2+.46,v+.06,spring-.36)
    for j in range(4):
        v=y+1.06+j*.216
        box(f'Plank{j}',TEMP,'temporary',x-width/2-.46,v,spring-.36,x+width/2+.46,v+.21,spring-.303)
    strut('ScaffoldBrace',TEMP,'temporary',(x-width/2-.31,y+2.10,.02),
           (x+width/2+.31,y+2.10,spring-.42),.095,.13)


def transform(c):
    return Matrix.Rotation(c.TURN*pi/180,4,'Z')@Matrix.Translation((-c.DOOR[0],-c.DOOR[1],0))


def save(c,site,path):
    if path.exists():raise FileExistsError(path)
    s=bpy.context.scene
    rot=transform(c)
    for o in s.objects:
        o.location=rot@o.location
        o.rotation_euler=rot.to_euler()
        if o['part']==TEMP:o.hide_render=o.hide_viewport=True
    anchor=bpy.data.objects.new('ANCHOR_place__'+c.ANCHOR,None)
    s.collection.objects.link(anchor)
    anchor.location=rot@Vector(c.ACCESS)
    anchor.empty_display_size=.21
    s['origin']=(*site.town(*c.DOOR),float(site.foot))
    s['orientation_city']=c.ANGLE-c.TURN
    cam=bpy.data.objects.new('CAM_'+c.ID,bpy.data.cameras.new(c.ID))
    s.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.clip_end=1200
    s.camera=cam
    look(c,c.CENTER_VIEW,c.EYE,c.WIDTH)
    s.render.resolution_x,s.render.resolution_y=1900,1310
    s.frame_set(1)
    bpy.context.view_layer.update()
    print('ASSEMBLED',c.ID,len(s.objects)-2,'solids',tuple(anchor.location),'origin',tuple(s['origin']))
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def look(c,target,eye,width):
    cam=bpy.context.scene.camera
    mat=transform(c)
    direction=(mat.to_3x3()@Vector(eye)).normalized()
    cam.location=mat@Vector(target)+direction*450
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
