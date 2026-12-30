extends Node3D

## A material test above the terrain north of Hadertor. Never saved into the town.
const MODES := ["wet", "dry", "leafless", "puddle"]
var stream: MeshInstance3D
var crown: MeshInstance3D
var wood := SurfaceTool.new()
var leaves := SurfaceTool.new()


func quad(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3,
        uv: Rect2, age := 0.0) -> void:
    var n := (d-a).cross(b-a).normalized()
    var coords := [uv.position,Vector2(uv.end.x,uv.position.y),uv.end,Vector2(uv.position.x,uv.end.y)]
    for i in [0,1,2,0,2,3]:
        tool.set_color(Color(0,0,0,age))
        tool.set_normal(n)
        tool.set_uv(coords[i])
        tool.add_vertex([a,b,c,d][i])


func finish(tool: SurfaceTool, key: String) -> MeshInstance3D:
    tool.generate_tangents()
    var model := MeshInstance3D.new()
    var slot := StandardMaterial3D.new()
    slot.resource_name = "MAT_" + key
    tool.set_material(slot)
    model.mesh = tool.commit()
    add_child(model)
    return model


func limb(a: Vector3, b: Vector3, r0: float, r1: float, sides: int) -> void:
    var axis := (b-a).normalized()
    var e := axis.cross(Vector3.RIGHT).normalized()
    for i in sides:
        var p := e.rotated(axis, TAU*i/sides)
        var q := e.rotated(axis, TAU*(i+1)/sides)
        var dv := TAU*(r0+r1)*.5/sides
        quad(wood,a+r0*p,b+r1*p,b+r1*q,a+r0*q,Rect2(a.y,i*dv,a.distance_to(b),dv))


func tree() -> void:
    wood.begin(Mesh.PRIMITIVE_TRIANGLES)
    leaves.begin(Mesh.PRIMITIVE_TRIANGLES)
    var base := Vector3(-1.11,0,2.95)
    var fork := base+Vector3(.09,2.10,-.15)
    limb(base,fork,.205,.135,20)
    var rng := RandomNumberGenerator.new()
    rng.seed = 1513
    for i in 12:
        var angle := TAU*i/12.0
        var radial := Vector3(cos(angle),0,sin(angle))
        var tip := fork + radial*rng.randf_range(.85,1.7) + Vector3.UP*rng.randf_range(.24,1.42)
        limb(fork,tip,.074,.022,8)
        for j in 7:
            var root := fork.lerp(tip,.47+.088*j)
            var direction := radial.rotated(Vector3.UP,rng.randf_range(-1.52,1.52))
            var side := direction.cross(Vector3.UP)*rng.randf_range(.18,.31)
            var end := root + direction*rng.randf_range(.25,.55) - Vector3.UP*rng.randf_range(.17,.79)
            var cell := Rect2((j%4)*.25+.0005,.2505,.249,.249)
            quad(leaves,end-side,end+side,root+side,root-side,cell,float(j%2))
    finish(wood,"Bark")
    crown = finish(leaves,"Foliage")
    crown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED


func build(site: Node3D, mode: String) -> void:
    site.city.add_child(self)
    position = site.ground(72,-275)+Vector3.UP*.94
    var banks := SurfaceTool.new()
    var bed := SurfaceTool.new()
    banks.begin(Mesh.PRIMITIVE_TRIANGLES)
    bed.begin(Mesh.PRIMITIVE_TRIANGLES)
    var z := [-18.,-5.,-2.85,-2.12,-.6,1.15,2.68,3.34,5.,18.]
    var y := [-1.,.36,.14,-.28,-.67,-.38,.08,.34,.34,-1.]
    for j in z.size()-1:
        var tool := banks if j < 2 or j > 5 else bed
        var prev := Vector3.ZERO
        for i in range(-24,25):
            var p := Vector3(i,0,.13*sin(i*1.6)+.06*cos(i*.7))
            var a := Vector3(0,y[j],z[j])
            var b := Vector3(0,y[j+1],z[j+1])
            if i > -24:
                quad(tool,a+prev,a+p,b+p,b+prev,Rect2(i-1,a.z,1,b.z-a.z))
            prev = p
    finish(banks,"Grass")
    finish(bed,"Cobble")
    var water := SurfaceTool.new()
    water.begin(Mesh.PRIMITIVE_TRIANGLES)
    quad(water,Vector3(-24,0,-3.0),Vector3(24,0,-3.0),Vector3(24,0,3.0),
        Vector3(-24,0,3.0),Rect2(-24,-3.0,48,6.0))
    stream = finish(water,"Water")
    stream.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    tree()
    var slots: int = site.lib.dress(self,0.0,position.y,.35)
    assert(slots == 5)
    stream.visible = mode != "dry"
    crown.visible = mode != "leafless"
    # Deliberately cover the entire stream to stress the short reflection ray.
    if mode == "puddle":
        stream.set_instance_shader_parameter("flow_speed",0.)
        stream.set_instance_shader_parameter("puddle",1.)


func move(scene: Node3D, t: float) -> void:
    scene.aim(position+Vector3(-.48+3.1*t,.34,4.35),position+Vector3(-.4+t,.28,1.2),60.0)


func shots(scene: Node3D) -> void:
    scene.aim(position+Vector3(.75,.34,4.87),position+Vector3(-.69,.99,1.4),56.0)
    await scene.capture("bank")
    crown.hide()
    await scene.capture("leafless")
    crown.show()
    scene.aim(position+Vector3(.48,.34,3.77),position+Vector3(.48,0,1.49),54.0)
    stream.hide()
    await scene.capture("bed")
    stream.show()
    for speed in [0.0, .35]:
        stream.set_instance_shader_parameter("flow_speed", speed)
        var key := "still" if speed == 0 else "flow"
        for i in 3:
            await scene.capture(key+str(i))
    stream.set_instance_shader_parameter("flow_speed",0.)
    stream.set_instance_shader_parameter("puddle",1.)
    await scene.capture("puddle")
    stream.set_instance_shader_parameter("puddle",0.)
    stream.set_instance_shader_parameter("flow_speed",.35)
    # Separate shadow-only card on level ground. Compare the same grass uncovered,
    # under the cutout and under an opaque quad of exactly the same dimensions.
    scene.aim(position+Vector3(7,.34,4.56),position+Vector3(7,.34,4.17),56.0)
    await scene.capture("clear")
    var card := SurfaceTool.new()
    card.begin(Mesh.PRIMITIVE_TRIANGLES)
    quad(card,Vector3(6.6,.84,3.91),Vector3(7.7,.84,3.91),Vector3(7.7,.84,5.01),
        Vector3(6.6,.84,5.01),Rect2(.0005,.0005,.249,.249),1.0)
    var sample := finish(card,"Foliage")
    sample.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
    var slots: int = scene.site.lib.dress(sample,0.0,position.y)
    assert(slots == 1)
    await scene.capture("cutout")
    sample.set_surface_override_material(0,StandardMaterial3D.new())
    await scene.capture("opaque")
