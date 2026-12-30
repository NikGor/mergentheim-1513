"""Bake photographic ImageGen RGB into periodic PBR maps. No procedural pigments."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def fuse(a, axis, period):
    """Minimum-cost overlap through the source image, with a thin feather along the cut."""
    a = np.swapaxes(a, 1, axis)
    length, width, _ = a.shape
    overlap = width-period
    if not 6 <= overlap < period:
        raise ValueError(f"{width} pixels across, overlap {overlap}")
    left, right = a[:,period:], a[:,:overlap]
    difference = np.abs(left-right).mean(axis=2)
    cost = ndi.gaussian_filter(difference,(1.6,1.6))
    cost[:, :3] = cost[:, -3:] = 1000
    # Return to the same point across the periodic boundary in the other axis.
    start = cost[:4].sum(axis=0).argmin()
    best = cost[0].copy()
    best[:] = 1e6
    best[start] = 0
    step = np.zeros_like(cost,np.int8)
    for i in range(1,length):
        p = np.pad(best,1,constant_values=np.inf)
        neighbours = np.stack((p[:-2],best,p[2:]))
        step[i] = np.argmin(neighbours,axis=0)-1
        best = cost[i]+neighbours.min(axis=0)
    seam = np.full(length,start,dtype=int)
    for i in range(length-1,0,-1):
        seam[i-1] = seam[i]+step[i,seam[i]]
    blend = np.clip(.5+(np.arange(overlap)[None,:]-seam[:,None])/5.,0,1).astype('f')
    out = a[:,:period].copy()
    out[:,:overlap] = left + blend[:,:,None]*(right-left)
    return np.swapaxes(np.roll(out,-overlap,axis=1),1,axis)


def albedo(path, size, crop=None):
    """The overlap joins material from the same scan. Retain the original RGB elsewhere."""
    with Image.open(path) as im:
        a = np.array(im.convert('RGB'),np.float32)
    w,h = crop or (round(a.shape[1]*.90),round(a.shape[0]*.90))
    a = fuse(fuse(a,1,w),0,h)
    wrapped = Image.fromarray(np.rint(a).astype('uint8'))
    return np.asarray(wrapped.resize(size,Image.Resampling.LANCZOS))


def blur(a, sigma):
    return ndi.gaussian_filter(a,sigma,mode='wrap')


def darker(light, size, threshold):
    """Thin local troughs between two shoulders. Broad areas of pigment are rejected."""
    trough = ndi.grey_closing(light,size=size,mode='wrap')-light
    return np.clip((trough-threshold)/(threshold+18),0,1)


def surface(key, rgb, u, v):
    h,w,_ = rgb.shape
    light = rgb.astype('f') @ np.array([.213,.715,.072],np.float32)
    # Work in millimetres. Detect edges at their physical widths, suppress colour casts.
    px,py = w/(1000*u),h/(1000*v)
    sx,sy = max(3,round(10*px)),max(3,round(10*py))
    # Tiny pores have a deliberately shallow response; a stain has no macro height.
    pore = darker(light,(3,3),8)
    grit = np.clip((light-blur(light,1.25))/23.,-1.,1.)
    fine = .078*grit-.091*pore
    patina = blur(np.abs(grit),1.6)
    if key == 'sackcloth':
        thread = np.clip((light-blur(light,4.0))/55.,-1,1)
        relief = .14*thread + .38*fine
        rough = .87+.08*patina
    elif key == 'splitwood':
        # The lower half is a crosscut. It has much less relief than torn fibres.
        fibre = np.clip((light-blur(light,(4.,.75)))/44.,-1,1)
        relief = .32*fibre + fine
        relief[h//2:] = .58*fine[h//2:]
        rough = .74+.16*patina
    elif key in ['oak','silver','board','bark']:
        checks = darker(blur(light,(.48,1.1)),(2*sy,1),16)
        checks *= np.clip((109-light)/69,0,1)
        fibre = np.clip((light-blur(light,(1.5,.4)))/35.,-1,1)
        relief = .14*fibre + fine - blur(checks,(.85,1.25))*(3.25 if key=='bark' else 1.68)
        # Hand-hewn timber has shallower checks than bark at this closer scale.
        relief *= {"silver": .46, "oak": .64}.get(key, 1.)
        rough = (.81 if key=='bark' else .65)+.12*checks+.145*patina
    elif key in ('lime','clay','earth'):
        pits = darker(blur(light,.54),(sy,sx),8)
        gain = {'lime':1.56,'clay':1.32,'earth':1.64}[key]
        relief = gain*(fine*1.68-.71*blur(pits,1.0))
        if key == 'lime':
            stroke = darker(blur(light,(1.6,3.8)),(24,16),2)
            relief -= 2.45*blur(stroke,1.3)
        rough = .78+.065*patina+.08*pits
    elif key=='tile':
        # The dark joint under a nose extends sideways; upright hairline gaps do not.
        gaps = darker(blur(light,.58),(2*sy,2*sx),16)*np.clip((101-light)/49,0,1)
        edge = darker(blur(light,(1.,2.5)),(sy*4,1),15)*np.clip((104-light)/50,0,1)
        lip = blur(edge,(2.25,1.5))
        relief = fine - 1.45*blur(gaps,.78) + 2.85*(np.roll(lip,-4,0)-lip)
        rough = .68+.11*gaps+.11*patina
    elif key in ['rubble','cobble']:
        joints = darker(blur(light,1.15),(3*sy,3*sx),12)
        if key == 'rubble':
            bed = darker(blur(light,(1.4,3.5)),(sy*4,1),7)
            relief = fine*2.0-2.4*blur(joints,1.3)-3.4*blur(bed,2.1)
            rough = .77+.12*joints+.077*patina
        else:
            # Only the boundaries flagged as sandy, recessed joints have a slope.
            sand = np.clip((rgb[:,:,0].astype('f')-rgb[:,:,2]-24)/19,0,1)
            seam = blur(joints*sand,1.5)
            relief = fine*1.9 - 5.2*blur(seam,1.8) - 2.1*blur(joints,1.)
            rough = .65+.21*seam+.065*patina
    elif key == 'boss':
        # Следы молотка и раковины Muschelkalk. Горб и лента уже в геометрии.
        chip = darker(blur(light,.75),(sy,sx),12)
        grain = np.clip((light-blur(light,3.8))/37.,-1,1)
        relief = 1.4*fine + .34*grain - 1.24*blur(chip,1.05)
        rough = .76+.12*patina+.09*chip
    elif key in ['ashlar','limestone','iron']:
        pitted = darker(blur(light,.72),(2*sy,2*sx),11)
        if key == 'iron':
            relief = fine*.66-.48*blur(pitted,1.6)
            rough = .44+.21*pitted+.23*patina
        else:
            relief = fine*2.5-1.36*blur(pitted,1.1)
            rough = .74+.15*patina+.08*pitted
    elif key in ['straw','grass']:
        fibre = darker(light,(3,6),18)
        relief = 1.72*fine-.38*blur(fibre,.6)
        rough = .71+.17*patina
    elif key == 'glass':
        # Grey lead between the olive panes, transmitted light kept dark.
        neutral = np.clip((rgb[:,:,2].astype('f')-rgb[:,:,1]+16)/11,0,1)
        came = blur(neutral,.9)
        ripples = blur(darker(light,(16,16),4),2.3)
        relief = 2.75*came + .85*ripples + fine*came
        rough = .13+.49*came+.09*ripples
    else:
        raise ValueError(key)
    dx = (np.roll(relief,1,1)-np.roll(relief,-1,1))*px*.5
    dy = (np.roll(relief,-1,0)-np.roll(relief,1,0))*py*.5
    z = 1/np.sqrt(1+dx*dx+dy*dy)
    normal = np.stack((z*dx,z*dy,z),axis=-1)
    color = np.dstack((rgb,np.rint(255*np.clip(rough,.06,.98)).astype('uint8')))
    return color, np.rint((normal+1)*127.5).astype('uint8')
