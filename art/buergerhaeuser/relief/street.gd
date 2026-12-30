extends "res://visit.gd"

const PAIRS := {"Ochsengasse45":"Cooper","Linen":"Laundry","Rush":"Broom"}
var plots := {}

func _run() -> void:
    output=OS.get_cmdline_user_args()[0]
    root.add_child(stage)
    stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    stage.add_child(eye)
    eye.current=true
    stage.msaa_3d=Viewport.MSAA_4X
    var light:=preload("day.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    sky=light.environment
    eye.attributes=CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier=1.28
    sky.ssr_enabled=false
    lib.break_repeats()
    var rows:Array=JSON.parse_string(FileAccess.get_file_as_string("res://row.json"))
    for row in rows:
        var old:String=row.asset
        var inst:=model(row)
        level(inst,0)
        if row.has("house_age"):lib.house_age(inst,row.house_age,1.)
        if not PAIRS.has(old):continue
        row.asset=PAIRS[old]
        if not FileAccess.file_exists("res://"+row.asset+".pose") or not ResourceLoader.exists("res://"+row.asset+".glb"):continue
        plots[row.asset]=JSON.parse_string(FileAccess.get_file_as_string("res://"+row.asset+".pose"))
        var replacement:=model(row)
        level(replacement,0)
        lib.house_age(replacement,row.house_age,1.)
    print("Vulkan ",RenderingServer.get_video_adapter_name())
    var sun:=light.get_node("Sun") as DirectionalLight3D
    var morning:=sun.transform
    for phase in ["shade","day","town"]:
        if phase=="town":
            # Лист 15 и tools/vorschau/overlay/overlay.gd, light().
            eye.attributes=null
            sky.sky=preload("cloudy.tres").sky
            sky.background_energy_multiplier=1.24
            sky.ambient_light_color=Color(.921,.953,1)
            sky.ambient_light_energy=.62
            sky.ssao_power=1.31
            sky.ssao_intensity=1.94
            sun.light_energy=1.23
        for version in ["old","new"]:
            for key in PAIRS:
                if not models.has(PAIRS[key]):continue
                models[key].visible=version=="old"
                models[PAIRS[key]].visible=version=="new"
            var suffix:String=phase+version
            sun.rotation_degrees=Vector3(-57.204611,26.863305,0) if phase=="shade" else Vector3(-34,124,0)
            if phase=="town":
                sun.transform=morning
            await shot("row"+suffix,Vector3(-101.5,2.32,54.2),Vector3(-114,4.52,55.8),61)
            await shot("street"+suffix,Vector3(-99.6,2.32,54.29),Vector3(-115.6,5.23,54.79),58)
            await shot("reverse"+suffix,Vector3(-131.2,2.323,51.75),Vector3(-115.6,6.18,54.1),62)
            await shot("inn"+suffix,Vector3(-128.4,2.361,51.25),Vector3(-114.,6.36,53.35),70)
            await shot("yards"+suffix,Vector3(-129.4,2.354,52.5),Vector3(-113.,6.54,54.14),68)
            await shot("walk"+suffix,Vector3(-135.,2.347,51.1),Vector3(-116.1,6.42,54.9),58)
            await shot("bend"+suffix,Vector3(-102.8,2.341,53.35),Vector3(-119,7.23,52.4),70)
            await shot("lane"+suffix,Vector3(-103.9,2.32,53.35),Vector3(-116.1,5.22,55.25),62)
            for key in plots:
                var obj:Node3D=models[key]
                if phase=="town":sun.transform=morning
                elif key=="Broom":sun.rotation_degrees=Vector3(-34,48,0) if phase=="day" else Vector3(-34,148,0)
                else:sun.rotation_degrees=Vector3(-57.204611,26.863305,0) if phase=="shade" else Vector3(-34,124,0)
                var distance:float=9.38 if key!="Broom" else 8.5
                await shot(key+"front"+suffix,obj.to_global(Vector3(-3.15,1.65,distance)),obj.to_global(Vector3(0,5.08,0)),66,Vector2i(1260,1400))
                var x:float=4.18 if key!="Broom" else 2.85
                await shot(key+"step"+suffix,obj.to_global(Vector3(x,1.65,4.28)),obj.to_global(Vector3(.56,2.53,0)),56)
                if key!="Cooper":
                    var at:float=plots[key].offset
                    await shot(key+"door"+suffix,obj.to_global(Vector3(at+1.31,1.65,2.02)),obj.to_global(Vector3(at,1.33,0)),62,Vector2i(1280,1140))
                if key=="Laundry" and phase=="town":
                    await shot("linenGlass"+suffix,obj.to_global(Vector3(-3.33,1.65,2.38)),obj.to_global(Vector3(-2.01,1.72,0)),40)
                    await shot("linenStone"+suffix,obj.to_global(Vector3(1.05,1.65,1.83)),obj.to_global(Vector3(1.97,.78,0)),49)
                    await shot("linenGable"+suffix,obj.to_global(Vector3(-.25,1.65,7.36)),obj.to_global(Vector3(0,6.41,0)),29)
                if key=="Cooper":
                    await shot("gate"+suffix,obj.to_global(Vector3(2.91,1.65,1.974)),obj.to_global(Vector3(1.59,1.382,0)),62,Vector2i(1496,1360))
                    await shot("lights"+suffix,obj.to_global(Vector3(-2.87,1.65,4.27)),obj.to_global(Vector3(-1.85,5.1,0)),22)
                    await shot("shop"+suffix,obj.to_global(Vector3(-4.72,1.65,3.83)),obj.to_global(Vector3(-.72,2.46,0)),57)
    await inspect_models(sun)

func inspect_models(sun: DirectionalLight3D) -> void:
    for source in models:
        if not plots.has(source):models[source].queue_free()
        models[source].visible=false
    for key in plots:
        var obj:Node3D=models[key]
        obj.visible=true
        obj.position=Vector3.ZERO
        obj.rotation=Vector3.ZERO
        var depth:float=plots[key].depth
        sun.rotation_degrees=Vector3(-29,134,0)
        for lod in 3:
            level(obj,lod)
            await shot(key+"rear"+str(lod),Vector3(5,1.65,-depth-9),Vector3(0,4.7,-depth),62)
            await shot(key+"side"+str(lod),Vector3(-maxf(11.,plots[key].width*.5+6.),1.65,-depth*.62),Vector3(0,4.7,-depth*.49),65)
        stage.size=Vector2i(960,540)
        var changes:=0
        var prev:=-1
        for i in 121:
            var t:=float(i)/120.
            eye.position=Vector3((16. if key=="Draper" else maxf(9.,plots[key].width*.5+4.))*sin(TAU*t),1.65,-depth*.5+(depth*.5+4.0+62.*pow(absf(2.*t-1.),3.))*cos(TAU*t))
            eye.look_at(Vector3(0,3.7,-depth*.5))
            var dist:=eye.position.length()
            var lod:=0 if dist<25 else 1 if dist<60 else 2
            if prev!=-1 and lod!=prev:changes+=1
            prev=lod
            level(obj,lod)
            await RenderingServer.frame_post_draw
            if i%10==0:stage.get_texture().get_image().save_jpg(output.path_join(key+"walk%03d.jpg"%i),.88)
        print("MOTION ",key," 121 changes ",changes)
        obj.visible=false
    for child in stage.get_children():
        print("Isolated ",child.name)
    await RenderingServer.frame_post_draw
    sky.background_mode=Environment.BG_COLOR
    sky.background_color=Color.WHITE
    sky.fog_enabled=false
    sky.adjustment_enabled=false
    var flat:=StandardMaterial3D.new()
    flat.cull_mode=BaseMaterial3D.CULL_DISABLED
    flat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    flat.albedo_color=Color.BLACK
    for key in plots:
        var obj:Node3D=models[key]
        obj.visible=true
        for body in obj.get_children():
            if body is MeshInstance3D:body.material_override=flat
        for house in plots[key].get("houses",[plots[key]]):
            obj.position.x=-house.get("centre",0.)
            var h:float=house.eave+house.get("attic_storey",0.)
            var depth:float=house.depth
            for lod in 3:
                level(obj,lod)
                for wait_frame in 5:await RenderingServer.frame_post_draw
                var tag:String=house.asset+"Mask"+str(lod)
                var size:=Vector2i(960,640)
                if house.has("common_arch") or house.get("layout")=="workshop":
                    # Проверка из обеих закрытых половин дома, ось прохода открыта.
                    for sign_side in [-1,1]:
                        var x:float=(-3.16 if sign_side<0 else 2.5) if key=="Dray" else sign_side*3.
                        if key=="Grain":x=-4.53 if sign_side<0 else 2.71
                        if key=="Carter":x=-1.47 if sign_side<0 else 1.49
                        # У левого косяка Carter нет нижней комнаты, одна
                        # стойка 102 мм. Изнутри измеряем верх над проездом.
                        var y:=3.96 if key=="Carter" and sign_side<0 else 1.65
                        if key=="Carpenter":x=-2.977 if sign_side<0 else 2.002
                        if key=="Smithy":x=-3.34 if sign_side<0 else 5.13
                        if key=="Wright":
                            x=-2.54 if sign_side<0 else 1.53
                            if sign_side<0:y=4.04
                        var part:=tag+("Left" if x<0 else "Right")
                        await shot(part+"Front",Vector3(x,y,-3.),Vector3(x,maxf(h*.53,y),0),77,size,true)
                        await shot(part+"Rear",Vector3(x,y,-depth+3),Vector3(x,maxf(h*.53,y),-depth),77,size,true)
                        await shot(part+"Side",Vector3(x,y,-depth*.47),Vector3(sign_side*house.width*.5,h*.61,-depth*.49),78,size,true)
                        await shot(part+"Peak",Vector3(x,h-.51,-3.),Vector3(x,house.height-.32,-depth*.5),77,size,true)
                    continue
                await shot(tag+"front",Vector3(0,1.65,-3.),Vector3(0,h*.53,0),65,size,true)
                await shot(tag+"top",Vector3(0,h-.51,-3.),Vector3(.1,house.height-.32,0),77,size,true)
                if key=="Draper":
                    await shot(tag+"rear",Vector3(4.6,1.65,-9.),Vector3(5.9,h*.74,-15.1),76,size,true)
                    await shot(tag+"peak",Vector3(4.6,h-.5,-9.),Vector3(4.5,house.height-.4,-11.65),76,size,true)
                    await shot(tag+"side-1",Vector3(4.6,1.65,-9.),Vector3(-1.,h*.61,-9.),78,size,true)
                    await shot(tag+"side1",Vector3(4.6,1.65,-9.),Vector3(7.12,h*.61,-5.19),78,size,true)
                    await shot(tag+"jet",Vector3(.2,1.65,-1.5),Vector3(.36,3.04,0),57,size,true)
                    await shot(tag+"ridge",Vector3(4.6,h-.67,-9.),Vector3(4.65,house.height,-8.91),97,size,true)
                    continue
                # На косых участках (Haus_015) продольная ось уходит за x=0.
                # Как в neighbours.fit, ведём глаз через середины сечений.
                var rear_x:float=0.
                if house.get("new_plot",false):
                    rear_x=(house.corners[2][0]+house.corners[3][0])*.5
                var eye_x:float=rear_x*(depth-3.)/depth
                await shot(tag+"rear",Vector3(eye_x,1.65,-depth+3),Vector3(rear_x,h*.74,-depth),76,size,true)
                await shot(tag+"peak",Vector3(eye_x,h-.5,-depth+3),Vector3(rear_x+.2,house.height-.4,-depth),76,size,true)
                for s in [-1,1]:
                    await shot(tag+"side"+str(s),Vector3(rear_x*.47,1.65,-depth*.47),Vector3(rear_x*.49+house.width*.5*s,h*.61,-depth*.49),78,size,true)
                await shot(tag+"jet",Vector3(.2,1.65,-1.5),Vector3(.36,3.04,0),57,size,true)
                await shot(tag+"ridge",Vector3(rear_x*.5,h-.67,-depth*.5),Vector3(rear_x*.52+.25,house.height,-depth*.52),97,size,true)
        obj.visible=false
    print("PASS street")
    quit()
