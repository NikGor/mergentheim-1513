"""Пучки у цоколя для съёмочной пробы. Ячейки Tuft по art/gruen/game_mesh.py."""
from math import cos, sin
from random import Random

import bpy


def verge(spots,seed):
    # Неподвижные карточки с разным креном. Владелец MAT_Foliage — общая библиотека.
    verts,faces,uv = [],[],[]
    rng = Random(seed)
    for x,y,z,scale in spots:
        for i in range(3 if scale>.84 else 2):
            stem = i==1 and rng.random()<.30
            h = (.37 if stem else .27)*scale*rng.uniform(.86,1.14)
            w = (.20 if stem else .323)*scale
            a = i*1.83 + rng.uniform(-.62,.62)
            angle = a+rng.uniform(.8,2.4)
            r = rng.uniform(.0,.046)*scale
            p,q = x+r*cos(angle),y+r*sin(angle)
            bottom = z-.039*scale
            first = len(verts)
            for s,t in ((0,0),(1,0),(1,1),(0,1)):
                dx = (s-.5)*w
                incline = t*.06*scale
                verts.append((p+dx*cos(a)+incline*cos(angle),q+dx*sin(a)+incline*sin(angle),bottom+h*t))
                uv.append(((9+238*s+256*int(stem))/1024,(22.25+224*t)/1024))
            faces.append([first+j for j in range(4)])
    data = bpy.data.meshes.new('Tufts')
    data.from_pydata(verts,[],faces)
    material = bpy.data.materials.get('MAT_Foliage') or bpy.data.materials.new('MAT_Foliage')
    data.materials.append(material)
    layer = data.uv_layers.new(name='Metres')
    layer.data.foreach_set('uv',[coord for pair in uv for coord in pair])
    c = data.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
    c.data.foreach_set('color',[0.]*4*len(data.loops))
    data.color_attributes.active_color_index = 0
    data.update()
    ob = bpy.data.objects.new('Tufts',data)
    bpy.context.scene.collection.objects.link(ob)
    return ob
