extends "res://detail.gd"

func inspect() -> void:
    preload("res://world/buildings.gd").finish = preload("res://finish.gd").apply
    await setup_day()
    for shot in [
        ["bridge",180.3,-86.31,202.,2.55,-93.,61.],
        ["arch",176.7,-84.33,204.,2.4,-93.,64.],
        ["fork",186.,-89.3,217.,2.62,-89.2,59.],
        ["stable",203.12,-141.1,221.3,.77,-159.5,53.],
        ["hay",206.3,-126.65,216.76,2.1,-165.73,44.],
        ["stall",220.,-154.55,213.,.29,-157.7,51.],
        ["manure",215.,-154.,211.53,-.23,-157.,53.],
        ["store",275.,-83.,296.,1.38,-78.,51.],
        ["barley",298.,-108.,315.,1.,-128.,60.],
        ["inner",241.,-85.,229.,4.7,-69.,59.],
        ["approach",148.9,-57.,154.,1.3,-73.,57.],
        ["planks",158.3,-73.72,171.,2.83,-80.,62.]]:
        var p:=Vector3(shot[1],0,shot[2])
        p.y=floor_at(p)+1.65
        await photo(shot[0],p,Vector3(shot[3],shot[4],shot[5]),shot[6])
    await photo("plan",Vector3(245,161,-111),Vector3(245,0,-112),56.)
    if not dest.ends_with("before"):
        await path()
    quit(1 if failed else 0)
