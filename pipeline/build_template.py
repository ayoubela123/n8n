import numpy as np, json, math, random, subprocess, sys, os, time
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
W, H, FPS = 1080, 1920, 30
PH = 1200; S = 1.5; BW = 1160
FD = "/usr/share/fonts/truetype/dejavu/"
_fc = {}
def F(name, size):
    k = (name, int(size))
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + name + ".ttf", int(size))
    return _fc[k]
SB, SN, MONO, MONOB, SER = "DejaVuSans-Bold", "DejaVuSans", "DejaVuSansMono", "DejaVuSansMono-Bold", "DejaVuSerif-Bold"
GOLD, RED, WHITE, GREY = (255, 200, 60), (190, 40, 32), (245, 245, 245), (170, 180, 192)
PAPER, INK = (238, 226, 196), (50, 36, 24)
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def clamp(x, a, b): return max(a, min(b, x))

meta = json.load(open("work/meta.json")); durs = meta["durs"]; SR = meta["sr"]
GAP = 0.28
T = []; t_ = 0.2
for d in durs: T.append(t_); t_ += d + GAP
E_ = [T[i] + durs[i] for i in range(len(durs))]
L = round((E_[-1] + 1.4) * FPS) / FPS; NF = int(round(L * FPS))
snap = lambda x: round(x * FPS) / FPS
SC = [0, snap(T[1]), snap(T[2]), snap(T[4]), snap(T[9]), L]   # hook | mapA | dossier | mapB | end

CAPS = [
 "In 1943, Britain floated a dead man onto a Spanish beach, to fool Hitler. And it worked.",
 "The Allies planned to invade Sicily. But everyone knew Sicily was the obvious target.",
 "So two British officers found a body. A homeless man who died after eating rat poison.",
 "They gave him a new life. A name, a rank, a fiancée's photo, love letters, a ring receipt. And letters saying the real targets were Greece and Sardinia.",
 "On April 30, a submarine slid him into the sea off Spain.",
 "Spain was neutral, but full of German agents. They secretly opened the letters, and photographed everything.",
 "The Germans believed it. Reinforcements went to Greece and Sardinia, and Rommel was sent to Greece.",
 "In July, about 160,000 Allied troops landed in Sicily.",
 "Nobody knows exactly how much it mattered. But Sicily fell faster, with fewer losses than predicted.",
 "The man was only officially named in 1996, as Glyndwr Michael. Follow for history they never taught you.",
]
def chunks(text, t0, t1):
    words = text.split(); groups = []; cur = []
    for w in words:
        cur.append(w); n = sum(len(x) for x in cur) + len(cur) - 1
        if len(cur) >= 3 or n >= 16 or w[-1] in ".,:;?!": groups.append(cur); cur = []
    if cur: groups.append(cur)
    wts = [sum(len(x) for x in g) + len(g) + (3 if g[-1][-1] in ".,:;?!" else 0) for g in groups]
    tot = sum(wts); out = []; a = t0
    for g, w in zip(groups, wts):
        b = a + (t1 - t0) * w / tot; out.append((a, b, " ".join(g))); a = b
    return out
CH = []
for i, c in enumerate(CAPS): CH += chunks(c, T[i], E_[i])

# ---------------- geography ----------------
def proj(lon, lat): return ((lon + 14) * 25.2, (62 - lat) * 35.0)
GEO = json.load(open("geo.json"))
HUELVA = proj(-7.3, 37.25); HOLY = proj(-4.9, 56.0); SIC = proj(14.0, 37.6); SAR = proj(9.0, 40.0)
GRE = proj(22.3, 39.0); BER = proj(13.4, 52.5); TUN = proj(10.2, 36.6); LIB = proj(15.0, 32.3)
SUB_PATH = [HOLY, (150, 320), (95, 520), (105, 720), (135, 820), HUELVA]
def path_pos(pts, p):
    seg = [math.dist(a, b) for a, b in zip(pts[:-1], pts[1:])]; tot = sum(seg); d = clamp(p, 0, 1) * tot
    for (a, b), s in zip(zip(pts[:-1], pts[1:]), seg):
        if d <= s or s == seg[-1]:
            u = d / s if s else 0; return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.atan2(b[1] - a[1], b[0] - a[0]))
        d -= s
def Pp(x, y): return (x * S, y * S)
def build_base():
    Wd, Hd = int(BW * S), int(1200 * S)
    g = np.linspace(0, 1, Hd)[:, None]
    arr = np.zeros((Hd, Wd, 3), np.float32)
    arr[..., 0] = 96 - 14 * g; arr[..., 1] = 112 - 14 * g; arr[..., 2] = 114 - 12 * g
    sea = Image.fromarray(arr.astype(np.uint8)); sd = ImageDraw.Draw(sea)
    for y in range(0, Hd, 30): sd.line([(0, y), (Wd, y)], fill=(104, 120, 121), width=1)
    rng = np.random.default_rng(3)
    nz = rng.random((50, 50)).astype(np.float32); nz = np.array(Image.fromarray((nz * 255).astype(np.uint8)).resize((Wd, Hd), Image.BICUBIC), np.float32) / 255
    land_a = np.zeros((Hd, Wd, 3), np.float32)
    land_a[..., 0] = 206 - 26 * nz; land_a[..., 1] = 188 - 28 * nz; land_a[..., 2] = 146 - 28 * nz
    land = Image.fromarray(land_a.astype(np.uint8))
    mask = Image.new("L", (Wd, Hd), 0); md = ImageDraw.Draw(mask)
    for o in GEO: md.polygon([Pp(*proj(*c)) for c in o["c"]], fill=255)
    base = Image.composite(land, sea, mask); bd = ImageDraw.Draw(base)
    for lon in range(-10, 32, 10):
        bd.line([Pp(*proj(lon, 62)), Pp(*proj(lon, 28))], fill=(120, 128, 122), width=1)
    for lat in range(30, 62, 10):
        bd.line([Pp(*proj(-14, lat)), Pp(*proj(32, lat))], fill=(120, 128, 122), width=1)
    for o in GEO:
        pts = [Pp(*proj(*c)) for c in o["c"]]
        bd.line(pts, fill=(112, 84, 56), width=int(2 * S), joint="curve")
    def lab(txt, lonlat, size, col, a="mm"):
        bd.text(Pp(*proj(*lonlat)), txt, font=F(MONOB, size * S), fill=col, anchor=a)
    gc = (122, 98, 70)
    for t_, ll, sz in (("SPAIN", (-3.6, 40.0), 26), ("FRANCE", (2.4, 46.6), 26), ("GERMANY", (10.2, 51.0), 24), ("ITALY", (12.0, 43.6), 24),
                       ("GREECE", (21.6, 40.2), 20), ("TUNISIA", (9.2, 33.6), 20), ("LIBYA", (17.0, 29.4), 26), ("ALGERIA", (3.0, 32.5), 26),
                       ("UK", (-2.2, 53.6), 26), ("PORTUGAL", (-8.2, 39.7), 16)):
        lab(t_, ll, sz, gc)
    wc = (60, 80, 86)
    lab("ATLANTIC OCEAN", (-9.5, 46.0), 24, wc); lab("MEDITERRANEAN SEA", (17.5, 35.2), 24, wc)
    return base
BASE = build_base()
_a = np.zeros((H, W, 3), np.uint8); _g = np.linspace(0, 1, H)[:, None]
_a[..., 0] = 9 - 5 * _g; _a[..., 1] = 13 - 7 * _g; _a[..., 2] = 22 - 11 * _g
BG = Image.fromarray(_a)
FADE = Image.fromarray(np.tile(np.clip((1200 - np.arange(PH)) / 200.0, 0, 1)[:, None] * 255, (1, W)).astype(np.uint8))
_ta = np.zeros((PH, W, 4), np.uint8); _ta[..., 3] = (np.clip(1 - np.arange(PH) / 360.0, 0, 1) * 185)[:, None]
TOPSHADE = Image.fromarray(_ta)
yy_, xx_ = np.mgrid[0:PH, 0:W]; rr_ = np.sqrt(((xx_ - 540) / 700.0) ** 2 + ((yy_ - 600) / 760.0) ** 2)
VIG = Image.fromarray((np.clip(rr_ - 0.55, 0, 1) * 150).astype(np.uint8))   # alpha for dark corners
BLACK = Image.new("RGB", (W, PH), (8, 6, 4))

# ---------------- helpers ----------------
def fit(d, text, font, maxw, size):
    while size > 20 and d.textlength(text, font=F(font, size)) > maxw: size -= 2
    return F(font, size)
def txt(d, xy, s, font, size, fill, anchor="mm", stroke=0, maxw=None):
    f = F(font, size) if maxw is None else fit(d, s, font, maxw, size)
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))
def typed(s, t0, t1, t):
    p = clamp((t - t0) / (t1 - t0), 0, 1); n = int(len(s) * p)
    return s[:n] + ("_" if 0 < p < 1 and int(t * 8) % 2 == 0 else "")
def plate(ov, box, fill, r=18): ImageDraw.Draw(ov).rounded_rectangle(box, r, fill=fill)
def rings(od, cx, cy, t, period, rmax, col, w=5, n=3):
    for k in range(n):
        ph = ((t / period) + k / n) % 1.0; r = ph * rmax; a = int(clamp(1 - ph, 0, 1) * col[3])
        od.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col[:3] + (a,), width=w)
def paper(w, h, lines, size=30, head=None, rot=0.0, alpha=1.0, n=None, headcol=RED, foot=None, lh=None, stamp=None):
    """Typed paper card -> RGBA image (with shadow). lines: list of (text, color)."""
    pad = 50
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, w - 1, h - 1], 10, fill=PAPER + (255,), outline=(150, 130, 96, 255), width=3)
    y = 34
    if head: cd.text((24, y), head, font=F(MONOB, int(size * 0.8)), fill=headcol, anchor="lm"); y += int(size * 1.35)
    lh = lh or int(size * 1.45); left = n if n is not None else 10 ** 6
    for s, col in lines:
        cd.text((24, y), s[:max(0, left)], font=F(MONOB, size), fill=col, anchor="lm"); left -= len(s); y += lh
    if foot: cd.text((24, h - 22), foot, font=F(MONO, int(size * 0.62)), fill=(115, 100, 78), anchor="lm")
    if stamp:
        st = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([w * 0.12, h * 0.38, w * 0.88, h * 0.62], 8, outline=(180, 30, 25, 215), width=7)
        sd.text((w / 2, h / 2), stamp, font=F(MONOB, int(size * 1.15)), fill=(180, 30, 25, 215), anchor="mm")
        st = st.rotate(-9, resample=Image.BICUBIC); card.alpha_composite(st)
    sh = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([30, 38, w + 30, h + 38], 10, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(10)); sh.alpha_composite(card, (30, 30))
    sh = sh.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1: sh.putalpha(sh.split()[3].point(lambda v: int(v * alpha)))
    return sh
def put(ov, img, cx, cy): ov.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))
def tag(ov, xy, text, size=28, rot=-2, alpha=1.0, col=INK):
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    w = int(d0.textlength(text, font=F(MONOB, size))) + 36; h = int(size * 1.9)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rectangle([0, 0, w - 1, h - 1], fill=PAPER + (255,), outline=(150, 130, 96, 255), width=3)
    cd.text((w / 2, h / 2), text, font=F(MONOB, size), fill=col, anchor="mm")
    sh = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([20, 26, w + 20, h + 26], fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(6)); sh.alpha_composite(card, (20, 20)); sh = sh.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1: sh.putalpha(sh.split()[3].point(lambda v: int(v * alpha)))
    put(ov, sh, xy[0], xy[1])
def marker(od, x, y, t, col=RED, rmax=70):
    rings(od, x, y, t, 1.6, rmax, col + (220,), 5, 2)
    od.ellipse([x - 11, y - 11, x + 11, y + 11], fill=col + (255,), outline=(255, 255, 255, 255), width=3)
def dashed(od, pts, prog, col, w=8, dash=26, gap=16):
    seg = [math.dist(a, b) for a, b in zip(pts[:-1], pts[1:])]; tot = sum(seg); lim = tot * clamp(prog, 0, 1)
    pos = 0.0; draw = True; run = 0.0; cur = None
    d = 0.0
    for (a, b), s in zip(zip(pts[:-1], pts[1:]), seg):
        u0 = 0.0
        while u0 < s and d < lim:
            step = min((dash if draw else gap) - run, s - u0, lim - d)
            if draw:
                p0 = (lerp(a[0], b[0], u0 / s), lerp(a[1], b[1], u0 / s)); p1 = (lerp(a[0], b[0], (u0 + step) / s), lerp(a[1], b[1], (u0 + step) / s))
                od.line([p0, p1], fill=col, width=w)
            u0 += step; d += step; run += step
            if run >= (dash if draw else gap) - 1e-6: run = 0.0; draw = not draw
    if prog > 0.02:
        x, y, ang = path_pos(pts, clamp(prog, 0, 1)); hl = 30
        od.polygon([(x + math.cos(ang) * hl, y + math.sin(ang) * hl), (x + math.cos(ang + 2.6) * hl * 0.8, y + math.sin(ang + 2.6) * hl * 0.8),
                    (x + math.cos(ang - 2.6) * hl * 0.8, y + math.sin(ang - 2.6) * hl * 0.8)], fill=col)
def sub(od, x, y, ang, zz):
    c, s = math.cos(ang), math.sin(ang); Ls, Ws = 70 * zz, 17 * zz
    pts = [(Ls / 2, 0), (Ls / 2 - 12 * zz, -Ws / 2), (-Ls / 2, -Ws / 2), (-Ls / 2, Ws / 2), (Ls / 2 - 12 * zz, Ws / 2)]
    od.polygon([(x + px * c - py * s, y + px * s + py * c) for px, py in pts], fill=(28, 30, 36, 255), outline=(255, 255, 255, 255))
    tw = [(-4 * zz, -Ws * 0.9), (14 * zz, -Ws * 0.9), (14 * zz, Ws * 0.9), (-4 * zz, Ws * 0.9)]
    od.polygon([(x + px * c - py * s, y + px * s + py * c) for px, py in tw], fill=(60, 64, 72, 255), outline=(255, 255, 255, 255))

# ---------------- camera ----------------
KF = [(SC[1], 560, 640, 1.0), (SC[2] - 0.3, 660, 800, 1.35), (T[4], 330, 540, 1.0), (E_[5], 420, 560, 1.0), (T[6] + 0.2, 600, 600, 1.0),
      (E_[6], 620, 640, 1.0), (T[7], 640, 850, 1.5), (T[8] + 0.4, 700, 880, 2.0), (SC[4], 700, 880, 2.0)]
def cam(t):
    if t <= KF[0][0]: return KF[0][1:]
    for (a, x0, y0, z0), (b, x1, y1, z1) in zip(KF[:-1], KF[1:]):
        if a <= t < b:
            u = ease((t - a) / (b - a)); return (lerp(x0, x1, u), lerp(y0, y1, u), lerp(z0, z1, u))
    return KF[-1][1:]
def crop_map(cx, cy, zz):
    vw, vh = 1080 / zz, PH / zz
    x0 = clamp(cx - vw / 2, 0, BW - vw); y0 = clamp(cy - vh / 2, 0, 1200 - vh)
    img = BASE.crop((int(x0 * S), int(y0 * S), int((x0 + vw) * S), int((y0 + vh) * S))).resize((W, PH), Image.BILINEAR)
    return img, x0, y0

def finish(p, t, head=None):
    p = Image.alpha_composite(p.convert("RGBA"), TOPSHADE)
    p = Image.composite(BLACK, p.convert("RGB"), VIG)
    d = ImageDraw.Draw(p)
    if head: txt(d, (540, 190), head, MONOB, 58, WHITE, stroke=4)
    return p

# ---------------- scenes ----------------
def scene_hook(t):
    img, x0, y0 = crop_map(300, 830, 2.1)
    p = img.convert("RGBA"); ov = Image.new("RGBA", (W, PH), (0, 0, 0, 160)); od = ImageDraw.Draw(ov)
    X, Y = (HUELVA[0] - x0) * 2.1, (HUELVA[1] - y0) * 2.1
    p = Image.alpha_composite(p, ov); ov = Image.new("RGBA", (W, PH), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    marker(od, X, Y, t, RED, 90)
    p = Image.alpha_composite(p, ov); d = ImageDraw.Draw(p)
    k0 = 1 + 0.16 * (1 - ease(t / 0.22))
    txt(d, (540, 250), typed("HUELVA, SPAIN · 30 APRIL 1943", 0.1, 1.0, t), MONOB, 42, (225, 215, 190), maxw=900)
    txt(d, (540, 420), "THEY FLOATED", SER, int(110 * k0), WHITE, stroke=4, maxw=940)
    txt(d, (540, 550), "A DEAD MAN", SER, int(110 * k0), RED if False else (235, 80, 66), stroke=4, maxw=940)
    txt(d, (540, 680), "ONTO A BEACH", SER, int(110 * k0), WHITE, stroke=4, maxw=940)
    txt(d, (540, 830), "TO FOOL HITLER", SB, int(80 * k0), GOLD, stroke=4, maxw=940)
    return finish(p.convert("RGB"), t)

def hdr_for(t):
    if t < T[4]: return "SPRING 1943"
    if t < T[7]: return "30 APRIL 1943" if t < T[6] else "APRIL 1943"
    return "JULY 1943"
def scene_map(t, fi):
    cx, cy, zz = cam(t); img, x0, y0 = crop_map(cx, cy, zz)
    tp = lambda x, y: ((x - x0) * zz, (y - y0) * zz); tl = lambda pts: [tp(*q) for q in pts]
    ov = Image.new("RGBA", (W, PH), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    # Sicily marker (from the start of the map section, persists)
    sX, sY = tp(*SIC)
    marker(od, sX, sY, t, RED, 80 * zz)
    if t < T[2]:
        a = ease((t - SC[1] - 0.6) / 0.4)
        if a > 0: tag(ov, (sX - 60, sY + 120), "SICILY: THE TARGET", 28, -2, a)
        if t > T[1] + 2.6: tag(ov, (sX + 20, sY - 130), "…AND EVERYONE KNEW", 26, 2, ease((t - T[1] - 2.6) / 0.4))
    # submarine run
    if t >= T[4]:
        pr = ease((t - T[4] - 0.2) / (durs[4] - 0.4))
        pts = SUB_PATH
        dashed(od, tl(pts), pr, (150, 30, 25, 255), 7)
        x, y, ang = path_pos(pts, pr); X, Y = tp(x, y); sub(od, X, Y, ang, zz)
        hX, hY = tp(*HUELVA)
        if pr > 0.97 or t > E_[4]:
            marker(od, hX, hY, t, RED, 70)
            tag(ov, (hX + 150, hY + 70), "HUELVA, SPAIN", 28, -3, ease((t - T[4] - durs[4] * 0.8) / 0.4))
    # beat 5: spain neutral + letters travel to Germany
    if t >= T[5]:
        k = t - T[5]
        mX, mY = tp(*proj(-3.6, 41.5))
        tag(ov, (mX + 40, mY - 40), "SPAIN: NEUTRAL", 26, 2, ease(k / 0.4))
        if k > 1.6:
            tag(ov, (tp(*HUELVA)[0] + 200, tp(*HUELVA)[1] - 90), "GERMAN AGENTS", 26, -2, ease((k - 1.6) / 0.4))
        if k > 2.8:
            pr = ease((k - 2.8) / 2.2)
            line = [HUELVA, proj(-1.5, 44.0), BER]
            dashed(od, tl(line), pr, (235, 200, 60, 255), 7)
            if pr > 0.9: tag(ov, tp(BER[0] + 20, BER[1] - 50), "READ + PHOTOGRAPHED", 24, 2, ease((pr - 0.9) / 0.1))
    # beat 6: reinforcements to Greece and Sardinia
    if t >= T[6]:
        k = t - T[6]
        for tgt, dl in ((GRE, 0.0), (SAR, 0.5)):
            pr = ease((k - dl) / 1.6)
            dashed(od, tl([BER, tgt]), pr, (190, 40, 32, 255), 9)
        if k > 1.8:
            a = ease((k - 1.8) / 0.4)
            gX, gY = tp(*GRE); tag(ov, (gX - 20, gY + 90), "GREECE", 26, -3, a); tag(ov, (gX - 50, gY + 150), "ROMMEL SENT HERE", 24, 2, a)
            rX, rY = tp(*SAR); tag(ov, (rX - 110, rY - 40), "SARDINIA", 26, 3, a)
    # beat 7: landing
    if t >= T[7]:
        k = t - T[7]
        for src_ in (LIB, TUN):
            dashed(od, tl([src_, SIC]), ease(k / 1.2), (30, 90, 160, 255), 10)
        n = int(160000 * (1 - (1 - clamp((k - 0.2) / 1.6, 0, 1)) ** 3))
        plate(ov, (60, 960, 1020, 1070), (20, 16, 12, 215), 16)
        d2 = ImageDraw.Draw(ov); txt(d2, (540, 1015), f"~{n:,} ALLIED TROOPS", MONOB, 58, (255, 232, 140, 255), maxw=900)
    if t >= T[8] + 0.6:
        a = ease((t - T[8] - 0.6) / 0.4)
        plate(ov, (60, 420, 1020, 560), (20, 16, 12, int(215 * a)), 16)
        d2 = ImageDraw.Draw(ov)
        txt(d2, (540, 465), "SICILY FELL FASTER THAN PREDICTED", MONOB, 40, (255, 255, 255, int(255 * a)), maxw=900)
        txt(d2, (540, 520), "(full effect of the hoax is unknown)", MONO, 30, (210, 200, 180, int(255 * a)), maxw=900)
    p = Image.alpha_composite(img.convert("RGBA"), ov)
    return finish(p, t, typed(hdr_for(t), SC[1], SC[1] + 0.9, t) if t < T[4] else typed(hdr_for(t), T[4], T[4] + 0.9, t) if t < T[7] else hdr_for(t))

def desk(t):
    img, _, _ = crop_map(600, 600, 1.0)
    img = img.filter(ImageFilter.GaussianBlur(14)); return Image.blend(img.convert("RGB"), Image.new("RGB", (W, PH), (30, 22, 16)), 0.78)
def scene_dossier(t, fi):
    tt = t - T[2]
    p = desk(t).convert("RGBA"); ov = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    if t < T[3] - 0.1:
        s = ease(tt / 0.4); k = durs[2]
        card = paper(840, 470, [("LONDON, JANUARY 1943", INK), ("", INK), ("A homeless Welsh", INK), ("labourer.", INK), ("Died after eating", INK), ("rat poison.", (150, 30, 25))],
                     size=44, head="THE BODY", rot=-2.5, n=int(120 * clamp((tt - 0.3) / (k - 0.6), 0, 1)), foot="Sources: NPR · History.com")
        put(ov, card, 540, 650 + (1 - s) * 500)
    else:
        k = t - T[3]
        items = [("ID CARD", ["Maj. William Martin", "Royal Marines"], -4, (290, 470)), ("PHOTO", ["of an invented", "fiancée, \"Pam\""], 3, (790, 470)),
                 ("2 LOVE LETTERS", ["from \"Pam\""], -2, (290, 700)), ("RING RECEIPT", ["Bond Street", "jeweller"], 4, (790, 700)),
                 ("THEATRE STUBS", ["London, the night", "before"], 3, (290, 930)), ("BANK NOTICE", ["an overdraft"], -3, (790, 930))]
        for i, (hd, ls, rot, (x, y)) in enumerate(items):
            a0 = 0.8 + i * 0.7
            if k >= a0:
                s = ease((k - a0) / 0.3)
                c = paper(480, 210, [(l, INK) for l in ls], size=32, head=hd, rot=rot, alpha=s, lh=40, stamp="FICTION" if i == 0 else None)
                put(ov, c, x, y - (1 - s) * 40)
        if k > durs[3] * 0.56:
            s = ease((k - durs[3] * 0.56) / 0.4)
            ov = Image.alpha_composite(ov, Image.new("RGBA", (W, PH), (0, 0, 0, int(150 * s))))
            card = paper(900, 560, [("Next targets:", INK), ("GREECE + SARDINIA", (150, 30, 25)), ("", INK), ("Sicily?", INK), ("Only a feint.", INK)], size=50,
                         head="THE FAKE LETTERS (paraphrased)", rot=-1.5, n=int(90 * clamp((k - durs[3] * 0.62) / 1.6, 0, 1)), foot="Sources: IWM · Wikipedia", stamp="FAKE" if k > durs[3] * 0.9 else None)
            put(ov, card, 540, 700 + (1 - s) * 400)
    p = Image.alpha_composite(p, ov)
    d = ImageDraw.Draw(p)
    txt(d, (540, 150), "OPERATION MINCEMEAT", MONOB, 50, (225, 215, 190), stroke=3, maxw=900)
    txt(d, (40, 1168), "Illustrated documents, not real photos", SN, 24, (170, 160, 140), anchor="lm")
    return finish(p.convert("RGB"), t)

def scene_end(t, fi):
    tt = t - T[9]
    p = desk(t).convert("RGBA"); ov = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    s = ease(tt / 0.4)
    card = paper(900, 640, [("Glyndwr Michael", INK), ("", INK), ("Named publicly: 1996", INK), ("(other candidates exist)", (110, 96, 74)), ("", INK), ("Buried in Huelva, Spain", INK), ("under another man's name", (150, 30, 25))],
                 size=44, head="OFFICIALLY IDENTIFIED AS", rot=-1.8, n=int(150 * clamp((tt - 0.2) / 3.2, 0, 1)), foot="Sources: Wikipedia · Mental Floss")
    put(ov, card, 540, 560 + (1 - s) * 300)
    p = Image.alpha_composite(p, ov); d = ImageDraw.Draw(p)
    if tt > 3.6:
        a = int(255 * ease((tt - 3.6) / 0.4))
        txt(d, (540, 1020), "FOLLOW FOR HISTORY", SB, 56, (255, 255, 255, a), maxw=900)
        txt(d, (540, 1095), "THEY NEVER TAUGHT YOU", SB, 56, (255, 200, 60, a), maxw=900)
    return finish(p.convert("RGB"), t)

SRC = [(0, "Sources: Wikipedia · National WWII Museum"), (SC[1], "Source: National WWII Museum"), (SC[2], "Sources: NPR · History.com"),
       (T[3], "Sources: Imperial War Museums · Wikipedia"), (SC[3], "Source: History.co.uk"), (T[5], "Sources: Wikipedia · Forces News"),
       (T[6], "Sources: Wikipedia · History.co.uk"), (T[7], "Source: History.com"), (T[8], "Source: Wikipedia"), (SC[4], "Sources: Wikipedia · Mental Floss")]
def compose(panel, t):
    fr = BG.copy(); fr.paste(panel, (0, 0), FADE); d = ImageDraw.Draw(fr)
    for a, b, s in CH:
        if a <= t < b:
            k = clamp(1 - (t - a) / 0.09, 0, 1); base = 88 * (1 + 0.14 * k)
            col = GOLD if any(c.isdigit() for c in s) else WHITE
            d.text((540, 1330), s, font=fit(d, s, SB, 880, base), fill=col, anchor="mm", stroke_width=11, stroke_fill=(0, 0, 0))
    src = ""
    for a, s in SRC:
        if t >= a: src = s
    if src: d.text((540, 1455), src, font=F(SN, 28), fill=(165, 172, 184), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    d.rectangle([90, 1500, 90 + int(740 * clamp(t / L, 0, 1)), 1506], fill=(255, 200, 60))
    return fr
def frame(t, fi=None):
    fi = int(round(t * FPS)) if fi is None else fi
    if t < SC[1]: panel = scene_hook(t)
    elif t < SC[2]: panel = scene_map(t, fi)
    elif t < SC[3]: panel = scene_dossier(t, fi)
    elif t < SC[4]: panel = scene_map(t, fi)
    else: panel = scene_end(t, fi)
    return compose(panel, t)

def build_audio(path):
    import soundfile as sf
    wavs = np.load("work/wavs.npy", allow_pickle=True)
    n = int((L + 0.5) * SR); mix = np.zeros(n, np.float32); voice = np.zeros(n, np.float32)
    for i, w in enumerate(wavs):
        s = int(T[i] * SR); voice[s:s + len(w)] += w.astype(np.float32)
    voice *= 0.85 / np.abs(voice).max()
    tt = np.arange(n) / SR; rng = np.random.default_rng(7)
    drone = (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * 82.4 * tt + 1) + 0.35 * np.sin(2 * np.pi * 65.4 * tt + 2)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * tt))
    noise = np.convolve(rng.standard_normal(n), np.ones(400) / 400, mode="same")
    drone = (drone * 0.5 + noise * 3.0).astype(np.float32)
    env = np.clip(tt / 1.5, 0, 1) * np.clip((L + 0.3 - tt) / 1.2, 0, 1)
    mix += drone * env * 0.055
    def thud(at, f0=95, amp=0.35, dur=0.45):
        s = int(at * SR); m = int(dur * SR); x = np.arange(m) / SR
        mix[s:s + m] += (np.sin(2 * np.pi * (f0 - 45 * x) * x) * np.exp(-x * 9) * amp).astype(np.float32)
    def click(at, amp=0.12):
        s = int(at * SR); m = int(0.015 * SR)
        mix[s:s + m] += (rng.standard_normal(m) * np.exp(-np.arange(m) / (0.004 * SR)) * amp).astype(np.float32)
    thud(T[2] + 0.05)                                   # body card lands
    for i in range(6): click(T[3] + 0.8 + i * 0.7 + 0.05)
    thud(T[3] + durs[3] * 0.56, 80, 0.4); thud(T[3] + durs[3] * 0.9, 120, 0.5, 0.3)  # letter card + FAKE stamp
    s = int(T[4] * SR); m = int(1.4 * SR); x = np.arange(m) / SR   # sonar ping
    mix[s:s + m] += (np.sin(2 * np.pi * 1250 * x) * np.exp(-x * 3.2) * 0.12).astype(np.float32)
    s = int(T[7] * SR); m = int(3.0 * SR); x = np.arange(m) / SR   # landing swell
    sw = np.convolve(rng.standard_normal(m), np.ones(60) / 60, mode="same") * np.sin(np.pi * clamp(1, 0, 1) * x / 3.0)
    mix[s:s + m] += (sw * 1.6 * 0.5).astype(np.float32)
    thud(T[9] + 0.1, 70, 0.3)
    out = np.tanh(mix + voice) * 0.95
    sf.write(path, out[: int(L * SR)], SR)

def render_chunk(args):
    a, b, out = args; tmp = out + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-f", "mp4", tmp], stdin=subprocess.PIPE)
    for fi in range(a, b): p.stdin.write(frame(fi / FPS, fi).tobytes())
    p.stdin.close(); rc = p.wait()
    if rc == 0: os.rename(tmp, out)
    return rc

if __name__ == "__main__":
    mode = sys.argv[1]
    print("T", [round(x, 2) for x in T], "L", L, "SC", [round(x, 2) for x in SC])
    if mode == "sheet":
        times = [0.0, 1.9, T[1] + 2.5, T[2] + 2.5, T[3] + 4.0, T[3] + 7.5, T[4] + 2.0, T[5] + 5.0, T[6] + 3.0, T[7] + 3.0, T[8] + 4.0, T[9] + 5.0]
        os.makedirs("work/sheet", exist_ok=True)
        for k, tm in enumerate(times): frame(tm).save(f"work/sheet/f{k:02d}.png")
        ims = [Image.open(f"work/sheet/f{k:02d}.png").resize((360, 640)) for k in range(len(times))]
        sh = Image.new("RGB", (360 * 6, 640 * 2))
        for k, im in enumerate(ims): sh.paste(im, ((k % 6) * 360, (k // 6) * 640))
        sh.save("work/sheet.png"); print("sheet ok")
    elif mode == "audio": build_audio("work/mix.wav"); print("audio ok")
    elif mode == "render":
        os.makedirs("work/chunks", exist_ok=True); step = 150; jobs = []
        for k, a in enumerate(range(0, NF, step)): jobs.append((a, min(NF, a + step), f"work/chunks/c{k:03d}.mp4"))
        t0 = time.time()
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as pool: rcs = pool.map(render_chunk, jobs, chunksize=1)
        print("rcs", set(rcs), "secs", round(time.time() - t0))
        with open("work/list.txt", "w") as f:
            for j in jobs: f.write(f"file '{os.path.abspath(j[2])}'\n")
