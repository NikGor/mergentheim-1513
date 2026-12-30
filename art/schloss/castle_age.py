"""Даты для общей палитры D31. Игровая хронология F в evidence.md, не датировка памятника."""

# Дерево, крыша, последняя переделка. Одно состояние на все уровни отдельной строки.
COURSES={
    "schloss_ring_stadt":(1463,1473,1491),
    "schloss_ring_knick":(1463,1475,1491),
    "schloss_ring_hang":(1463,1476,1494),
    "schloss_ring_nord":(1463,1481,1504),
    "schloss_ring_eck":(1463,1481,1503),
    "schloss_ring_ost":(1463,1487,1498),
    "schloss_ring_wiese":(1463,1486,1493),
    "schloss_ring_sued":(1463,1485,1493),
    "schloss_ring_aue":(1463,1482,1497),
}
YEARS={
    **COURSES,
    "schlosstor":(1473,1499,1507),
    "schloss_return_1":(1473,1481,1507),
    "schloss":(1476,1487,1503),
    "blaeserturm":(1462,1462,1497),
    "palas":(1457,1463,1507),
    "schlosskapelle":(1472,1478,1492),
    "northeast":(1483,1483,1502),
    "north":(1474,1474,1500),
    "schloss_bastei":(1461,1487,1498),
    "schloss_wehrsteg":(1491,1498,1506),
    "schloss_ostturm":(1468,1476,1497),
    "schloss-east":(1483,1493,1501),
    "schloss_feldwest":(1463,1481,1503),
    "schloss_feldost":(1463,1490,1509),
    "schloss_nw":(1468,1471,1503),
    "bergfried":(1470,1470,1506),
    "schloss_barn_1":(1468,1468,1496),
    "schloss_barn_2":(1484,1484,1502),
    "schloss_barn_3":(1492,1492,1509),
}


def roofing(rows,geometry,folder):
    import numpy as np
    covered={row["id"] for row in rows if any(part[0] in ("Tile","Shingle") for part in geometry[row["asset"]])}
    # Две рамы идут через конструктор, а в geometry остаётся их коллизия.
    for i in (1,3):
        for level in range(3):
            with np.load(folder/f"SchlossBarn{i}{level}.npz") as mesh:
                assert "Tile" in mesh["mat"]
        covered.add(f"schloss_barn_{i}")
    assert covered==set(YEARS),covered.symmetric_difference(YEARS)
    for row in rows:
        passport(row)


def passport(row):
    key=row["id"]
    if key in YEARS:
        frame,roof,alteration=YEARS[key]
        row["house_age"]=dict(years=dict(frame=frame,roof=roof,alteration=alteration),
                              means=2,trade="order",seed=sum(map(ord,key)),mixed_joinery=False)
        if key in ("schlosskapelle","schloss","blaeserturm","northeast","north","schloss_nw","schloss_bastei","schloss_wehrsteg",
                   "schloss_ostturm","schloss-east"):
            row["house_age"]["years"]["lime"]=1506
