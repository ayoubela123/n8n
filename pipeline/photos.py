"""Public-domain photo helpers for the history shorts. Places, ships, documents, objects, events. No portraits of public figures.
Usage: from photos import commons_search, nasa_search, download, photo_card
"""
import json, time, urllib.parse, urllib.request, io
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
UA = "UntaughtHistoryBot/1.0 (ayoubelatiki@gmail.com)"
OK_LIC = ("public domain", "pd", "cc0", "cc-zero", "no restrictions")
def _get(url, tries=5, binary=False):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r: data = r.read()
            return data if binary else json.loads(data)
        except Exception as e:
            time.sleep(8 * (i + 1))     # Wikimedia rate-limits the shared proxy: back off and retry
    raise RuntimeError("fetch failed: " + url)
def commons_search(query, n=6, width=1400):
    """Wikimedia Commons. Returns dicts with title, url, license, credit. Only public-domain/CC0 results are returned."""
    q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrsearch": query + " filetype:bitmap",
                                "gsrlimit": n * 3, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": width})
    d = _get("https://commons.wikimedia.org/w/api.php?" + q); out = []
    for p in d.get("query", {}).get("pages", {}).values():
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {}); lic = m.get("LicenseShortName", {}).get("value", "").lower()
        if not any(k in lic for k in OK_LIC): continue
        out.append({"title": p["title"], "url": ii["thumburl"], "license": lic, "credit": "Wikimedia Commons, public domain", "page": ii.get("descriptionurl", "")})
    return out[:n]
def nasa_search(query, n=6):
    d = _get("https://images-api.nasa.gov/search?media_type=image&q=" + urllib.parse.quote(query)); out = []
    for it in d["collection"]["items"][:n]:
        href = it["links"][0]["href"] if it.get("links") else None
        if href: out.append({"title": it["data"][0]["title"], "url": href.replace("~thumb", "~medium"), "license": "public domain (NASA)", "credit": "NASA"})
    return out
def download(url):
    return Image.open(io.BytesIO(_get(url, binary=True))).convert("RGB")
def photo_card(img, w=760, caption="", credit="", rot=-3.0, sepia=True, typewriter="DejaVuSansMono-Bold"):
    """Tilted paper card with a muted photo, typed caption and credit line, plus drop shadow -> RGBA."""
    pad = 22; ph_w = w - 2 * pad; ph_h = int(ph_w * 0.68)
    im = ImageOps.fit(img, (ph_w, ph_h), Image.LANCZOS); im = ImageOps.grayscale(im)
    im = ImageOps.colorize(im, (24, 16, 10), (244, 232, 204)) if sepia else im.convert("RGB")
    h = pad + ph_h + 100
    card = Image.new("RGBA", (w, h), (238, 226, 196, 255)); cd = ImageDraw.Draw(card)
    card.paste(im, (pad, pad)); cd.rectangle([0, 0, w - 1, h - 1], outline=(150, 130, 96, 255), width=3)
    cd.text((pad, pad + ph_h + 34), caption, font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + typewriter + ".ttf", 30), fill=(50, 36, 24), anchor="lm")
    cd.text((pad, pad + ph_h + 76), credit, font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 20), fill=(115, 100, 78), anchor="lm")
    sh = Image.new("RGBA", (w + 70, h + 70), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([35, 45, w + 35, h + 45], fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(12)); sh.alpha_composite(card, (35, 35))
    return sh.rotate(rot, expand=True, resample=Image.BICUBIC)
