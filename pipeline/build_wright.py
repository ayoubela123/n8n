import numpy as np, json, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
W,H,FPS=1080,1920,30
m=json.load(open("work/meta.json")); S=m["starts"]; T=50.2
B=S+[T]
def grade(im):
    g=ImageOps.autocontrast(ImageOps.grayscale(im),cutoff=1)
    s=ImageOps.colorize(g,(14,10,8),(238,224,196)).convert("RGB")
    return Image.blend(im.convert("RGB"),s,0.88)
IM={k:grade(Image.open(f"cache/{k}.jpg")) for k in ["first2","end","f4","glider02"]}
# crop first2 to remove nothing; end has white border - crop 3%
e=IM["end"]; w,h=e.size; IM["end"]=e.crop((int(w*.04),int(h*.04),int(w*.96),int(h*.96)))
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
    x0=min(max(cx*iw-ww/2,0),iw-ww); y0=min(max(cy*ih-hh/2,0),ih-hh)
    return im.resize((W,H),Image.BICUBIC,box=(x0,y0,x0+ww,y0+hh))
def fit(k,s0,s1,u,yc=0.5):
    im=IM[k]; s=lerp(s0,s1,u); bw=int(W*s); bh=int(im.size[1]*bw/im.size[0])
    c=bg_blur(k); r=im.resize((bw,bh),Image.BICUBIC)
    c.paste(r,((W-bw)//2,int(H*yc-bh/2))); return c
def telegram(u,lines,hl=None,zoom=1.0):
    c=Image.new("RGB",(W,H),(22,17,13)); 
    cw,ch=860,560; card=Image.new("RGB",(cw,ch),(226,212,178)); d=ImageDraw.Draw(card)
    d.rectangle([0,0,cw-1,ch-1],outline=(120,100,70),width=4)
    d.text((cw//2,50),"WESTERN UNION-STYLE TELEGRAM"[:0]+"TELEGRAM · 17 DEC 1903",font=mono(26),fill=(110,92,66),anchor="mm")
    d.line([40,84,cw-40,84],fill=(140,120,90),width=2)
    total=sum(len(l) for l in lines); n=int(total*min(1,u*1.2)); y=130
    for l in lines:
        sh=l[:max(0,n)]; n-=len(l)
        col=(40,28,20)
        if hl and hl in l: col=(150,30,20)
        d.text((44,y),sh,font=mono(38),fill=col); y+=62
    d.text((cw//2,ch-34),"Orville Wright to Bishop Milton Wright · Library of Congress",font=mono(20),fill=(100,85,62),anchor="mm")
    if zoom!=1.0: card=card.resize((int(cw*zoom),int(ch*zoom)),Image.BICUBIC); cw,ch=card.size
    c.paste(card,((W-cw)//2,int(H*0.33-ch/2)+0)); return c
def compare(u):
    c=Image.new("RGB",(W,H),(22,17,13)); d=ImageDraw.Draw(c)
    a=ease(min(1,u*2.5)); 
    d.text((W//2-250,560),"57",font=font(300),fill=(int(220*a),int(205*a),int(170*a)),anchor="mm")
    d.text((W//2+250,560),"59",font=font(300),fill=(int(232*a),int(190*a),int(92*a)),anchor="mm")
    d.text((W//2-250,740),"TELEGRAM",font=mono(34),fill=(190,170,135),anchor="mm")
    d.text((W//2+250,740),"NPS · LIBRARY OF CONGRESS TEXT",font=mono(22),fill=(190,170,135),anchor="mm")
    d.text((W//2,560),"vs",font=font(70,False),fill=(150,130,100),anchor="mm")
    return c
BARS=[("1",120,"12 s"),("2",175,"12 s"),("3",200,"15 s"),("4",852,"59 s")]
def bars(img,u):
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    d.rectangle([60,300,W-60,790],fill=(10,8,6,170))
    for i,(n,ft,s) in enumerate(BARS):
        a=ease(min(1,max(0,(u*4-i*0.7)/1.0)))
        y=350+i*115; col=(232,190,92) if n=="4" else (214,200,168)
        d.text((90,y+30),"FLIGHT "+n,font=mono(28),fill=col,anchor="lm")
        maxw=W-120-300
        d.rectangle([330,y+8,330+int(maxw*ft/852*a),y+52],fill=col+(255,))
        d.text((330+int(maxw*ft/852*a)+12,y+30),f"{int(ft*a)} ft · {s}" if a>0.98 else f"{int(ft*a)} ft",font=mono(26),fill=col,anchor="lm")
    img=img.convert("RGBA"); img.alpha_composite(ov); return img.convert("RGB")
# shot list: (start,end,type,args)
SH=[]
def seg(i,specs): 
    a,b=B[i],B[i+1]; n=len(specs)
    for j,sp in enumerate(specs): SH.append((a+(b-a)*j/n,a+(b-a)*(j+1)/n)+sp)
seg(0,[("cover","first2",(.45,.45,.6),(.4,.45,.45)),("fit","first2",1.0,1.1)])
seg(1,[("cover","end",(.5,.5,.95),(.5,.5,.8)),("cover","end",(.62,.38,.5),(.6,.38,.4)),("cover","first2",(.2,.75,.5),(.25,.75,.45))])
seg(2,[("fit","first2",1.05,1.0),("cover","first2",(.55,.42,.6),(.48,.42,.45)),("cover","first2",(.93,.5,.55),(.88,.5,.45))])
seg(3,[("fit","f4",1.0,1.12),("cover","end",(.5,.5,.9),(.4,.5,.75)),("fit","first2",1.0,1.08)])
seg(4,[("cover","end",(.3,.6,.7),(.38,.6,.6)),("fit","end",1.0,1.08)])
seg(5,[("tg",0,1.0),("tg",.5,1.12)])
seg(6,[("tg2",0,1.1),("cmp",),("cover","first2",(.5,.45,.7),(.45,.45,.5))])
seg(7,[("fit","first2",1.0,1.1),("cover","first2",(.4,.45,.5),(.35,.45,.42)),("fit","glider02",1.0,1.1)])
TL=["SUCCESS FOUR FLIGHTS","THURSDAY MORNING ALL","AGAINST TWENTY ONE MILE","WIND STARTED FROM LEVEL"]
TL2=["...LONGEST FLIGHT","57 SECONDS..."]
GOLD=(232,190,92); WHITE=(244,236,218)
CAPS=[ # beat -> list of (text,color)
 [("THE FIRST FLIGHT\nLASTED 12 SECONDS",GOLD)],
 [("17 DECEMBER 1903",WHITE),("KITTY HAWK\n10:35 AM",WHITE)],
 [("ORVILLE WRIGHT\nFLEW 120 FEET",WHITE)],
 [("THREE MORE FLIGHTS",WHITE),("WILBUR'S WAS THE\nLONGEST: 852 FEET",WHITE)],
 [("THAT AFTERNOON\nA TELEGRAM HOME",WHITE)],
 [("“Success four flights\nThursday morning”",WHITE)],
 [("TELEGRAM: 57 SECONDS",WHITE),("NOT 59?",GOLD)],
 [("TELEGRAM OR MUSEUM?\nTELL ME BELOW",GOLD),("NEXT: THE GLIDER BEHIND\nTHOSE 12 SECONDS",GOLD)],
]
CAPY={3:1090,5:1100,6:1060}
LABELS=[(B[1]+0.3,B[2]-0.4,"KITTY HAWK · 17 DEC 1903"),(B[4]+0.3,B[5]-0.3,"KITTY HAWK · THAT AFTERNOON"),(B[7]+4.2,T-0.3,"1902 GLIDER, ONE YEAR EARLIER")]
CRED=[(0,B[5],"Photos: Wright Brothers, 1903 · Wikimedia Commons, public domain"),(B[5],B[6]+0.01,"Telegram text: Library of Congress, Wright Brothers Papers"),(B[6]+0.01,B[7],"NPS, Library of Congress"),(B[7],T,"Photos: Wright Brothers, 1902-03 · Wikimedia Commons, public domain")]
def beat_of(t):
    for i in range(8):
        if B[i]<=t<B[i+1]: return i
    return 7
vig=np.zeros((H,W),np.float32); yy,xx=np.mgrid[0:H,0:W]; r=np.sqrt(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2); vig=np.clip(1-0.55*np.clip(r-0.5,0,1)**1.4,0.35,1)
rng=np.random.default_rng(3); GR=[(rng.standard_normal((H//2,W//2))*7).astype(np.float32) for _ in range(5)]
def txt(d,text,y,col,sz=66):
    lines=text.split("\n")
    while True:
        f=font(sz)
        if max(d.textlength(l,font=f) for l in lines)<=800 or sz<40: break
        sz-=2
    for i,l in enumerate(lines):
        yy=y+(i-(len(lines)-1)/2)*(sz*1.3)
        d.text((W//2,yy),l,font=f,fill=col,anchor="mm",stroke_width=6,stroke_fill=(0,0,0))
def frame(fi):
    t=fi/FPS; sh=next(s for s in SH if s[0]<=t<s[1]) if t<SH[-1][1] else SH[-1]
    u=(t-sh[0])/(sh[1]-sh[0]); u=min(max(u,0),1); typ=sh[2]; b=beat_of(t)
    if typ=="cover": img=cover(sh[3],sh[4],sh[5],ease(u))
    elif typ=="fit": img=fit(sh[3],sh[4],sh[5],ease(u))
    elif typ=="tg": img=telegram(min(1,(t-B[5])/2.0),TL,None,lerp(sh[3] if False else 1.0,sh[4],u))
    elif typ=="tg2": img=telegram(1.0,["...LONGEST","57 SECONDS..."],"57",lerp(1.1,1.2,u))
    else: img=compare(u)
    if b==3: img=bars(img,(t-B[3])/(B[4]-B[3]))
    a=np.asarray(img).astype(np.float32)*vig[...,None]
    g=GR[fi%5]; g=np.repeat(np.repeat(g,2,0),2,1)[:H,:W]; a=np.clip(a+g[...,None],0,255)
    img=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(img,"RGBA")
    # captions
    caps=CAPS[b]; bl=B[b+1]-B[b]; k=min(len(caps)-1,int((t-B[b])/bl*len(caps)))
    ts=B[b]+bl*k/len(caps); fa=1.0 if b==0 else min(1,(t-ts)/0.25)
    text,col=caps[k]; ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
    txt(od,text,CAPY.get(b,960),col+(int(255*fa),),96 if b==0 else 70)
    img=img.convert("RGBA"); img.alpha_composite(ov); img=img.convert("RGB"); d=ImageDraw.Draw(img,"RGBA")
    for a0,a1,lab in LABELS:
        if a0<=t<a1:
            al=min(1,(t-a0)/0.4,(a1-t)/0.4); d.text((W//2,520),lab,font=mono(34),fill=(238,224,196,int(255*al)),anchor="mm",stroke_width=3,stroke_fill=(0,0,0))
    for a0,a1,c in CRED:
        if a0<=t<a1: d.text((60,1400),c,font=mono(24),fill=(230,218,190,215),stroke_width=2,stroke_fill=(0,0,0))
    return img
if __name__=="__main__":
    if sys.argv[1]=="sheet":
        ts=[0.0,2.5,6,9,13,16,20,23,27,33,37,40,44,48]
        sheet=Image.new("RGB",(7*270,2*480))
        for i,t in enumerate(ts):
            f=frame(int(t*FPS)).resize((270,480)); sheet.paste(f,((i%7)*270,(i//7)*480))
        sheet.save("work/sheet.png")
    else:
        p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","work/mix.wav","-t",str(T),"-vf","format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","160k","-movflags","+faststart","work/out.mp4"],stdin=subprocess.PIPE)
        for fi in range(int(T*FPS)):
            p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
