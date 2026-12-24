# Turns the drawings into the web pictures in ../img.
# Usage: python images.py FOLDER    FOLDER holds hold, hug, film, field, open and frame-1 to frame-6, all .png
import sys, os
import cv2, numpy as np
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1]+'/', os.path.dirname(os.path.abspath(__file__))+'/../img/'
blur = lambda x, r: cv2.GaussianBlur(x.astype(np.float32), (0, 0), r)

def soften(name, left, right, bottom=.07):
    """Smooth the shadow and fade it out before it meets the edge. The figure itself is untouched."""
    a = np.asarray(Image.open(SRC+name+'.png').convert('RGBA')).astype(np.float32).copy(); h, w = a.shape[:2]
    def ramp(n, lo, hi):
        x = np.arange(n)/n; m = np.ones(n)
        if lo: m *= np.clip(x/lo, 0, 1)
        if hi: m *= np.clip((1-x)/hi, 0, 1)
        return m*m*(3-2*m)
    solid = a[..., 3] > 250
    near = np.asarray(Image.fromarray((solid*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    smooth = blur(np.where(near, 0, a[..., 3]), w/150)/np.maximum(blur(~near, w/150), 1e-3)
    alpha = np.where(near, a[..., 3], smooth); fade = ramp(h, 0, bottom)[:, None]*ramp(w, left, right)[None]
    a[..., :3] = np.where(near[..., None], a[..., :3], [26, 12, 6]); a[..., 3] = np.where(solid, alpha, alpha*fade)
    return Image.fromarray(a.round().astype(np.uint8))

def save(im, name, widths):
    for w in widths:
        im.resize((w, round(im.height*w/im.width)), Image.LANCZOS).save(f'{OUT}{name}-{w}.webp', quality=74, alpha_quality=100, method=6)

for n in ('hold', 'hug'): save(soften(n, .13, .3), n, (480, 720, 960, 1300))
for n in ('film', 'field'): save(soften(n, .12, .2), n, (560, 1000))
save(soften('open', .08, .08), 'open', (640, 1200))
frames = [soften(f'frame-{i}', .13, .3) for i in range(1, 7)]; W = 660; H = round(frames[0].height*W/frames[0].width)
strip = Image.new('RGBA', (W*6, H), (0, 0, 0, 0))
for i, f in enumerate(frames): strip.paste(f.resize((W, H), Image.LANCZOS), (i*W, 0))
strip.save(OUT+'hug-frames.webp', quality=55, alpha_quality=100, method=6)
