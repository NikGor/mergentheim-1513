extends Node
## По art/muehlen/wheel.gd. Порог смещён к южному мостику, лоток и сброс в той же сетке.
const AXIS := Vector3(2.05,-1.69,-6.60)
const NOMINAL := .62*1.60*.32*4.95
var discharge:=NOMINAL
var ratio:=1.
var phase:=0.
var wheels:Array[MeshInstance3D]=[]
var gates:Array[MeshInstance3D]=[]
var jets:Array[MeshInstance3D]=[]
var spills:Array[MeshInstance3D]=[]

func set_flow(rate:float)->void:
    discharge=clampf(rate,0.,NOMINAL*.49/.32)

func take(shell:MeshInstance3D,arrays:Array,material:Material,label:String)->MeshInstance3D:
    var node:=MeshInstance3D.new()
    var mesh:=ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    mesh.surface_set_material(0,material)
    node.name=label
    node.mesh=mesh
    shell.add_child(node)
    for key in ["visibility_range_begin","visibility_range_end","visibility_range_begin_margin",
                "visibility_range_end_margin","visibility_range_fade_mode","custom_aabb"]:
        node.set(key,shell.get(key))
    for key in ["house_tone","floor_y"]:
        var value:Variant=shell.get_instance_shader_parameter(key)
        if value!=null:node.set_instance_shader_parameter(key,value)
    return node

func streams(node:MeshInstance3D,arrays:Array,wet:Material)->void:
    var pts:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
    var indices:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
    var zones:Array[PackedInt32Array]=[[],[],[]]
    for i in range(0,indices.size(),3):
        var p:Vector3=(pts[indices[i]]+pts[indices[i+1]]+pts[indices[i+2]])/3.
        var id:=0
        if p.z<2.451 and p.z> -13.49:
            if absf(p.x-AXIS.x)<.80:id=1
            elif absf(p.x-4.92)<.96:id=2
        zones[id].append_array(indices.slice(i,i+3))
    for i in range(3):
        arrays[Mesh.ARRAY_INDEX]=zones[i]
        var part:=take(node,arrays,wet,["Reach","Jet","Spill"][i])
        part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        if i==1:jets.append(part)
        elif i==2:spills.append(part)
        else:part.set_instance_shader_parameter("flow_speed",.39)

func detach(node:MeshInstance3D)->void:
    var old:=node.mesh
    var shell:=ArrayMesh.new()
    for i in old.get_surface_count():
        var material:=node.get_active_material(i)
        var arrays:=old.surface_get_arrays(i)
        match old.surface_get_material(i).resource_name:
            "MAT_Oak_Fresh":wheels.append(take(node,arrays,material,"Waterwheel"))
            "MAT_Board":gates.append(take(node,arrays,material,"Sluice"))
            "MAT_Water":streams(node,arrays,material)
            _:
                shell.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
                shell.surface_set_material(shell.get_surface_count()-1,material)
        node.set_surface_override_material(i,null)
    node.mesh=shell

func attach(mill:Node3D)->void:
    if mill.has_node("WaterDrive"):return
    name="WaterDrive"
    mill.add_child(self)
    var links:Dictionary[MeshInstance3D,NodePath]={}
    for node:MeshInstance3D in mill.find_children("SM_Ziegelmuehle_*","MeshInstance3D",true,false):
        links[node]=node.visibility_parent
        node.visibility_parent=NodePath()
    for node in links:detach(node)
    for node in links:
        node.visibility_parent=links[node]
        if links[node].is_empty():continue
        for child in node.get_children():
            if child is MeshInstance3D:
                child.visibility_parent=child.get_path_to(node.get_node(links[node]))
    assert(wheels.size()==3 and gates.size()==2 and jets.size()==2 and spills.size()==2)
    advance(0.)

func advance(dt:float)->void:
    var target:=discharge/NOMINAL
    var decay:=exp(-dt/1.2)
    phase=fposmod(phase+TAU/6.*(target*dt+(ratio-target)*1.2*(1.-decay)),TAU)
    ratio=target+(ratio-target)*decay
    var basis:=Basis(Vector3.RIGHT,phase)
    for disk in wheels:
        disk.transform=Transform3D(basis,AXIS-basis*AXIS)
        var shell:=disk.get_parent() as MeshInstance3D
        disk.custom_aabb=disk.transform.inverse()*shell.custom_aabb
    for gate in gates:gate.position.y=.32*(ratio-1.)
    for jet in jets:jet.set_instance_shader_parameter("flow_speed",4.95*ratio)
    for spill in spills:spill.set_instance_shader_parameter("flow_speed",1.60+.82*(1.-ratio))

func _process(delta:float)->void:
    advance(delta)
