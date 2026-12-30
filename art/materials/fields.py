"""Маска земли за рвом. Границы L10/L20/L30, ширина и чередование полос — C."""
from pathlib import Path
import math
import sys
from PIL import ImageChops, Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"stadtmodell"))
from plan import read_plan

SIDE = 2048
SCALE = SIDE/1200.


def pixels(points):
    return [((x+500)*SCALE,(z+780)*SCALE) for x,z in points]


def strips(angle, garden):
    # Межи поперёк уклона, у сада гряды короче. Просветы остаются залуженными.
    im = Image.new("RGB",(SIDE,SIDE))
    draw = ImageDraw.Draw(im)
    widths = [9,15,12,8,11,17,14] if garden else [24,36,19,32,28,44,21]
    start = -1200.
    i = 0
    c,s = math.cos(angle),math.sin(angle)
    while start<1200:
        end = start+widths[i%len(widths)]
        pts = [(u*c-v*s,u*s+v*c) for u,v in
               [(start,-1200),(end,-1200),(end,1200),(start,1200)]]
        val = [188,74,130,243,92][i%5]
        color = (0,0,val) if garden else ((0,val,0) if i%5 in [1,4] else (val,0,0))
        draw.polygon(pixels(pts),color)
        start = end+1.4
        i += 1
    return im


def orchards(mask):
    """Покос меняет смесь трав, след ног открывает грунт. Вне оград сохраняем дорогу и ров."""
    def ramp(v):
        return min(1.,max(0.,v))

    for x,z in [(-291,-29),(295,96),(17,-302),(-64,248)]:
        north = z==-302
        a,b = pixels([(x-14,z-11),(x+14,z+10)] if not north else [(-12,-324),(96,-246)])
        for i in range(int(a[0]),int(b[0])):
            for j in range(int(a[1]),int(b[1])):
                u,v = (i+.5)/SCALE-500-x,(j+.5)/SCALE-780-z
                red,green,blue,cover = mask.getpixel((i,j))
                if cover<245:
                    continue
                ripple = math.sin(.49*u+.37*v)+math.cos(.21*u-.52*v)
                edge = .14*ripple+.08*math.sin(13*u+17*v)
                cut = ramp(min(11.9-abs(u),8.36-abs(v+.5))+edge)
                foot = abs(u-3+.21*math.sin(v*.7))
                trail = ramp((.81-foot+edge)*1.8)*ramp((v+6)/4)*ramp(8.7-v)
                if north:
                    lead = u-3
                    bend = math.exp(-.144*max(0,lead))
                    d = abs(v-21+13*bend-.51*math.sin(lead*.22))/math.hypot(1,1.872*bend)
                    trail = max(trail,ramp((.88-d+edge)*1.66)*ramp(lead+.68)*ramp(48-lead))
                    meadow = ramp((60-math.hypot(u-32,v-53))/15)*ramp((56-v)/7)*ramp((79-u)/7)
                    red = max(red,meadow*(43+19*ripple))
                red += cut*(81+28*math.sin(2.43*u+.38*v+edge)+7*ripple-red)
                mask.putpixel((i,j),(round(red),green,round(blue*(1-cut)),round(cover-74*trail)))
    return mask


def generate():
    plan = read_plan()
    crops = Image.new("RGB",(SIDE,SIDE))
    beds = {"aecker-west":.34,"aecker-sued":1.14,"gaerten-west":.29,
            "gaerten-ost":1.03,"gaerten-sued":.24,"gaerten-nord":-.41,"brunnengaerten":-.33}
    for item in sorted(plan["L10"],key=lambda e:"gaerten" in e["id"]):
        name = item["id"]
        pts = pixels(item["subs"][0][0])
        if name in beds:
            region = Image.new("L",crops.size)
            ImageDraw.Draw(region).polygon(pts,255)
            crops.paste(strips(beds[name],"gaerten" in name),(0,0),region)
    for item in plan["L10"]:
        if item["id"] in ("anger","wasen","zwischen-baechen"):
            ImageDraw.Draw(crops).polygon(pixels(item["subs"][0][0]),0)
    water = {e["id"]:e["subs"][0][0] for e in plan["L20"]}
    ring = pixels(water["stadtgraben"]+water["graben-schloss"][::-1])
    outside = Image.new("L",crops.size,255)
    draw = ImageDraw.Draw(outside)
    draw.polygon(ring,0)
    # Signed cross-section. 0 town, 128 ditch centre, 255 outer meadow.
    bank = Image.new("L",crops.size)
    land = ImageDraw.Draw(bank)
    for r in range(round(6*SCALE),0,-1):
        land.line(ring+[ring[0]],round(128*(1.-(r-1)/(6*SCALE))),2*r+1,joint="curve")
    inside = ImageChops.invert(outside)
    outside = Image.composite(bank,ImageChops.invert(bank),inside)
    draw = ImageDraw.Draw(outside)
    for road in plan["L30"]:
        if not road["id"].endswith("-rand"):
            draw.line(pixels(road["subs"][0][0]),0,round(road["sw"]*SCALE),joint="curve")
    crops.putalpha(outside)
    return orchards(crops.filter(ImageFilter.GaussianBlur(1.1)))


if __name__=="__main__":
    generate().save(HERE/"maps/fields.png")
