"""Выгруженные GLB, план X/Z в метрах Godot, уровень 0 у порога капеллы."""
from pathlib import Path
import json
import sys
import numpy as np
from layout import C,unit
from stadtaufbau.geometry import Model,axes


def trace(vertices,samples,lo=-100.,hi=100.):
    # Все попадания луча в треугольники нужной поверхности.
    triangles=vertices[:,:,[0,2,1]]
    mat=np.concatenate((triangles[:,:,:2],np.ones((*triangles.shape[:2],1))),2)
    ok=np.abs(np.linalg.det(mat))>1.e-7
    p=triangles[ok]
    mat=np.linalg.inv(mat[ok])
    qq=np.column_stack([samples,np.ones(len(samples))])
    weights=np.einsum("ab,tbc->atc",qq,mat)
    elevations=np.einsum("atc,tc->at",weights,p[:,:,2])
    elevations[(weights.min(2)<-.00003)|(elevations<lo)|(elevations>hi)]=np.nan
    return elevations


def verify(folder):
    folder=folder/"assets/city"
    rows={r["id"]:r for r in json.loads((folder/"manifest.json").read_text())["items"]}
    def get(row,n):
        info=rows[row]
        model=Model(folder/(row+".glb"))
        name=f"SM_{info['asset']}_LOD{n}"
        result={}
        for slot,(v,_normals,mat) in zip(model.batches(name),model.triangles(name)):
            tri=v[mat].astype(float)
            tri[:,:,[0,2]]=tri[:,:,[0,2]]@axes(info['front']).T+info['origin'][:2]
            result[model.data["materials"][slot["material"]]["name"][4:]]=tri
        return result
    p=np.asarray(C["schlosskapelle"]["outline"])
    a,b,c=p[9],p[7],p[3]
    normal=unit(p[0]-a)
    d=a+normal*((c-a)@normal)
    u,v,w,t=p[6],p[5],p[4],p[3]
    main=[(a,9.54),(p[8],9.54),(b,9.54),((b+c)/2,16.61),(c,9.54),(d,9.54),((a+d)/2,16.61),(a,9.54)]
    choir=[(u,6.85),(v,6.85),((v+w)/2,11.50),(w,6.85),(t,6.85)]
    aisle=[(d,9.10),(c,9.10),(p[2],6.04),(p[1],5.945),(p[0],6.04),(d,9.10)]
    for level in range(3):
        model=get("schlosskapelle",level)
        tile=model['Tile']
        for name,path in [('Неф',main),('Хор',choir),('Придел',aisle)]:
            if name=='Придел':
                wood=model["Dark" if level==2 else "Oak_Old"]
                roof=np.concatenate((tile[tile[:,:,1].max(1)<9.26],wood))
            elif name=='Хор':
                roof=tile[tile[:,:,1].max(1)<11.67]
            else:
                roof=tile[(tile[:,:,1].min(1)>8.95)&(tile[:,:,1].min(1)<10)]
            for (l,z),(r,h) in zip(path,path[1:]):
                line=np.linspace(l,r,97)
                height=np.linspace(z,h,97)
                if name=="Придел":
                    edge=(line-p[0])@normal
                    height[edge>-.446]=5.945
                hits=trace(roof,line)
                diff=hits-height[:,None]
                above=np.min(np.where(diff>=0,diff,np.inf),axis=1)
                below=np.max(np.where(diff<=0,diff,-np.inf),axis=1)
                assert np.isfinite(above).all() and np.isfinite(below).all(),(name,l,r)
            print(level,name,"контактов со скатом и подшивкой",(len(path)-1)*97)
        # Два тона черепицы в каждом уровне, независимо от D31.
        obj=Model(folder/"schlosskapelle.glb")
        name="SM_SchlossChapel_LOD"+str(level)
        slot=next(s for s in obj.batches(name) if obj.data["materials"][s["material"]]["name"]=="MAT_Tile")
        v0=obj.array(slot["attributes"]["POSITION"])
        uv=obj.array(slot["attributes"]["TEXCOORD_1"])
        assert abs(uv[(v0[:,1]>13.)&(v0[:,1]<17.),0].mean()-.824)<.001
        assert abs(uv[v0[:,1]<8.,0].mean()-1.177)<.001
        # Устье прохода 5, выше линии арки оставлен сплошной простенок.
        axis=np.asarray(C["inneres-tor"]["axis"])
        points=unit(axis[1]-axis[0])
        side=np.array([-points[1],points[0]])
        # Дно желоба и выпуск. Измеряем по фактическим горизонтальным точкам,
        # проверяем отсутствие пересечения подшивки и поверхности стока.
        length=np.linalg.norm(p[2]-p[0])
        x=np.linspace(.09,length+.75,173)
        probes=p[0]+x[:,None]*unit(p[2]-p[0])-.208*normal
        water=trace(wood,probes,5.5,6.6)
        floor=np.nanmax(water,1)
        error=np.max(abs(floor-(6.247-.0076*x)))
        print("Профиль",[(round(float(x[i]),3),round(float(floor[i]),4),round(6.247-.0076*x[i],4)) for i in np.flatnonzero(abs(floor-(6.247-.0076*x))>.0001)[:4]])
        assert error<.0001 and (np.diff(floor)<0).all()
        print(level,"отвод воды, ошибка дна",error,"падение",floor[0]-floor[-1])

        points=np.concatenate(list(model.values())).reshape(-1,3)
        xy=points[:,[0,2]]
        out=(xy-axis[0])@side
        low=abs(out[points[:,1]<4.55]).min()
        print(level,'до оси под воротами',round(low,3),'м')
        assert low>1.8
        # Визуальный просвет каждой щели и опора на обоих косяках.
        wall=np.concatenate(list(get("southeast",level).values()))
        outline=np.array(C["southeast"]["outline"])
        for i,center in [(0,5.33),(1,5.80),(1,12.54)]:
            tangent=unit(outline[i+1]-outline[i])
            normal_in=tangent[::-1]*[1,-1]
            local=wall.copy()
            plan=wall[:,:,[0,2]]-outline[i]
            local[:,:,0]=plan@tangent
            local[:,:,1]=plan@normal_in
            local[:,:,2]=wall[:,:,1]
            slit=[[center+x,z] for x in (-.06,0,.06) for z in (5.43,5.74,6.06)]
            hits=trace(local,np.array(slit),-.1,.75)
            assert not np.isfinite(hits).any(),(i,center)
            for x in (-.29,.29):
                reveal=trace(local,np.array([[center+x,5.74]]),-.1,.75)
                assert np.isfinite(reveal).sum()>=2
        print(level,"щели, свободно 27 лучей, камень по 6 краям")
        # Дно у выпуска не упирается в щипец или ряд черепицы.
        impact=trace(tile,probes[-2:],-1.,floor[-1]+.025)
        assert not np.isfinite(impact).any()
        if level<2:
            # Поперечные лучи в створах каждого из двух валиков и под створкой.
            jamb=model["Ashlar"].copy()
            axis=unit(a-d)
            rel=jamb[:,:,[0,2]]-d
            jamb[:,:,2]=jamb[:,:,1]
            jamb[:,:,0]=rel@(axis[::-1]*[1,-1])
            jamb[:,:,1]=rel@axis-4.85
            probes=np.array([[depth,z] for depth in (-.11,.116,.42) for z in (.24,.65,1.22,1.62,1.91)])
            hits=trace(jamb,probes,-1.69,1.69)
            half=np.nanmin(abs(hits),axis=1).reshape(3,-1)
            assert np.all(half[0]>half[1]+.09) and np.all(half[1]>half[2]+.08)
            assert np.max(abs(half[2]-.92))<.0001
            width=np.nanmin(np.where(hits>0,hits,np.nan),axis=1)-np.nanmax(np.where(hits<0,hits,np.nan),axis=1)
            assert np.allclose(width[-5:],1.84,atol=.0001)
            print(level,"портал, просвет по трём сечениям",np.round(width.reshape(3,5).mean(axis=1),4))
            # Два высоких окна в нефе и две южные ячейки хора.
            for l,r,x,z in [(a,p[8],2.67,6.3),(p[8],b,5.92,6.2),(u,v,2.83,4.0),(u,v,7.06,4.0)]:
                glass=model["Glass"]
                unit_x=unit(r-l)
                local=glass.copy()
                plan=glass[:,:,[0,2]]-l
                local[:,:,0]=plan@unit_x
                local[:,:,1]=plan@(unit_x[::-1]*[1,-1])
                local[:,:,2]=glass[:,:,1]
                depth=trace(local,np.array([[x,z]]),0,1)
                assert np.any(np.isclose(depth,.421,atol=.0001))
            print(level,"четыре окна, стекло на 421 мм")


if __name__=="__main__":
    verify(Path(sys.argv[1]))
