"""Дворовые плотницкие работы F. Координаты отсчитываются по месту на стене."""

from section import BOARD, OAK, IRON, TILE, Plane, Polygon, np


def sloping_roof(p, a, b, height, reach, fall, tile=False, rafters=True):
    """Тыльная кромка входит в стену. Склон задаём длиной и падением."""
    length = np.hypot(reach, fall)
    roof = Plane(p.mesh, "shed", p.point(0, height, 0.045), p.u,
                 (-reach*p.depth - fall*p.v)/length)
    # При оси от стены к свесу положительная глубина направлена вверх.
    roof.block("deck", TILE if tile else BOARD, a, b, 0, length, -0.015, 0.07, grain=(0, 1))
    if rafters and not p.lod:
        for x in (a+.105,b-.195):
            roof.block("rafter", OAK, x, x+.09, 0, length-.04, -.123, -.0185, grain=(0,1))


def shed_fraction(s):
    # По фасаду к улице, чтобы убрать скат и опоры с участка Scheune_060.
    return .486 if s["asset"] == "Burr" else .727


def fittings(p, a, b, s):
    if p.lod==2:
        return
    kind = s["yard_work"]
    centre=(a+b)*.5
    if kind == "drying_rack" and not p.lod:
        # Два шеста на выпусках прибитых к стене стоек, в стороне от решётки.
        x = centre - (b - a) * .145
        for offset in (-1.47, 1.47):
            u = x + offset
            p.block("rack", BOARD, u-.044, u+.044, .99, 1.96, -.103, .023, grain=(0, 1))
            for z in (1.13, 1.83):
                p.block("arm", BOARD, u-.042, u+.042, z-.094, z, -.35, -.052)
                p.block("pin", IRON, u-.016, u+.016, z, z+.088, -.337, -.304, grain=(0, 1))
        for z in (1.13, 1.83):
            p.block("pole", BOARD, x-1.74, x+1.79, z, z+.076, -.299, -.214)
    if kind=="pole" and not p.lod:
        # Жердь для просушки на двух железных крюках.
        for x in (centre-1.42,centre+1.42):
            p.block("hook",IRON,x-.021,x+.021,1.88,1.92,-.235,.07)
            p.block("hook",IRON,x-.021,x+.021,1.91,2.01,-.235,-.207)
        p.block("pole",BOARD,centre-1.88,centre+1.91,1.92,1.997,-.193,-.116)
    if kind=="privy":
        x=centre-(b-a)*.204
        z=s["datum"]+.07
        for u in (x-.473,x+.34):
            p.block("joist",OAK,u,u+.133,z-.176,z,-1.137,.25)
            q=Plane(p.mesh,"bracket",p.point(u+.069,z,0),p.depth)
            q.solid("knee",OAK,Polygon([(-.96,-.175),(-.78,-.175),(.02,-.88),(.02,-1.04)]),-.051,.051,(1,-.9))
            p.block("rail",BOARD,u,u+.134,z,z+1.86,-1.024,-.981,grain=(0,1))
            p.block("cheek",BOARD,u,u+.133,z,z+1.84,-.99,.016,grain=(0,1))
        p.block("floor",BOARD,x-.51,x+.51,z,z+.063,-1.065,.024)
        for low,high in ((z+.06,z+1.46),(z+1.54,z+1.845)):
            p.block("door",BOARD,x-.489,x+.489,low,high,-1.056,-.991,grain=(0,1))
        p.block("slit",OAK,x-.469,x+.469,z+1.45,z+1.55,-.984,None,tone=.77)
        if not p.lod:
            for i in range(6):
                u=x-.489+i*.163
                p.block("stave",BOARD,u,u+.157,z+.065,z+1.46,-1.072,-1.052,grain=(0,1))
            p.block("tie",OAK,x-.51,x+.51,z+1.27,z+1.366,-1.1,-1.067)
        sloping_roof(p,x-.63,x+.63,z+2.28,1.285,.378)
    if kind=="lean_to":
        # Открытый навес над рабочим местом кожевника.
        x=a+shed_fraction(s)*(b-a)
        for u in (x-1.535,x+1.395):
            p.block("shoe",OAK,u,u+.14,-.27,1.96,-1.21,-1.07,grain=(0,1))
            q=Plane(p.mesh,"prop",p.point(u+.07,0,0),p.depth)
            q.solid("knee",OAK,Polygon([(-1.09,1.38),(-1.09,1.54),(-.51,2.06),(-.33,2.06)]),-.047,.047,(.72,.69))
        p.block("beam",OAK,x-1.65,x+1.65,1.94,2.065,-1.228,-1.059)
        p.block("wall",OAK,x-1.65,x+1.65,2.61,2.74,-.133,.06)
        sloping_roof(p,x-1.72,x+1.72,2.90,1.55,.88,True)


def flight(p, x, z):
    """Погрузочная лестница к сушильной клети. Низ тетив в грунте."""
    top = x-.82
    foot=top-4.25
    rise=z+.05
    for u in (x-.7,x+.64):
        p.block("post",OAK,u-.069,u+.069,-.23,z,-1.07,-.935,grain=(0,1))
        p.block("joist",OAK,u-.071,u+.071,z-.15,z,-1.16,.19)
    p.block("stage",BOARD,top,x+.82,z,z+.05,-1.14,.085)
    for d in (-1.037,-.185):
        p.solid("string",OAK,Polygon([(foot,-.33),(top+.1,rise-.26),(top+.1,rise-.05),(foot,-.078)]),d,d+.086,(4.25,rise))
    for j in range(17):
        h=(j+1)*rise/18
        u=foot+j*.25
        if p.lod:
            p.mesh.face("stair",BOARD,[p.point(x,h,y) for x,y in [(u,-1.09),(u+.266,-1.09),(u+.266,-.063),(u,-.063)]],p.depth)
        else:
            p.block("tread",BOARD,u,u+.266,h-.065,h,-1.09,-.063,grain=(0,1))
    for j in (0,8,17):
        u=foot+j*.25
        h=rise*j/17
        p.block("stanchion",OAK,u,u+.085,h-.23,h+.9,-1.139,-1.044,grain=(0,1))
    p.solid("handrail",OAK,Polygon([(foot-.1,.77),(top+.14,rise+.9),(top+.14,rise+1),(foot-.1,.87)]),-1.144,-1.038,(4.25,rise))
    p.block("stanchion",OAK,x+.64,x+.73,z,z+1.01,-1.133,-1.04,grain=(0,1))
    p.block("handrail",OAK,top,x+.78,z+.915,z+1.015,-1.142,-1.041)


def stone_return(p, a, b, s, sign):
    """Бут связывает перед с боком. Тычки перевязаны с ложками в толще стены."""
    from section import STONE, base

    cap = (s["eave"] - .18 if s["floors"] == 1 else s["datum"] - .286)
    length = .74 + .043 * (s["seed"] % 5)
    def span(x, y):
        return (x, y) if sign > 0 else (-y, -x)

    base(p, *span(.2, length))
    # Внутренний край постели доходит до передней стены. Ряды
    # разной длины стыкуются с забутовкой, снаружи стойки нет.
    if p.lod or s.get("yard_work") != "masonry":
        p.block("return", STONE, *span(.362, length), .36, cap, -.007, .366)
    else:
        levels = np.linspace(.36, cap, round((cap - .36) / .32) + 1)
        for i, (z, t) in enumerate(zip(levels, levels[1:])):
            seam = length - (.092 if i % 2 else .237)
            p.block("header", STONE, *span(.362, seam), z, t, -.019 - .006*(i%3), .366)
            p.block("bed", STONE, *span(seam, length), z, t, -.004, .366)
    return (length, b) if sign > 0 else (a, -length)


def collision(s):
    """Корпус и отдельные замкнутые объёмы под стойками навеса или лестницей."""
    xy=np.array(s["corners"])
    faces=[]
    def shell(base,lo,hi):
        points=np.array([[x,y,z] for level in (lo,hi) for (x,y),z in zip(base,np.broadcast_to(level,4))])
        for a,b,c,d in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            faces.extend(points[[[a,b,c],[c,d,a]]])
    shell(xy,-1.56,5.75)
    if "wicket" in s:
        q = s["wicket"]
        a, b, y = q["left"], q["right"], q["depth"]
        shell([(a,y-.071), (b,y-.071), (b,y+.086), (a,y+.086)], -.36, q["height"])
        return np.array(faces)
    r=xy[1,0]
    depth=xy[2:,1].mean()
    def side(x,y):
        # Та же билинейная привязка, что у neighbours.fit.
        return np.array([r+x,y])+(xy[2]-[r,depth]+(xy[2]-xy[3]-[2*r,0])*x/(2*r))*y/depth
    def box_at(u,v,a,b,high):
        shell([side(u,a),side(v,a),side(v,b),side(u,b)],-.38,high)
    assert s["square_side"][0]==1
    if s["yard_work"]=="lean_to":
        x=depth*shed_fraction(s)
        for u in (x-1.535,x+1.395):
            box_at(1.07,1.21,u,u+.14,1.96)
    else:
        x=(depth+s["jetty"])*(.5+s["square_side"][4])-s["jetty"]
        z=s["datum"]+.332
        box_at(.055,1.14,x-5.07,x-.82,[.12,.12,z,z])
        box_at(.055,1.14,x-.82,x+.82,z)
    return np.array(faces)


def gallery(p, r, floor, handed):
    """Дворовая галерея. Поперечные балки в гнёздах, на конце закрытая клеть."""
    left, right = -r + .46, r - .46
    edge = left if handed == -1 else right - 1.06
    lo = left + (1.06 if handed == -1 else 0)
    hi = right - (1.06 if handed == 1 else 0)
    posts = np.linspace(lo+.059, hi-.059, 1 + int(np.ceil((hi-lo)/1.85)))
    for x in [*posts, edge + (.062 if handed == -1 else .998)]:
        p.block("cantilever", OAK, x-.061, x+.061, floor-.203, floor-.052, -1.201, .32)
        p.block("upright", OAK, x-.053, x+.053, floor-.052, floor+1.991,
                -1.083, -.977, grain=(0, 1))
        if not p.lod:
            cut = Plane(p.mesh, "console", p.point(x, floor, 0), p.depth)
            cut.solid("brace", OAK, Polygon([(-1.04,-.203),(-.873,-.203),
                      (.03,-.912),(.03,-1.05)]), -.053, .053, (1,-.8))
    p.block("deck", BOARD, left, right, floor-.052, floor+.007, -1.143, .075)
    p.block("wall_plate", OAK, left-.08, right+.08, floor+1.968, floor+2.106, -1.12,-.96)
    p.block("handrail", OAK, lo, hi, floor+.91, floor+1.013, -1.158, -.943)
    p.block("footrail", OAK, lo, hi, floor+.04, floor+.14, -1.111, -.967)
    p.block("end", BOARD, hi-.062 if handed < 0 else lo,
            hi if handed < 0 else lo+.062, floor+.018, floor+.983, -1.06, .013)
    count = 1 if p.lod else round((hi-lo)/.186)
    for i in range(count):
        a = lo + i*(hi-lo)/count
        p.block("pale"+str(i), BOARD, a, a+(hi-lo)/count-.004, floor+.037,
                floor+.914, -1.142, -1.107, grain=(0,1))
    # Вход со стороны мостка. Узкая отдушина между двумя рядами досок.
    for u in (edge, edge+.999):
        p.block("cheek", BOARD, u, u+.061, floor, floor+2.061, -1.13, .02, grain=(0,1))
    for a,b in ((0,1.52),(1.603,2.025)):
        p.block("privy", BOARD, edge, edge+1.06, floor+a, floor+b, -1.165, -1.104, grain=(0,1))
    p.block("slit", OAK, edge+.018, edge+1.04, floor+1.512, floor+1.61, -1.084, None, tone=.71)
    sloping_roof(p, left-.165, right+.165, floor+2.51, 1.414, .391)
