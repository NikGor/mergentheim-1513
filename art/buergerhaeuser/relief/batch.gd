extends "res://street.gd"

func district(boxes:Dictionary) -> void:
    var workshop:=false
    for tag in ["Parcel","Tread","Hencoop","Shank","Harrow","Chock","Smithy","Wagoner","Vintner","Tanner","Carpenter","Escort","Receiver","Suetzel","Steam"]:
        workshop = workshop or plots.has(tag)
    for key in boxes:
        var earth:bool = key=="Boden_Stadt" and workshop
        var mesh:=SurfaceTool.new()
        mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
        for point in boxes[key]:
            if earth:
                mesh.set_uv(Vector2(point[0],point[2]))
                mesh.set_color(Color(0.27,0.0,0.18,0.45))
            mesh.add_vertex(vec(point))
        mesh.generate_normals()
        if earth:
            mesh.generate_tangents()
        var obj:=MeshInstance3D.new()
        obj.mesh=mesh.commit()
        var cover:=StandardMaterial3D.new()
        cover.albedo_color=Color("908372") if key=="Boden_Stadt" else Color("968f87")
        cover.roughness=1.
        cover.cull_mode=BaseMaterial3D.CULL_DISABLED
        obj.material_override=lib.materials["MAT_Earth"] if earth else cover
        stage.add_child(obj)
        models[key]=obj

# В узком переулке общий план фасада иначе попадает внутрь соседа.
# Для видов фильма возвращаем видимость всей улицы.
func isolate(key:String) -> Array:
    var hidden:=[]
    for tag in models:
        if tag==key or tag=="Boden_Stadt" or tag.begins_with("Film"): continue
        if (plots.has("Groom") or plots.has("Wain") or plots.has("Hayloft") or plots.has("Haydoor")) and tag in ["Ochsengasse","OchsenWest","OchsenKies","Burgstrasse","BurgKies","BurgSpuren","Hafner","HafnerTor","HafnerKies","HafnerBach","HafnerStand"]:continue
        if (plots.has("Reiff") or plots.has("Butcher") or plots.has("Axle") or plots.has("Spigot") or plots.has("Serge")) and tag in ["Ochsengasse","OchsenWest","OchsenKies","Marktplatz"]:continue
        if models[tag].visible:
            hidden.append(models[tag])
            models[tag].visible=false
    return hidden

# Обмерные линии изгородей для проверки подъезда. Сохраняем разрывы между
# концами линий, столбы ставим с внутренней стороны каждой секции.
func enclosures(runs:Dictionary) -> Node3D:
    var group:=Node3D.new()
    stage.add_child(group)
    for kind in runs:
        var wood:=StandardMaterial3D.new()
        wood.albedo_color=Color("645344") if kind=="Court_board" else Color("73604a")
        wood.roughness=1.
        var unit:=BoxMesh.new()
        unit.material=wood
        var members:Array[Transform3D]=[]
        for edge in runs[kind]:
            var a:=Vector3(edge[0],edge[4],edge[1])
            var b:=Vector3(edge[2],edge[4],edge[3])
            var length:=a.distance_to(b)
            var x:=(b-a).normalized()
            var z:=x.cross(Vector3.UP)
            var height:=1.36 if kind=="Court_board" else 1.06
            for end in [a+.047*x,b-.047*x]:
                members.append(Transform3D(Basis(.092*x,Vector3.UP*(height+.22),.092*z),end+Vector3.UP*height*.47))
            var n:=ceili(length/.18) if kind=="Court_board" else 15
            for i in n:
                var mid:=(a+b)*.5
                var size:=Vector3(length-.084,height/n-.008,.045)
                if kind=="Court_board":
                    mid=a.lerp(b,(i+.5)/n)+Vector3.UP*(height*.49+.024*sin(i*10.+a.x))
                    size=Vector3(length/n-.006,height,.047)
                else:
                    mid+=Vector3.UP*height*(i+.48)/n+z*(.018 if i%2 else -.018)
                members.append(Transform3D(Basis(size.x*x,size.y*Vector3.UP,size.z*z),mid))
        var draw:=MultiMeshInstance3D.new()
        var mesh:=MultiMesh.new()
        mesh.transform_format=MultiMesh.TRANSFORM_3D
        mesh.mesh=unit
        mesh.instance_count=members.size()
        for i in members.size():mesh.set_instance_transform(i,members[i])
        draw.multimesh=mesh
        group.add_child(draw)
    return group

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
    sky.ssr_enabled=false
    sky.sky=preload("cloudy.tres").sky
    sky.background_energy_multiplier=1.24
    sky.ambient_light_color=Color(.921,.953,1)
    sky.ambient_light_energy=.62
    sky.ssao_radius=.48
    sky.ssao_detail=.9
    sky.ssao_power=2.4
    sky.ssao_intensity=4.5
    var sun:=light.get_node("Sun") as DirectionalLight3D
    sun.light_energy=1.23
    lib.break_repeats()
    var job:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://series.json"))
    for row in job.rows:
        var inst:=model(row)
        level(inst,0)
        if row.has("gear"):
            inst.rotation.y=deg_to_rad(row.gear.angle)
            inst.scale=Vector3.ONE*row.gear.scale
        if row.has("scatter"):
            # Весь огород из одного набора экземпляров, как при установке в городе.
            for part in inst.get_children():
                if not part is MeshInstance3D or not part.visible:continue
                var mesh:=part.mesh.duplicate() as Mesh
                for index in mesh.get_surface_count():
                    mesh.surface_set_material(index,part.get_active_material(index))
                var field:=MultiMesh.new()
                field.transform_format=MultiMesh.TRANSFORM_3D
                field.mesh=mesh
                field.instance_count=row.scatter.size()
                for i in row.scatter.size():
                    var point:Array=row.scatter[i]
                    var basis:=Basis(Vector3.UP,deg_to_rad(point[3])).scaled(Vector3.ONE*point[4])
                    field.set_instance_transform(i,Transform3D(basis,Vector3(point[0],point[2],point[1])))
                var crops:=MultiMeshInstance3D.new()
                crops.multimesh=field
                inst.add_child(crops)
                part.hide()
        if row.get("kind")=="terrain":
            for body in inst.get_children():
                if body is MeshInstance3D:preload("res://finish.gd").apply(body)
        if row.has("house_age"):lib.house_age(inst,row.house_age,1.)
    plots=job.plots
    district(job.boxes)
    print("Vulkan ",RenderingServer.get_video_adapter_name())
    for key in plots:
        if plots[key].get("passage_id")=="cart_drive" and not await walk_arch(key):
            quit(1)
            return
    if job.get("revision",false):
        await revision(job,sun)
        await inspect_models(sun)
        return
    if plots.has("Escort") or plots.has("Receiver") or plots.has("Suetzel") or plots.has("Steam"):
        var places=load("res://visit_addresses.gd").new()
        await places.inspect(self,job,sun)
        return
    if plots.has("Carpenter"):
        var homes=load("res://visit_homes.gd").new()
        await homes.inspect(self,job,sun)
        return
    if plots.has("Vintner") or plots.has("Tanner"):
        var courts=load("res://visit_courts.gd").new()
        await courts.inspect(self,job,sun)
        return
    if plots.has("Wagoner") and plots.has("Bakehouse"):
        var walk=load("res://visit_hader.gd").new()
        await walk.inspect(self,job,sun)
        return
    if plots.has("Smithy") and plots.has("Wright"):
        var tour=load("res://visit_shop.gd").new()
        await tour.inspect(self,job,sun)
        return
    if (plots.has("Spun") and not await walk_arch("Spun")) or (plots.has("Dray") and not await walk_arch("Dray")):
        quit(1)
        return
    for hour in ["11","18"]:
        sun.look_at(-vec(job.sun[hour]))
        for version in ["old","new"]:
            for key in plots:
                models[key].visible=version=="new"
                models[plots[key].previous].visible=version=="old"
            for key in plots:
                var obj:Node3D=models[key]
                var dist:=8.32 if key!="Manger" else 7.59
                var shift:float=-2.51 if plots[key].offset>0 else 2.51
                var height:float=plots[key].height
                var at:=obj.to_global(Vector3(0,height*.391,0))
                var fov:=99. if key=="Manger" else 83. if key=="Grain" else 70.
                if key=="Manger":shift=0.
                if plots[key].get("new_plot",false):
                    var market:bool=plots[key].street_card in [1,2,25]
                    dist=13.1 if market else 7.24
                    shift=2.2 if market else .87
                    if plots[key].street_card==6:
                        dist=12.83 if key=="Courtway" else 9.81
                        shift=-1.87 if plots[key].offset>0 else 1.98
                    var above:=atan((height-1.65)/dist)
                    var below:=atan(1.86/dist)
                    at=obj.to_global(Vector3(0,1.65+dist*tan((above-below)*.5),0))
                    fov=maxf(rad_to_deg(above+below)+8.,rad_to_deg(2*atan(plots[key].width*.617/dist))+4.)
                var cross_street:bool=plots[key].get("lane",false) or plots.has("Reiff") or plots.has("Butcher") or plots.has("Axle") or plots.has("Spigot") or plots.has("Serge")
                if cross_street:
                    dist=maxf(plots[key].width*.94,height*.93)
                    shift=2.7 if plots[key].offset>0 else -2.63
                    var rise:=atan((height-1.65)/dist)
                    var fall:=atan(1.86/dist)
                    at=obj.to_global(Vector3(0,1.65+dist*tan((rise-fall)*.5),0))
                    fov=maxf(rad_to_deg(rise+fall)+7.,rad_to_deg(2*atan(plots[key].width*.617/dist))+4.)
                if key=="Draper":
                    dist=9.27
                    shift=5.28
                    at=obj.to_global(Vector3(2.07,4.52,-2.61))
                    fov=56.
                var hidden:=isolate(key if version=="new" else plots[key].previous) if cross_street or not job.cameras.is_empty() else []
                await shot(key+hour+version,obj.to_global(Vector3(shift,1.65,dist)),at,fov,Vector2i(1260,1280))
                if key=="Bore" and version=="new":
                    await shot("pipes"+hour,obj.to_global(Vector3(.18,1.52,1.44)),obj.to_global(Vector3(-1.11,.66,.31)),54,Vector2i(1900,1000))
                if key=="Collar" and version=="new":
                    await shot("shop"+hour,obj.to_global(Vector3(.57,1.65,1.56)),obj.to_global(Vector3(1.,1.61,.12)),54,Vector2i(1900,1000))
                if key=="Spun" and version=="new":
                    await shot("street"+hour,obj.to_global(Vector3(-.25,1.65,13.7)),obj.to_global(Vector3(0,5.08,0)),58,Vector2i(1540,1280))
                    await shot("yard"+hour,obj.to_global(Vector3(1.47,1.65,-22.3)),obj.to_global(Vector3(.24,4.76,-9.6)),62,Vector2i(1540,1280))
                    await shot("walkIn"+hour,obj.to_global(Vector3(-.18,1.65,-.67)),obj.to_global(Vector3(.36,1.47,-9.64)),82,Vector2i(1540,1280))
                    await shot("walkOut"+hour,obj.to_global(Vector3(.57,1.65,-7.76)),obj.to_global(Vector3(0,1.38,0)),82,Vector2i(1540,1280))
                    await shot("entry"+hour,obj.to_global(Vector3(-1.33,1.65,4.55)),obj.to_global(Vector3(-.79,1.48,0)),47,Vector2i(1540,1280))
                if version=="new":
                    var x:float=plots[key].offset
                    if key=="Bannock" and hour=="11":
                        await shot("BannockGoods",obj.to_global(Vector3(-.69,1.65,2.1)),obj.to_global(Vector3(-1.14,1.41,0)),57,Vector2i(1260,1280))
                    if key=="Baldric" and hour=="11":
                        await shot("BaldricGoods",obj.to_global(Vector3(1.48,1.65,2.52)),obj.to_global(Vector3(.86,1.68,.04)),57,Vector2i(1260,1280))
                    if plots[key].get("lane",false) and hour=="11":
                        await lane_details(key,obj)
                    if plots[key].has("roof_mend"):
                        var patch_x:float=plots[key].roof_mend[0]
                        var roof_view:=obj.to_global(Vector3(patch_x*.55,1.65,dist))
                        await shot("repair"+key+hour,roof_view,obj.to_global(Vector3(0,plots[key].eave*1.35,-1.23)),27.,Vector2i(1900,1000))
                    if key=="Reiff":
                        await shot("hoop"+hour,obj.to_global(Vector3(-.72,1.65,4.07)),obj.to_global(Vector3(-1.83,1.44,.15)),47.,Vector2i(1900,1000))
                    if key=="Butcher":
                        await shot("stall"+hour,obj.to_global(Vector3(-2.87,1.65,3.54)),obj.to_global(Vector3(-2.19,1.55,0)),39.,Vector2i(1900,1000))
                        await shot("block"+hour,obj.to_global(Vector3(-1.24,1.65,1.57)),obj.to_global(Vector3(-2.28,1.56,0)),48.,Vector2i(1900,1000))
                    if key=="Shoe":
                        await shot("cobbler"+hour,obj.to_global(Vector3(1.48,1.65,1.97)),obj.to_global(Vector3(.61,1.31,0)),48,Vector2i(1540,1150))
                    await shot(key+hour+"step",obj.to_global(Vector3(x+(.61 if key=="Draper" else shift*.64),1.65,2.7)),obj.to_global(Vector3(x,1.95,0)),66,Vector2i(1200,1100))
                for neighbor in hidden:neighbor.visible=true
            if hour=="11":
                for view in job.cameras:
                    # На втором листе даём дополнительный разрез без передней
                    # каменной стены. Направления самого фильма не меняются.
                    var omit:String="Johanniter" if view.number==12 else "Kelter" if view.number==16 else ""
                    if models.has(omit):models[omit].visible=false
                    await shot("film"+str(int(view.number))+version,vec(view.eye),vec(view.target),view.fov,Vector2i(1920,1080))
                    if models.has(omit):models[omit].visible=true
            if version=="new" and hour=="11":
                for key in plots:
                    if not plots[key].get("quoins",false):continue
                    var obj:Node3D=models[key]
                    var r:float=plots[key].width*.5
                    var hidden:=isolate(key)
                    if plots.has("Shoelast") or plots.has("Larder") or plots.has("CornCrib") or job.north:
                        # Обе дистанции отсчитываем от середины одного ската.
                        var eaves:bool=plots[key].front=="eaves"
                        var half:float=plots[key].depth*.5
                        var normal:=Vector3.FORWARD if eaves else Vector3.RIGHT
                        if (obj.global_basis*normal).z>0.:normal=-normal
                        var surface:=Vector3(0,lerpf(plots[key].eave,plots[key].height,.46),-half)
                        surface+=normal*(half if eaves else r)*.5
                        var axis:Vector3=(normal*plots[key].pitch+Vector3.UP).normalized()
                        for metres in [8,25]:
                            await shot(key+"roof"+str(metres),obj.to_global(surface+axis*metres),obj.to_global(surface),42.,Vector2i(1280,800))
                    await shot(key+"corner",obj.to_global(Vector3(r+1.17,1.65,1.2)),obj.to_global(Vector3(r,.25,0)),37,Vector2i(1520,980))
                    if plots[key].has("gallery") or (plots[key].has("yard_opening") and not plots[key].has("yard_work")):
                        var rear:float=plots[key].depth
                        await shot(key+"lane",obj.to_global(Vector3(r*.6,1.65,-rear-maxf(7.5,r*1.93))),obj.to_global(Vector3(0,plots[key].eave*.56,-rear)),58,Vector2i(1600,1000))
                    elif plots[key].get("lane",false) and plots[key].has("square_side"):
                        var wall_side:float=plots[key].square_side[0]
                        var length_side:float=plots[key].depth
                        var side_distance:=maxf(plots[key].eave*1.14,length_side*.86)
                        var centre_height:float=plots[key].eave*.55
                        if plots[key].front=="eaves":
                            centre_height=plots[key].height*.45
                            side_distance=maxf(side_distance,plots[key].height*1.04)
                        if key in ["Granary","LederSechs","Larder","Shears","Stover","Hopper","CornCrib","Winepress"] or job.north:
                            centre_height=plots[key].height*.44
                            side_distance=maxf(side_distance,plots[key].height*1.03)
                        await shot(key+"lane",obj.to_global(Vector3(wall_side*(r+side_distance),1.65,-length_side*.34)),obj.to_global(Vector3(wall_side*r,centre_height,-length_side*.5)),58,Vector2i(1600,1000))
                    elif plots[key].has("return_wall"):
                        var sign_side:float=plots[key].return_wall.side
                        var poly:Array=plots[key].corners
                        var corner:Array=poly[2 if sign_side>0 else 3]
                        var mid:float=-corner[1]*.5
                        var u:float=(corner[0]+sign_side*r)*.5
                        var d:=Vector3(-mid*2,0,corner[0]-sign_side*r).normalized()*sign_side
                        await shot(key+"lane",obj.to_global(Vector3(u,1.65,mid)+d*maxf(6.6,-mid*1.35)),obj.to_global(Vector3(u,3.8,mid)),65,Vector2i(1600,1000))
                    for neighbor in hidden:neighbor.visible=true
            if version=="new" and not job.fences.is_empty():
                var bounds:=enclosures(job.fences)
                await shot("LoftCourt"+hour,Vector3(46.7,1.87,-56.6),Vector3(49.8,2.28,-49.1),71,Vector2i(1680,1050))
                await shot("TitheCourt"+hour,Vector3(67.4,1.88,-64.7),Vector3(60.4,2.41,-58.1),54,Vector2i(1680,1050))
                await shot("FodderCourt"+hour,Vector3(54.7,2.02,-32.6),Vector3(61.9,2.67,-36.8),60,Vector2i(1680,1050))
                await shot("CoppiceCourt"+hour,Vector3(89.2,2.12,-70.4),Vector3(85.2,3.54,-60.2),58,Vector2i(1680,1050))
                bounds.visible=false
                bounds.queue_free()
            if version=="new" and plots.has("Poise") and plots.has("Dray"):
                await shot("seam"+hour,Vector3(-211.2,2.44,-10.9),Vector3(-206.62,5.51,-3.93),72,Vector2i(1900,1000))
                await shot("joint"+hour,Vector3(-208.04,2.41,-6.29),Vector3(-206.55,3.09,-3.77),67,Vector2i(1440,1290))
                await shot("backjoint"+hour,Vector3(-199.85,2.4,8.29),Vector3(-202.82,3.92,3.11),68,Vector2i(1900,1000))
                await shot("backclose"+hour,Vector3(-201.46,2.38,5.97),Vector3(-202.94,3.36,2.97),67,Vector2i(1440,1290))
                await shot("gateview"+hour,Vector3(-223.4,2.50,-1.7),Vector3(-205,4.52,-4.8),52,Vector2i(1900,1000))
                var dray:Node3D=models["Dray"]
                await shot("timber"+hour,dray.to_global(Vector3(-1.06,1.65,3.55)),dray.to_global(Vector3(-.92,1.49,-4.1)),57,Vector2i(1900,1000))
            # Контроль узких стыков D40. Два конца межи в плане и отметки карниза.
            if version=="new" and hour=="11":
                for edge in [
                    ["Poise","Dray",Vector3(-206.405,0,-3.414),Vector3(-202.951,0,3.045),.815,6.835],
                    ["Saline","Twig",Vector3(52.155,0,-80.793),Vector3(51.054,0,-72.393),-0.260,4.760],
                    ["Saline","Quill",Vector3(66.856,0,-79.363),Vector3(66.087,0,-73.298),-0.093,4.767],
                    ["Scullery","Bine",Vector3(71.432,0,71.793),Vector3(72.350,0,78.493),1.400,4.720],
                    ["Platter","Pack",Vector3(62.587,0,-137.308),Vector3(63.076,0,-132.413),-0.723,2.857],
                    ["Herbs","Darn",Vector3(25.551,0,65.994),Vector3(26.333,0,59.246),0.458,6.478],
                    ["Wisp","Cradle",Vector3(123.562,0,65.190),Vector3(128.988,0,65.102),2.078,7.118],
                    ["Sliver","Lodger",Vector3(55.051,0,-144.320),Vector3(55.250,0,-149.798),-0.771,2.329],
                    ["Chisel","Peel",Vector3(105.291,0,-146.160),Vector3(105.949,0,-152.705),-0.267,5.013],
                ]:
                    if not plots.has(edge[0]):continue
                    for rear_view in [false,true]:
                        var at_edge:Vector3=edge[3] if rear_view else edge[2]
                        var away:Vector3=(at_edge-(edge[2] if rear_view else edge[3])).normalized()
                        var eye_edge:Vector3=at_edge+away*maxf(2.12,(edge[5]-edge[4])*.66)+Vector3.UP*(edge[4]+1.65)
                        var focus_edge:Vector3=at_edge+Vector3.UP*lerpf(edge[4],edge[5],.45)
                        var mark:String=edge[0]+edge[1]+("Court" if rear_view else "Street")
                        await shot(mark,eye_edge,focus_edge,83,Vector2i(956,1300))
            if version=="new" and plots.has("Pack") and plots.has("Chisel"):
                await shot("northline"+hour,Vector3(48,.822,-140.1),Vector3(87,3.8,-142.7),54,Vector2i(1900,1000))
                await shot("northback"+hour,Vector3(115,1.428,-140.6),Vector3(65,3.8,-142.9),47,Vector2i(1900,1000))
                await shot("packjoint"+hour,Vector3(63,.886,-143.6),Vector3(62.6,2.38,-137.4),70,Vector2i(1900,1000))
                await shot("workshop"+hour,Vector3(105,1.327,-140.4),Vector3(102.67,2.37,-146.35),69,Vector2i(1900,1000))
            if version=="new" and plots.has("Herbs") and plots.has("Wisp"):
                await shot("marketjoint"+hour,Vector3(24,2.1,72),Vector3(25.44,3.76,66),72,Vector2i(1900,1000))
                await shot("stalljoint"+hour,Vector3(119.3,3.552,64.82),Vector3(123.4,4.72,65.13),85,Vector2i(1900,1000))
                await shot("vinewall"+hour,Vector3(54,.849,-139),Vector3(55.42,2.34,-144.35),65,Vector2i(1900,1000))
                await shot("darnrise"+hour,Vector3(25.9,2.07,68.55),Vector3(25.48,6.42,66.06),29,Vector2i(1200,1000))
                await shot("darntop"+hour,Vector3(25.54,8.06,66.96),Vector3(25.34,6.12,66.24),38,Vector2i(1200,1000))
                await shot("lodgerrise"+hour,Vector3(54.8,.87,-141.89),Vector3(55.17,2.28,-144.42),34,Vector2i(1200,1000))
                await shot("lodgertop"+hour,Vector3(54.65,4.41,-143.62),Vector3(55.17,2.2,-144.44),34,Vector2i(1200,1000))
            if version=="new" and plots.has("Saline") and plots.has("Scullery"):
                await shot("saltrow"+hour,Vector3(45,1.1619,-88),Vector3(57.8,3.8,-80.2),60,Vector2i(1900,1100))
                await shot("vinerow"+hour,Vector3(78,2.881,65),Vector3(70.4,3.93,71.5),61,Vector2i(1900,1100))
                await shot("twigjoin"+hour,Vector3(53,1.2438,-85),Vector3(52.14,2.33,-80.8),79,Vector2i(1080,1520))
                await shot("inkjoin"+hour,Vector3(66.5,1.3656,-84.4),Vector3(66.86,2.79,-79.37),76,Vector2i(1080,1520))
                await shot("vinejoin"+hour,Vector3(71.5,2.7687,67.9),Vector3(71.41,3.68,71.66),84,Vector2i(1080,1520))
            if version=="new" and plots.has("Hayrack"):
                var barn:Node3D=models["Hayrack"]
                await shot("loading"+hour,barn.to_global(Vector3(-.06,1.65,4.2)),barn.to_global(Vector3(.60,2.09,0)),51,Vector2i(1900,1000))
                await shot("weave"+hour,barn.to_global(Vector3(-.32,1.65,1.45)),barn.to_global(Vector3(-1.18,1.07,0)),51,Vector2i(1900,1000))
            if version=="new" and plots.has("BurgAcht") and plots.has("BurgSechs"):
                for key in ["BurgAcht","BurgSechs"]:
                    var obj:Node3D=models[key]
                    var view:Vector3=obj.to_global(Vector3(0,1.65,10.48))
                    await shot(key+"meter"+hour,view,obj.to_global(Vector3(0,4.989,0)),66,Vector2i(1540,2080))
                    var pts:=[]
                    for x in [-plots[key].width*.5,plots[key].width*.5]:
                        for z in [0.,plots[key].eave]:
                            var q:=eye.unproject_position(obj.to_global(Vector3(x,z,0)))
                            pts.append([q.x,q.y])
                    var file:=FileAccess.open(output.path_join(key+"-axis.json"),FileAccess.WRITE)
                    file.store_string(JSON.stringify(pts))
                    file.close()
                    var counter:float=-1.05 if key=="BurgAcht" else -.32
                    await shot(key+"wares"+hour,obj.to_global(Vector3(counter,1.65,4.62)),obj.to_global(Vector3(counter,1.55,0)),48,Vector2i(1620,1120))
                await shot("pair"+hour,Vector3(57.16,2.035,-9.41),Vector3(67.04,5.1,-1.86),61,Vector2i(1900,1100))
                await shot("return"+hour,Vector3(59.18,2.07,-2.46),Vector3(63.03,4.548,2.1),74,Vector2i(1260,1580))
            if version=="new" and plots.has("Bowl"):
                var bowls:Node3D=models["Bowl"]
                await shot("pots"+hour,bowls.to_global(Vector3(3.21,1.65,3.15)),bowls.to_global(Vector3(2.85,1.17,0)),48,Vector2i(1900,1000))
                await shot("edge"+hour,bowls.to_global(Vector3(3.53,1.65,1.41)),bowls.to_global(Vector3(3.97,.008,.38)),39,Vector2i(1900,1000))
            if version=="new" and plots.has("Brine"):
                var brine:Node3D=models["Brine"]
                await shot("pots"+hour,brine.to_global(Vector3(-2.87,1.65,2.77)),brine.to_global(Vector3(-1.64,1.05,0)),54,Vector2i(1900,1000))
                await shot("edge"+hour,brine.to_global(Vector3(-3.41,1.65,1.59)),brine.to_global(Vector3(-2.73,.12,.33)),44,Vector2i(1900,1000))
            if version=="new" and plots.has("Axle"):
                await shot("east"+hour,Vector3(-75,2.169,60.9),Vector3(-58,4.62,65.1),54,Vector2i(1900,1000))
                await shot("west"+hour,Vector3(-51.95,2.102,64.9),Vector3(-63.42,4.28,62.41),60,Vector2i(1900,1000))
            if version=="new" and plots.has("Spigot"):
                await shot("church"+hour,Vector3(-36.4,1.484,-30.8),Vector3(-47,4.27,-25.23),67,Vector2i(1900,1000))
                await shot("wine"+hour,Vector3(-31,1.434,-36),Vector3(-37.1,3.8,-42.25),66,Vector2i(1900,1000))
            if version=="new" and plots.has("Serge"):
                var serge:Node3D=models["Serge"]
                var buckle:Node3D=models["Buckle"]
                await shot("grave"+hour,serge.to_global(Vector3(5,1.65,7.23)),buckle.to_global(Vector3(1,5,0)),66,Vector2i(1900,1000))
                await shot("tailor"+hour,buckle.to_global(Vector3(-7.6,1.65,6.32)),serge.to_global(Vector3(.5,4.52,0)),62,Vector2i(1900,1000))
            if version=="new" and plots.has("Tow"):
                await shot("road"+hour,Vector3(-9,2.028,78),Vector3(-12,3.93,107),60,Vector2i(1900,1000))
                await shot("back"+hour,Vector3(-4,2.381,118),Vector3(-10,4.14,94),61,Vector2i(1900,1000))
            if version=="new" and plots.has("Jug"):
                await shot("road"+hour,Vector3(-23,2.570,142),Vector3(-33,5.1,154),63,Vector2i(1900,1000))
                await shot("back"+hour,Vector3(-31,3.209,177),Vector3(-36.5,5.86,163),72,Vector2i(1900,1000))
            if version=="new" and plots.has("Draper"):
                var draper:Node3D=models["Draper"]
                await shot("corner"+hour,draper.to_global(Vector3(18.9,1.65,5.51)),draper.to_global(Vector3(6.11,4.67,-4.99)),47,Vector2i(1900,1000))
                await shot("bolts"+hour,draper.to_global(Vector3(7.87,1.65,1.4)),draper.to_global(Vector3(4.29,1.77,-2.225)),48,Vector2i(1900,1000))
            if version=="new" and plots.has("Posthof"):
                var post:Node3D=models["Posthof"]
                await shot("yard"+hour,post.to_global(Vector3(1.43,1.65,7.26)),post.to_global(Vector3(-.12,2.77,0)),47,Vector2i(1900,1000))
                await shot("horn"+hour,post.to_global(Vector3(.73,1.65,2.181)),post.to_global(Vector3(2.06,1.95,0)),42,Vector2i(1640,900))
            if version=="new" and plots.has("Wick"):
                await shot("bridge"+hour,Vector3(139,2.871285,-10.65),Vector3(107,8.94,-10.06),63,Vector2i(1900,1000))
                await shot("street"+hour,Vector3(77,2.21019,-9.7),Vector3(110,9.12,-9.86),63,Vector2i(1900,1000))
    await inspect_models(sun)

# Обе версии у одного порога. Соседи скрыты, чтобы не заслоняли боковой проём.
func revision(job:Dictionary,sun:DirectionalLight3D) -> void:
    var soil:=MeshInstance3D.new()
    var plane:=PlaneMesh.new()
    plane.size=Vector2(64,64)
    soil.mesh=plane
    var surface:=StandardMaterial3D.new()
    surface.albedo_color=Color("908372")
    surface.roughness=1.
    soil.material_override=surface
    stage.add_child(soil)
    for obj in models.values():obj.visible=false
    for key in plots:
        var focus:Node3D=models[key]
        soil.position=focus.position-Vector3.UP*.004
        if key=="Sliver":
            # Уличная щека и спуск во двор. Пересечение видно только на среднем уровне.
            models.Lodger.visible=true
            sun.look_at(-vec(job.sun["11"]))
            for tag in ["Earlier"+key,key]:
                var wall:Node3D=models[tag]
                level(wall,1)
                wall.visible=true
                await shot(tag+"Cheek",Vector3(54.61,3.54,-143.2),Vector3(55.213,2.687,-144.525),36,Vector2i(1050,720))
                await shot(tag+"Drip",Vector3(55.18,3.17,-150.98),Vector3(55.38,2.27,-149.58),33,Vector2i(1050,720))
                wall.visible=false
                level(wall,0)
            models.Lodger.visible=false
            continue
        if plots[key].has("entry"):
            var u:float=plots[key].offset
            sun.look_at(-vec(job.sun["11"]))
            for tag in ["Earlier"+key,key]:
                models[tag].visible=true
                await shot(tag+"Jamb",focus.to_global(Vector3(u+.55,1.65,2.52)),focus.to_global(Vector3(u,1.11,0)),52,Vector2i(1050,1110))
                models[tag].visible=false
        if plots[key].has("stack_head"):
            focus.visible=true
            await chimney_view(key,focus,job,sun)
            focus.visible=false
            continue
        if plots[key].get("passage_id")=="cart_drive":
            var cut:Array=plots[key].common_arch.cuts
            var front:=Vector3((cut[0][0][0]+cut[0][1][0])*.5,1.51,0)
            var back:=Vector3((cut[1][0][0]+cut[1][1][0])*.5,1.51,-plots[key].depth)
            var line:=(back-front).normalized()
            var distance:float=8.9 if key=="Carter" else 10.1
            sun.look_at(-vec(job.sun["11"]))
            for tag in ["Earlier"+key,key]:
                models[tag].visible=true
                await shot(tag+"Entry",focus.to_global(Vector3(1.6,1.65,distance)),focus.to_global(Vector3(0,3.54,0)),67,Vector2i(1280,920))
                models[tag].visible=false
            focus.visible=true
            await shot(key+"Through",focus.to_global(front-line*2.08),focus.to_global(back),72,Vector2i(1280,920))
            await shot(key+"Back",focus.to_global(back+line*3.35),focus.to_global(front+Vector3.UP*.47),67,Vector2i(1280,920))
            focus.visible=false
            continue
        var setup:Array=plots[key].compare
        var hour:="18" if focus.to_global(vec(setup[0])).x<focus.position.x else "11"
        sun.look_at(-vec(job.sun[hour]))
        for tag in ["Earlier"+key,key]:
            models[tag].visible=true
            await shot(tag+"Square",focus.to_global(vec(setup[0])),focus.to_global(vec(setup[1])),setup[2],Vector2i(1280,920))
            if key in ["Skillet","Rein"]:
                var kitchen:bool=key=="Skillet"
                soil.position.y=.226 if kitchen else .338
                var centre:=Vector3(28.74,3.2,33.45) if kitchen else Vector3(26.15,3.65,53.42)
                var gallery:=Vector3(30.809,5.541,41.359) if kitchen else Vector3(29.457,5.541,49.559)
                var yard:=Vector3(38.1,2.06,36.4) if kitchen else Vector3(34.85,2.03,48.7)
                await shot(tag+"Yard",yard,centre,57,Vector2i(1280,920))
                await shot(tag+"Gallery",gallery,centre,82,Vector2i(1280,920))
            if key=="Spigot":
                await shot(tag+"Shavings",focus.to_global(Vector3(2.15,1.65,2.1)),focus.to_global(Vector3(2.78,.14,.23)),31,Vector2i(1280,920))
            models[tag].visible=false
    soil.queue_free()

# Листы 32a и 33a. Узлы фасада с уровня глаз, колпаки с соседнего чердака.
func lane_details(key:String,obj:Node3D) -> void:
    var details:Dictionary={
        "Sack":[["glazing",[-.41,1.65,5.87],[-1.59,4.96,-.02],21.5]],
        "Bast":[["shore",[-3.81,1.65,3.18],[-5.98,1.52,0],49.],
                ["patch",[2.63,1.65,3.27],[1.66,1.46,0],51.]],
        "Clog":[["bench",[-1.39,1.65,2.1],[-2.05,1.62,0],44.],
                ["shoes",[-2.47,1.65,1.03],[-2.66,1.13,.22],31.]],
        "Cress":[["plinth",[-7.04,1.65,-9.43],[-5.51,.25,-11.08],46.]]
    }
    for detail in details.get(key,[]):
        await shot(detail[0],obj.to_global(vec(detail[1])),obj.to_global(vec(detail[2])),detail[3],Vector2i(1584,990))
    if plots[key].has("flue"):
        var x:float=plots[key].flue[0]
        var depth:float=plots[key].depth*.42
        var crown:float=plots[key].eave+(depth+plots[key].jetty)*plots[key].pitch+plots[key].flue[1]
        await shot(key+"Flue",obj.to_global(Vector3(x+2.67,crown+.65,4.2-depth)),obj.to_global(Vector3(x,crown-.36,-depth)),28.,Vector2i(1584,990))

# Дальний объектив с улицы. Щипец виден со стороны того ската, на котором стоит труба.
func chimney_view(key:String,focus:Node3D,job:Dictionary,sun:DirectionalLight3D) -> void:
    var head:=vec(plots[key].stack_head)
    var side:=signf(head.x)
    var oblique:=.42 if plots[key].front=="eaves" else .85
    var distance:=maxf(14.,head.y*1.17)
    var street:=Vector3(side*distance*oblique,1.65,distance)
    var target:=head-Vector3.UP*.43
    var angle:=rad_to_deg(2.*atan(1.43/street.distance_to(target)))
    var hour:="18" if focus.to_global(street).x<focus.position.x else "11"
    sun.look_at(-vec(job.sun[hour]))
    await shot(key+"Stack",focus.to_global(street),focus.to_global(target),angle,Vector2i(1050,900))
    if key in ["Grain","Reiff","Carter"]:
        var eye_line:=Vector3(2.26*side,1.87,3.54)
        await shot(key+"Mouth",focus.to_global(head+eye_line),focus.to_global(head-Vector3.UP*.13),19.,Vector2i(1344,960))

# Проверяем ту же капсулу и треугольную коллизию, что и при прогулке.
# На стенде поверхность грунта опущена на 4 мм для показа дороги.
func walk_arch(key:String) -> bool:
    var house:Node3D=models[key]
    var shapes:=[house.get_node("COL_"+key),models["Boden_Stadt"]]
    if key=="Dray":shapes.append(models["FilmMuehlwehr"].get_node("COL_Muehlwehr"))
    if plots[key].get("passage_id")=="cart_drive":
        for road in ["Ochsengasse","OchsenWest"]:
            shapes.append(models[road].get_node("COL_"+road))
    var body:=StaticBody3D.new()
    stage.add_child(body)
    for mesh:MeshInstance3D in shapes:
        var col:=CollisionShape3D.new()
        col.shape=mesh.mesh.create_trimesh_shape()
        body.add_child(col)
        col.global_transform=mesh.global_transform
        if mesh==models["Boden_Stadt"]:
            col.position.y+=.004
    var player:=CharacterBody3D.new()
    var capsule:=CapsuleShape3D.new()
    capsule.height=1.78
    capsule.radius=.31
    player.floor_snap_length=.24
    player.floor_constant_speed=true
    player.floor_max_angle=.802851
    var hull:=CollisionShape3D.new()
    hull.shape=capsule
    hull.position.y=.89
    player.add_child(hull)
    stage.add_child(player)
    var path:Array=plots[key].common_arch.path
    var points:=[Vector3(path[0][0],house.position.y,path[0][1]),Vector3(path[1][0],house.position.y,path[1][1])]
    for k in 2:
        var a:Vector3=points[k]
        var b:Vector3=points[1-k]
        var axis:Vector3=(b-a).normalized()
        for offset:float in [0.,-.32,.32]:
            var start:=a+Vector3.UP.cross(axis)*offset
            player.position=start+Vector3.UP*.08
            for settle in 8:
                await physics_frame
                player.velocity=Vector3.DOWN
                player.move_and_slide()
            var progress:=0.
            for i in range(ceil(a.distance_to(b)/.09)+30):
                await physics_frame
                player.velocity=axis*5.4+Vector3.DOWN*.6
                player.move_and_slide()
                progress=(player.position-start).dot(axis)
                if absf(player.position.y-start.y)>.115 or player.is_on_wall():
                    push_error("Столкновение в проходе "+str(player.position))
                    return false
                if progress>=a.distance_to(b):
                    break
            if progress<a.distance_to(b) or not player.is_on_floor():
                push_error("Не дошёл до конца прохода "+str(progress))
                return false
            print("PASS capsule ",key," ",k," ",offset," ",progress)
    player.queue_free()
    body.queue_free()
    return true
