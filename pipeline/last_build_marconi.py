"""Marconi 1901 short: PIL frame renderer. usage: python3 build.py sheet | render"""
import sys, json, math, random, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance
import soundfile as sf
sys.path.insert(0, os.path.dirname(__file__)); from photos import photo_card

W, H, FPS = 1080, 1920, 30
D = os.path.dirname(os.path.abspath(__file__))
G = "/usr/share/fonts/truetype/google-fonts/ofl/"
F = lambda n, s: ImageFont.truetype(G + n, s)
ANTON = "anton/Anton-Regular.ttf"; TYPE = "anonymouspro/AnonymousPro-Bold.ttf"; SERIF = "crimsontext/CrimsonText-SemiBold.ttf"; CARDO = "cardo/Cardo-Regular.ttf"; BLACK = "firasans/FiraSans-Black.ttf"
BG = (14, 17, 26); AMBER = (255, 196, 64); RED = (222, 58, 46); PAPER = (238, 226, 196); INK = (40, 30, 22)
meta = json.load(open(D + "/work/meta.json")); S = meta["starts"]; DUR = [s + d for s, d in zip(S, meta["durs"])]
TOTAL = meta["total"] + 0.35
BEATS = [l.strip().strip('",') for l in open(D + "/audio.py").read().split("BEATS=[")[1].split("]")[0].strip().splitlines() if l.strip()]
voice, sr = sf.read(D + "/work/voice.wav")

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def spring(x):
    if x <= 0: return 0.0
    return 1 - math.exp(-7 * x) * math.cos(11 * x)

# ---------- assets ----------
def sepia(im, lo=(20, 14, 9), hi=(246, 232, 202)):
    return ImageOps.colorize(ImageOps.grayscale(im), lo, hi)
PH = {k: Image.open(D + "/ph/" + k + ".jpg").convert("RGB") for k in ["mnfld", "poldhu_ant", "poldhu_st"]}
CR = "Photo: Wikimedia Commons, public domain"
CARD = {
    "kite": photo_card(PH["mnfld"], w=900, caption="Raising a kite aerial, Signal Hill, 1901", credit=CR, rot=-2.5),
    "ant": photo_card(PH["poldhu_ant"], w=880, caption="Poldhu aerials, Cornwall, c.1901", credit=CR, rot=2.2),
    "st": photo_card(PH["poldhu_st"], w=860, caption="Poldhu station, Cornwall, 1900", credit=CR, rot=-1.8),
}
def bg_from(im, dark=0.35, blur=18):
    b = ImageOps.fit(sepia(im), (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
    return ImageEnhance.Brightness(b).enhance(dark)
BGS = {k: bg_from(v) for k, v in PH.items()}
KITE_FULL = sepia(PH["mnfld"])
CLIPS = {c: [Image.open(f"{D}/clips/{c}/{i:03d}.png").convert("L") for i in range(1, 80)] for c in ["f1", "f2", "f3"]}
FOOT_CR = 'Footage: "Telephone and Telegraph" (1946), Prelinger Archives, public domain. Illustrative, not from 1901'

rng = np.random.default_rng(7)
GRAIN = [Image.fromarray((rng.normal(128, 26, (H // 2, W // 2))).clip(0, 255).astype(np.uint8)).resize((W, H)) for _ in range(6)]
yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
VIG = Image.fromarray((np.clip(1 - (r - 0.55) * 1.2, 0.25, 1) * 255).astype(np.uint8))

# ---------- map ----------
world = json.load(open(D + "/world.json"))
LON0, LON1, LAT0, LAT1 = -75, 8, 36, 64
MX0, MY0, MX1, MY1 = 60, 520, 1020, 1180
def proj(lon, lat):
    return (MX0 + (lon - LON0) / (LON1 - LON0) * (MX1 - MX0), MY1 - (lat - LAT0) / (LAT1 - LAT0) * (MY1 - MY0))
def make_map():
    im = Image.new("RGB", (W, H), (22, 34, 44)); d = ImageDraw.Draw(im)
    d.rectangle([MX0, MY0, MX1, MY1], fill=(34, 52, 62))
    for ft in world["features"]:
        g = ft["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in polys:
            pts = [proj(x, y) for x, y in p[0]]
            d.polygon(pts, fill=(196, 178, 140), outline=(120, 100, 72))
    for lat in range(40, 64, 10):
        d.line([proj(LON0, lat), proj(LON1, lat)], fill=(70, 92, 100), width=1)
    for lon in range(-70, 10, 20):
        d.line([proj(lon, LAT0), proj(lon, LAT1)], fill=(70, 92, 100), width=1)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([MX0, MY0, MX1, MY1], fill=255)
    out = Image.new("RGB", (W, H), BG); out.paste(im, (0, 0), m)
    d = ImageDraw.Draw(out); d.rectangle([MX0, MY0, MX1, MY1], outline=(200, 180, 140), width=4)
    d.text((MX0 + 470, MY1 - 110), "ATLANTIC OCEAN", font=F(SERIF, 38), fill=(150, 175, 180), anchor="mm")
    return out
MAP = make_map()
POL = proj(-5.26, 50.03); SIG = proj(-52.68, 47.57)

# ---------- helpers ----------
def text_center(d, xy, s, font, fill=(255, 255, 255), stroke=6, sc=(0, 0, 0)):
    d.text(xy, s, font=font, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sc)
def paste_rot(base, im, cx, cy, scale=1.0, rot=0.0):
    if scale != 1.0: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def slam(base, s, y, size, t, t0, color=(255, 255, 255), font=ANTON):
    k = spring((t - t0) * 1.8) if t >= t0 else 0
    if t < t0: return
    sc = 1.6 - 0.6 * k
    lay = Image.new("RGBA", (W, size * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    text_center(d, (W / 2, size), s, F(font, size), fill=color, stroke=max(4, size // 14))
    paste_rot(base, lay, W / 2, y, scale=sc)
def clipping(outlet, date, headline, body_pre, hl, hl_col, src, rot):
    w, h = 900, 640; c = Image.new("RGBA", (w, h), (243, 236, 214, 255)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, w - 1, h - 1], outline=(160, 145, 110), width=3)
    d.text((40, 36), outline_txt(outlet), font=F(BLACK, 34), fill=(30, 26, 22))
    d.text((w - 40, 44), date, font=F(TYPE, 28), fill=(90, 80, 64), anchor="ra")
    d.line([40, 92, w - 40, 92], fill=(30, 26, 22), width=3)
    y = 116
    for line in wrap(headline, F(SERIF, 56), w - 80):
        d.text((40, y), line, font=F(SERIF, 56), fill=(20, 18, 16)); y += 64
    y += 16
    for line in wrap(body_pre, F(CARDO, 32), w - 80):
        d.text((40, y), line, font=F(CARDO, 32), fill=(60, 52, 44)); y += 42
    y += 6
    for line in wrap(hl, F(SERIF, 42), w - 90):
        bb = d.textbbox((40, y), line, font=F(SERIF, 42)); d.rectangle([bb[0] - 8, bb[1] - 4, bb[2] + 8, bb[3] + 8], fill=hl_col)
        d.text((40, y), line, font=F(SERIF, 42), fill=(20, 16, 12)); y += 56
    d.text((40, h - 46), "Source: " + src, font=F(TYPE, 26), fill=(110, 98, 80))
    sh = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([40, 52, w + 40, h + 52], fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(14)); sh.alpha_composite(c, (40, 40))
    return sh.rotate(rot, expand=True, resample=Image.BICUBIC)
def outline_txt(s): return s
def wrap(s, font, maxw):
    words = s.split(); lines = []; cur = ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if font.getlength(t) <= maxw: cur = t
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines
REF1 = clipping("ETHW · IEEE MILESTONE", "IEEE Milestone, 1985", "Reception of Transatlantic Radio Signals, 1901",
                "Engineering and Technology History Wiki:", "“the only witness was George Kemp, hardly an impartial observer”", (255, 214, 70), "ethw.org", 2.0)
REF2 = clipping("WSHU", "Dec 14, 2015", "So What Did Marconi Hear?",
                "Dr. John Belrose, Communications Research Centre in Canada, IEEE analysis, 1995:", "the success would have been “impossible.”", (240, 110, 90), "wshu.org", -2.2)
def quote_card():
    w, h = 900, 520; c = Image.new("RGBA", (w, h), (236, 228, 205, 255)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, w - 1, h - 1], outline=(150, 130, 96), width=3)
    d.text((44, 40), "DEC 12, 1901 · SIGNAL HILL", font=F(TYPE, 30), fill=(120, 60, 40))
    y = 130
    for line in wrap("“Can you hear anything, Mr Kemp?”", F(SERIF, 76), w - 88):
        d.text((44, y), line, font=F(SERIF, 76), fill=(24, 20, 16)); y += 92
    d.text((44, h - 110), "Words attributed to Marconi, handing over the earpiece.", font=F(CARDO, 28), fill=(80, 70, 56))
    d.text((44, h - 62), "Source: History of Science Museum, Oxford", font=F(TYPE, 24), fill=(110, 98, 80))
    sh = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([40, 52, w + 40, h + 52], fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(14)); sh.alpha_composite(c, (40, 40)); return sh.rotate(1.5, expand=True, resample=Image.BICUBIC)
QUOTE = quote_card()
def later_card():
    w, h = 900, 560; c = Image.new("RGBA", (w, h), (240, 232, 210, 255)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, w - 1, h - 1], outline=(150, 130, 96), width=3)
    d.text((44, 40), "TWO MONTHS LATER", font=F(ANTON, 84), fill=(26, 22, 18))
    for i, line in enumerate(["Signals strong enough to", "print on a Morse inker,", "in front of witnesses."]):
        d.text((44, 170 + i * 58), line, font=F(SERIF, 50), fill=(40, 34, 28))
    d.rectangle([0, 400, w, 470], fill=(250, 246, 232)); d.line([0, 400, w, 400], fill=(180, 165, 130), width=2); d.line([0, 470, w, 470], fill=(180, 165, 130), width=2)
    d.text((44, h - 50), "Source: ETHW; History of Science Museum, Oxford", font=F(TYPE, 24), fill=(110, 98, 80))
    return c
LATER = later_card()

def footage(base, clip, t, t0, label):
    i = min(78, int((t - t0) * FPS)); fr = CLIPS[clip][i]
    b = ImageOps.fit(fr, (W, H)).filter(ImageFilter.GaussianBlur(16)); b = ImageEnhance.Brightness(sepia(b)).enhance(0.4)
    base.paste(b.convert("RGBA"), (0, 0))
    z = 1.0 + 0.06 * (t - t0); fw = int(1000 * z); fh = int(750 * z)
    f = sepia(fr.resize((fw, fh), Image.LANCZOS)).crop(((fw - 1000) // 2, (fh - 750) // 2, (fw - 1000) // 2 + 1000, (fh - 750) // 2 + 750))
    base.paste(f.convert("RGBA"), (40, 470))
    d = ImageDraw.Draw(base); d.rectangle([40, 470, 1040, 1220], outline=(230, 215, 180), width=5)
    for k in range(0, 1000, 48):
        d.rectangle([52 + k, 446, 76 + k, 460], fill=(60, 54, 44)); d.rectangle([52 + k, 1230, 76 + k, 1244], fill=(60, 54, 44))
    for j, ln in enumerate(wrap(FOOT_CR, F(TYPE, 22), 980)):
        d.text((48, 1254 + j * 26), ln, font=F(TYPE, 22), fill=(220, 205, 170))

def photo_scene(base, key, t, t0, t1, bgk, cy=900, z0=0.96, z1=1.06):
    base.paste(BGS[bgk].convert("RGBA"), (0, 0))
    p = (t - t0) / max(0.01, t1 - t0); k = spring((t - t0) * 1.6)
    paste_rot(base, CARD[key], W / 2, cy + (1 - k) * 260, scale=z0 + (z1 - z0) * p)

def stamp(base, s, cx, cy, t, t0, rot=-12, color=RED):
    if t < t0: return
    k = spring((t - t0) * 2.2); sc = 2.2 - 1.2 * k
    f = F(BLACK, 92); tw = int(f.getlength(s)) + 60
    lay = Image.new("RGBA", (tw, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([6, 6, tw - 6, 144], outline=color + (230,), width=10)
    d.text((tw / 2, 77), s, font=f, fill=color + (230,), anchor="mm")
    paste_rot(base, lay, cx, cy, scale=sc, rot=rot)

def waveform(base, t, y=1500, big=False):
    d = ImageDraw.Draw(base); n = 44; span = 0.9
    for i in range(n):
        tt = t - span / 2 + i * span / n; a = int(tt * sr); b = int((tt + span / n) * sr)
        v = 0 if a < 0 or b > len(voice) else float(np.sqrt(np.mean(voice[a:b] ** 2)))
        hgt = 6 + min(1, v * 9) * (60 if not big else 220)
        x = 140 + i * 18
        d.rounded_rectangle([x, y - hgt / 2, x + 9, y + hgt / 2], 4, fill=AMBER if not big else (120, 230, 200))

def captions(base, t):
    for bi, (s0, s1) in enumerate(zip(S, DUR)):
        if s0 <= t < s1 + 0.12:
            words = BEATS[bi].replace("Mister", "Mr").replace("nineteen-oh-one", "1901").replace("December twelfth", "December 12").replace("five hundred", "500").split()
            chunks = []; cur = []
            for wd in words:
                cur.append(wd)
                if len(cur) >= 3 or wd.endswith((".", "?", ",")): chunks.append(" ".join(cur)); cur = []
            if cur: chunks.append(" ".join(cur))
            L = [len(c) + 4 for c in chunks]; tot = sum(L); acc = s0
            for c, l in zip(chunks, L):
                e = acc + (s1 - s0) * l / tot
                if acc <= t < e or (c == chunks[-1] and t >= acc):
                    d = ImageDraw.Draw(base); f = F(ANTON, 76)
                    hot = any(k in c.upper() for k in ["TWO MEN", "IMPOSSIBLE", "THREE CLICKS", "DOT", "WITNESS"])
                    lines = wrap(c.upper(), f, 820)
                    for j, ln in enumerate(lines):
                        text_center(d, (W / 2 - 40, 1370 + j * 86 - (len(lines) - 1) * 43), ln, f, fill=AMBER if hot else (255, 255, 255), stroke=7)
                    return
                acc = e

# ---------- timeline ----------
def frame(t):
    base = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(base); shake = (0, 0)
    if t < 2.6:  # HOOK
        base.paste(BGS["mnfld"].convert("RGBA"), (0, 0))
        paste_rot(base, CARD["kite"], W / 2, 860, scale=1.0 + 0.03 * t)
        d = ImageDraw.Draw(base)
        d.rectangle([0, 230, W, 520], fill=(0, 0, 0, 255))
        slam(base, "3 CLICKS.", 310, 120, t, -0.2, color=AMBER)
        slam(base, "ONLY 2 MEN HEARD THEM.", 450, 84, t, -0.2)
        text_center(ImageDraw.Draw(base), (W / 2, 190), "125 YEARS AGO THIS WEEK", F(TYPE, 40), fill=(230, 220, 200), stroke=3)
        if t < 0.25: shake = (random.randint(-14, 14), random.randint(-14, 14))
    elif t < S[1]:  # MAP route
        base.paste(MAP.convert("RGBA"), (0, 0)); d = ImageDraw.Draw(base)
        p = ease((t - 2.6) / 2.2); pts = []
        for i in range(61):
            u = i / 60 * p; x = POL[0] + (SIG[0] - POL[0]) * u; y = POL[1] + (SIG[1] - POL[1]) * u - math.sin(math.pi * u) * 170
            pts.append((x, y))
        if len(pts) > 1: d.line(pts, fill=AMBER, width=9)
        for (x, y), name, anc in [(POL, "POLDHU, CORNWALL", "mm"), (SIG, "SIGNAL HILL, NEWFOUNDLAND", "mm")]:
            d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=RED, outline=(255, 255, 255), width=4)
        d.text((POL[0] - 24, POL[1] + 48), "POLDHU,\nCORNWALL", font=F(BLACK, 34), fill=(255, 255, 255), anchor="ra", align="right", stroke_width=5, stroke_fill=(0, 0, 0))
        d.text((SIG[0] - 30, SIG[1] + 44), "SIGNAL HILL,\nNEWFOUNDLAND", font=F(BLACK, 34), fill=(255, 255, 255), anchor="la", stroke_width=5, stroke_fill=(0, 0, 0))
        if p > 0.95: slam(base, "MORE THAN 2,000 MILES", 400, 74, t, 4.85, color=AMBER)
        d.text((MX0, MY1 + 14), "Map: illustration", font=F(TYPE, 22), fill=(170, 160, 140))
    elif t < S[2]:  # date stamp over kite photo
        photo_scene(base, "kite", t, S[1], S[2], "mnfld", cy=880, z0=1.0, z1=1.08)
        stamp(base, "12 DEC 1901", W / 2 + 150, 520, t, S[1] + 0.35)
        if 0 <= t - (S[1] + 0.35) < 0.15: shake = (random.randint(-12, 12), random.randint(-12, 12))
    elif t < 10.6:  # footage wires
        footage(base, "f1", t, S[2], "")
        slam(base, "500 FT OF WIRE", 380, 110, t, S[2] + 0.5, color=AMBER)
    elif t < S[3]:  # kite zoom crop
        z = 1.0 + 0.25 * (t - 10.6) / (S[3] - 10.6)
        src = KITE_FULL; ch = int(src.height / z); cw = int(ch * 9 / 16); cx = int(src.width * 0.74); cy = src.height // 2
        x0 = min(max(0, cx - cw // 2), src.width - cw); y0 = max(0, cy - ch // 2)
        crop = src.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
        base.paste(crop.convert("RGBA"), (0, 0)); d = ImageDraw.Draw(base)
        d.text((60, 1560), "Detail of the 1901 photo. " + CR, font=F(TYPE, 22), fill=(240, 230, 210), stroke_width=2, stroke_fill=(0, 0, 0))
        slam(base, "THE AERIAL: A KITE", 360, 96, t, 10.75)
    elif t < 13.7:  # Poldhu antenna
        photo_scene(base, "ant", t, S[3], 13.7, "poldhu_ant", cy=860)
        slam(base, "CORNWALL, ENGLAND", 330, 92, t, S[3] + 0.2)
    elif t < S[4]:  # key footage + dots
        footage(base, "f2", t, 13.7, "")
        d = ImageDraw.Draw(base)
        text_center(d, (W / 2 - 180, 360), "S =", F(ANTON, 140), fill=(255, 255, 255))
        for i, td in enumerate([14.25, 14.7, 15.15]):
            if t >= td:
                k = spring((t - td) * 2); rr = 34 * k
                cx = W / 2 - 20 + i * 110
                d.ellipse([cx - rr, 360 - rr, cx + rr, 360 + rr], fill=AMBER)
    elif t < 17.8:  # listening: big waveform with static
        base.paste(BGS["mnfld"].convert("RGBA"), (0, 0)); d = ImageDraw.Draw(base)
        d.rectangle([60, 560, 1020, 1180], fill=(8, 22, 20, 255), outline=(120, 230, 200), width=4)
        pts = []
        for i in range(240):
            x = 80 + i * 3.85; ph = t * 9 + i * 0.35
            y = 870 + math.sin(ph) * 10 + random.gauss(0, 28)
            for c in [0.3, 0.5, 0.7]:
                y -= 120 * math.exp(-((i / 240 - c) ** 2) / 0.0008) * (0.6 + 0.4 * math.sin(t * 5))
            pts.append((x, y))
        d.line(pts, fill=(120, 230, 200), width=4)
        d.text((80, 580), "SIGNAL? OR STATIC?", font=F(TYPE, 36), fill=(120, 230, 200))
        d.text((80, 1190), "Illustration", font=F(TYPE, 22), fill=(170, 200, 190))
        slam(base, "HE SAYS HE HEARD IT", 380, 96, t, 16.1)
    elif t < S[5]:  # quote card
        base.paste(BGS["mnfld"].convert("RGBA"), (0, 0))
        k = spring((t - 17.8) * 1.6); paste_rot(base, QUOTE, W / 2, 860 + (1 - k) * 300, scale=1.0 + 0.02 * (t - 17.8))
    elif t < 22.3:  # tape printer
        footage(base, "f3", t, S[5], "")
        slam(base, "TOO WEAK FOR TAPE", 380, 104, t, S[5] + 0.3, color=RED)
    elif t < S[6]:  # REF 1
        base.paste(BGS["poldhu_st"].convert("RGBA"), (0, 0))
        k = spring((t - 22.3) * 1.6); paste_rot(base, REF1, W / 2, 840 + (1 - k) * 320, scale=1.0 + 0.02 * (t - 22.3))
    elif t < 27.3:  # REF 2
        base.paste(BGS["poldhu_ant"].convert("RGBA"), (0, 0))
        k = spring((t - S[6]) * 1.6); paste_rot(base, REF2, W / 2, 840 + (1 - k) * 320, scale=1.0 + 0.02 * (t - S[6]))
        stamp(base, "IMPOSSIBLE?", W / 2 + 120, 360, t, S[6] + 1.4, rot=8)
        if 0 <= t - (S[6] + 1.4) < 0.15: shake = (random.randint(-12, 12), random.randint(-12, 12))
    elif t < S[7]:  # reasons
        photo_scene(base, "st", t, 27.3, S[7], "poldhu_st", cy=900)
        for i, (s, td) in enumerate([("DAYLIGHT", 27.4), ("STATIC", 27.9), ("A KITE IN THE WIND", 28.4)]):
            slam(base, s, 250 + i * 110, 84, t, td, color=AMBER if i == 0 else (255, 255, 255))
    elif t < 31.4:  # two months later
        base.paste(BGS["poldhu_ant"].convert("RGBA"), (0, 0))
        k = spring((t - S[7]) * 1.6); card = LATER.copy(); dc = ImageDraw.Draw(card)
        n = int((t - S[7]) * 10)
        for i in range(min(n, 18)):
            if i % 4 != 3: dc.ellipse([50 + i * 46, 425, 70 + i * 46, 445], fill=(30, 30, 60))
        paste_rot(base, card, W / 2, 860 + (1 - k) * 300, rot=-1.5)
    else:  # LOOP END
        base.paste(BGS["mnfld"].convert("RGBA"), (0, 0))
        paste_rot(base, CARD["kite"], W / 2, 860, scale=1.03 + 0.03 * (t - 31.4))
        d = ImageDraw.Draw(base); d.rectangle([0, 230, W, 520], fill=(0, 0, 0, 255))
        slam(base, "3 CLICKS.", 310, 120, t, 31.5, color=AMBER)
        slam(base, "ONLY 2 MEN HEARD THEM.", 450, 84, t, 32.3)
        if t > 33.7: text_center(ImageDraw.Draw(base), (W / 2, 1640), "FOLLOW: UNTAUGHT HISTORY", F(BLACK, 40), fill=(255, 255, 255), stroke=4)
    d = ImageDraw.Draw(base)
    captions(base, t)
    waveform(base, t)
    d.text((40, 60), "AI VOICE", font=F(TYPE, 26), fill=(230, 220, 200), stroke_width=2, stroke_fill=(0, 0, 0))
    img = base.convert("RGB")
    g = GRAIN[int(t * FPS) % 6]; img = Image.blend(img, Image.merge("RGB", (g, g, g)), 0.06)
    img = Image.composite(img, Image.new("RGB", (W, H), (0, 0, 0)), VIG)
    if shake != (0, 0): img = img.transform((W, H), Image.AFFINE, (1, 0, shake[0], 0, 1, shake[1]), fillcolor=(0, 0, 0))
    return img

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "sheet":
        ts = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.05, 1.5, 3.5, 5.0, 6.5, 9.3, 11.3, 12.8, 14.9, 16.9, 18.9, 21.0, 23.5, 26.0, 28.3, 30.2, 32.5, 34.4]
        ims = [frame(t).resize((270, 480)) for t in ts]; cols = 6; rows = math.ceil(len(ims) / cols)
        sh = Image.new("RGB", (cols * 270, rows * 480), "white")
        for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sh.save(D + "/work/sheet.png")
    elif mode == "chunk":
        a, b = int(sys.argv[2]), int(sys.argv[3]); random.seed(a)
        p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", f"{D}/work/chunk_{a:05d}.mp4"], stdin=subprocess.PIPE)
        for i in range(a, b): p.stdin.write(frame(i / FPS).tobytes())
        p.stdin.close(); p.wait()
