"""Открытые на площадь боковые стены. X идёт вдоль стены со стороны зрителя."""

from section import Plane, Frame, box, Polygon, base, BOARD, OAK, IRON, LIME, STONE, np, d
from frame import unit

# Сторона, доля стены от середины, пролёт, вид низа, положение верхнего окна,
# направление первой связи и положение люка относительно оси щипца.
FACES = {
    "Vatroom": (1, -.211, .78, "vent", 0, -1, .41),
    "Strawloft": (-1, -.146, .86, "hatch", 0, 1, -.27),
    "Mews": (-1, .152, 1.11, "bars", 0, -1, 0),
    "Oakcrib": (1, .197, .78, "panel", 0, 1, .32),
    "Haydoor": (-1, -.148, 1.17, "bars", 0, -1, 0),
    "Oatstore": (1, .201, .93, "hatch", 0, 1, -.39),
    "Cartbay": (1, .184, .65, "vent", 0, -1, 0),
    "Stanchion": (-1, -.135, .88, "bars", 0, 1, .25),
    "Tendril": (1, .151, .84, "bars", -.134, 1, 0),
    "Turnbench": (1, -.212, .98, "hatch", .142, -1, 0),
    "Floss": (-1, -.173, 1.21, "bars", -.112, -1, 0),
    "Patchwork": (-1, .14, .8, "vent", -.16, -1, 0),
    "ReedComb": (-1, -.138, 1.21, "bars", .181, -1, 0),
    "Nailshop": (1, .185, .91, "hatch", -.24, 1, 0),
    "Breadbox": (-1, -.22, .62, "vent", -.124, 1, 0),
    "Vinepole": (1, -.147, .79, "hatch", .13, -1, .44),
    "Hidework": (1, .128, .82, "hatch", -.123, -1, 0),
    "Footman": (1, -.157, .76, "vent", .206, 1, .48),
    "Seedling": (-1, .117, .61, "bars", -.125, 1, 0),
    "Hearth": (1, .187, .84, "bars", -.14, -1, 0),
    "Pannier": (-1, -.16, .64, "vent", .162, 1, 0),
    "Hostler": (1, .186, .81, "bars", 0, -1, .36),
    "Kersey": (-1, -.145, .79, "hatch", .195, -1, 0),
    "Retainer": (-1, .198, .76, "panel", -.116, 1, -.44),
    "CornCrib": (1, .194, .79, "hatch", 0, -1, 0),
    "Rafter": (-1, -.175, .84, "bars", 0, 1, 0),
    "Skein": (1, -.143, 1.16, "bars", .118, 1, 0),
    "Shears": (-1, .211, .68, "vent", -.16, -1, 0),
    "Larder": (1, -.188, .68, "vent", .113, -1, 0),
    "Winepress": (-1, .184, 1.03, "hatch", -.126, -1, 0),
    "Stover": (1, -.139, .83, "bars", 0, -1, .37),
    "Hopper": (1, .167, .77, "bars", -.236, 1, 0),
    "Shoelast": (1, -.187, .85, "bars", .17, -1, 0),
    "Rennet": (-1, .229, .76, "vent", -.125, 1, 0),
    "Quince": (1, .146, .84, "hatch", -.208, 1, 0),
    "Cask": (-1, -.134, .98, "bars", .126, -1, 0),
    "Hayloft": (1, .151, .91, "bars", 0, -1, .76),
    "PomaceRack": (1, -.212, .84, "hatch", .13, -1, 0),
    "Neat": (-1, -.14, .74, "vent", 0, 1, 0),
    "DrayBarn": (1, .197, 1.23, "panel", 0, 1, 0),
    "Breeching": (1, -.161, .75, "bars", .105, 1, .12),
    "SheafHouse": (1, .21, .89, "hatch", 0, -1, 0),
    "Daywork": (-1, -.23, .95, "panel", .166, 1, 0),
    "Roomer": (1, -.186, .87, "vent", 0, -1, -.69),
    "Thread": (-1, .216, .72, "hatch", -.203, -1, 0),
    "Griddle": (1, -.17, .61, "vent", -.09, -1, 0),
    "Foal": (1, .139, .83, "bars", 0, 1, 0),
    "Bushel": (-1, -.17, .68, "hatch", 0, -1, -.4),
    "Currycomb": (-1, -.188, .87, "bars", 0, 1, .41),
    "Clout": (1, .22, .76, "hatch", -.124, -1, 0),
    "Treadle": (-1, .174, .74, "vent", 0, -1, 0),
    "BeamScale": (1, -.227, 1.03, "bars", .18, 1, 0),
    "Groom": (-1, -.19, .94, "hatch", 0, 1, -.63),
    "Wring": (-1, .276, .78, "bars", 0, -1, .87),
    "Hovel": (1, -.157, 1.25, "panel", 0, 1, .33),
    "Cordwood": (-1, .13, 1.02, "vent", 0, -1, -.25),
    "Wain": (1, .162, .86, "hatch", 0, -1, -.57),
    "Stack": (-1, -.215, .71, "vent", 0, 1, .31),
    "Byre": (1, -.097, 1.12, "bars", 0, -1, .47),
    "Granary": (1, .236, .83, "hatch", 0, 1, 0),
    "LederSechs": (-1, -.227, .85, "bars", .239, -1, 0),
    "Primer": (1, -.14, .65, "bars", .083, 1, 0),
    "Cleft": (-1, .213, .87, "hatch", -.148, -1, 0),
    "Hoe": (1, .118, .61, "vent", -.185, 1, 0),
    "Pallet": (-1, -.181, .66, "vent", .073, -1, .46),
    "Malt": (-1, -.24, .61, "vent", 0, 1, 0),
    "Grist": (-1, -.097, 1.11, "bars", 0, -1, -.51),
    "Barley": (-1, .148, .81, "hatch", 0, -1, 0),
    "Bran": (1, .215, .71, "vent", 0, 1, .38),
    "Grape": (-1, -.184, .89, "bars", .188, 1, 0),
    "Shirring": (1, .128, .59, "vent", -.08, -1, .42),
    "Lintel": (1, .197, .73, "vent", -.23, 1, 0),
    "Picket": (-1, -.162, .97, "door", .226, -1, 0),
    "Quintal": (1, -.208, .82, "hatch", .192, -1, 0),
    "Tanpit": (1, .146, .63, "vent", -.19, 1, -.71),
    "Brad": (1, -.185, 1.13, "bars", .123, 1, .65),
    "Crust": (1, .248, .92, "door", -.029, -1, 0),
    "Collar": (1, -.081, .79, "hatch", .138, 1, -.38),
    "Portage": (-1, 0.241, 0.49, "vent", -0.169, -1, 0),
    "Tape": (1, -0.221, 0.65, "hatch", 0.164, 1, 0),
    "Bale": (1, 0.174, 0.71, "bars", -0.194, -1, -0.76),
    "Bundle": (-1, 0.191, 0.56, "vent", 0, -1, 0),
    "Sprig": (-1, -0.202, 0.96, "door", 0.214, 1, 0),
    "Chaff": (1, -0.268, 0.67, "vent", 0.239, 1, 0),
    "Truss": (1, -0.172, 0.99, "hatch", 0.208, -1, 0),
    "Spur": (1, 0.144, 0.92, "door", -0.087, -1, 0),
    "Spill": (-1, -0.241, 0.72, "panel", 0.19, 1, 0.57),
    "Thrum": (-1, 0.191, 0.82, "vent", 0.221, -1, 0),
    "Burr": (1, -0.236, 1.26, "hatch", -0.028, 1, 0),
    "Twine": (1, 0.147, 1.62, "bars", -0.189, -1, 0),
    "Binding": (-1, -0.114, 0.73, "hatch", 0.162, 1, -0.14),
    "Kindling": (1, 0.082, 0.92, "bars", -0.091, 1, 0.08),
    "Spelt": (1, -0.116, 0.87, "hatch", 0, -1, 0.16),
    "Chip": (-1, -0.127, 0.81, "vent", 0.092, -1, 0.18),
    "Curd": (-1, -0.104, 0.87, "bars", 0.14, -1, 0.21),
    "Privet": (1, 0.125, 0.79, "vent", -0.094, 1, 0.14),
    "Clasp": (-1, -0.105, 1.04, "hatch", 0.104, -1, 0.16),
    "Strick": (-1, -0.115, 0.78, "vent", 0.12, 1, 0.21),
    "Batten": (-1, -0.059, 0.82, "bars", 0.107, 1, -0.12),
    "Darning": (-1, -.145, .37, "vent", .225, -1, 0),
    "Brack": (1, -0.12, 0.89, "vent", 0.104, -1, 0.19),
    "Trellis": (1, -0.08, 0.72, "vent", 0.12, 1, 0.21),
    "Bough": (1, -0.067, 0.78, "bars", 0.13, 1, -0.17),
    "Garret": (-1, -.226, .42, "vent", .072, 1, 0),
    "Flax": (1, -.235, .31, "vent", .073, 1, 0),
    "Taw": (-1, .136, .69, "panel", -.209, 1, 0),
    "Poise": (-1, -0.078, 0.83, "bars", 0.13, 1, -0.14),
    "Bore": (1, 0.08, 1.01, "hatch", 0.117, 1, 0.16),
    "Wisp": (-1, -0.129, 0.78, "bars", 0.19, -1, 0.21),
    "Cradle": (1, 0.125, 0.79, "hatch", -0.12, -1, 0.19),
    "Sliver": (1, -0.09, 0.77, "vent", 0.134, 1, -0.17),
    "Pack": (1, -0.116, 0.78, "bars", 0.087, -1, 0.21),
    "Platter": (-1, 0.117, 0.86, "hatch", 0, 1, 0.17),
    "Peel": (1, 0.123, 0.72, "vent", -0.116, 1, 0.14),
    "Potash": (1, 0.123, 0.89, "hatch", -0.061, 1, 0.21),
    "Vintage": (-1, -.216, .62, "vent", .23, -1, 0),
    "Spline": (1, 0.093, 0.7, "vent", -0.07, 1, 0.19),
    "Bulb": (1, -0.163, 1.19, "bars", 0.118, 1, -0.16),
    "Berry": (-1, -0.107, 1.06, "bars", 0.077, 1, -0.22),
    "Lace": (1, -.081, .54, "panel", .19, 1, 0),
    "Cruse": (1, -0.141, 0.61, "vent", 0, 1, 0.27),
    "Fibre": (-1, -.175, .98, "bars", .128, -1, 0),
    "Radish": (1, 0.129, 0.73, "vent", 0, -1, 0.19),
    "Clod": (1, -0.122, 0.87, "hatch", 0.037, 1, -0.16),
    "Arbour": (-1, .171, .61, "panel", -.209, -1, 0),
    "Hop": (-1, -0.183, 0.67, "vent", 0, 1, 0.2),
    "Churn": (1, -0.101, 0.76, "vent", 0.105, 1, 0.18),
    "Runner": (1, 0.123, 0.89, "hatch", -0.07, -1, -0.22),
    "Trug": (-1, .218, .39, "vent", -.126, -1, -.46),
    "Spoke": (1, 0.141, 0.71, "vent", 0.06, -1, -0.2),
    "Selvedge": (1, -0.111, 0.93, "bars", 0, 1, -0.25),
    "Plane": (1, 0.119, 0.73, "vent", -0.157, -1, 0.29),
    "Crimp": (-1, -0.141, 1.17, "hatch", 0.117, 1, -0.2),
    "Shave": (-1, 0.091, 0.87, "bars", -0.135, -1, 0.21),
    "Crate": (-1, .153, .79, "hatch", -.19, 1, 0),
    "Loft": (-1, -0.078, 0.69, "vent", 0, 1, -0.26),
    "Tithe": (1, 0.06, 0.8, "hatch", 0, -1, 0.16),
    "Fodder": (1, -0.14, 0.72, "vent", 0, 1, 0.25),
    "Coppice": (-1, 0.16, 1.31, "bars", 0, -1, -0.32),
    "Rushlight": (1, -0.112, 0.72, "vent", 0.16, -1, 0.19),
    "Rawhide": (-1, .224, .66, "panel", -.172, -1, 0),
    "Buskin": (-1, -0.14, 0.86, "hatch", 0.117, 1, 0.28),
    "Lodger": (-1, 0.136, 0.91, "bars", 0, -1, 0.13),
    "Twist": (-1, .215, .95, "hatch", -.211, -1, 0),
    "Darn": (1, 0.11, 0.73, "vent", -0.09, 1, -0.19),
    "Yoke": (1, 0.118, 1.04, "bars", 0.074, -1, 0.28),
    "Errand": (1, -0.12, 0.68, "vent", 0, -1, 0.19),
    "Quill": (-1, -0.114, 0.82, "bars", 0.104, -1, 0.21),
    "Bine": (1, -0.178, 0.79, "vent", 0.113, 1, 0.22),
    "Scullery": (-1, -0.104, 0.87, "hatch", 0, -1, 0.19),
    "Oven": (1, 0.113, 0.84, "vent", -0.117, -1, 0.16),
    "Heddle": (-1, -0.124, 1.26, "bars", 0.178, 1, 0.29),
    "Rake": (1, -0.17, 0.98, "hatch", 0.047, -1, -0.29),
    "Flail": (1, -.095, .61, "vent", .14, -1, 0),
    "Grange": (-1, -0.12, 0.86, "vent", 0, 1, 0.14),
    "Strap": (-1, 0.132, 0.79, "bars", -0.18, 1, -0.28),
    "Currier": (1, -0.194, 0.8, "hatch", 0.117, -1, 0.19),
    "Tare": (-1, -0.113, 0.74, "vent", 0.161, -1, 0.22),
    "Leek": (1, .213, .39, "vent", -.16, -1, 0),
    "Girdle": (1, 0.126, 1.03, "hatch", -0.14, -1, -0.39),
    "Spun": (1, -0.185, 1.12, "bars", 0.184, 1, 0.14),
    "Reel": (-1, 0.161, 0.84, "vent", -0.12, -1, 0.37),
    "Nail": (1, -0.18, 0.88, "bars", 0.084, 1, -0.16),
    "Lath": (1, 0.21, 0.76, "vent", -0.14, -1, 0.22),
    "Stitch": (-1, -0.1, 0.94, "hatch", 0, -1, 0.34),
    "Cot": (-1, .184, .87, "door", -.078, 1, 0),
    "Skillet": (1, 0.26, 0.81, "vent", -0.14, 1, 0.19),
    "Rein": (-1, -0.275, 0.94, "bars", -0.235, -1, -0.28),
    "Bast": (1, -0.168, 0.74, "vent", 0, 1, 0.28),
    "Sack": (-1, 0.03, 1.11, "bars", -0.07, 1, 0.24),
    "Parsley": (1, -0.17, 0.92, "vent", 0.13, -1, -0.23),
    "Cleat": (1, 0.094, 1.01, "hatch", -0.11, 1, 0.08),
    "Clog": (1, 0.135, 0.82, "bars", -0.045, 1, -0.26),
    "Thorn": (1, -0.234, 1.07, "hatch", 0, -1, 0.37),
    "Curry": (-1, 0.174, 1.3, "bars", -0.21, -1, 0.12),
    "Reiff": (1, -0.162, 2.38, "counter", 0.13, 1, -0.48),
    "Pullet": (-1, 0.103, 1.86, "counter", 0, -1, 0.27),
    "Candle": (1, 0.165, 2.04, "counter", -0.13, -1, 0.52),
    "Herbs": (-1, -0.14, 1.93, "counter", 0.092, 1, -0.18),
    "Hod": (1, 0.142, 0.78, "vent", -0.12, 1, 0.1),
    "Bobbin": (1, -0.175, 1.26, "bars", 0, 1, 0.37),
    "Pail": (1, -0.09, 0.92, "vent", 0.21, -1, 0),
    "Vinegar": (1, 0.17, 1.01, "bars", 0, -1, 0),
    "Serge": (-1, 0.243, 2.09, "counter", 0.123, -1, 0),
    "Bed": (-1, -0.157, 1.21, "bars", 0.088, -1, 0),
    "Mandrel": (1, -0.24, 1.28, "bars", 0, 1, 0),
    "Brine": (-1, 0.13, 1.93, "counter", 0, 1, -0.31),
    "Pressing": (-1, 0.206, 0.97, "vent", -0.14, -1, 0),
    "Jug": (1, -0.24, 1.84, "counter", -0.22, -1, 0),
    "Press": (-1, 0.146, 1.79, "counter", 0.26, 1, 0),
    "Patch": (1, -0.21, 1.93, "counter", -0.07, -1, 0),
    "Salter": (1, -0.216, 1.88, "counter", 0.17, 1, 0),
}

WORK = {
    "Tendril": ("pole", "panel"), "Turnbench": ("lights", "pair"),
    "Floss": ("drying_rack", "bars"), "Patchwork": ("masonry", "panel"),
    "ReedComb": ("lights", "pair"), "Breadbox": ("masonry", "panel"),
    "Nailshop": ("vent", "bars"), "Vinepole": ("pole", "hatch"),
    "Footman": ("vent", "hatch"), "Hearth": ("masonry", "panel"),
    "Seedling": ("drying_rack", "bars"),
    "Pannier": ("vent", "panel"), "Retainer": ("masonry", "bars"),
    "Skein": ("lights", "pair"), "Shears": ("masonry", "panel"),
    "Larder": ("masonry", "panel"), "Winepress": ("pole", "hatch"),
    "Hopper": ("vent", "bars"),
    "Shoelast": ("masonry", "panel"), "Rennet": ("vent", "hatch"),
    "Quince": ("drying_rack", "bars"), "Cask": ("lights", "pair"),
    "PomaceRack": ("drying_rack", "bars"),
    "Breeching": ("masonry", "panel"), "Daywork": ("vent", "hatch"),
    "Thread": ("pole", "hatch"), "Griddle": ("vent", "panel"),
    "Clout": ("masonry", "panel"), "BeamScale": ("lights", "pair"),
    "Wring": ("drying_rack", "panel"),
    "Primer": ("lights", "pair"), "Cleft": ("pole", "hatch"),
    "Hoe": ("vent", "panel"), "Pallet": ("vent", "bars"),
    "Grape": ("masonry", "hatch"), "Shirring": ("lights", "pair"),
    "Lintel": ("vent", "panel"), "Picket": ("door", "hatch"),
    "Quintal": ("lights", "pair"), "Tanpit": ("pole", "panel"),
    "Brad": ("lights", "hatch"), "Crust": ("door", "bars"),
    "Leek": ("vent", "panel"), "Lace": ("blind", "panel"),
    "Flax": ("vent", "panel"), "Taw": ("blind", "panel"),
    "Darning": ("vent", "panel"), "Rawhide": ("pole", "panel"),
    "Fibre": ("lights", "pair"), "Cot": ("door", "hatch"),
    "Vintage": ("vent", "panel"), "Twist": ("lights", "pair"),
    "Crate": ("pole", "bars"), "Flail": ("vent", "panel"),
    "Collar": ("pole", "bars"),
    "Garret": ("vent", "panel"),
    "Arbour": ("blind", "panel"),
    "Trug": ("vent", "panel"),
    # Первый этаж задан FACES, здесь назначение стены и свет наверху.
    "Spill": ("pole", "hatch"), "Thrum": ("privy", "hatch"),
    "Burr": ("lean_to", "panel"), "Twine": ("lights", "pair"),
    "Sprig": ("door", "panel"), "Chaff": ("stairs", "hatch"),
    "Truss": ("masonry", "panel"), "Spur": ("door", "bars"),
    "Portage": ("vent", "panel"), "Tape": ("lights", "pair"),
    "Bale": ("masonry", "bars"), "Bundle": ("vent", "panel"),
}

# На этих семи стенах мозаика проходит проверку без дополнительной изнанки.
FLUSH = {"Reiff", "Pullet", "Hod", "Bobbin", "Mandrel", "Jug", "Pressing"}


class Infill(Plane):
    boarding = False
    daub = False

    def solid(self, name, mat, shape, depth, back, grain=(1, 0), bevel=0, **kw):
        if self.daub and mat == LIME and not self.lod:
            mat = "Clay"
        if self.boarding and mat == LIME:
            mat, grain, depth = BOARD, (0, 1), 0 if self.lod else 0.023
            kw["tone"] = 0.82
        # Скрытые щёки зашивки и стыков в одном слое не нужны.
        if self.lod and name.startswith(
            ("post", "lap", "stud", "rail", "field", "header", "plate", "king", "knee")
        ):
            back = None
        return super().solid(name, mat, shape, depth, back, grain, 0, **kw)


def light(p, a, b, lo, hi, kind):
    # Дно и четыре откоса входят в гнездо между стойками. Взгляд изнутри
    # перекрывает тыльная поверхность створок, в лавке — дощатая стенка.
    shop = kind == "counter"
    if p.lod:
        # Вдали контур проёма остаётся на месте, дно на глубине откоса.
        p.block(
            "lining", BOARD, a - 0.01, b + 0.01, lo - 0.01, hi + 0.01, 0.12, None, grain=(0, 1), tone=0.69
        )
        for x in (a, b - 0.05):
            p.block("edge", OAK, x, x + 0.05, lo, hi, -0.013, 0.126, grain=(0, 1))
        if shop:
            p.block("shelf", BOARD, a, b, lo, lo + 0.073, -0.421, 0.122)
        return
    depth = 0.54 if shop else 0.15
    p.block(
        "lining", BOARD, a - 0.008, b + 0.008, lo - 0.008, hi + 0.008, depth, None, grain=(0, 1), tone=0.69
    )
    for x in (a, b - 0.048):
        p.block("jamb", OAK, x, x + 0.048, lo, hi, -0.022, depth, grain=(0, 1))
    p.block("sill", BOARD, a - 0.052, b + 0.052, lo, lo + 0.073, -0.421 if shop else -0.103, depth)
    p.block("lintel", OAK, a, b, hi - 0.065, hi, -0.024, depth)
    if shop:
        # Две створки. Верхняя на паре деревянных упоров.
        q = Plane(p.mesh, "awning", p.point(0, hi - 0.047, -0.053), p.u, -0.96 * p.depth - 0.28 * p.v)
        n = round((b - a) / 0.19)
        for k in range(n):
            q.block(
                "leaf",
                BOARD,
                a + k * (b - a) / n,
                a + (k + 1) * (b - a) / n - 0.003,
                0,
                0.76,
                -0.022,
                0.025,
                grain=(0, 1),
            )
        if not p.lod:
            for x in (a + 0.04, b - 0.04):
                side = Plane(p.mesh, "prop", p.point(x, hi, 0), p.depth)
                side.solid(
                    "strut",
                    OAK,
                    Polygon([(-0.68, -0.254), (-0.635, -0.234), (0, -0.743), (0, -0.824)]),
                    -0.026,
                    0.026,
                    (0.63, -0.52),
                )
            p.block("rack", BOARD, a + 0.05, b - 0.05, lo + 0.56, lo + 0.596, 0.204, depth)
            from merchant import wares

            goods = {
                "Reiff": "vines",
                "Pullet": "stall",
                "Candle": "candles",
                "Herbs": "garden",
                "Brine": "salt",
                "Jug": "vines",
                "Patch": "stitch",
                "Press": "vines",
                "Salter": "salt",
            }
            key = p.mesh.seed.removeprefix("house_")
            if key in goods:
                wares(p, (a + b) * 0.5, lo + 0.073, goods[key])
            if key == "Serge":
                from merchandise import bolt

                for j in range(3):
                    bolt(
                        p,
                        "stock" + str(j),
                        "Madder" if j == 1 else "Woad",
                        a + 0.18 + 0.56 * j,
                        a + 0.67 + 0.56 * j,
                        lo + 0.073,
                        lo + 0.158,
                        -0.28,
                        0.19,
                    )
    elif kind == "hatch":
        n = 5
        for k in range(n):
            p.block(
                "board",
                BOARD,
                a + 0.048 + k * (b - a - 0.096) / n,
                a + 0.045 + (k + 1) * (b - a - 0.096) / n,
                lo + 0.073,
                hi - 0.065,
                0.062,
                0.105,
                grain=(0, 1),
                tone=1.19 if k == 1 else 0.91,
            )
        if not p.lod:
            for z in [lo + 0.21, hi - 0.2]:
                p.block("hinge", IRON, a - 0.072, a + (b - a) * 0.64, z, z + 0.034, 0.045, 0.063)
    else:
        for x in np.linspace(a, b, round((b - a) / 0.182) + 1)[1:-1]:
            p.block("bar", OAK, x - 0.023, x + 0.023, lo + 0.073, hi - 0.065, 0.012, 0.079, grain=(0, 1))


OTHER = {
    "Hidework": (-1, -.135, .69, "vent", .181, 1, 0),
    "Winepress": (1, -.211, .74, "vent", .206, 1, 0),
    "Skein": (-1, .201, .89, "hatch", -.22, 1, 0),
    "Neat": (1, .162, 1.15, "bars", 0, -1, 0),
    "Thread": (1, -.188, .81, "bars", .117, 1, 0),
    "Cleft": (1, -.188, .81, "bars", .128, -1, 0),
    "Hoe": (-1, -.211, .64, "hatch", .163, 1, 0),
    "Girdle": (-1, -0.169, 0.76, "vent", 0.134, -1, -0.32),
    "Reel": (1, -0.212, 0.71, "bars", 0.175, 1, 0.1),
    "Skillet": (-1, -0.23, 0.78, "bars", 0.087, -1, -0.07),
    "Sack": (1, -0.053, 0.75, "vent", 0.074, -1, -0.13),
    "Parsley": (-1, 0.22, 1.09, "bars", -0.19, 1, 0.28),
}


def on_wall(s, sign):
    if s.get("square_side", (0,))[0] == sign:
        return s
    if s["asset"] in OTHER:
        return dict(s, square_side=OTHER[s["asset"]], yard_work=None)
    return None


def courtyard(p, radius, s):
    # Смотрим от двора, слева калитка в огород и конец ограды конюха.
    rear = (
        (0, 0.145, 2.26, "stable", -0.19, 1, 0)
        if s["asset"] == "Rein"
        else (0, -0.203, 1.65, "counter", 0.147, -1, 0)
    )
    side(p, -radius, radius, dict(s, square_side=rear, jetty=0))
    return p


def side(p, a, b, s):
    sign, shift, width, kind, upper, hand, _ = s["square_side"]
    work = s.get("yard_work") if sign else None
    if work:
        from yardwork import fittings
        fittings(p, a, b, s)
    # Фасадная кладка занимает первые 366 мм. Деревянная рама
    # нижнего этажа начинается только за каменным возвратом.
    start = a - (s["jetty"] if sign > 0 else 0)
    end = b + (s["jetty"] if sign < 0 else 0)
    if sign and s.get("stone_ground"):
        from yardwork import stone_return

        a, b = stone_return(p, a, b, s, sign)
    spans = [(a, b)]
    if kind in ("stable","door"):
        from section import door

        centre = (a + b) / 2 + shift * (b - a)
        u, v = centre - width / 2, centre + width / 2
        spans = [(a, u), (v, b)]
        if kind=="stable":
            door(p, u, v, 2.565, True, step=s["stable_step"])
        else:
            door(p,u,v,2.184,step=s.get("yard_step",.062))
    for left, right in spans:
        base(p, left, right)
        p.block("plate", OAK, left, right, 0.36, 0.534, d("plate"), 0.2)
    single = s["floors"] == 1
    cap = s["eave"] - 0.18
    p.block("head", OAK, start, end, cap, s["eave"], d("plate"), 0.2)
    if not single:
        p.block("belt", OAK, start, end, s["datum"] - 0.286, s["datum"] + 0.282, d("plate"), 0.2)
    for high in range(1 if single else 2):
        l, r = (start, end) if high else (a, b)
        z = s["datum"] + 0.282 if high else 0.534
        t = cap if high or single else s["datum"] - 0.286
        upper_types = {
            "Rawhide": ("hatch", "panel"),
            "Rushlight": ("bars", "panel"),
            "Twist": ("panel", "hatch"),
            "Yoke": ("hatch", "panel"),
            "Oven": ("panel", "hatch"),
            "Flail": ("hatch", "panel"),
            "Leek": ("panel", "hatch"),
            "Girdle": ("bars", "panel"),
            "Reel": ("hatch", "panel"),
            "Nail": ("panel", "hatch"),
            "Sack": ("hatch", "panel"),
            "Cleat": ("bars", "panel"),
            "Parsley": ("panel", "hatch"),
            "Clog": ("panel", "hatch"),
            "Curry": ("hatch", "panel"),
        }
        opening = upper_types.get(s["asset"], ("bars", "bars"))[int(sign > 0)] if high else kind
        if high and work:
            opening = s["yard_light"]
        balcony = high and not sign and s.get("gallery")
        if high and not sign:
            opening = "hatch" if kind == "stable" or balcony else "bars"
        w = min(1.47, (r - l) * 0.23) if high else width
        if balcony:
            w = .924
        if opening == "pair":
            w = min(2.42, (r-l)*.27)
        x = (l + r) / 2 + (upper if high else shift) * (r - l)
        u, v = x - w / 2, x + w / 2
        sill = z + (0.77 if high else 0.48 if kind == "counter" else 1.035 if kind == "vent" else 0.69)
        top = min(t - 0.181, sill + (1.22 if opening == "counter" else 0.59 if opening == "vent" else 1.02))
        if balcony:
            from yardwork import gallery
            sill, top = z, min(z+1.958,t-.158)
            gallery(p, r, z+.067, balcony)
        elif opening=="door":
            sill,top=z,2.184
        elif high and work=="stairs":
            from yardwork import flight
            sill,top=z,t-.19
            flight(p,x,z)
        elif opening == "stable":
            sill, top = z, 2.565
        elif high and kind == "stable":
            sill, top = z + 0.22, t - 0.18
        q = Infill(p.mesh, p.name + str(high), p.o, p.u)
        q.daub = sign and (s.get("yard_cladding") == "clay" or s["asset"] in ("Leek", "Flax", "Darning", "Shirring"))
        q.boarding = sign and s.get("yard_cladding") == "board"
        # Раскосы и проём вырезаны из одного контура, шаг разбит по косякам.
        f = Frame(q, box(l, z, r, t))
        for i, j in enumerate((l, u - 0.15, v, r - 0.15)):
            f.beam("post" + str(i), j, j + 0.15, z, t, True)
        if opening != "panel":
            f.beam("hole", u, v, sill, top, mat=None)
        if opening not in ("stable","door") and sill>z:
            f.beam("rail", u, v, sill - 0.135, sill)
        f.beam("header", u, v, top, top + 0.138)
        for n, (left, right) in enumerate(((l + 0.15, u - 0.15), (v + 0.15, r - 0.15))):
            # У пряхи длинный бок (почти 18 м) разбит чаще, чтобы
            # верхние раскосы опирались на стойки по всей ширине.
            span = 2.09 if s["asset"] == "Floss" and sign else 2.56
            count = max(1, int(np.ceil((right - left) / span)))
            xs = np.linspace(left - 0.074, right + 0.074, count + 1)
            for i, (c, e) in enumerate(zip(xs, xs[1:])):
                key = f"{n}_{i}"
                if i:
                    f.beam("stud" + key, c - 0.074, c + 0.074, z, t, True)
                c += 0.074
                e -= 0.074
                if e - c < 0.39:
                    continue
                if (n + i + high) % 3 == 1 and opening not in ("stable","door") and sill>z:
                    f.beam("rail" + key, c, e, sill - 0.135, sill)
                else:
                    x0, x1 = (c, e) if hand * (-1) ** (n + high) > 0 else (e, c)
                    f.brace("lap" + key, box(c, z, e, t), (x0, z + 0.19), (x1, t - 0.214), 0.144)
        f.close()
        if opening == "pair":
            q.block("mullion",OAK,x-.066,x+.066,sill,top,-.011,.165,grain=(0,1))
            light(q,u,x-.066,sill,top,"bars")
            light(q,x+.066,v,sill,top,"hatch")
        elif opening not in ("panel", "stable", "door"):
            light(q, u, v, sill, top, opening)
        if opening == "counter" and not sign:
            # Каменный лоток под концом раздачи с уклоном от стены.
            trough = Plane(
                p.mesh, "drain", p.point(u + 0.28, 0.84, 0.02), p.u, -0.98 * p.depth - 0.20 * p.v
            )
            trough.block("bed", STONE, -0.127, 0.127, 0, 0.58, -0.05, 0.009)
            for x in [-0.127, 0.083]:
                trough.block("lip", STONE, x, x + 0.044, 0, 0.58, 0.008, 0.089)
        if p.lod and s["asset"] not in FLUSH:
            # Изнанка среднего плана закрывает Т-стыки мозаики. Проём
            # заканчивается раньше, на отметке 120 мм от лица.
            q.block("inner", BOARD, l, r, z - 0.018, t + 0.018, 0.196, None, grain=(0, 1))


def loft(roof, m, j, s):
    a, b = roof.corners2[[j, (j + 1) % 4]]
    axis = unit(b - a)
    w = np.linalg.norm(b - a)
    p = Infill(m, "loft" + str(j), np.r_[a, 0], np.r_[axis, 0])
    p.boarding = True
    diff = roof.equations[0] - roof.equations[1]
    mid = -(diff[:2] @ a + diff[2]) / (diff[:2] @ axis)
    z = roof.topwall
    top = (a + axis * mid) @ roof.equations[0][:2] + roof.equations[0][2]
    shape = Polygon([(0, z), (w, z), (mid, top)])
    centre = mid + s["square_side"][-1]
    width = min(1.22, w * 0.18)
    l, r = centre - width / 2, centre + width / 2
    t = z + min(1.69, (top - z) * 0.55)
    f = Frame(p, shape)
    f.beam("base", 0, w, z, z + 0.17)
    f.beam("plate", 0, w, t, t + 0.149)
    f.beam("postL", l - 0.14, l, z + 0.17, t, True)
    f.beam("postR", r, r + 0.14, z + 0.17, t, True)
    f.beam("hole", l, r, z + 0.17, t, mat=None)
    f.beam("king", mid - 0.08, mid + 0.08, t + 0.149, top, True)
    for i, (x, y) in enumerate(((0, l - 0.14), (w, r + 0.14))):
        foot = x + (y - x) * 0.29
        if abs(foot - y) > 0.62:
            f.brace(
                "knee" + str(i),
                box(min(x, y), z + 0.17, max(x, y), t),
                (foot, z + 0.17),
                (y, t - 0.22),
                0.133,
            )
    # Отдельные доски сходятся к стойкам и запилам. У верхней части люка
    # одно свежее полотно, рядом тёмные старые доски.
    f.close()
    light(p, l, r, z + 0.17, t, "hatch")
    if p.lod and s["asset"] not in FLUSH:
        p.solid("inner", BOARD, shape, 0.198, None, (0, 1))
