import os
import json, sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 675
RED = (190, 18, 18); DRED = (150, 12, 12); DRED2 = (168, 15, 15); LRED = (205, 40, 40)
WHITE = (255, 255, 255); BLACK = (18, 18, 18); PIN = (210, 20, 20); GRAY = (232, 232, 232)
fb = os.environ.get("ML_FONT_BOLD", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
fs = os.environ.get("ML_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
import os
ROOT = os.environ.get("MLREPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATES = json.load(open(os.path.join(ROOT, 'tools', 'ne_states.json')))
LOGO = Image.open(os.path.join(ROOT, 'static', 'logo.png')).convert('RGB')

def wrap(d, text, font, maxw):
    words = text.split(); lines = []; cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def draw_pin(d, cx, cy, s, color):
    d.ellipse([cx-s, cy-s, cx+s, cy+s], fill=color)
    d.polygon([(cx-s*0.72, cy+s*0.6), (cx+s*0.72, cy+s*0.6), (cx, cy+s*1.9)], fill=color)
    d.ellipse([cx-s*0.4, cy-s*0.4, cx+s*0.4, cy+s*0.4], fill=WHITE)

def draw_globe(d, cx, cy, r, color, wdt=3):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=color, width=wdt)
    d.ellipse([cx-r*0.45, cy-r, cx+r*0.45, cy+r], outline=color, width=wdt-1)
    d.line([cx-r, cy, cx+r, cy], fill=color, width=wdt-1)
    d.arc([cx-r, cy-r*0.55, cx+r, cy+r*0.55], 0, 180, fill=color, width=wdt-1)
    d.arc([cx-r, cy-r*0.55, cx+r, cy+r*0.55], 180, 360, fill=color, width=wdt-1)

def map_transform(polys, box):
    xs = [p[0] for poly in polys for ring in poly for p in ring]
    ys = [p[1] for poly in polys for ring in poly for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    bx0, by0, bx1, by1 = box
    sc = min((bx1-bx0)/(x1-x0), (by1-by0)/(y1-y0))
    ox = bx0 + ((bx1-bx0) - (x1-x0)*sc)/2
    oy = by0 + ((by1-by0) - (y1-y0)*sc)/2
    def t(p): return (ox + (p[0]-x0)*sc, oy + (y1-p[1])*sc)
    return [[ [t(p) for p in ring] for ring in poly] for poly in polys]

def draw_map(base, state, box):
    polys = STATES.get(state) or STATES["Manipur"]
    tp = map_transform(polys, box)
    ov = Image.new('RGBA', base.size, (0,0,0,0))
    od = ImageDraw.Draw(ov)
    for poly in tp:
        od.polygon(poly[0], fill=(255,110,110,60))
    mask = Image.new('L', base.size, 0)
    md = ImageDraw.Draw(mask)
    for poly in tp:
        md.polygon(poly[0], fill=255)
    dots = Image.new('RGBA', base.size, (0,0,0,0))
    dd = ImageDraw.Draw(dots)
    x0, y0, x1, y1 = [int(v) for v in box]
    for yy in range(y0, y1, 9):
        for xx in range(x0 + (4 if (yy//9)%2 else 0), x1, 9):
            dd.ellipse([xx-1.6, yy-1.6, xx+1.6, yy+1.6], fill=(255,140,140,115))
    comp = Image.alpha_composite(ov, dots)
    comp.putalpha(Image.composite(comp.split()[3], Image.new('L', base.size, 0), mask))
    base.paste(comp.convert('RGB'), (0,0), comp.split()[3])
    d = ImageDraw.Draw(base)
    for poly in tp:
        d.line(poly[0] + [poly[0][0]], fill=(255,85,85), width=4, joint='curve')

BAND_SLOPE = 38  # top edge rises this much left to right
def band_top(x): return 552 - BAND_SLOPE * x / W
def band_bot(x): return 638 - BAND_SLOPE * x / W

def card(fn, headline, label, state):
    im = Image.new('RGB', (W, H), RED)
    d = ImageDraw.Draw(im)
    for yy in range(H):
        t = yy / H
        d.line([(0,yy),(W,yy)], fill=(int(RED[0]-18*t), int(RED[1]-10*t), int(RED[2]-10*t)))
    # diagonal accents
    d.polygon([(0,0),(220,0),(0,420)], fill=DRED2)
    d.polygon([(1200,0),(980,0),(1200,260)], fill=DRED2)
    d.polygon([(1040,0),(1200,0),(1200,120)], fill=DRED)
    d.polygon([(1200,675),(860,675),(1200,430)], fill=DRED2)
    # map right (skipped for national/India stories)
    has_map = state in STATES
    if has_map:
        draw_map(im, state, (880, 120, 1165, 480))
    # headline top-left
    d = ImageDraw.Draw(im)
    maxw = 800 if has_map else 1060
    size = 68
    while size > 26:
        f = ImageFont.truetype(fb, size)
        lines = wrap(d, headline, f, maxw)
        if len(lines) <= 6 and len(lines)*int(size*1.22) <= 430: break
        size -= 2
    y = 95
    for ln in lines:
        d.text((60, y), ln, font=f, fill=WHITE); y += int(size*1.22)
    # white slanted bottom band
    d.polygon([(0,band_top(0)),(W,band_top(W)),(W,band_bot(W)),(0,band_bot(0))], fill=WHITE)
    # thin red line along band top edge
    d.line([(0,band_top(0)),(W,band_top(W))], fill=RED, width=4)
    # gray accent wedges at band ends
    d.polygon([(0,band_top(0)+8),(150,band_top(150)+2),(95,band_bot(95)),(0,band_bot(0))], fill=GRAY)
    d.polygon([(0,band_top(0)+26),(60,band_top(60)+22),(20,band_bot(20)),(0,band_bot(0))], fill=WHITE)
    d.polygon([(1105,band_top(1105)-2),(1200,band_top(1200)),(1200,band_bot(1200)),(1145,band_bot(1145))], fill=GRAY)
    # band content row: logo | pin+label | globe+domain (measured, centered, shrunk to fit)
    lh = 54
    lw = int(LOGO.width * lh / LOGO.height)
    lsize, dsize = 32, 28
    while True:
        lf = ImageFont.truetype(fb, lsize)
        df = ImageFont.truetype(fs, dsize)
        total = (lw + 28 + 26 + 40 + d.textlength(label.upper(), font=lf)
                 + 28 + 24 + 38 + d.textlength("mirrorlilong.com", font=df))
        if total <= W - 200 or lsize <= 22:
            break
        lsize -= 2; dsize -= 2
    x = max(120, (W - total) / 2)
    cy = (band_top(x+lw/2) + band_bot(x+lw/2)) / 2
    im.paste(LOGO.resize((lw, lh)), (int(x), int(cy - lh/2)))
    x += lw + 28
    cy = (band_top(x) + band_bot(x)) / 2
    d.line([(x, cy-26),(x, cy+26)], fill=(150,150,150), width=2)
    x += 26
    cy = (band_top(x+16) + band_bot(x+16)) / 2
    draw_pin(d, x+16, cy-6, 13, PIN)
    d.text((x+40, cy-22), label.upper(), font=lf, fill=BLACK)
    x += 40 + d.textlength(label.upper(), font=lf) + 28
    cy = (band_top(x) + band_bot(x)) / 2
    d.line([(x, cy-26),(x, cy+26)], fill=(150,150,150), width=2)
    x += 24
    cy = (band_top(x+14) + band_bot(x+14)) / 2
    draw_globe(d, x+14, cy, 14, BLACK)
    d.text((x+38, cy-17), "mirrorlilong.com", font=df, fill=BLACK)
    im.save(fn)

if __name__ == "__main__":
    card(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "Manipur")
