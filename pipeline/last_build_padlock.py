import numpy as np, json, math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from multiprocessing import Pool
from photos import photo_card
W,H,FPS=1080,1920,30; CX=500
FD="/usr/share/fonts/truetype/dejavu/";_fc={}
def F(n,s):
    k=(n,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(FD+n+".ttf",int(s))
    return _fc[k]
SB,COND,SER,MONO,MONOB,SN="DejaVuSans-Bold","DejaVuSansCondensed-Bold","DejaVuSerif-Bold","DejaVuSansMono","DejaVuSansMono-Bold","DejaVuSans"
WHITE=(246,242,230);GOLD=(255,205,80);GREY=(176,190,190);CYAN=(120,235,235);INK=(48,30,12)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
meta=json.load(open("work/meta.json"));durs=meta["durs"];SR=meta["sr"];LET=meta["letters"];N=len(durs)
T=[];t=0.05
for d in durs:T.append(t);t+=d+0.22
E_=[T[i]+durs[i] for i in range(N)]
L=round((E_[-1]+1.5)*FPS)/FPS;NF=int(round(L*FPS))
CAPS=["This lock sat under a beach for 400 years. Now we know its code.",
"It's from the Ann Francis, a merchant ship sailing home from Spain.",
"In December 1583, a storm drove it onto a beach in south Wales.",
"Centuries later, a metal detectorist found the lock. Its rings still turned. Experts suspect it guarded a small chest.",
"4 rings, 6 letters each. That's 1,296 possible codes.",
"So they didn't guess. They CT scanned it, and saw how the notches inside lined up.",
None,
"The museum team tried it. It worked.",
"But what did it mean to its owner? Nobody knows. What's your guess?"]
def chunks(text,t0,t1):
    g=[];cur=[]
    for w in text.split():
        cur.append(w);n=len(" ".join(cur))
        if len(cur)>=3 or n>=15 or w[-1] in ".,:;?!":g.append(" ".join(cur));cur=[]
    if cur:g.append(" ".join(cur))
    wt=[len(x)+(5 if x[-1] in ".,?!" else 1) for x in g];tot=sum(wt);a=t0;o=[]
    for x,w in zip(g,wt):b=a+(t1-t0)*w/tot;o.append((a,b,x));a=b
    return o
CH=[]
for i,s in enumerate(CAPS):
    if s: CH+=chunks(s,T[i],E_[i])
    else:
        a=[T[i]]+[T[i]+x for x in LET]+[E_[i]]
        for j,w in enumerate(["The code is:","A","A N","A N C","ANCE"]):CH.append((a[j],a[j+1],w))
# background: deep sea-green
yy,xx=np.mgrid[0:H,0:W];r=np.sqrt(((xx-500)/900.)**2+((yy-800)/1200.)**2)
rng=np.random.default_rng(1583);nz=rng.normal(0,3,(H,W))
bg=np.stack([14-8*r+nz,52-32*r+nz,54-32*r+nz],-1)
BG=Image.fromarray(np.clip(bg,0,255).astype(np.uint8))
def P(n):return Image.open(f"ph/{n}.png").convert("RGB")
def card(src,cap,cred,rot,w=780,sepia=True):return photo_card(src,w=w,caption=cap,credit=cred,rot=rot,sepia=sepia)
w_=P("wreck").crop((8,8,1176,860))
CARD={"wreck":card(w_,"A VESSEL IN DISTRESS (LATER ART)","After Turner · Cleveland Museum of Art, CC0",-2.5),
"storm":card(P("storm").crop((10,10,1150,883)),"STORMY SHORE (LATER PAINTING)","Cleveland Museum of Art, CC0",2.4,sepia=False),
"lockA":card(P("lockA"),"A DIFFERENT OLD PADLOCK","Photo: The Met, CC0, via Wikimedia",2.5),
"lockB":card(P("lockB"),"ANOTHER 17th-CENTURY PADLOCK","Ryazan Kremlin Museum photo, CC0, Wikimedia",-2.8,w=640)}
def put(base,im,cx,cy,a=1.0,s=1.0):
    if a<=0:return
    if s!=1:im=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    m=im.split()[3]
    if a<1:m=m.point(lambda v:int(v*a))
    base.paste(im.convert("RGB"),(int(cx-im.width/2),int(cy-im.height/2)),m)
def txt(d,y,s,font,size,col,x=CX,maxw=800,stroke=5):
    while d.textlength(s,font=F(font,size))>maxw:size-=2
    d.text((x,y),s,font=F(font,size),fill=col,anchor="mm",stroke_width=stroke,stroke_fill=(3,14,14))
def note(d,y,s):txt(d,y,s,SN,28,GREY,stroke=3)
# brass cylinder lock (illustration)
def cyl(w,h,base):
    x=np.linspace(-1,1,h)[:,None];sh=np.clip(1.15-x**2*0.85+0.18*np.exp(-((x+.35)/.12)**2),0,1.3)
    a=np.clip(np.array(base)[None,None,:]*sh[:,:,None],0,255)
    im=Image.fromarray(np.repeat(a,w,1).astype(np.uint8)).convert("RGBA")
    m=Image.new("L",(w,h),0);ImageDraw.Draw(m).rounded_rectangle([0,0,w-1,h-1],18,fill=255);im.putalpha(m);return im
BRASS=(214,164,70);RING=cyl(128,260,(226,178,82));END=cyl(92,300,(170,124,50));ROD=cyl(600,80,(150,110,46))
ABC="ABCDEFGHIKLMNORST"
def lock(im,cx,cy,chars,s=1.0,open_=0.0,spin=(0,0,0,0)):
    c=Image.new("RGBA",(820,640),(0,0,0,0));d=ImageDraw.Draw(c)
    ox=int(110*open_)
    # shackle
    for col,wd in (((60,42,16),52),((196,150,66),38),((245,212,130),10)):
        d.arc([150+ox,40,670+ox,360],180,360,fill=col,width=wd)
        d.line([(150+ox+wd//2,200),(150+ox+wd//2,420 if open_<.05 else 270)],fill=col,width=wd)
        d.line([(670+ox-wd//2,200),(670+ox-wd//2,420)],fill=col,width=wd)
    c.alpha_composite(ROD,(110,390))
    c.alpha_composite(END,(60,280));c.alpha_composite(END,(668,280))
    d=ImageDraw.Draw(c)
    for i in range(4):
        x=152+i*129;c.alpha_composite(RING,(x,300));d=ImageDraw.Draw(c)
        d.rectangle([x+2,300,x+6,560],fill=(90,62,22))
        off=spin[i]%1.0
        for k in (-1,0,1):
            y=430+(k+(off))*95
            if 320<y<540:
                near=1-min(abs(y-430)/110,1)
                ch=chars[i] if k==0 else "•"
                d.text((x+64,y),ch,font=F(SER,int(34+56*near)),fill=(48,30,8,int(90+165*near)),anchor="mm")
    d.line([(140,372),(680,372)],fill=(255,240,190,200),width=4);d.line([(140,490),(680,490)],fill=(255,240,190,200),width=4)
    if s!=1:c=c.resize((int(820*s),int(640*s)),Image.BICUBIC)
    sh=Image.new("RGBA",c.size,(0,0,0,0));sh.paste((0,0,0,150),(0,0),c.split()[3]);sh=sh.filter(ImageFilter.GaussianBlur(18))
    p=(int(cx-c.width/2),int(cy-c.height/2))
    im.paste((0,0,0),(p[0],p[1]+28),sh.split()[3]);im.paste(c.convert("RGB"),p,c.split()[3])
def rnd(i,t,rate=11):return ABC[(int(t*rate)*(i*3+5)+i*7)%len(ABC)]
ILL="Lock drawing: illustration, not the real object"
def s0(t):
    im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,185,"FOUND ON A WELSH BEACH",MONOB,44,CYAN)
    txt(d,305,"A 400-YEAR-OLD",COND,108,WHITE,stroke=7)
    txt(d,440,"LOCK'S CODE",COND,140,GOLD,stroke=7)
    txt(d,570,"HAS BEEN CRACKED",COND,96,WHITE,stroke=7)
    lock(im,CX,920,[rnd(i,t) for i in range(4)],.98+.05*t/4,spin=[(t*1.7+i*.3)%1-.5 for i in range(4)])
    d=ImageDraw.Draw(im);note(d,1225,ILL);return im
def s1(t):
    k=t-T[1];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,230,"THE ANN FRANCIS",SER,80,GOLD);txt(d,335,"MERCHANT SHIP",COND,76,WHITE)
    put(im,CARD["wreck"],CX,760,ease(k/.25),.97+.05*k/4);d=ImageDraw.Draw(im)
    txt(d,1170,"SPAIN  →  NORFOLK, ENGLAND",MONOB,46,CYAN)
    return im
MAP=P("map");MX,MY=677,856
def s2(t):
    k=t-T[2];im=BG.copy()
    u=ease((k-.5)/2.6)
    cw=1150-720*u;ch=cw*0.86
    cx=640+(MX-640)*u;cy=484+(MY-60-484)*u
    x0=clamp(cx-cw/2,40,1240-cw);y0=clamp(cy-ch/2,0,968-ch) if ch<968 else (968-ch)/2
    m=MAP.crop((int(x0),int(y0),int(x0+cw),int(y0+ch))).resize((820,int(820*0.86)),Image.LANCZOS)
    px,py=90,420;im.paste(m,(px,py));d=ImageDraw.Draw(im)
    d.rectangle([px-8,py-8,px+828,py+m.height+8],outline=(226,196,130),width=8)
    if u>.8:
        X=px+(MX-x0)*820/cw;Y=py+(MY-y0)*820/cw
        rr=48+10*math.sin(t*6);d.ellipse([X-rr,Y-rr,X+rr,Y+rr],outline=(220,30,20),width=9)
    txt(d,220,"28 DECEMBER 1583",SER,80,GOLD)
    txt(d,320,"WRECKED AT MARGAM",COND,80,WHITE)
    note(d,1170,"Map: H. Llwyd, 'Cambriae Typus' (1500s)")
    note(d,1212,"National Library of Wales, public domain")
    return im
def s3(t):
    k=t-T[3];D=durs[3];im=BG.copy();d=ImageDraw.Draw(im)
    if k<D*.62:
        txt(d,230,"FOUND BY A",COND,80,WHITE);txt(d,340,"METAL DETECTORIST",COND,100,GOLD)
        sp=ease((k-D*.36)/1.0)
        turn=[((k-D*.36)*1.4+i*.2)%1-.5 if k>D*.36 and k<D*.58 else 0 for i in range(4)]
        ly=1060-290*ease((k-.4)/1.8)
        lock(im,CX,ly,[rnd(i,t,5) if D*.36<k<D*.58 else "?" for i in range(4)],.9,spin=turn)
        sand=ease((k-.4)/1.8)
        d=ImageDraw.Draw(im);pts=[(0,1290)]
        for x in range(0,1081,60):pts.append((x,880+190*sand+22*math.sin(x/97)))
        pts+=[(1080,1290)];d.polygon(pts,fill=(168,138,92))
        r2=np.random.default_rng(5)
        for _ in range(500):
            x=r2.integers(0,1080);y=r2.integers(int(920+190*sand),1190) if 920+190*sand<1188 else 1189;d.point((x,y),fill=(120,96,60))
        if k>D*.36:txt(d,470,"THE RINGS STILL TURNED",MONOB,52,CYAN)
        d.rounded_rectangle([120,1200,880,1250],14,fill=(8,28,28));note(d,1225,ILL)
    else:
        j=k-D*.62
        txt(d,230,"EXPERTS SUSPECT",COND,90,WHITE);txt(d,340,"A SMALL CHEST",COND,110,GOLD)
        put(im,CARD["lockA"],CX,800,ease(j/.25),.95+.04*j/3)
    return im
def s4(t):
    k=t-T[4];D=durs[4];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,230,"4 RINGS",COND,130,WHITE)
    if k>D*.2:txt(d,360,"× 6 LETTERS EACH",COND,84,CYAN)
    lock(im,CX,720,[rnd(i,t,14) for i in range(4)],.95,spin=[(t*3+i*.27)%1-.5 for i in range(4)]);d=ImageDraw.Draw(im)
    n=int(1296*ease((k-D*.38)/(D*.35)))
    if k>D*.38:
        txt(d,1060,f"{n:,}",SB,150,GOLD,stroke=7);txt(d,1165,"POSSIBLE CODES",MONOB,52,WHITE)
    note(d,1235,ILL+" · other letters invented");return im
def s5(t):
    k=t-T[5];im=Image.new("RGB",(W,H),(3,12,22));d=ImageDraw.Draw(im)
    for x in range(0,1081,60):d.line([(x,0),(x,H)],fill=(10,34,52),width=2)
    for y in range(0,H,60):d.line([(0,y),(1080,y)],fill=(10,34,52),width=2)
    txt(d,220,"CT SCAN",SER,110,CYAN);txt(d,330,"NO CUTTING, NO DAMAGE",MONOB,44,WHITE)
    if k<durs[5]*.34:
        put(im,CARD["lockB"],CX,800,ease(k/.25),1.02+.04*k/3)
    else:
        j=k-durs[5]*.34;al=ease((j-1.2)/1.4)
        d.rounded_rectangle([90,760,910,820],20,outline=CYAN,width=5)
        for i in range(4):
            x=180+i*170;off=(1-al)*[120,-95,70,-130][i]
            d.ellipse([x,610+off,x+120,970+off],outline=(150,240,250),width=7)
            d.ellipse([x+28,700+off,x+92,880+off],outline=(70,150,175),width=4)
            d.rectangle([x+44,722+off,x+76,760+off],fill=(255,205,80))
        sx=90+((j*.55)%1)*820;d.line([(sx,540),(sx,1040)],fill=(210,255,255),width=6)
        if al>.95:txt(d,1100,"NOTCHES LINE UP",COND,84,GOLD)
        note(d,1215,"Scan view: simplified illustration")
    return im
def s6(t):
    k=t-T[6];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,260,"THE CODE",COND,130,WHITE)
    ch=[];sp=[]
    for i,c in enumerate("ANCE"):
        if k>=LET[i]:ch.append(c);sp.append(0)
        else:ch.append(rnd(i,t,13));sp.append((t*3+i*.3)%1-.5)
    lock(im,CX,780,ch,1.05,spin=sp);d=ImageDraw.Draw(im)
    note(d,1215,ILL);return im
def s7(t):
    k=t-T[7];im=BG.copy()
    o=ease((k-durs[7]*.62)/.35)
    lock(im,CX-40,720,list("ANCE"),.98,open_=o);d=ImageDraw.Draw(im)
    txt(d,250,"TESTED THAT EVENING",COND,84,WHITE)
    if o>.5:txt(d,1060,"IT OPENS",SER,120,GOLD)
    txt(d,1160,"ON SHOW IN SWANSEA, WALES",MONOB,42,CYAN)
    note(d,1225,ILL);return im
def s8(t):
    k=t-T[8];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,240,"A · N · C · E",SER,120,GOLD,stroke=7)
    put(im,CARD["storm"],CX,720,ease(k/.3),.94+.04*k/5);d=ImageDraw.Draw(im)
    txt(d,1095,"A NAME? A WORD?",COND,90,WHITE);txt(d,1200,"COMMENT YOUR GUESS",MONOB,52,CYAN)
    return im
SC=[s0,s1,s2,s3,s4,s5,s6,s7,s8]
SRC=["Cardiff Univ. / Museum Wales via ScienceDaily","Discover Magazine · ScienceDaily","ScienceDaily · Discover Magazine","ScienceDaily (Cardiff Univ.)",
"Discover Magazine","ScienceDaily · Discover Magazine","ScienceDaily (Cardiff Univ.)","ScienceDaily · Discover Magazine","ScienceDaily (Cardiff Univ.)"]
def frame(t):
    i=0
    for k in range(1,N):
        if t>=T[k]-0.08:i=k
    im=SC[i](max(t,T[i]) if i else t)
    d=ImageDraw.Draw(im)
    for a,b,s in CH:
        if a<=t<b:
            k=clamp(1-(t-a)/.09);sz=int(84*(1+.12*k))
            txt(d,1370,s,SB,sz,GOLD if (any(c.isdigit() for c in s) or "ANCE" in s) else WHITE,maxw=800,stroke=10)
    txt(d,1470,"Source: "+SRC[i],SN,26,GREY,stroke=3)
    d.rectangle([100,1510,100+int(800*clamp(t/L)),1517],fill=GOLD)
    return im
def build_audio(path):
    import soundfile as sf
    wavs=np.load("work/wavs.npy",allow_pickle=True);n=int(L*SR);v=np.zeros(n,np.float32);m=np.zeros(n,np.float32)
    for i,w in enumerate(wavs):
        s=int(T[i]*SR);v[s:s+len(w)]+=w.astype(np.float32)
    v*=0.85/np.abs(v).max()
    tt=np.arange(n)/SR;r=np.random.default_rng(9)
    sea=np.convolve(r.standard_normal(n),np.ones(90)/90,mode="same")*(.35+.65*np.sin(2*np.pi*.14*tt)**2)
    pad=sum(np.sin(2*np.pi*f*tt) for f in (73.4,110,146.8))
    m+=(sea*.12+pad*.012).astype(np.float32)*np.clip((L-tt)/1.2,0,1).astype(np.float32)
    def click(at,a=.22,f=2100):
        s=int(at*SR);k=int(.05*SR);x=np.arange(k)/SR
        if s+k<n:m[s:s+k]+=((np.sin(2*np.pi*f*x)*.6+r.standard_normal(k)*.5)*np.exp(-x*140)*a).astype(np.float32)
    def thud(at,a=.4,f=90):
        s=int(at*SR);k=int(.5*SR);x=np.arange(k)/SR
        if s+k<n:m[s:s+k]+=(np.sin(2*np.pi*(f-40*x)*x)*np.exp(-x*9)*a).astype(np.float32)
    for j in range(8):click(.1+j*.17,.12)
    thud(T[2],.45,70)
    for j in range(10):click(T[4]+j*.13,.1)
    for j in range(6):click(T[3]+durs[3]*.36+j*.18,.14)
    for x in LET:click(T[6]+x,.4,1500);thud(T[6]+x,.18,140)
    click(T[7]+durs[7]*.62,.55,900);thud(T[7]+durs[7]*.65,.45,100)
    sf.write(path,np.tanh(v+m)*.95,SR)
def chunk(a):
    a0,b0,out=a
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for f in range(a0,b0):p.stdin.write(frame(f/FPS).tobytes())
    p.stdin.close();return p.wait()
if __name__=="__main__":
    print("L",L,[round(x,2) for x in T])
    if sys.argv[1]=="sheet":
        ts=[0,T[1]+2,T[2]+4,T[3]+2.8,T[3]+durs[3]*.8,T[4]+durs[4]*.85,T[5]+1,T[5]+durs[5]*.9,T[6]+LET[2]+.1,T[7]+durs[7]*.95,T[8]+3,T[3]+.5]
        sh=Image.new("RGB",(2160,1280))
        for k,x in enumerate(ts):sh.paste(frame(x).resize((360,640)),((k%6)*360,(k//6)*640))
        sh.save("work/sheet.png")
    else:
        build_audio("work/mix.wav");os.makedirs("work/ch",exist_ok=True)
        jobs=[(a,min(a+150,NF),f"work/ch/c{a:05d}.mp4") for a in range(0,NF,150)]
        with Pool(4) as p:print(set(p.map(chunk,jobs)))
        open("work/list.txt","w").write("".join(f"file '{os.path.abspath(j[2])}'\n" for j in jobs))
