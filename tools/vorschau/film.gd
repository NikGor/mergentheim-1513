extends SceneTree
# seconds, foot start x z, foot end, looking-at x z, pitch in and out, FOV
const CUTS=[
 [6,59.,-259.3,53.42,-250.97,45.,-231.,.27,.36,58.],
 [5,17.92,-86.85,24.35,-86.85,30.,-85.,.26,.34,56.],
 [6,-12.,-17.,-15.,-26.,-6.,-60.,.24,.34,56.],
 [6,-1.9,-12.,-.5,-3.6,17.65,42.70,.256,.122,50.],
 [6,-137.6,-33.5,-128.8,-34.,-123.8,-49.,.26,.21,53.],
 [6,-117.5,-58.,-119.3,-64.,-126.62,-63.9,.13,.06,58.],
 [6,54.1,-9.41,61.4,-10.4,68.9,-1.86,.22,.33,52.],
 [6,68.,-6.,77.,-6.7,126.,-9.,.16,.19,57.],
 [5,84.,-7.5,91.5,-7.8,161.,-16.,.13,.14,46.],
 [6,143.,-23.,152.,-24.,181.,-29.,.24,.32,57.],
 [7,151.8,-69.98,160.8,-75.1,171.,-81.,.27,.42,66.],
 [5,203.12,-141.1,208.65,-146.1,221.3,-159.5,.025,.085,53.],
 [6,196.6,-33.,204.5,-33.,223.,-40.8,.21,.27,58.],
 [5,-.4,79.,-1.6,86.4,8.4,107.,.192,.21,47.],
 [5,-5.6,138.6,-7.4,145.9,-17.,156.,.19,.25,56.],
 [6,-157.5,49.5,-148.5,50.,-121.,53.,.12,.16,54.],
 [6,-136.,54.,-127.,55.5,-102.,52.,.16,.22,64.],
 [7,-119.,52.,-108.,53.7,-40.,69.,.17,.12,53.]
]
# Время, стопы, поворот и наклон. Высоты взяты с коллизии прохода и лестницы.
# Углы раскрыты через полный оборот, чтобы на площадке взгляд шёл к двору.
const GALLERY = [
	[0., Vector3(8.088, .171, 39.444), -1.75, .21],
	[4., Vector3(14.977, .2113, 40.6915), -1.74, .07],
	[10., Vector3(25.23, .3103, 42.62), -1.73, .04],
	[14.5, Vector3(33.125, .338, 43.907), -1.55, .08],
	[17., Vector3(37.25, .338, 44.58), -2.95, .15],
	[19.9, Vector3(37.5, .338, 49.19), -4.49, .24],
	[21., Vector3(35.849, .338, 49.088), -4.55, .37],
	[21.43, Vector3(35.138, .338, 48.972), -4.55, .37],
	[25.4, Vector3(29.957, 3.8913, 48.127), -5.38, .08],
	[26.3, Vector3(29.114, 3.8913, 47.99), -6.31, -.12],
	[28.8, Vector3(29.72, 3.8913, 44.31), -7.24, -.35],
	[30., Vector3(29.77, 3.8913, 44.00), -7.42, -.39],
]

var scene: Node
var w: CharacterBody3D
var space: PhysicsDirectSpaceState3D

func _initialize() -> void:
	scene=load("res://world/market_lane.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	run.call_deferred()

func run() -> void:
	for i in 30: await process_frame
	w=scene.walker
	var ui=scene.get_node("UI")
	ui.open(ui.Screen.WALK)
	ui.hud.quiet=true
	ui.hide()
	ui.settings.values.vsync=false
	ui.settings.values.fps_cap=0
	ui.settings.apply(scene,root)
	w.automated=true
	w.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
	space=w.get_world_3d().direct_space_state
	var titles=CanvasLayer.new()
	root.add_child(titles)
	var caption=Label.new()
	titles.add_child(caption)
	caption.position=Vector2(88,893)
	caption.add_theme_font_override("font",preload("res://ui/style.gd").font(530,true))
	caption.add_theme_font_size_override("font_size",52)
	caption.add_theme_color_override("font_color",Color("fff1d2"))
	caption.add_theme_color_override("font_shadow_color",Color(0,0,0,.94))
	caption.add_theme_constant_override("shadow_offset_y",2)
	caption.add_theme_constant_override("shadow_outline_size",7)
	var gallery: bool = scene.city.roots.has("yard_house_196_436_1")
	var args := PackedStringArray([
		"-loglevel","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgba",
		"-s","1920x1080","-framerate","30","-i","pipe:0","-frames:v","4050" if gallery else "3150",
		"-an","-threads","3","-c:v","libx264","-preset","veryfast","-crf","17",
		"-maxrate","6700k" if gallery else "8600k","-bufsize","10M","-pix_fmt","yuv420p","-movflags","+faststart",
		OS.get_environment("FILM_DIR")+"/tour.mp4"
	])
	var proc := OS.execute_with_pipe("ffmpeg",args,true)
	if proc.is_empty():
		push_error("Не удалось запустить FFmpeg")
		quit(1)
		return
	var pipe: FileAccess = proc.stdio
	for j in CUTS.size():
		if j==15:
			scene.sun.rotation_degrees=Vector3(-9.56370,-107.9783,0.)
			scene.sun.light_color=Color(1.,.844,.63)
			scene.sun.light_energy=1.09
			var env=scene.get_node("Day").environment
			env.ambient_light_energy=.51
			env.background_energy_multiplier=1.02
		caption.text="Мергентхайм  ·  19 июля 1513 года" if j==0 else "Вечер  ·  Ochsengasse"
		var a=CUTS[j]
		var n=a[0]*30
		var feet: Array[Vector3]=[]
		var track=Vector3(a[3]-a[1],0,a[4]-a[2]).normalized()
		var right=track.cross(Vector3.UP)
		for i in n:
			var p=Vector3(a[1],0,a[2]).lerp(Vector3(a[3],0,a[4]),float(i)/(n-1))
			var hit=space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*4,p-Vector3.UP*9,1,[w.get_rid()]))
			if hit.is_empty():
				push_error("Под камерой нет земли в плане %d" % (j+1))
				quit(1)
				return
			feet.append(hit.position)
			if i>0 and feet[i].distance_to(feet[i-1])>.13:print("STEP ",j," ",feet[i-1]," ",feet[i])
		w.eyes.fov=a[9]
		for i in n:
			caption.modulate.a=(smoothstep(0.,15.,i)*(1.-smoothstep(88.,115.,i)) if j in [0,15] else 0.)
			var t=float(i)/(n-1)
			var p=feet[i]
			var y=0.
			for k in range(-9,10):y+=feet[clampi(i+k,0,n-1)].y
			var phase=i*TAU/30.*.93
			p.y=y/19.+.009*sin(2.*phase)
			p+=right*.014*sin(phase)
			var yaw=atan2(feet[i].x-a[5],feet[i].z-a[6])
			if j==3:
				var pan=smoothstep(.03,.94,t)
				var start=atan2(feet[i].x-24.5,feet[i].z+10.5)
				yaw=lerp_angle(start,yaw,pan)
				w.eyes.fov=lerpf(50.,18.5,smoothstep(.51,.98,t))
			w.place(p,yaw,lerpf(a[7],a[8],smoothstep(0.,1.,t)))
			if i==0:
				for k in 9:await process_frame
			await RenderingServer.frame_post_draw
			var im=root.get_texture().get_image()
			im.convert(Image.FORMAT_RGBA8)
			if not pipe.store_buffer(im.get_data()):
				push_error("Прервалась запись кадра")
				quit(1)
				return
		print("План ",j+1," записан, кадров ",n)
		if j == 3 and gallery:
			await through_court(pipe)
	pipe.close()
	while OS.is_process_running(proc.pid):
		await process_frame
	quit(OS.get_process_exit_code(proc.pid))

func through_court(pipe: FileAccess) -> void:
	w.eyes.fov = 69.
	var segment := 0
	for frame in 900:
		var seconds := frame / 30.
		while seconds > GALLERY[segment+1][0]:
			segment += 1
		var a: Array = GALLERY[segment]
		var b: Array = GALLERY[segment+1]
		var t := inverse_lerp(float(a[0]), float(b[0]), seconds)
		var head := smoothstep(0., 1., t)
		var pos: Vector3 = a[1].lerp(b[1], t)
		pos.y += .009 * sin(seconds * TAU * 1.86)
		w.place(pos, lerpf(a[2], b[2], head), lerpf(a[3], b[3], head))
		if frame == 0:
			for k in 9: await process_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		if not pipe.store_buffer(image.get_data()):
			push_error("Прервалась запись двора")
			quit(1)
			return
	print("Корона, кадров 900")
