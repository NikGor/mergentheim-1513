extends SceneTree
func _initialize() -> void:
	var scene=load("res://world/market_lane.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	run.call_deferred(scene)
func run(scene) -> void:
	for i in 40: await process_frame
	var w=scene.walker
	var ui=scene.get_node("UI")
	ui.open(ui.Screen.WALK)
	ui.hud.quiet=true
	ui.hide()
	w.automated=true
	w.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
	var space=w.get_world_3d().direct_space_state
	var out=OS.get_environment("SHOT_DIR")
	var library=load("res://assets/city/materials/library.gd").new()
	# Для ранее собранного города подгружаем тот же код листа и ячейку 16.
	var mat=library.materials["MAT_Foliage"]
	var source=FileAccess.get_file_as_string(OS.get_environment("LIBRARY"))
	mat.shader.code=source.split('const LEAF := """')[1].split('"""')[0]
	var branch=Image.load_from_file(OS.get_environment("ELDER"))
	branch.convert(Image.FORMAT_RGBA8)
	branch.resize(256,256,Image.INTERPOLATE_LANCZOS)
	branch.fix_alpha_edges()
	branch.generate_mipmaps()
	mat.set_shader_parameter("elder",ImageTexture.create_from_image(branch))
	if not library.materials.has("MAT_SplitWood"):
		var folder=OS.get_environment("LIBRARY").get_base_dir()
		var palette=JSON.parse_string(FileAccess.get_file_as_string(folder+"/palette.json"))
		var spec=palette.maps.splitwood
		var tint=palette.materials.MAT_SplitWood[1]
		var split=library.materials["MAT_Oak_Fresh"].duplicate()
		split.resource_name="MAT_SplitWood"
		split.set_shader_parameter("period",Vector2(spec[2],spec[3]))
		split.set_shader_parameter("tint",Vector3(tint[0],tint[1],tint[2]))
		split.set_shader_parameter("vary",0.)
		for slot in ["color","normal"]:
			var tex=Image.load_from_file(folder+"/maps/splitwood_"+slot+".png")
			tex.generate_mipmaps()
			split.set_shader_parameter("pigment" if slot=="color" else "relief",ImageTexture.create_from_image(tex))
		library.materials["MAT_SplitWood"]=split
	var sites=JSON.parse_string(FileAccess.get_file_as_string(out+"/sites.json"))
	var props={}
	var districts=OS.get_environment("BENCH")
	if districts in ["","1"]:districts="ochsen,markt,burg"
	if districts!="0":
		var street=JSON.parse_string(FileAccess.get_file_as_string(out+"/street.json"))
		for row in street:
			var p=row.at
			var base=Vector3(p[0],p[2],p[1])
			var tr=Transform3D(Basis(Vector3.UP,deg_to_rad(row.angle)),base)
			props[row.id]=load_model(scene,library,out,row.id,tr)
		await physics_frame
		var probe=CapsuleShape3D.new()
		probe.radius=.31
		probe.height=1.78
		var test=PhysicsShapeQueryParameters3D.new()
		test.shape=probe
		test.exclude=[w.get_rid()]
		test.collision_mask=1
		for row in street:
			var item=props[row.id]
			var forward=-item.basis.z
			test.motion=forward*1.6
			for dx in [-.32,0,.32]:
				test.transform=Transform3D(Basis.IDENTITY,item.position+Vector3.UP*.94-forward*1.1+item.basis.x*dx*row.width)
				var result=space.cast_motion(test)
				print(row.id," capsule ",result)
				if result[1]>=1:push_error("Open gap "+row.id)
		for district in districts.split(","):
			await bench(w,props,out,district)
		quit()
		return
	for key in sites:
		if OS.get_environment("ONLY")!="" and not key in OS.get_environment("ONLY").split(","):continue
		var s=sites[key]
		var f=Vector3(s[2],0,s[3]).normalized()
		var base=Vector3(s[0],s[4],s[1])+f*s[5]
		var p=Vector3(s[7],0,s[8])
		var hit=space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*3,p-Vector3.UP*9,1,[w.get_rid()]))
		w.eyes.rotation=Vector3.ZERO
		w.eyes.fov=62
		w.place(hit.position,atan2(p.x-s[9],p.z-s[10]),.02)
		for other in props:
			props[other].hide()
			for body in props[other].find_children("*","StaticBody3D",true,false): body.collision_layer=0
		await shot(out+"/"+key+"-before")
		props[key]=load_model(scene,library,out,key,Transform3D(Basis(f.cross(Vector3.UP),Vector3.UP,-f),base))
		await shot(out+"/"+key+"-after")
		var height={"2c":1.1,"3a":1.33,"2g":1.27,"2f":1.42,"3b":1.35,"3h":1.54,"3c":1.14,"3e":1.39,"2a":1.12,"2b":1.17,"3g":1.45,"3f":1.29,"2h":1.62}[key]
		w.eyes.look_at(base+Vector3.UP*height)
		w.eyes.fov=rad_to_deg(2*atan((height+.22)/p.distance_to(Vector3(base.x,0,base.z))))
		for frame in 12: await process_frame
		await RenderingServer.frame_post_draw
		var crop=root.get_texture().get_image().get_region(Rect2i(360,0,1200,1080))
		crop.save_jpg(out+"/"+key+"-close.jpg",.95)
		w.eyes.rotation=Vector3(.02,0,0)
		w.eyes.fov=62
		var capsule=CapsuleShape3D.new()
		capsule.radius=.31
		capsule.height=1.78
		var query=PhysicsShapeQueryParameters3D.new()
		query.shape=capsule
		query.exclude=[w.get_rid()]
		query.collision_mask=1
		query.motion=f*1.6
		if key=="3e":
			query.motion=f*3.1
			query.transform=Transform3D(Basis.IDENTITY,base+Vector3.UP*.96-f*.65-f.cross(Vector3.UP)*.152)
			var open=space.cast_motion(query)
			print("3e open ",open)
			assert(open[0]==1.)
			continue
		for offset in [-.32,0,.32]:
			query.transform=Transform3D(Basis.IDENTITY,base+Vector3.UP*.94-f*1.1+f.cross(Vector3.UP)*offset*s[6])
			var sweep=space.cast_motion(query)
			print(key," capsule ",sweep)
			assert(sweep[0]>0 and sweep[1]<1)
		if key=="2g":
			for j in 91:
				w.position=hit.position+f.cross(Vector3.UP)*(j-45)*.045+f*1.4
				w.eyes.look_at(base+Vector3.UP*1.56)
				await RenderingServer.frame_post_draw
				if j%3==0: root.get_texture().get_image().save_jpg(out+"/walk%03d.jpg"%j,.86)
	quit()

func load_model(scene,library,out,key,tr):
	var gltf=GLTFDocument.new()
	var state=GLTFState.new()
	assert(gltf.append_from_file(out+"/"+key+".glb",state)==OK)
	var model=gltf.generate_scene(state)
	scene.add_child(model)
	model.transform=tr
	for mesh in model.find_children("*","MeshInstance3D",true,false):
		if mesh.name.begins_with("COL"):
			mesh.hide()
			mesh.create_trimesh_collision()
			continue
		assert(library.dress(mesh,.65,tr.origin.y,.25,"natural")>0)
		var lod=mesh.name.right(1).to_int()
		mesh.visibility_range_begin=[0,16,35][lod]
		mesh.visibility_range_end=[16,35,75][lod]
	return model

func shot(path):
	for j in 28: await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg(path+".jpg",.94)
	print(path)

func bench(w,props,out,district):
	root.size=Vector2i(1920,1080)
	Engine.max_fps=0
	var viewport=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport,true)
	w.eyes.fov=70
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var routes={
		"markt":[[-12,8],[-12,14],[-12,20],[-12,26],[-12,32],[-12,38],[-12,44],[-11,50],[-10,56],[-10,62]],
		"burg":[[26,-4],[32,-4.5],[38,-5],[44,-5.5],[50,-6],[56,-6.5],[62,-7],[68,-7.5],[74,-8],[80,-8.7],[86,-9.6],[92,-10],[98,-10],[104,-10],[110,-10],[116,-10],[122,-10],[128,-10]],
		"ochsen":JSON.parse_string(FileAccess.get_file_as_string(out+"/route.json"))}
	var markers=routes[district]
	var shots={
		"markt":[["W00",10,24],["W00",12,29],["W01",-10,26],["W01",-12,31],["W02",-13,39],["W02",-12,45]],
		"burg":[["W16",27,-1],["W18",76,-10],["W19",80,-7.6],["W22",93,-11],["W24",101,-12],["W26",126,-9]],
		"ochsen":[["W49",-66.90,62.323],["W53",-40,66.1],["W10",-25,147.2]]}
	for key in props:props[key].show()
	var path=PackedVector3Array()
	var space=w.get_world_3d().direct_space_state
	for marker in markers:
		var p=Vector3(marker[0],0,marker[1])
		var hit=space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*3,p-Vector3.UP*9,1,[w.get_rid()]))
		path.append(hit.position)
	for i in shots[district].size():
		var spec=shots[district][i]
		var goal=Vector3(-18.5617,0.1729,29.8419) if spec[0]=="W01" else props[spec[0]].position
		var point=Vector3(spec[1],0,spec[2])
		var ray=PhysicsRayQueryParameters3D.create(point+Vector3.UP*3,point-Vector3.UP*9,1,[w.get_rid()])
		point=space.intersect_ray(ray).position
		w.place(point,atan2(point.x-goal.x,point.z-goal.z),-.08)
		w.eyes.look_at(goal+Vector3.UP*1.27)
		w.eyes.fov=55
		await shot(out+"/"+district+"-%02d-"%i+spec[0])
		if district=="ochsen":
			w.eyes.fov=31
			await shot(out+"/detail-"+spec[0])
	if district=="ochsen":return
	w.eyes.fov=70
	w.eyes.rotation=Vector3.ZERO
	for j in 240:
		var t=(j if j<120 else 239-j)*(path.size()-1)/120.
		var k=int(t)
		w.position=path[k].lerp(path[k+1],t-k)
		w.rotation.y=atan2(path[k].x-path[k+1].x,path[k].z-path[k+1].z)+(0 if j<120 else PI)
		await RenderingServer.frame_post_draw
		if j%4==0:
			var frame=root.get_texture().get_image()
			frame.resize(960,540)
			frame.save_jpg(out+"/"+district+"-route%03d.jpg"%j,.85)
	for enabled in [false,true,true,false,false,true]:
		for key in props:
			props[key].visible=enabled or (key.begins_with("W") and int(key.substr(1)) in range(30,54))
		for j in 90: await process_frame
		var times=[]
		for j in 600:
			var t=(j if j<300 else 599-j)*(path.size()-1)/300.
			var k=int(t)
			w.position=path[k].lerp(path[k+1],t-k)
			w.rotation.y=atan2(path[k].x-path[k+1].x,path[k].z-path[k+1].z)+(0 if j<300 else PI)
			await RenderingServer.frame_post_draw
			times.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))
		times.sort()
		print("GPU ",district," ",enabled," p95 ",times[569]," median ",times[299]," size ",root.size)
