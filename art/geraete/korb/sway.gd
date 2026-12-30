extends Node3D
## На корне экземпляра. Все уровни качаются вокруг одной точки схода каната.
const PIVOT := Vector3(3.582,3.54,.201)
var elapsed := 0.0

func _process(delta: float) -> void:
    elapsed += delta
    pose(elapsed)

func pose(seconds: float) -> void:
    var basis_turn := Basis(Vector3.RIGHT,deg_to_rad(1.5)*sin(seconds*2.35))
    for obj in get_children():
        if obj.name.begins_with("SM_Schandkorb_Basket_"):
            obj.transform=Transform3D(basis_turn,PIVOT-basis_turn*PIVOT)
