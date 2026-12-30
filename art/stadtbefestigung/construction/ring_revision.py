"""Шесть наверший D41. Только видимые сетки, без пересборки старых прясел."""
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
import sanzen
import westzug
from mesh import Batch, material, BOARD, OAK, STONE, CUT, NEW, IRON

NUMBERS = (9,19,17,6,7,2)


def ties():
    """Опустить пять затяжек северного прясла под короткий скат, как в curtain."""
    obj=bpy.data.objects['SM_SanzenNord_Body_LOD0']
    key='Eighth_SanzenNord_LOD0'
    if key in bpy.data.meshes:
        return
    old=obj.data
    old.use_fake_user=True
    obj.data=old.copy()
    old.name=key
    obj.data.name=obj.name
    mesh=obj.data
    edges={v.index:[] for v in mesh.vertices}
    for edge in mesh.edges:
        i,j=edge.vertices
        edges[i].append(j)
        edges[j].append(i)
    count=0
    used=set()
    for i,adj in edges.items():
        if i in used or len(adj)!=3:
            continue
        lengths=sorted(round((mesh.vertices[i].co-mesh.vertices[j].co).length,3) for j in adj)
        if lengths!=[.125,.145,1.850]:
            continue
        stack=[i]
        beam=set()
        while stack:
            v=stack.pop()
            if v not in beam:
                beam.add(v)
                stack.extend(edges[v])
        assert len(beam)==8
        used.update(beam)
        for v in beam:
            mesh.vertices[v].co.z-=.07
        count+=1
    assert count==5,count
    mesh.update()


def update(n,out):
    tower=f'Tower{n:02}'
    src=HERE/('Sanzenbachsthurm.blend' if n==9 else tower+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src))
    if n==9:
        ties()
    for lod in range(3):
        name='SM_'+tower+'_Body_LOD'+str(lod)
        target=bpy.data.objects[name]
        data=target.data
        # Сохранённая копия mesh без экземпляра в игровой сцене.
        label='Eighth_'+tower+'_LOD'+str(lod)
        if label not in bpy.data.meshes:
            data.name=label
            data.use_fake_user=True
        b=Batch(tower,'LOD'+str(lod))
        if n==9:
            for part in (sanzen.cheeks,sanzen.stairs,sanzen.rear,sanzen.field):
                part(b,lod)
        else:
            westzug.rectangle(b,lod,n)
        tmp=b.finish()
        if lod:
            alias={BOARD:OAK,CUT:STONE,NEW:OAK,IRON:OAK}
            if lod==2 and n not in (9,17):
                alias[OAK]=STONE
            if lod==2 and n==9:
                alias['Limestone']=STONE
            for slot in tmp.material_slots:
                key=slot.material.name[4:]
                slot.material=material(alias.get(key,key))
        # После объединения досок и бруса у материала один слот.
        mesh=tmp.data
        keys=list(dict.fromkeys(mesh.materials))
        remap=[keys.index(mat) for mat in mesh.materials]
        slots=[remap[f.material_index] for f in mesh.polygons]
        mesh.materials.clear()
        for mat in keys:
            mesh.materials.append(mat)
        for face,index in zip(mesh.polygons,slots):
            face.material_index=index
        target.data=tmp.data
        bpy.data.objects.remove(tmp,do_unlink=True)
        if not data.users:
            bpy.data.meshes.remove(data)
        target.data.name=name
        print(name,len(target.data.loop_triangles),len(set(target.data.materials)))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/src.name),compress=True)


if __name__=='__main__':
    dest,*selected=sys.argv[sys.argv.index('--')+1:]
    out=Path(dest).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    for number in list(map(int,selected)) or NUMBERS:
        assert number in NUMBERS
        update(number,out)
