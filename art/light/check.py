"""Photometric and periodicity guardrails for ungraded Godot frames."""
import json
import math
from pathlib import Path
import sys
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MAPS = json.loads((HERE.parent/"materials/palette.json").read_text())["maps"]
# Ranges are in Y' (0..255) of the saved sRGB control views.
LIMITS = {"market": (125,195), "lane": (76,147), "burg": (105,182), "gate": (95,165),
          "arch": (46,108), "country": (125,205), "panels": (105,171), "turn": (72,155)}
DARK = 8
WHITE = 247
CLIP_PERCENT = .5
WEIGHTS = np.array([.2126,.7152,.0722], dtype=np.float32)


def frame(path):
    with Image.open(path) as im:
        if im.mode != "RGB":
            raise ValueError(f"{path.name}: need RGB, got {im.mode}")
        return np.asarray(im, dtype=np.float32)


def light(name, rgb):
    y = rgb @ WEIGHTS
    mean, black, blown = y.mean(), (y <= DARK).mean()*100, (y >= WHITE).mean()*100
    channel = (rgb.max(axis=2) >= 252).mean()*100
    print(f"{name:9} Y' {mean:6.2f} black {black:.4f}% white {blown:.4f}% channel {channel:.4f}%")
    lo, hi = LIMITS[name]
    if not lo <= mean <= hi or max(black, blown, channel) >= CLIP_PERCENT or y.std() < 12:
        raise ValueError(f"{name}: exposure")
    return mean


def check_views(folder):
    for label, expected in (("hours",(1852,1020)), ("patterns",(1584,1266))):
        sheet = folder/(label+".jpg")
        with Image.open(sheet) as page:
            if page.size != expected or sheet.stat().st_size > 600000:
                raise ValueError(f"{sheet.name}: dimensions or size")
    means = {}
    for key in LIMITS:
        path = folder / (key+".jpg")
        image = frame(path)
        if image.shape != (855,1520,3) or path.stat().st_size > 600000:
            raise ValueError(f"{path.name}: dimensions or size")
        means[key] = light(key, image)
    if means["market"] - means["arch"] < 45:
        raise ValueError("Missing contrast from arch to open square")


def contrast(folder):
    # All rectangles are in the same 960 x 1200 view as the Cycles source.
    areas = [(522,244,105,105), (557,933,105,30), (547,427,40,66), (213,211,150,43)]
    reference = HERE.parent / "materials/views/blender_used_front.jpg"
    measurements = []
    for key in ["cycles","baseline","tint","fill","contacts","summer"]:
        im = frame(reference if key == "cycles" else folder/(key+".jpg"))
        values = np.array([im[y:y+h,x:x+w].mean(axis=(0,1)) for x,y,w,h in areas])
        print(key, *["/".join(str(v) for v in sample.round().astype(int)) for sample in values])
        measurements.append(values)
    target, old, *_, new = measurements
    if np.abs(target[:3]-new[:3]).max() > 13 or np.abs(target-new).mean() > np.abs(target-old).mean()*.55:
        raise ValueError("Shadow or sunlit lime departs from Cycles")
    for key in ("inn","turn","arch","lane"):
        a = frame(folder/(key+".jpg"))
        b = frame(folder/(key+"_ssil.jpg"))
        print(f"SSIL {key}: signed change {((b-a) @ WEIGHTS).mean():+.2f}, "
              f"mean absolute change {np.abs((b-a) @ WEIGHTS).mean():.2f}")


def correlation(path, distance):
    # Front-facing plane, no pitch. A horizontal metre spans f / depth pixels.
    y = frame(path) @ WEIGHTS
    h, w = y.shape
    f = .5*h / math.tan(math.radians(27))
    line = h//2
    joint = line + 1.65*f/distance
    areas = [range(max(5,math.ceil(line-4.35*f/distance)+3), int(joint)-6,2),
             range(math.ceil(joint)+7,h-6,2)]
    result = []
    for wall, rows in zip([True,False],areas):
        scores = []
        for j in rows:
            step = round(MAPS["rubble"][2]*f/distance if wall else MAPS["earth"][2]*(j-line)/1.65)
            a, b = y[j,:w-step], y[j,step:]
            a, b = a-a.mean(), b-b.mean()
            scores.append(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-8))
        result.append(float(np.mean(scores)))
    return np.array(result)


def tiling(folder):
    for d in (5,20,60):
        before, after = [correlation(folder / f"{label}_{d}.jpg", d) for label in ("base","pattern")]
        print(f"{d:2d} m, wall / ground", before.round(3), "->", after.round(3))
        if not (np.all(before > .65) and np.all(after < .40) and np.all(before-after > .42)):
            raise ValueError(f"{d} m: pattern or wrong camera")


def house_comparison(folder):
    """Uncropped Cycles and game frames. The original renders have a different pixel count."""
    zones = {
        "street": {},
        "step": {"lime": (.61,.136,.823,.21), "door": (.585,.558,.757,.774),
                 "rut": (.23,.89,.451,.934), "iron": (.625,.635,.675,.679)},
        "joint": {"lime": (.76,.255,.895,.481), "post": (.469,.663,.524,.854),
                  "shutter": (.052,.126,.22,.313)},
    }
    for key, patches in zones.items():
        target = HERE.parent/"ochsengasse_13/views/v3"/(key+".png")
        actual = folder/("house_studio_"+key+".jpg")
        with Image.open(target) as left, Image.open(actual) as right:
            if abs(left.width/left.height-right.width/right.height) > .001:
                raise ValueError(f"{key}: aspect mismatch")
            w,h = (1191,794) if key == "step" else (875,round(875*right.height/right.width))
            sheet = Image.new("RGB",(2*w+2,h),(32,30,29))
            for i,photo in enumerate((left,right)):
                photo = photo.convert("RGB")
                sheet.paste(photo.resize((w,h),Image.Resampling.LANCZOS), (i*(w+2),0))
                for label,(x,y,x2,y2) in patches.items():
                    rect = (int(x*photo.width),int(y*photo.height),
                            int(x2*photo.width),int(y2*photo.height))
                    a = np.asarray(photo.crop(rect),dtype=np.float32)
                    print(key, ("Cycles","Godot")[i], label,
                          *np.rint(a.mean((0,1))).astype(int), f"std {(a@WEIGHTS).std():.1f}")
            pair = folder/("house_"+key+".jpg")
            for quality in range(94,77,-2):
                sheet.save(pair,quality=quality, optimize=True)
                if pair.stat().st_size <= 600000:
                    break
            else:
                raise ValueError(f"{key}: sheet size")
    for i in range(0,97,8):
        image = frame(folder/f"approach_{i:03d}.jpg")
        y = image @ WEIGHTS
        if image.shape != (720,1280,3) or not 45 < y.mean() < 200 or y.std() < 18:
            raise ValueError(f"Approach {i}: exposure or size")


def reference(folder):
    for model in ["wall","ox","house"]:
        if model == "house" and not any(folder.glob("house_*.jpg")):
            continue
        modes = ["day","afternoon"] + (["studio"] if model == "house" else [])
        sizes = {"street":(1900,1440,3),"step":(1280,1920,3)}
        if model == "house":
            sizes["joint"] = (1820,1540,3)
        for shot,shape in sizes.items():
            previous = None
            for mode in modes:
                key = f"{model}_{mode}_{shot}"
                pixels = frame(folder/(key+".jpg"))
                if pixels.shape != shape:
                    raise ValueError(f"{key}: field of view or resolution")
                y = pixels @ WEIGHTS
                low = (y <= DARK).mean()*100
                high = (y >= WHITE).mean()*100
                print(f"{key:25} mean {y.mean():6.2f}, black {low:.3f}%, white {high:.3f}%")
                if not 50 < y.mean() < 200 or y.std() < 18 or high > CLIP_PERCENT or low > 6:
                    raise ValueError(f"{key}: exposure")
                if previous is not None and np.abs(y-previous).mean() < 2:
                    raise ValueError(f"{key}: identical lighting")
                previous = y
    if (folder/"house_studio_step.jpg").exists():
        house_comparison(folder)


def water(folder):
    # Camera fixed along -Z. +U points right. The dry bed is the same mesh.
    dry = frame(folder/"bed.jpg")
    wet = frame(folder/"still0.jpg")
    if np.abs(wet-frame(folder/"still2.jpg")).mean() > .15:
        raise ValueError("Surface moved at zero flow")
    puddle = frame(folder/"puddle.jpg")
    if np.abs(puddle-wet).mean() < 3 or np.abs(puddle-dry).mean() < 3:
        raise ValueError("No still, silty water")
    diff = np.abs(dry-wet)
    centre = diff[195:275,690:1400].mean()
    edge = diff[525:602,690:1400].mean()
    if not (centre > 15 and .5 < edge < centre*.7 and diff[752:,690:1400].mean() < 1):
        raise ValueError("Missing depth gradient at the bank")
    # Subtract neighbouring frames to suppress the stationary bottom. At 0.35 m/s
    # the ripples travel 0.105 m between two shots taken nine frames apart.
    series = [frame(folder/f"flow{i}.jpg")[210:244,690:1400] @ WEIGHTS for i in range(3)]
    first, second = np.diff(series, axis=0)
    def score(i):
        x = first[:,50:-50].ravel()
        y = second[:,50+i:second.shape[1]-50+i].ravel()
        x, y = x-x.mean(), y-y.mean()
        return np.dot(x,y)/max(np.linalg.norm(x)*np.linalg.norm(y),1e-6)
    scores = [score(i) for i in range(-45,46)]
    offset = int(np.argmax(scores))-45
    corr = max(scores)
    print(f"Bank RGB difference: centre {centre:.2f}, edge {edge:.2f}, flow {offset:+d} px r={corr:.3f}")
    if not 15 <= offset <= 28 or corr < .50 or first.std() < .9:
        raise ValueError("Missing ripples, bad direction or speed")
    # Check shadow casting independently of the visible side of the leaf card.
    clear, cutout, opaque = [frame(folder/(name+".jpg")) @ WEIGHTS
                             for name in ("clear","cutout","opaque")]
    full = (clear-opaque).mean()
    fraction = (clear-cutout).mean()/max(full,1e-6)
    print(f"Cutout shadow / opaque quad {fraction:.3f}")
    if full < 5 or not .22 <= fraction <= .45:
        raise ValueError("Missing foliage shadow or opaque billboard")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--reference"]:
        reference(Path(sys.argv[2]))
        print("PASS reference")
        raise SystemExit(0)
    if sys.argv[1:2] == ["--water"]:
        water(Path(sys.argv[2]))
        print("PASS water")
        raise SystemExit(0)
    if sys.argv[1:] == ["--broken"]:
        light("market", np.zeros((855,1520,3), dtype=np.float32))
        raise SystemExit(0)
    path = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"views"
    check_views(path)
    if len(sys.argv)>1:
        contrast(path)
        tiling(path)
        for route in ["lane","market","arch"]:
            files = sorted(path.glob(f"walk_{route}_*.jpg"))
            if len(files) != 16:
                raise ValueError(f"{route}: incomplete movement")
            values = np.stack([frame(f) @ WEIGHTS for f in files])
            levels = values.mean(axis=(1,2))
            dark = 100*(values <= DARK).mean(axis=(1,2)).max()
            hot = 100*(values >= WHITE).mean(axis=(1,2)).max()
            print(f"walk {route}: {levels.min():.2f}–{levels.max():.2f}, black {dark:.4f}%, white {hot:.4f}%")
            if max(dark,hot) >= CLIP_PERCENT:
                raise ValueError(f"{route}: clipped motion")
    print("PASS exposure")
