import numpy as np, json, math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from multiprocessing import Pool
from photos import photo_card
W,H,FPS=1080,1920,30
CX=500  # centre of safe area (right 15% kept free)
FD="/usr/share/fonts/truetype/dejavu/"; _fc={}
def F(n,s):
    k=(n,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(FD+n+".ttf",int(s))
    return _fc[k]
SB,SER,MONO,MONOB,SN="DejaVuSans-Bold","DejaVuSerif-Bold","DejaVuSansMono","DejaVuSansMono-Bold","DejaVuSans"
INK=(38,36,30);PAPER=(236,229,204);AMBER=(255,196,70);WHITE=(246,246,240);REDC=(222,70,50)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
meta=json.load(open("work/meta.json"));durs=meta["durs"];SR=meta["sr"]
T=[];t=0.15
for d in durs:T.append(t);t+=d+0.26
E_=[T[i]+durs[i] for i in range(len(durs))]
L=round((E_[-1]+1.5)*FPS)/FPS;NF=int(round(L*FPS))
CAPS=["In 1952, a fog settled on London. Thousands of people died.",
 "It began on December 5. It was bitterly cold, so Londoners burned more coal.",
 "Then a lid of warmer air trapped the smoke over the city.",
 "Every day, about 1,000 tonnes of smoke particles poured into it.",
 "In places, people couldn't see their own feet.",
 "At one point, most buses were cancelled. In some cinemas, the audience couldn't even see the screen.",
 "On December 9, it finally cleared. About 4,000 people were known to have died.",
 "Later estimates put the toll as high as 12,000.",
 "Four years later, Britain passed the Clean Air Act.",
 "Could you find your way home, if you couldn't see your feet?"]
def chunks(text,t0,t1):
    g=[];cur=[]
    for w in text.split():
        cur.append(w);n=len(" ".join(cur))
        if len(cur)>=3 or n>=16 or w[-1] in ".,:;?!":g.append(" ".join(cur));cur=[]
    if cur:g.append(" ".join(cur))
    wt=[len(x)+(4 if x[-1] in ".,?!" else 1) for x in g];tot=sum(wt);a=t0;o=[]
    for x,w in zip(g,wt):b=a+(t1-t0)*w/tot;o.append((a,b,x));a=b
    return o
CH=[c for i,s in enumerate(CAPS) for c in chunks(s,T[i],E_[i])]

# ---- assets ----
P={k:Image.open(f"ph/{k}.png").convert("RGB") for k in ("trams","police","chim","graph")}
NA="Photo: Nationaal Archief, CC0 (W. van de Poll)"
CARD={"trams":photo_card(P["trams"],w=780,caption="LONDON FOG, undated",credit=NA,rot=-2.5),
      "police":photo_card(P["police"],w=780,caption="ANOTHER LONDON FOG",credit=NA,rot=2.2),
      "chim":photo_card(P["chim"],w=780,caption="LONDON CHIMNEY POTS, 2005",credit="Photo: A. Pingstone, public domain",rot=2.6)}
def bgmake(key):
    im=ImageOps.fit(P[key],(1188,2112)).convert("L").filter(ImageFilter.GaussianBlur(9))
    return ImageOps.colorize(im,(10,12,9),(112,114,88))
BG={k:bgmake(k) for k in ("trams","police","chim")}
def noise(seed,cell):
    r=np.random.default_rng(seed).random((2112//cell+2,2160//cell+2))
    im=Image.fromarray((r*255).astype(np.uint8)).resize((2160,2112),Image.BICUBIC)
    a=np.array(im,np.float32)/255
    a[:,1920:]=a[:,1920:]*(1-np.linspace(0,1,240))+a[:,:240]*np.linspace(0,1,240)
    return Image.fromarray((np.clip((a[:,:1920+240]-.3)*1.7,0,1)*255).astype(np.uint8))
FOG=[noise(1,190),noise(2,110)]
FOGCOL=Image.new("RGB",(W,H),(168,168,134))
def fog(img,t,amt):
    for k,(n,sp) in enumerate(zip(FOG,(38,-60))):
        off=int(t*sp)%1920
        m=Image.new("L",(W,H));m.paste(n,(-off,0));m.paste(n,(1920-off,0))
        m=m.point(lambda v:int(v*amt*(0.6 if k else 1)))
        img=Image.composite(FOGCOL,img,m)
    return img
def back(key,t,t0,dark=0):
    z=(t-t0)*7
    return BG[key].crop((int(54-min(z,50)/2),96,int(54-min(z,50)/2)+W,96+H)).copy()
def put(base,im,cx,cy,a=1.0,s=1.0):
    if a<=0:return
    if s!=1:im=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    m=im.split()[3]
    if a<1:m=m.point(lambda v:int(v*a))
    base.paste(im.convert("RGB"),(int(cx-im.width/2),int(cy-im.height/2)),m)
def txt(d,y,s,font,size,col,x=CX,maxw=820,stroke=5):
    while d.textlength(s,font=F(font,size))>maxw:size-=2
    d.text((x,y),s,font=F(font,size),fill=col,anchor="mm",stroke_width=stroke,stroke_fill=(8,8,6))
def slip(lines,w,rot,size=40,head=None,foot=None):
    lh=int(size*1.5);h=50+(lh if head else 0)+lh*len(lines)+(44 if foot else 0)
    c=Image.new("RGBA",(w,h),PAPER+(255,));d=ImageDraw.Draw(c);y=25+lh//2
    d.rectangle([0,0,w-1,h-1],outline=(150,138,100),width=3)
    if head:d.text((w//2,y),head,font=F(MONOB,int(size*.7)),fill=(160,40,28),anchor="mm");y+=lh
    for s,col,sz in lines:
        z=sz
        while d.textlength(s,font=F(MONOB,z))>w-50:z-=2
        d.text((w//2,y),s,font=F(MONOB,z),fill=col,anchor="mm");y+=lh
    if foot:d.text((w//2,h-28),foot,font=F(MONO,24),fill=(100,90,70),anchor="mm")
    return c.rotate(rot,expand=True,resample=Image.BICUBIC)
def slide(t,t0,dist=60):return (1-ease((t-t0)/.35))*dist

# ---- scenes ----
def s_hook(t):
    im=back("trams",t,0);im=fog(im,t,.45);d=ImageDraw.Draw(im)
    txt(d,230,"LONDON · DECEMBER 1952",MONOB,44,(228,222,190))
    txt(d,365,"A FOG",SER,150,WHITE,stroke=7)
    txt(d,520,"KILLED",SER,150,REDC,stroke=7)
    txt(d,665,"THOUSANDS",SER,124,WHITE,stroke=7)
    put(im,CARD["trams"],CX,995,s=0.86+0.02*ease(t/4))
    return im
def s_date(t):
    im=back("chim",t,T[1]);im=fog(im,t,.3)
    k=t-T[1]
    page=slip([("DECEMBER",INK,56),("5",(160,40,28),150),("1952 · bitterly cold",INK,40)],520,-3,size=100)
    put(im,page,CX,440-slide(t,T[1]),ease(k/.25),0.88)
    if k>2.0:put(im,CARD["chim"],CX,975+slide(t,T[1]+2.0),ease((k-2)/.3),0.9)
    return im
def smoke(d,x,y,t,ph,top):
    for i in range(9):
        u=((t*0.22+i/9+ph)%1)
        yy=y-u*(y-top);r=14+u*55;xx=x+math.sin(u*7+ph*9)*30+u*40
        g=int(60+u*40);d.ellipse([xx-r,yy-r,xx+r,yy+r],fill=(g,g,g-10,int(210*(1-u*.55))))
def s_lid(t):
    k=t-T[2];im=Image.new("RGB",(W,H),(30,40,52))
    ov=Image.new("RGBA",(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    lid=int(360+260*ease(k/2.6))
    d.rectangle([0,lid-140,W,lid],fill=(190,96,50,235))
    haze=ease((t-T[2]-1.5)/4)
    d.rectangle([0,lid,W,1180],fill=(130,128,90,int(190*haze)))
    xs=[130,320,520,720,900]
    for i,x in enumerate(xs):smoke(d,x,950+(i%2)*40,t,i*.17,lid+30)
    for i,x in enumerate(range(-20,1100,190)):
        top=1010+(i%2)*45
        d.rectangle([x,top,x+170,1200],fill=(14,14,12,255));d.polygon([(x,top),(x+85,top-60),(x+170,top)],fill=(14,14,12,255))
        d.rectangle([x+120,top-90,x+145,top-20],fill=(14,14,12,255))
    im.paste(ov.convert("RGB"),(0,0),ov.split()[3]);d=ImageDraw.Draw(im)
    txt(d,lid-70,"WARMER AIR = THE LID",MONOB,44,WHITE)
    txt(d,lid+60,"COLD AIR + COAL SMOKE",MONOB,40,(240,236,200))
    for x in (160,500,840):
        d.line([(x,lid-250),(x,lid-165)],fill=WHITE,width=10);d.polygon([(x-24,lid-175),(x+24,lid-175),(x,lid-142)],fill=WHITE)
    if t>=T[3]:
        u=ease((t-T[3]-.2)/1.8);a=ease((t-T[3])/.3)
        put(im,slip([(f"~{int(1000*u):,}",(160,40,28),120),("TONNES OF SMOKE",INK,48),("EVERY DAY OF THE FOG",INK,38)],740,-2,size=96,foot="Source: Met Office"),CX,830,a)
    txt(d,1215,"Illustration, not to scale",SN,28,(205,205,190),stroke=3)
    return im
def s_feet(t):
    k=t-T[4];im=Image.new("RGB",(W,H),(74,76,58));d=ImageDraw.Draw(im)
    for y in range(930,1180,70):d.line([(0,y),(W,y)],fill=(52,54,40),width=4)
    for x,fl in ((370,-1),(630,1)):
        d.rectangle([x-55,700,x+55,980],fill=(22,22,34))
        d.rounded_rectangle([x-70+min(0,fl*50),950,x+70+max(0,fl*50),1050],45,fill=(12,10,8))
    im=fog(im,t,.12)
    a=ease((k-.7)/1.8)
    m=np.clip((np.arange(H)-640)/330,0,1)*235*a
    im=Image.composite(FOGCOL,im,Image.fromarray(np.tile(m[:,None],(1,W)).astype(np.uint8)))
    d=ImageDraw.Draw(im)
    txt(d,300,"COULDN'T SEE",SER,100,WHITE)
    txt(d,430,"THEIR OWN FEET",SER,100,AMBER)
    txt(d,540,"Isle of Dogs, London",MONOB,42,(235,232,205))
    txt(d,1215,"Illustration",SN,28,(30,30,24),stroke=0)
    return im
def s_city(t):
    k=t-T[5];half=durs[5]*0.45
    if k<half:
        im=back("police",t,T[5]);im=fog(im,t,.35)
        put(im,CARD["police"],CX,700+slide(t,T[5]),1,0.98)
        d=ImageDraw.Draw(im);txt(d,240,"MOST BUSES CANCELLED",SB,70,WHITE)
    else:
        im=Image.new("RGB",(W,H),(12,10,10));d=ImageDraw.Draw(im)
        d.polygon([(110,380),(890,380),(840,820),(160,820)],fill=(226,224,206))
        txt(d,600,"THE END?",SER,100,(70,66,56),stroke=0)
        haze=ease((k-half)/2.4)
        ov=Image.new("RGB",(W,H),(112,112,86))
        m=FOG[0].crop((int(t*40)%800,0,int(t*40)%800+W,H)).point(lambda v:int(min(255,(v*.5+175)*haze)))
        band=Image.new("L",(W,H),0);band.paste(m.crop((0,300,W,960)),(0,300));band=band.filter(ImageFilter.GaussianBlur(40))
        im=Image.composite(ov,im,band);d=ImageDraw.Draw(im)
        for row,y in enumerate((960,1060,1160)):
            for x in range(60+row%2*60,1080,150):d.ellipse([x,y,x+90,y+100],fill=(2,2,2));d.rounded_rectangle([x-20,y+75,x+110,y+170],40,fill=(2,2,2))
        txt(d,230,"EVEN INSIDE CINEMAS",SB,70,AMBER)
        txt(d,1215,"Illustration",SN,28,(200,200,190),stroke=3)
    return im
def graphcard(rev):
    g=P["graph"];gw=640;gh=int(g.height*gw/g.width);g=g.resize((gw,gh),Image.LANCZOS)
    # reveal the plotted days from left to right
    x0,x1=int(gw*.14),int(gw*.87);y1=int(gh*.915)
    cut=int(x0+(x1-x0)*rev)
    if cut<x1:ImageDraw.Draw(g).rectangle([cut,int(gh*.075),x1,int(gh*.90)],fill=g.getpixel((int(gw*.93),int(gh*.5))))
    c=Image.new("RGBA",(gw+40,gh+90),PAPER+(255,));c.paste(g,(20,20));d=ImageDraw.Draw(c)
    d.text(((gw+40)//2,gh+55),"UK Committee on Air Pollution, 1953 · public domain",font=F(MONO,19),fill=(90,80,62),anchor="mm")
    return c.rotate(-1.4,expand=True,resample=Image.BICUBIC)
def s_graph(t):
    k=t-T[6];im=back("police",t,T[6]).point(lambda v:int(v*.45))
    rev=ease((k-.2)/4.2)
    put(im,graphcard(rev),CX,595,1,0.84)
    d=ImageDraw.Draw(im);txt(d,150,"DEATHS vs SMOKE, DEC 1952",MONOB,48,WHITE)
    if t>=T[6]+durs[6]*.55 and t<T[7]:
        put(im,slip([("~4,000",(160,40,28),110),("KNOWN DEAD",INK,46)],600,3,size=66),CX,1120,ease((t-T[6]-durs[6]*.55)/.25))
    if t>=T[7]:
        u=ease((t-T[7]-.3)/1.5)
        put(im,slip([(f"{int(4000+8000*u):,}",(160,40,28),120),("LATER ESTIMATES, UP TO",INK,40)],660,-2.5,size=70),CX,1120)
    return im
def s_act(t):
    k=t-T[8];im=back("chim",t,T[8]);im=fog(im,t,.4*(1-ease(k/2.5)))
    put(im,slip([("CLEAN AIR",INK,100),("ACT",INK,100),("1956",(160,40,28),130)],660,-2,size=100,head="BRITAIN"),CX,450-slide(t,T[8]),ease(k/.2),0.88)
    put(im,CARD["chim"],CX,990,ease((k-.6)/.4),0.82)
    return im
def s_end(t):
    k=t-T[9];im=back("trams",t,T[9]);im=fog(im,t,.45+.2*ease(k/3));d=ImageDraw.Draw(im)
    txt(d,330,"COULD YOU FIND",SER,90,WHITE)
    txt(d,450,"YOUR WAY HOME?",SER,90,AMBER)
    put(im,CARD["trams"],CX,810,1,0.82 if k<=durs[9]*.8 else 0.76)
    if k>durs[9]*.8:
        txt(d,1135,"FOLLOW FOR HISTORY",SB,56,WHITE);txt(d,1210,"THEY NEVER TAUGHT YOU",SB,56,AMBER)
    return im
def daystrip(im,t):
    if not (T[1]<=t<T[2] or T[4]<=t<T[6]):return
    d=ImageDraw.Draw(im)
    d.rounded_rectangle([250,85,750,160],12,fill=(24,24,20),outline=AMBER,width=3)
    d.text((CX,123),"5–9 DECEMBER 1952",font=F(MONOB,36),fill=AMBER,anchor="mm")
SRC=[(0,"Sources: Met Office · London Museum"),(T[1],"Sources: Met Office · Britannica"),(T[3],"Source: Met Office"),(T[5],"Sources: London Museum · Britannica"),
     (T[6],"Sources: Met Office · Britannica"),(T[7],"Sources: National Archives (UK) · London Museum"),(T[8],"Sources: Britannica · London Museum"),(T[9],"AI voice")]
SCENES=[(0,s_hook),(T[1],s_date),(T[2],s_lid),(T[4],s_feet),(T[5],s_city),(T[6],s_graph),(T[8],s_act),(T[9],s_end)]
def frame(t,fi=None):
    i=max(k for k,(a,_) in enumerate(SCENES) if t>=a-1e-6 or k==0)
    a,f=SCENES[i];im=f(t)
    if i>0 and t-a<0.3: im=Image.composite(FOGCOL,im,Image.new("L",(W,H),int(255*(1-(t-a)/.3))))  # fog wipe
    daystrip(im,t)
    # bottom shade
    sh=np.clip((np.arange(H)-1200)/180,0,1)*215
    im=Image.composite(Image.new("RGB",(W,H),(8,9,7)),im,Image.fromarray(np.tile(sh[:,None],(1,W)).astype(np.uint8)))
    d=ImageDraw.Draw(im)
    for a,b,s in CH:
        if a<=t<b:
            txt(d,1350,s,SB,int(80*(1+.12*clamp(1-(t-a)/.09))),AMBER if any(c.isdigit() for c in s) else WHITE,maxw=800,stroke=10)
    src=[s for a,s in SRC if t>=a][-1]
    txt(d,1465,src,SN,28,(190,192,175),stroke=3)
    d.rectangle([90,1508,90+int(820*clamp(t/L)),1514],fill=AMBER)
    return im
def build_audio(path):
    import soundfile as sf
    wavs=np.load("work/wavs.npy",allow_pickle=True);n=int((L+.5)*SR);mix=np.zeros(n,np.float32);v=np.zeros(n,np.float32)
    for i,w in enumerate(wavs):s=int(T[i]*SR);v[s:s+len(w)]+=w.astype(np.float32)
    v*=0.85/np.abs(v).max()
    tt=np.arange(n)/SR;rng=np.random.default_rng(11)
    wind=np.convolve(rng.standard_normal(n),np.ones(90)/90,mode="same")*(.6+.4*np.sin(2*np.pi*.13*tt))
    pad=np.sin(2*np.pi*73.4*tt)+.5*np.sin(2*np.pi*110*tt+1)+.3*np.sin(2*np.pi*87.3*tt)
    env=np.clip(tt/1.0,0,1)*np.clip((L-tt)/1.2,0,1)
    mix+=((wind*.22+pad*.025)*env).astype(np.float32)
    def horn(at,amp=.12,dur=1.6):
        s=int(at*SR);m=min(int(dur*SR),n-s);x=np.arange(m)/SR
        e=np.clip(x/.25,0,1)*np.clip((dur-x)/.5,0,1)
        mix[s:s+m]+=((np.sin(2*np.pi*98*x)+.5*np.sin(2*np.pi*147*x)+.25*np.sin(2*np.pi*196*x))*e*amp).astype(np.float32)
    def thud(at,amp=.35):
        s=int(at*SR);m=int(.4*SR);x=np.arange(m)/SR;mix[s:s+m]+=(np.sin(2*np.pi*(90-45*x)*x)*np.exp(-x*9)*amp).astype(np.float32)
    horn(0.0,.13);horn(T[4]-.1,.09);horn(T[9]-.1,.09)
    for at in (T[1],T[3],T[6]+durs[6]*.55,T[8]):thud(at+.05)
    sf.write(path,(np.tanh(mix+v)*.95)[:int(L*SR)],SR)
def chunk(a_):
    a,b,out=a_
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","20","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for fi in range(a,b):p.stdin.write(frame(fi/FPS).tobytes())
    p.stdin.close();return p.wait()
if __name__=="__main__":
    m=sys.argv[1];print("L",L,[round(x,2) for x in T])
    if m=="sheet":
        ts=[0,T[1]+3.2,T[2]+3,T[3]+2.5,T[4]+2.4,T[5]+1.5,T[5]+5,T[6]+4.5,T[7]+2.5,T[8]+2,T[9]+1.5,T[9]+2.9]
        sh=Image.new("RGB",(2160,1280))
        for k,x in enumerate(ts):sh.paste(frame(x).resize((360,640)),((k%6)*360,(k//6)*640))
        sh.save("work/sheet.png")
    elif m=="audio":build_audio("work/mix.wav")
    else:
        os.makedirs("work/chunks",exist_ok=True)
        jobs=[(a,min(NF,a+150),f"work/chunks/c{k:03d}.mp4") for k,a in enumerate(range(0,NF,150))]
        with Pool(4) as p:print(set(p.map(chunk,jobs,chunksize=1)))
        open("work/list.txt","w").write("".join(f"file '{os.path.abspath(j[2])}'\n" for j in jobs))
