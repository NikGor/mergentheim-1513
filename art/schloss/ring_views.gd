extends "res://east_views.gd"
## Лист 66. Ограда от стыка с городской стеной до AueRain.


func inspected(id: String) -> bool:
    return id.begins_with("schloss_ring_") or id.begins_with("schloss_barn_") or super.inspected(id)


func patch(folder: String,key: String,layout: Array) -> void:
    super.patch(folder,key,layout)
    if key=="SM_Boden_Stadt":
        var info: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("manifest.json")))
        super.patch(folder,"SM_Stadtmauer",info.patches.SM_Stadtmauer)


func perimeter() -> void:
    # Идти вдоль обеих ломаных, отступая внутрь на 3 м по нормали.
    var test: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(dest.path_join("compare/manifest.json")))
    var north: Array[Vector3]=[]
    var south: Array[Vector3]=[]
    for row: Dictionary in test.items:
        if not row.id.begins_with("schloss_ring_"): continue
        var route:=north if row.axis=="SM_Schlossmauer" else south
        var inward:=Vector2(row.front[0],row.front[1])
        for i in 2:
            var cut:=Vector2(row.cuts[i][0],row.cuts[i][1])
            var p:=Vector2(row.path[i][0],row.path[i][1])+3.04*cut/cut.dot(inward)
            if row.id=="schloss_ring_stadt" and i==0: p+=Vector2(2.,.61)
            var root_at:=at_foot(p.x,p.y)-Vector3.UP*1.65
            if i==0 and route.size():
                assert(root_at.distance_to(route.back())<.002)
                continue
            if i==1:
                var start:=route.back() as Vector3
                var count:=ceili(start.distance_to(root_at)/5.)
                for j in range(1,count):
                    var q:=start.lerp(root_at,float(j)/count)
                    route.append(at_foot(q.x,q.z)-Vector3.UP*1.65)
            route.append(root_at)
    assert(north.size()>25 and south.size()>35)
    check(north)
    check(south)
    if errors==0:
        await traverse(north,true,-3.)
        await traverse(south,true,-3.)


func curtains() -> void:
    if OS.get_cmdline_user_args().has("perimeter"):
        await perimeter()
        return
    await shot("pasture",at_foot(302.,-185.),Vector3(251.,.19,-204.),28.)
    await shot("bend",stand(-3.,.46),Vector3(341.,.22,-139.),25.)
    await shot("north",at_foot(265.,-206.),Vector3(246.,1.,-200.),43.)
    await shot("east",at_foot(337.,-149.),Vector3(347.12,.15,-136.9),44.)
    await shot("farm",at_foot(288.,-139.),Vector3(345.,.25,-153.),28.)
    await shot("corner",at_foot(299.,-204.),Vector3(288.,.28,-229.),43.)
    await shot("aue",at_foot(271.2,24.5),Vector3(280.77,3.54,35.56),45.)
    if OS.get_cmdline_user_args().has("before"): return
    var face:=Vector3(.819,0.,-.574)
    var inside:=Vector3(.574,0.,.819)
    var nose:=Vector3(193.8,-1.7,-164.2)+face*71.
    var chip:=Vector3(347.11,-2.253,-137.51)
    await shot("spur",nose+inside*7.3+face*4.4+Vector3.UP*1.65,nose+Vector3.UP*2.15,44.)
    await shot("base",nose+inside*4.05-face*2.19+Vector3.UP*1.65,nose+Vector3.UP*1.48+inside,49.)
    await shot("tie",nose+inside*3.1-face*4.26+Vector3.UP*1.65,nose-face*1.52+Vector3.UP*2.6,58.)
    await shot("crack",at_foot(340.6,-135.8),chip+Vector3.UP*2.62,53.)
    await shot("drop",at_foot(343.54,-141.02),chip+Vector3.UP*3.61,42.)
    await shot("nettles",at_foot(343.99,-136.6),chip+Vector3(-1.,.51,.21),54.)
    await shot("back",at_foot(352.06,-145.33),chip+Vector3.UP*2.42,43.)
    await shot("roof",chip+Vector3(-6.,7.75,3.8),chip+Vector3.UP*4.,39.)
    await shot("southeast",at_foot(340.,-26.),Vector3(349.,2.,-19.5),47.)
    await shot("town",at_foot(158.,-138.),Vector3(147.,2.52,-148.),47.)
    await shot("west",at_foot(174.,-140.),Vector3(156.,2.66,-145.),44.)
    await shot("past",at_foot(340.1,-145.4),chip+Vector3.UP*2.35,39.)
    await shot("turn",at_foot(311.,5.),Vector3(305.,2.55,17.7),39.)
    await shot("pair",at_foot(231.,-180.),Vector3(226.,1.43,-187.),49.)
    await shot("burg153",at_foot(153.,-9.852),WATCH+Vector3.UP*12.,28.)
    await shot("whole",Vector3(367.,106.,-253.),Vector3(257.,0.,-100.),63.)
    for n in 3:
        show(n)
        await shot("span"+str(n),at_foot(331.,-158.),chip+Vector3.UP*2.,29.)
        await shot("pier"+str(n),at_foot(281.,-188.),nose+Vector3.UP*2.61,25.)
    show(0)
    for i in 121:
        var dz:=lerpf(-9.,9.,float(i)/120.)
        cam.fov=65.
        cam.position=at_foot(342.6,chip.z+dz)
        cam.look_at(chip+Vector3.UP*2.51)
        await RenderingServer.frame_post_draw
        if i%30==0:
            root.get_texture().get_image().save_jpg(dest.path_join("fall"+str(i)+".jpg"),.92)
    print("RING 121")
