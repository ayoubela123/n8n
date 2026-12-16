import numpy as np, json, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
W,H,FPS=1080,1920,30
m=json.load(open("work/meta.json")); S=m["starts"]; T=46.0
B=S+[T]
def grade(im):
    g=ImageOps.autocontrast(ImageOps.grayscale(im),cutoff=1)
    s=ImageOps.colorize(g,(14,10,8),(238,224,196)).convert("RGB")
    return Image.blend(im.convert("RGB"),s,0.85)
IM={k:grade(Image.open(f"cache/{k}.jpg")) for k in ["currier","loc","hutch"]}
e=IM["loc"]; w,h=e.size; IM["loc"]=e.crop((int(w*.03),int(h*.04),int(w*.97),int(h*.86)))  # drop paper border/caption
e=IM["currier"]; w,h=e.size; IM["currier"]=e.crop((int(w*.01),int(h*.01),int(w*.99),int(h*.99)))
def font(sz,b=True): return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf"%("-Bold" if b else ""),sz)
mono=lambda sz: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",sz)
BLUR={}
def bg_blur(k):
    if k not in BLUR:
        im=IM[k]; c=ImageOps.fit(im,(W//4,H//4)).filter(ImageFilter.GaussianBlur(10)).resize((W,H))
        BLUR[k]=Image.eval(c,lambda x:int(x*0.4))
    return BLUR[k].copy()
def lerp(a,b,u): return a+(b-a)*u
def ease(u): return u*u*(3-2*u)
def cover(k,c0,c1,u):
    im=IM[k]; iw,ih=im.size
    cx,cy,z=[lerp(a,b,u) for a,b in zip(c0,c1)]
    hh=z*ih; ww=hh*W/H
    if ww>iw: ww=iw; hh=ww*H/W
    if hh>ih: hh=ih; ww=hh*W/H
    x0=min(max(cx*iw-ww/2,0),iw-ww); y0=min(max(cy*ih-hh/2,0),ih-hh)
    return im.resize((W,H),Image.BICUBIC,box=(x0,y0,x0+ww,y0+hh))
def fit(k,s0,s1,u,yc=0.5):
    im=IM[k]; s=lerp(s0,s1,u); bw=int(W*s); bh=int(im.size[1]*bw/im.size[0])
    c=bg_blur(k); r=im.resize((bw,bh),Image.BICUBIC)
    c.paste(r,((W-bw)//2,int(H*yc-bh/2))); return c
BG=(22,17,13)
def chests(u,t0=0):
    c=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(c)
    n=int(342*min(1,u*1.15)); cols=18; sz=44; gx=(W-cols*sz)//2; gy=400
    for i in range(342):
        x=gx+(i%cols)*sz; y=gy+(i//cols)*sz
        col=(150,118,70) if i<n else (52,42,32)
        d.rectangle([x+3,y+3,x+sz-4,y+sz-4],fill=col,outline=(30,22,14))
        if i<n: d.line([x+3,y+sz//2,x+sz-4,y+sz//2],fill=(110,84,48),width=2)
    d.text((W//2,310),f"{n} CHESTS",font=font(84),fill=(232,190,92),anchor="mm")
    return c
def pounds(u):
    c=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(c)
    a=ease(min(1,u*1.3)); v=int(90000*a)
    d.text((W//2,560),f"{v:,}+",font=font(190),fill=(238,224,196),anchor="mm")
    d.text((W//2,720),"POUNDS OF TEA",font=mono(52),fill=(190,170,135),anchor="mm")
    d.text((W//2,800),"EAST INDIA COMPANY",font=mono(36),fill=(150,130,100),anchor="mm")
    d.text((W//2,1380),"Smithsonian Magazine: \"more than 90,000 pounds\"",font=mono(25),fill=(200,185,150),anchor="mm")
    return c
def padlock(u):
    c=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(c)
    cx,cy=W//2,880; z=1+0.06*u
    bw,bh=int(300*z),int(250*z)
    d.rectangle([cx-bw//2,cy-bh//2+60,cx+bw//2,cy+bh//2+60],fill=(150,118,70),outline=(40,30,18),width=6)
    d.ellipse([cx-24,cy+30,cx+24,cy+78],fill=(30,22,14)); d.rectangle([cx-9,cy+66,cx+9,cy+130],fill=(30,22,14))
    sw=int(200*z)
    d.arc([cx-sw//2,cy-bh//2-100,cx+sw//2,cy-bh//2+120],180,360,fill=(190,170,135),width=26)
    d.line([cx-sw//2,cy-bh//2+10,cx-sw//2,cy-bh//2+60],fill=(190,170,135),width=26)
    # break: gap on right side
    gap=int(40*min(1,u*3))
    d.line([cx+sw//2,cy-bh//2+10,cx+sw//2,cy-bh//2+60-gap if gap else cy-bh//2+60],fill=(190,170,135),width=26)
    if gap: d.line([cx+sw//2-18,cy-bh//2+10-gap//2,cx+sw//2+18,cy-bh//2+10-gap//2],fill=BG,width=8)
    d.text((W//2,1260),"ILLUSTRATION",font=mono(30),fill=(150,130,100),anchor="mm")
    return c
def quote(u):
    c=Image.new("RGB",(W,H),BG); cw,ch=900,640; card=Image.new("RGB",(cw,ch),(226,212,178)); d=ImageDraw.Draw(card)
    d.rectangle([0,0,cw-1,ch-1],outline=(120,100,70),width=4)
    d.text((cw//2,56),"AN ANONYMOUS OBSERVER · DEC 1773",font=mono(26),fill=(110,92,66),anchor="mm")
    d.line([40,92,cw-40,92],fill=(140,120,90),width=2)
    lines=["“another was procured,","and sent to him”"]; tot=sum(len(l) for l in lines); n=int(tot*min(1,u*1.5)); y=200
    for l in lines:
        d.text((cw//2,y),l[:max(0,n)],font=font(50),fill=(40,28,20),anchor="mm"); n-=len(l); y+=84
    d.text((cw//2,ch-90),"about the captain's padlock",font=mono(28),fill=(100,85,62),anchor="mm")
    d.text((cw//2,ch-40),"quoted in Smithsonian Magazine",font=mono(24),fill=(100,85,62),anchor="mm")
    z=1+0.08*u; card=card.resize((int(cw*z),int(ch*z)),Image.BICUBIC); cw,ch=card.size
    c.paste(card,((W-cw)//2,int(H*0.42-ch/2))); return c
def timeline(u):
    c=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(c)
    x0,x1=140,W-140; y=760; a=ease(min(1,u*1.6))
    d.line([x0,y,x0+int((x1-x0)*a),y],fill=(232,190,92),width=8)
    for x,lab,sub in ((x0,"1773","THE EVENT"),(x1,"1825","“BOSTON TEA PARTY”")):
        on=(x==x0) or a>0.97
        col=(238,224,196) if on else (70,58,44)
        d.ellipse([x-18,y-18,x+18,y+18],fill=col)
        d.text((x,y-100),lab,font=font(86),fill=col,anchor="mm")
        d.text((x,y+80),sub,font=mono(26),fill=col,anchor="mm")
    n=int(52*a)
    d.text((W//2,y+230),f"{n} YEARS",font=font(120),fill=(232,190,92),anchor="mm")
    d.text((W//2,1380),"First in print, History.com / Benjamin Carp",font=mono(24),fill=(200,185,150),anchor="mm")
    return c
SH=[]
def seg(i,specs):
    a,b=B[i],B[i+1]; n=len(specs)
    for j,sp in enumerate(specs): SH.append((a+(b-a)*j/n,a+(b-a)*(j+1)/n)+sp)
seg(0,[("cover","currier",(.5,.5,.62),(.5,.5,.5)),("cover","loc",(.72,.45,.55),(.62,.45,.42)),("chests",),("cover","currier",(.2,.55,.55),(.3,.55,.45))])
seg(1,[("cover","loc",(.4,.4,.55),(.3,.42,.45)),("cover","currier",(.78,.4,.5),(.7,.4,.42))])
seg(2,[("pounds",),("cover","loc",(.78,.6,.6),(.7,.62,.45)),("cover","currier",(.55,.8,.55),(.5,.7,.45))])
seg(3,[("cover","currier",(.15,.7,.6),(.25,.7,.5)),("cover","loc",(.2,.7,.5),(.28,.7,.42)),("pad",),("quote",)])
seg(4,[("cover","hutch",(.5,.3,.6),(.5,.55,.5)),("cover","hutch",(.4,.75,.45),(.5,.85,.4)),("tl",)])
seg(5,[("cover","loc",(.5,.5,.9),(.5,.5,.6)),("fit","currier",1.0,1.1),("cover","currier",(.5,.3,.7),(.5,.5,.5))])
GOLD=(232,190,92); WHITE=(244,236,218)
CAPS=[
 [("342 CHESTS OF TEA\nDESTROYED",GOLD),("16 DECEMBER 1773",WHITE),("THEN SOMEBODY\nREPLACED A PADLOCK",GOLD)],
 [("HUNDREDS OF MEN,\nTHREE SHIPS",WHITE),("DARTMOUTH · ELEANOR\n· BEAVER",WHITE)],
 [("90,000+ POUNDS\nINTO THE SEA",WHITE),("",WHITE)],
 [("THE REST OF THE\nCARGO: UNTOUCHED",WHITE),("BUT ONE CAPTAIN'S\nPADLOCK BROKE",WHITE),("",WHITE)],
 [("THE GOVERNOR'S LETTER\nNOV 1773",WHITE),("THE NAME CAME\n52 YEARS LATER",WHITE)],
 [("VANDALISM OR A\nCAREFUL PROTEST?",GOLD),("TELL ME BELOW\nNEXT: THE WRIGHT\nBROTHERS' GLIDER",GOLD)],
]
CAPY={}
LABELS=[(B[1]+0.3,B[2]-0.3,"BOSTON HARBOR · 16 DEC 1773"),(B[3]+0.2,B[3]+3.3,"GRIFFIN'S WHARF · NIGHT"),(B[4]+0.2,B[4]+2.9,"OLD SOUTH MEETING HOUSE")]
CRED=[(0,B[2],"Print: N. Currier, 1846 · Library of Congress, public domain"),
 (B[2],B[3]+0.01,"Source: Smithsonian Magazine · Print: N. Currier, 1846, PD"),
 (B[3]+0.01,B[4],"Quote: Smithsonian Magazine · Print: N. Currier, 1846, PD"),
 (B[4],B[5],"Letter: Old South Meeting House, via Wikimedia Commons, PD"),
 (B[5],T,"Print: N. Currier, 1846 · Library of Congress, public domain")]
def beat_of(t):
    for i in range(6):
        if B[i]<=t<B[i+1]: return i
    return 5
yy,xx=np.mgrid[0:H,0:W]; r=np.sqrt(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2); vig=np.clip(1-0.55*np.clip(r-0.5,0,1)**1.4,0.35,1)
rng=np.random.default_rng(3); GR=[(rng.standard_normal((H//2,W//2))*7).astype(np.float32) for _ in range(5)]
def txt(d,text,y,col,sz=66):
    lines=text.split("\n")
    while True:
        f=font(sz)
        if max(d.textlength(l,font=f) for l in lines)<=800 or sz<40: break
        sz-=2
    for i,l in enumerate(lines):
        yy_=y+(i-(len(lines)-1)/2)*(sz*1.3)
        d.text((W//2,yy_),l,font=f,fill=col,anchor="mm",stroke_width=6,stroke_fill=(0,0,0))
def frame(fi):
    t=fi/FPS; sh=next((s for s in SH if s[0]<=t<s[1]),SH[-1])
    u=min(max((t-sh[0])/(sh[1]-sh[0]),0),1); typ=sh[2]; b=beat_of(t)
    if typ=="cover": img=cover(sh[3],sh[4],sh[5],ease(u))
    elif typ=="fit": img=fit(sh[3],sh[4],sh[5],ease(u))
    elif typ=="chests": img=chests(u)
    elif typ=="pounds": img=pounds(u)
    elif typ=="pad": img=padlock(u)
    elif typ=="quote": img=quote(u)
    else: img=timeline(u)
    a=np.asarray(img).astype(np.float32)*vig[...,None]
    g=GR[fi%5]; g=np.repeat(np.repeat(g,2,0),2,1)[:H,:W]; a=np.clip(a+g[...,None],0,255)
    img=Image.fromarray(a.astype(np.uint8))
    caps=CAPS[b]; bl=B[b+1]-B[b]; k=min(len(caps)-1,int((t-B[b])/bl*len(caps)))
    ts=B[b]+bl*k/len(caps); fa=1.0 if (b==0 and k==0) else min(1,(t-ts)/0.25)
    text,col=caps[k]
    if text:
        ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
        cy={"pad":1100,"quote":1180,"tl":1230,"chests":1330,"pounds":1100}.get(sh[2],960)
        if b==0 and k==0: cy=960
        txt(od,text,cy,col+(int(255*fa),),96 if (b==0 and k==0) else 66)
        img=img.convert("RGBA"); img.alpha_composite(ov); img=img.convert("RGB")
    d=ImageDraw.Draw(img,"RGBA")
    for a0,a1,lab in LABELS:
        if a0<=t<a1:
            al=min(1,(t-a0)/0.4,(a1-t)/0.4); d.text((W//2,520),lab,font=mono(32),fill=(238,224,196,int(255*al)),anchor="mm",stroke_width=3,stroke_fill=(0,0,0))
    for a0,a1,c in CRED:
        if a0<=t<a1: d.text((60,1440),c,font=mono(24),fill=(236,226,200,245),stroke_width=2,stroke_fill=(0,0,0))
    return img
if __name__=="__main__":
    if sys.argv[1]=="sheet":
        ts=[0.0,2.5,5,8,11.5,14,17,20,23,26,29,33,36,40,43,45.5]
        sheet=Image.new("RGB",(8*270,2*480))
        for i,t in enumerate(ts):
            f=frame(int(t*FPS)).resize((270,480)); sheet.paste(f,((i%8)*270,(i//8)*480))
        sheet.save("work/sheet.png")
    else:
        p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","work/mix.wav","-t",str(T),"-vf","format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","26","-maxrate","6M","-bufsize","12M","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","160k","-movflags","+faststart","work/out.mp4"],stdin=subprocess.PIPE)
        for fi in range(int(T*FPS)): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
