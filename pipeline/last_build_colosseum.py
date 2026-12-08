import numpy as np, json, math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
from photos import photo_card
W,H,FPS=1080,1920,30; CX=500
FD="/usr/share/fonts/truetype/dejavu/";_fc={}
def F(n,s):
    k=(n,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(FD+n+".ttf",int(s))
    return _fc[k]
SB,COND,SER,SERR,MONO,MONOB,SN="DejaVuSans-Bold","DejaVuSansCondensed-Bold","DejaVuSerif-Bold","DejaVuSerif","DejaVuSansMono","DejaVuSansMono-Bold","DejaVuSans"
IVORY=(244,236,220);GOLD=(232,178,80);RED=(190,40,30);INK=(30,24,20);YEL=(255,222,60);DIM=(176,160,140)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
meta=json.load(open("work/meta.json"));durs=meta["durs"];SR=meta["sr"];N=len(durs)
T=[];t=0.0
for d in durs:T.append(t);t+=d+0.18
E_=[T[i]+durs[i] for i in range(N)]
L=round((E_[-1]+0.30)*FPS)/FPS;NF=int(round(L*FPS))
CAPS=["These holes in the Colosseum once spelled an emperor’s name.",
"Bronze letters were pinned there, until they were torn off.",
"Centuries later, a new message was carved right over the top.",
"In 1995, a historian read the holes. His answer: Titus.",
"Now a Warwick team has laser-scanned 66 of them.",
"They can’t prove it. But another name fits the holes.",
"Domitian. The emperor whose memory Rome officially condemned.",
"And he may still be hiding in…"]
def chunks(text,t0,t1):
    g=[];cur=[]
    for w in text.split():
        cur.append(w);n=len(" ".join(cur))
        if len(cur)>=3 or n>=15 or w[-1] in ".,:;?!…":g.append(" ".join(cur));cur=[]
    if cur:g.append(" ".join(cur))
    wt=[len(x)+(5 if x[-1] in ".,?!:" else 1) for x in g];tot=sum(wt);a=t0;o=[]
    for x,w in zip(g,wt):b=a+(t1-t0)*w/tot;o.append((a,b,x));a=b
    return o
CH=[]
for i,s in enumerate(CAPS):CH+=chunks(s,T[i],E_[i])
rng=np.random.default_rng(96)
def noise(w,h,base,amp,blur=0,seed=1):
    r=np.random.default_rng(seed)
    lo=np.array(Image.fromarray((r.random((h//24+2,w//24+2))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC),dtype=float)/255-.5
    a=np.array(base,float)[None,None,:]+(lo*amp*2.2+r.normal(0,amp*.5,(h,w)))[:,:,None]
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
# deep oxblood wall + vignette
bg=np.array(noise(W,H,(58,22,18),11,seed=3),float)
yy,xx=np.mgrid[0:H,0:W];v=1-.55*np.clip(((xx-540)/760)**2+((yy-860)/1150)**2,0,1)
BG=Image.fromarray((bg*v[:,:,None]).astype(np.uint8))
# ---------- marble slab illustration ----------
SW,SH=1100,760
def slab_base():
    im=noise(SW,SH,(214,206,190),9,seed=11).convert("RGBA");d=ImageDraw.Draw(im)
    r=np.random.default_rng(5)
    for k in range(9):
        x,y=r.uniform(0,SW),r.uniform(0,SH);pts=[(x,y)]
        for j in range(14):x+=r.uniform(10,70);y+=r.uniform(-30,40);pts.append((x,y))
        d.line(pts,fill=(178,170,158,255),width=int(r.integers(1,4)))
    m=Image.new("L",(SW,SH),0)
    poly=[(8,40),(250,6),(560,22),(860,4),(1092,34),(1070,300),(1096,520),(1064,748),(760,728),(430,756),(120,732),(20,750),(36,480),(6,250)]
    ImageDraw.Draw(m).polygon(poly,fill=255);im.putalpha(m);return im
SLAB=slab_base()
# 66 holes in three rows
def holes():
    r=np.random.default_rng(66);out=[]
    for row,(y,n) in enumerate(((165,24),(380,22),(590,20))):
        xs=np.linspace(90,1010,n)
        for i,x in enumerate(xs):out.append((x+r.uniform(-9,9),y+(i%2)*95-48+r.uniform(-18,18)))
    return out
HOLES=holes();assert len(HOLES)==66
def hole(d,x,y,w=11,h=17):
    d.rectangle([x-w+3,y-h+4,x+w+3,y+h+4],fill=(244,238,224,255))
    d.rectangle([x-w,y-h,x+w,y+h],fill=(38,28,20,255))
def slab(mode="holes",p=0.0):
    im=SLAB.copy();d=ImageDraw.Draw(im)
    if mode=="carved":
        for j,(s,y) in enumerate((("RVFIVS CAECINA",250),("FELIX",420),("LAMPADIVS",590))):
            n=int(len(s)*clamp(p*3-j*.9));u=s[:n]
            fx=F(SER,104);x=SW/2-d.textlength(s,font=fx)/2
            d.text((x+4,y+4),u,font=fx,fill=(250,244,232,255),anchor="lm");d.text((x,y),u,font=fx,fill=(96,62,44,255),anchor="lm")
    for x,y in HOLES:hole(d,x,y)
    if mode=="bronze":      # letters fall away
        r=np.random.default_rng(8)
        for j,(s,y) in enumerate((("IMP CAES",165),("S V A V E I",380),("I N R S A",590))):
            fx=F(SER,150 if j==0 else 108);x=SW/2-d.textlength(s,font=fx)/2
            for i,ch in enumerate(s):
                w=d.textlength(ch,font=fx);k=ease((p-(j*.18+i*.035))/.35)
                if ch!=" " and k<1:
                    d.text((x+w/2+k*r.uniform(-90,90),y+k*k*620),ch,font=fx,fill=(176,122,52,int(255*(1-k))),anchor="mm",stroke_width=2,stroke_fill=(92,60,24,int(255*(1-k))))
                x+=w
    if mode=="reveal":
        for j,(s,y,sz) in enumerate((("IMP CAESAR",165,112),("DOMITIANVS",380,142),("AVGVSTVS",590,112))):
            n=int(math.ceil(len(s)*clamp(p*2.2-j*.35)));fx=F(SER,sz);x=SW/2-d.textlength(s,font=fx)/2
            d.text((x+5,y+6),s[:n],font=fx,fill=(70,40,10,200),anchor="lm")
            d.text((x,y),s[:n],font=fx,fill=(186,128,44,255),anchor="lm",stroke_width=2,stroke_fill=(252,214,130,255))
    return im
def put(base,im,cx,cy,s=1.0,rot=0,shadow=True):
    if s!=1:im=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    if rot:im=im.rotate(rot,expand=True,resample=Image.BICUBIC)
    m=im.split()[3];x,y=int(cx-im.width/2),int(cy-im.height/2)
    if shadow:
        sm=m.resize((m.width//8,m.height//8)).filter(ImageFilter.GaussianBlur(2)).resize(m.size).point(lambda v:int(v*.6))
        base.paste((8,3,2),(x+16,y+26),sm)
    base.paste(im.convert("RGB"),(x,y),m)
def txt(d,y,s,font,size,col,x=CX,maxw=800,stroke=0,sc=INK):
    while d.textlength(s,font=F(font,size))>maxw:size-=2
    d.text((x,y),s,font=F(font,size),fill=col,anchor="mm",stroke_width=stroke,stroke_fill=sc)
def tag(d,y,s,size=30,fg=IVORY,bgc=(24,12,10),font=SN):
    while d.textlength(s,font=F(font,size))>780:size-=2
    w=d.textlength(s,font=F(font,size));d.rounded_rectangle([CX-w/2-16,y-size*.8,CX+w/2+16,y+size*.8],8,fill=bgc);txt(d,y,s,font,size,fg)
def P(n):return Image.open(f"ph/{n}.png").convert("RGB")
def card(src,cap,cred,rot):return photo_card(src,w=800,caption=cap,credit=cred,rot=rot,sepia=True)
CARD={"ext":card(P("ext").crop((150,130,1770,1330)),"THE COLOSSEUM, ROME, c.1890s","Library of Congress photochrom · public domain",-2.6),
"int":card(P("int"),"INSIDE THE ARENA, c.1890s","Library of Congress photochrom · public domain",2.4),
"pir":card(P("pir"),"PIRANESI'S VIEW, 1776","G.B. Piranesi · SMK Denmark · public domain",-1.8),
"butt":card(P("butt"),"THE OUTER WALL TODAY","Photo: Wilfredo Rodríguez · CC0",2.0)}
ILL="Illustration: hole positions are not exact"
def base():
    im=BG.copy();return im,ImageDraw.Draw(im)
def hook(k):
    im,d=base()
    txt(d,215,"COLOSSEUM HOLES",COND,134,IVORY,stroke=4)
    txt(d,370,"SPELLED A NAME",COND,140,GOLD,stroke=4)
    put(im,slab(),CX+10,830,0.80+.025*k,-2.0)
    d=ImageDraw.Draw(im);tag(d,1190,ILL,28)
    return im
def closeup(k,mode="holes",p=0,cx=520,cy=760,s=1.55):
    im,d=base();put(im,slab(mode,p),cx-k*26,cy,s+.03*k,-3.5)
    d=ImageDraw.Draw(im);tag(d,1225,"Illustration",28)
    return im
def photo(name,k,title,sub=None):
    im,d=base()
    txt(d,260,title,COND,104,IVORY,stroke=4)
    put(im,CARD[name],CX,740,0.95+.035*k)
    d=ImageDraw.Draw(im)
    if sub:tag(d,1170,sub,50,INK,GOLD,MONOB)
    return im
def titus(k,p):
    im,d=base()
    txt(d,235,"1995",SER,190,GOLD,stroke=4)
    put(im,slab(),CX,690,0.74+.02*k,1.5);d=ImageDraw.Draw(im)
    tag(d,1040,"Historian Géza Alföldy's reading",40)
    if p>0:
        sz=int(230*(1+.5*(1-ease(p/.2))))
        txt(d,690,"TITUS",SER,sz,RED,stroke=9,sc=IVORY)
        tag(d,1135,"(first his father, Vespasian, then Titus)",32)
    tag(d,1215,ILL,28)
    return im
def clipping(k,reveal=False):
    c=Image.new("RGBA",(820,720),(240,233,214,255));d=ImageDraw.Draw(c)
    d.text((410,58),"Archaeology News",font=F(SER,60),fill=INK,anchor="mm")
    d.text((410,112),"ONLINE MAGAZINE  ·  DECEMBER 3, 2026",font=F(SN,26),fill=(90,80,70),anchor="mm")
    d.line([(40,145),(780,145)],fill=INK,width=5);d.line([(40,155),(780,155)],fill=INK,width=2)
    lines=["“Ghost inscription”","in the Colosseum","may have named","Domitian, not Titus,","scans suggest"]
    f=F(SER,62)
    for i,s in enumerate(lines):
        y=215+i*86
        if i==2:
            w=d.textlength(s,font=f);h=ease((k-.35)/.5)
            d.rectangle([410-w/2-10,y-40,410-w/2-10+(w+20)*h,y+40],fill=YEL)
        if i==3:
            wd=d.textlength("Domitian",font=f);w=d.textlength(s,font=f);x0=410-w/2
            d.text((410,y),s,font=f,fill=INK,anchor="mm")
            if not reveal:d.rectangle([x0-6,y-38,x0+wd+4,y+38],fill=(20,16,14))
            continue
        d.text((410,y),s,font=f,fill=INK,anchor="mm")
    d.text((410,672),"Source: archaeologymag.com",font=F(MONO,28),fill=(100,88,74),anchor="mm")
    im,_=base();put(im,c,CX,720,0.97+.025*k,-2.8)
    return im
def scan(k):
    im,d=base()
    txt(d,230,"LASER SCAN",COND,120,IVORY,stroke=4)
    s=slab();sd=ImageDraw.Draw(s)
    x=60+k/1.7*1000
    n=0
    for hx,hy in HOLES:
        if hx<x:sd.rectangle([hx-17,hy-23,hx+17,hy+23],outline=(30,130,255,255),width=6);n+=1
    sd.rectangle([x-6,0,x+6,SH],fill=(40,150,255,235))
    put(im,s,CX,690,.76,0);d=ImageDraw.Draw(im)
    txt(d,1080,f"{n} HOLES",MONOB,100,GOLD,stroke=4)
    tag(d,1210,"Illustration of the scan, not the real data",28)
    return im
def quote(k):
    c=Image.new("RGBA",(820,740),(245,240,228,255));d=ImageDraw.Draw(c)
    d.rectangle([0,0,820,16],fill=RED)
    d.text((80,110),"“",font=F(SER,170),fill=RED,anchor="mm")
    lines=["We may never be","able to establish","the original wording","with certainty"]
    f=F(SER,60)
    for i,s in enumerate(lines):
        y=190+i*88;w=d.textlength(s,font=f)
        h=ease((k-.25-i*.22)/.3)
        if i>=2 and h>0:d.rectangle([410-w/2-10,y-40,410-w/2-10+(w+20)*h,y+40],fill=YEL)
        d.text((410,y),s,font=f,fill=INK,anchor="mm")
    d.text((410,560),"Prof. Alison Cooley",font=F(SB,42),fill=INK,anchor="mm")
    d.text((410,615),"co-author, University of Warwick",font=F(SN,32),fill=(80,70,62),anchor="mm")
    d.text((410,690),"Source: news.europawire.eu · 7 Dec 2026",font=F(MONO,26),fill=(100,88,74),anchor="mm")
    im,_=base();put(im,c,CX,720,0.96+.025*k,2.2)
    return im
def reveal(k,p):
    im,d=base()
    sz=int(150*(1+.5*(1-ease(k/.18))))
    txt(d,260,"DOMITIAN",SER,sz,GOLD,stroke=7,maxw=820)
    put(im,slab("reveal",p),CX,760,0.72+.015*k,-1.5);d=ImageDraw.Draw(im)
    tag(d,1130,"PROPOSED reading, not recovered text",38,INK,YEL,SB)
    tag(d,1215,"Illustration",28)
    return im
def condemned(k):
    im=photo("butt",k,"AD 96",None);d=ImageDraw.Draw(im)
    w=d.textlength("MEMORY CONDEMNED",font=F(MONOB,64))
    st=Image.new("RGBA",(int(w)+70,130),(0,0,0,0));sd=ImageDraw.Draw(st)
    sd.rectangle([4,4,st.width-5,125],fill=(244,236,220,240),outline=RED,width=10)
    sd.text((st.width/2,66),"MEMORY CONDEMNED",font=F(MONOB,64),fill=RED,anchor="mm")
    put(im,st,CX,1150,1+.35*(1-ease(k/.16)),4)
    return im
# shot list: (start, function of seconds-since-start)
def S():
    a=lambda i,f=0.:T[i]+durs[i]*f
    s=[(0,hook),
    (a(0,.52),lambda k:photo("ext",k,"IN THE COLOSSEUM")),
    (a(1)-.08,lambda k:closeup(k,"bronze",0.02+k*.12,540,700,1.0)),
    (a(1,.55),lambda k:closeup(k,"bronze",.35+k*.55,540,700,1.2)),
    (a(2)-.08,lambda k:photo("int",k,"CENTURIES LATER")),
    (a(2,.46),lambda k:closeup(k,"carved",.15+k*.6,525,700,.76)),
    (a(3)-.08,lambda k:photo("pir",k,"WHOSE NAME?")),
    (a(3,.36),lambda k:titus(k,0)),
    (a(3,.76),lambda k:titus(k+1.8,k+.01)),
    (a(4)-.08,lambda k:clipping(k)),
    (a(4,.56),scan),
    (a(5)-.08,lambda k:closeup(k,"holes",0,300,700,1.7)),
    (a(5,.27),quote),
    (a(6)-.08,lambda k:reveal(k,.12+k*.7)),
    (a(6,.42),condemned),
    (a(7)-.08,lambda k:clipping(k+.9,True)),
    (a(7,.55),lambda k:hook(k-(L-a(7,.55))))]
    return s
SHOTS=S()
SRC=["University of Warwick study, 2026","Univ. of Warwick · La Brújula Verde","La Brújula Verde · Archaeology News","Archaeology News · Univ. of Warwick",
"Journal of Roman Archaeology, 2026","University of Warwick, via EuropaWire","Univ. of Warwick · Britannica","University of Warwick study, 2026"]
def frame(t):
    j=0
    for n,(a,_) in enumerate(SHOTS):
        if t>=a:j=n
    a,fn=SHOTS[j];k=t-a
    im=fn(k);d=ImageDraw.Draw(im)
    if 0<k<.12 and j and j<len(SHOTS)-1:        # punch-in on each cut
        z=1+.05*(1-k/.12);w,h=int(W/z),int(H/z)
        im=im.crop(((W-w)//2,(H-h)//2,(W+w)//2,(H+h)//2)).resize((W,H));d=ImageDraw.Draw(im)
    i=0
    for q in range(1,N):
        if t>=T[q]-.08:i=q
    for c0,c1,s in CH:
        if c0<=t<c1:
            g=clamp(1-(t-c0)/.09) if t>.1 else 0;sz=int(78*(1+.1*g))
            while d.textlength(s,font=F(SB,sz))>750:sz-=2
            w=d.textlength(s,font=F(SB,sz))
            d.rounded_rectangle([CX-w/2-26,1360-sz*.82,CX+w/2+26,1360+sz*.82],18,fill=(16,8,6))
            hot=any(x in s for x in ("66","Titus","Domitian","name","1995","condemned"))
            txt(d,1360,s,SB,sz,GOLD if hot else IVORY)
    tag(d,1462,"Source: "+SRC[i],26,DIM)
    if T[7]<=t:txt(d,1515,"follow for more",SN,28,DIM)
    return im
def build_audio(path):
    import soundfile as sf
    wavs=np.load("work/wavs.npy",allow_pickle=True);n=int(L*SR);v=np.zeros(n,np.float32);m=np.zeros(n,np.float32)
    for i,w in enumerate(wavs):
        s=int(T[i]*SR);v[s:s+len(w)]+=w.astype(np.float32)[:n-s]
    v*=0.85/np.abs(v).max()
    tt=np.arange(n)/SR;r=np.random.default_rng(9)
    m+=(sum(np.sin(2*np.pi*f*tt) for f in (65.4,98))*.016*(1+.3*np.sin(2*np.pi*.4*tt))).astype(np.float32)
    def add(at,sig):
        s=int(at*SR)
        if 0<=s<n:k=min(len(sig),n-s);m[s:s+k]+=sig[:k].astype(np.float32)
    def clink(a,f):x=np.arange(int(.35*SR))/SR;return (np.sin(2*np.pi*f*x)+.6*np.sin(2*np.pi*f*2.76*x))*np.exp(-x*16)*a
    def boom(a):x=np.arange(int(1.3*SR))/SR;nz=np.convolve(r.standard_normal(len(x)),np.ones(200)/200,"same");return (nz*3+np.sin(2*np.pi*48*x))*np.exp(-x*3.2)*a
    def swish(a):x=np.arange(int(.18*SR))/SR;return r.standard_normal(len(x))*np.sin(np.pi*x/.18)**2*a
    add(0,boom(.16))
    for a,_ in SHOTS[1:-1]:add(a-.05,swish(.035))
    for j in range(7):add(T[1]+.4+j*.33+r.uniform(0,.1),clink(.07,r.uniform(900,1700)))
    for j in range(8):add(T[2]+durs[2]*.46+j*.2,clink(.06,2400))
    x=np.arange(int(1.6*SR))/SR;add(T[4]+durs[4]*.56,np.sin(2*np.pi*(500+500*x)*x)*.035)
    add(T[6]-.06,boom(.3))
    add(T[6]+durs[6]*.42,boom(.18))
    sf.write(path,np.tanh(v+m)*.95,SR)
def chunk(a):
    a0,b0,out=a
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for f in range(a0,b0):p.stdin.write(frame(f/FPS).tobytes())
    p.stdin.close();return p.wait()
if __name__=="__main__":
    st=[a for a,_ in SHOTS]+[L]
    print("L",L,"shot lengths",[round(st[i+1]-st[i],2) for i in range(len(st)-1)])
    if sys.argv[1]=="sheet":
        ts=[a+(st[i+1]-a)*.75 for i,(a,_) in enumerate(SHOTS)];ts[0]=0
        sh=Image.new("RGB",(6*360,3*640),"black")
        for k,x in enumerate(ts):sh.paste(frame(x).resize((360,640),Image.LANCZOS),((k%6)*360,(k//6)*640))
        sh.save("work/sheet.png")
    else:
        build_audio("work/mix.wav");os.makedirs("work/ch",exist_ok=True)
        jobs=[(a,min(a+150,NF),f"work/ch/c{a:05d}.mp4") for a in range(0,NF,150)]
        with Pool(4) as p:print(set(p.map(chunk,jobs)))
        open("work/list.txt","w").write("".join(f"file '{os.path.abspath(j[2])}'\n" for j in jobs))
