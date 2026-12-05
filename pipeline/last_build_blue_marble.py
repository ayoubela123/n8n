import numpy as np, json, math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageOps
from multiprocessing import Pool
from photos import photo_card
W,H,FPS=1080,1920,30; CX=500
FD="/usr/share/fonts/truetype/dejavu/";_fc={}
def F(n,s):
    k=(n,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(FD+n+".ttf",int(s))
    return _fc[k]
SB,COND,SER,MONO,MONOB,SN="DejaVuSans-Bold","DejaVuSansCondensed-Bold","DejaVuSerif-Bold","DejaVuSansMono","DejaVuSansMono-Bold","DejaVuSans"
WHITE=(244,244,240);YEL=(255,212,70);BLUE=(120,190,255);GREY=(165,172,188)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
meta=json.load(open("work/meta.json"));durs=meta["durs"];SR=meta["sr"];N=len(durs)
T=[];t=0.05
for d in durs:T.append(t);t+=d+0.22
E_=[T[i]+durs[i] for i in range(N)]
L=round((E_[-1]+1.3)*FPS)/FPS;NF=int(round(L*FPS))
CAPS=["The most famous photo of Earth was upside down.",
"December 7, 1972. Apollo 17 is about 5 hours into its flight to the Moon.",
"Some 29,000 km out, with the Sun behind them, the crew sees an almost fully lit Earth.",
"One of them takes this picture, with a 70 mm camera.",
"But in the original, the South Pole is at the top.",
"So before the world saw it, it was turned around, and cropped.",
"Now look. Africa. Arabia. Madagascar. And the white cap of Antarctica.",
"NASA noted it was the first time an Apollo flight path let them photograph that southern ice cap.",
"It became one of the most reproduced photos in history. Which way up would you hang it?"]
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
# ---- photos ----
ORIG=Image.open("ph/orig.png").convert("RGB")
EX,EY,ER=758,557,498
def disc(size):
    g=ORIG.crop((EX-ER,EY-ER,EX+ER,EY+ER)).resize((size,size),Image.LANCZOS)
    m=Image.new("L",(size*3,size*3),0);ImageDraw.Draw(m).ellipse([6,6,size*3-6,size*3-6],fill=255)
    g.putalpha(m.resize((size,size),Image.LANCZOS));return g
G=disc(996)
PD="Photo: NASA, public domain"
CARD={"launch":photo_card(Image.open("ph/launch.png"),w=800,caption="APOLLO 17 NIGHT LAUNCH",credit=PD,rot=-2.4,sepia=False),
"roll":photo_card(Image.open("ph/roll.png"),w=800,caption="APOLLO 17 ON THE PAD",credit=PD,rot=2.4),
"cam":photo_card(Image.open("ph/cam.png"),w=800,caption="APOLLO 11 HASSELBLAD (70 mm)",credit="Photo: Smithsonian, CC0, via Wikimedia",rot=2.0,sepia=False),
"orig":photo_card(ORIG.crop((0,0,1920,1306)),w=800,caption="THE FRAME AS TAKEN",credit="Frame AS17-148-22727 · NASA, public domain",rot=-2.0,sepia=False)}
def colour(key,src,cap,cred,rot):
    flat=photo_card(src,w=800,caption=cap,credit=cred,rot=0,sepia=False)
    ph=ImageOps.fit(src,(756,int(756*.68)),Image.LANCZOS)
    flat.paste(ph,(35+22,35+22));return flat.rotate(rot,expand=True,resample=Image.BICUBIC)
CARD["orig"]=colour("orig",ORIG.crop((0,0,1920,1306)),"THE FRAME AS TAKEN","Frame AS17-148-22727 · NASA, public domain",-2.0)
CARD["launch"]=colour("launch",Image.open("ph/launch.png").convert("RGB"),"APOLLO 17 NIGHT LAUNCH",PD,-2.4)
rng=np.random.default_rng(1972)
bg=np.zeros((H,W,3),np.float32);yy=np.linspace(0,1,H)[:,None]
bg[...,0]=4+6*yy;bg[...,1]=5+7*yy;bg[...,2]=14+16*yy
BG=Image.fromarray(bg.astype(np.uint8))
STARS=[(rng.integers(0,W),rng.integers(0,H),rng.random()) for _ in range(330)]
def space(t):
    im=BG.copy();d=ImageDraw.Draw(im)
    for x,y,s in STARS:
        v=int(70+150*s*(.75+.25*math.sin(t*2+x)));r=1 if s<.9 else 2
        x2=(x-t*6*(.3+s))%W;d.ellipse([x2-r,y-r,x2+r,y+r],fill=(v,v,v))
    return im
def globe(im,cx,cy,R,ang=0,a=1.0):
    g=G.resize((int(2*R),int(2*R)),Image.BICUBIC)
    if ang:g=g.rotate(ang,resample=Image.BICUBIC)
    m=g.split()[3]
    if a<1:m=m.point(lambda v:int(v*a))
    im.paste(g.convert("RGB"),(int(cx-g.width/2),int(cy-g.height/2)),m)
def put(base,im,cx,cy,a=1.0,s=1.0):
    if a<=0:return
    if s!=1:im=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    m=im.split()[3]
    if a<1:m=m.point(lambda v:int(v*a))
    base.paste(im.convert("RGB"),(int(cx-im.width/2),int(cy-im.height/2)),m)
def txt(d,y,s,font,size,col,x=CX,maxw=780,stroke=5):
    while d.textlength(s,font=F(font,size))>maxw:size-=2
    d.text((x,y),s,font=F(font,size),fill=col,anchor="mm",stroke_width=stroke,stroke_fill=(2,3,10))
def credit(d,y,s="Photo: NASA, AS17-148-22727, public domain"):txt(d,y,s,SN,28,GREY,stroke=3)
def s0(t):
    im=space(t);globe(im,CX,880,350+14*ease(t/3));d=ImageDraw.Draw(im)
    txt(d,180,"THE MOST FAMOUS PHOTO OF EARTH",MONOB,40,BLUE)
    txt(d,290,"IT WAS TAKEN",COND,100,WHITE,stroke=7)
    txt(d,410,"UPSIDE DOWN",COND,130,YEL,stroke=7)
    credit(d,1270);return im
def s1(t):
    k=t-T[1];im=space(t);d=ImageDraw.Draw(im)
    txt(d,230,"7 DECEMBER 1972",SER,80,YEL);txt(d,330,"APOLLO 17",COND,100,WHITE)
    if k<durs[1]*.5:put(im,CARD["launch"],CX,830+(1-ease(k/.35))*80,ease(k/.25),.98+.05*k/4)
    else:
        put(im,CARD["roll"],CX,830,ease((k-durs[1]*.5)/.25),.98+.04*(k-durs[1]*.5)/4)
        d=ImageDraw.Draw(im);txt(d,1220,"About 5 hours after launch",MONOB,46,BLUE)
    return im
def s2(t):
    k=t-T[2];im=space(t);d=ImageDraw.Draw(im)
    txt(d,210,"ABOUT 29,000 KM OUT",COND,90,WHITE)
    sx,sy=CX,380
    for r,c in ((110,(60,45,10)),(80,(130,95,20)),(52,(255,215,90))):d.ellipse([sx-r,sy-r,sx+r,sy+r],fill=c)
    d.text((sx+190,sy),"SUN",font=F(MONOB,40),fill=YEL,anchor="mm")
    shipy=620+8*math.sin(t*2)
    for off in (-170,0,170):
        for j in range(12):
            u=(j/12+t*.35)%1;y=sy+110+u*(1000-sy-300);d.line([(sx+off*u,y),(sx+off*u*1.02,y+22)],fill=(190,150,50),width=5)
    d.polygon([(sx,shipy+45),(sx-32,shipy-20),(sx+32,shipy-20)],fill=(205,210,218));d.rectangle([sx-32,shipy-62,sx+32,shipy-20],fill=(160,168,180))
    d.text((sx+150,shipy-20),"CREW",font=F(MONOB,40),fill=WHITE,anchor="mm")
    # lit Earth drawn as a plain disc (diagram)
    cy=1000;R=170;d.ellipse([CX-R,cy-R,CX+R,cy+R],fill=(52,120,200),outline=(190,225,255),width=8)
    d.text((CX,cy),"EARTH",font=F(MONOB,52),fill=WHITE,anchor="mm",stroke_width=4,stroke_fill=(10,40,80))
    if k>durs[2]*.55:txt(d,1215,"Day side faces the crew",MONOB,42,BLUE)
    txt(d,1270,"Diagram: illustration, not to scale",SN,28,GREY,stroke=3);return im
def s3(t):
    k=t-T[3];im=space(t);d=ImageDraw.Draw(im)
    txt(d,230,"ONE CLICK",COND,120,YEL);txt(d,340,"70 mm film",MONOB,52,WHITE)
    put(im,CARD["cam"],CX,830,ease(k/.25),.97+.06*k/4)
    if k>durs[3]*.7:
        f=1-clamp((k-durs[3]*.7)/.35)
        if f>0:im=Image.blend(im,Image.new("RGB",(W,H),(255,255,255)),f*.85)
    return im
def s4(t):
    k=t-T[4];im=space(t);d=ImageDraw.Draw(im)
    txt(d,200,"THE ORIGINAL",COND,100,WHITE)
    put(im,CARD["orig"],CX,760,ease(k/.25),1.0+.04*k/3);d=ImageDraw.Draw(im)
    if k>1.0:
        a=ease((k-1.0)/.3)
        txt(d,1160,"↑ SOUTH POLE ON TOP",SB,60,YEL)
    return im
def s5(t):
    k=t-T[5];im=space(t)
    u=ease((k-.5)/1.6);z=ease((k-2.2)/1.0)
    R=250+130*z
    # wide original frame shrinks away into the cropped disc
    globe(im,CX,760,R,ang=-180*u);d=ImageDraw.Draw(im)
    if z<1:
        c=int(235*(1-z));h=R+70+60*z
        d.rectangle([CX-h,760-h,CX+h,760+h],outline=(c,c,c),width=6)
    txt(d,220,"TURNED AROUND" if k<2.2 else "AND CROPPED",COND,100,YEL)
    txt(d,1215,"Animation of the NASA photo",SN,28,GREY,stroke=3);credit(d,1270);return im
R6=385;C6=(CX,760)
def pt(x,y,R=R6,c=C6):return (c[0]+(x-450)*R/450,c[1]+(y-450)*R/450)
def tag(d,p,q,s,a):
    d.line([p,q],fill=YEL,width=6);d.ellipse([p[0]-12,p[1]-12,p[0]+12,p[1]+12],fill=YEL,outline=(0,0,0),width=3)
    w=d.textlength(s,font=F(MONOB,44))+30
    d.rounded_rectangle([q[0]-w/2,q[1]-34,q[0]+w/2,q[1]+34],12,fill=(6,8,18),outline=YEL,width=4)
    d.text(q,s,font=F(MONOB,44),fill=WHITE,anchor="mm")
def s6(t):
    k=t-T[6];im=space(t);globe(im,*C6,R6,ang=180);d=ImageDraw.Draw(im)
    txt(d,230,"NOW LOOK",COND,100,WHITE)
    d_=durs[6]
    if k>d_*.18:tag(d,pt(310,270),(220,520),"AFRICA",1)
    if k>d_*.34:tag(d,pt(500,80),(710,350),"ARABIA",1)
    if k>d_*.52:tag(d,pt(520,375),(700,800),"MADAGASCAR",1)
    if k>d_*.75:tag(d,pt(470,830),(300,1170),"ANTARCTICA",1)
    credit(d,1270);return im
def s7(t):
    k=t-T[7];im=space(t);u=ease(k/2.2)
    R=385+345*u;cy=760+(-330)*u*1.0
    # push in on the southern ice cap
    layer=space(t);globe(layer,CX,cy,R,ang=180)
    mask=Image.new("L",(W,H),0);md=ImageDraw.Draw(mask);md.rounded_rectangle([90,330,910,1200],30,fill=255)
    im.paste(layer,(0,0),mask);d=ImageDraw.Draw(im);d.rounded_rectangle([90,330,910,1200],30,outline=(230,230,225),width=5)
    txt(d,190,"A FIRST FOR APOLLO",COND,84,YEL);txt(d,280,"the south polar ice cap",MONOB,44,WHITE)
    credit(d,1250);return im
def s8(t):
    k=t-T[8];im=space(t)
    if k<durs[8]*.52:
        globe(im,CX,780,350,ang=180);d=ImageDraw.Draw(im)
        txt(d,230,"ONE OF THE MOST",COND,84,WHITE);txt(d,325,"REPRODUCED PHOTOS",COND,84,YEL);credit(d,1250)
    else:
        u=k-durs[8]*.52
        globe(im,285,770,198,ang=180);globe(im,705,770,198,ang=0);d=ImageDraw.Draw(im)
        txt(d,260,"WHICH WAY UP",COND,110,WHITE);txt(d,385,"WOULD YOU HANG IT?",COND,90,YEL)
        txt(d,1030,"A",SB,80,YEL,x=285);txt(d,1030,"B",SB,80,YEL,x=705)
        if t>E_[8]-.3:txt(d,1150,"FOLLOW FOR HISTORY",SB,48,WHITE);txt(d,1210,"THEY NEVER TAUGHT YOU",SB,48,YEL)
        credit(d,1270)
    return im
SC=[s0,s1,s2,s3,s4,s5,s6,s7,s8]
SRC=["NASA · Wikipedia"]*N
SRC[1]="Wikipedia · NASA";SRC[2]="Wikipedia · Fstoppers";SRC[3]="NASA · Wikipedia";SRC[4]="Wikipedia · FOX 9";SRC[5]="Wikipedia · FOX 9";SRC[6]="NASA caption";SRC[7]="NASA caption"
def frame(t):
    i=max([k for k in range(N) if t>=T[k]] or [0])
    im=SC[i](t)
    if i>0 and i not in (5,6) and t-T[i]<0.2:
        im=Image.blend(Image.new("RGB",(W,H),(4,5,14)),im,clamp((t-T[i])/.2))
    d=ImageDraw.Draw(im)
    for a,b,s in CH:
        if a<=t<b:txt(d,1375,s,SB,int(72*(1+.1*clamp(1-(t-a)/.09))),YEL if any(c.isdigit() for c in s) else WHITE,maxw=760,stroke=10)
    txt(d,1465,"Source: "+SRC[i]+" · AI voice",SN,26,GREY,maxw=780,stroke=3)
    d.rectangle([110,1505,110+int(780*clamp(t/L)),1511],fill=BLUE)
    return im
def build_audio(path):
    import soundfile as sf
    wavs=np.load("work/wavs.npy",allow_pickle=True);n=int((L+.5)*SR);mix=np.zeros(n,np.float32);v=np.zeros(n,np.float32)
    for i,w in enumerate(wavs):s=int(T[i]*SR);v[s:s+len(w)]+=w.astype(np.float32)
    v*=0.85/np.abs(v).max();tt=np.arange(n)/SR;r=np.random.default_rng(7)
    pad=sum(np.sin(2*np.pi*f*tt+p)*(.6+.4*np.sin(2*np.pi*m*tt+p)) for f,p,m in ((110,0,.11),(164.8,1,.07),(220.3,2,.13),(277.2,3,.05)))
    env=np.clip(tt/.8,0,1)*np.clip((L-tt)/1.2,0,1)
    mix+=(pad*.018*env).astype(np.float32)
    def add(at,x):s=int(at*SR);m=min(len(x),n-s);mix[s:s+m]+=x[:m].astype(np.float32)
    x=np.arange(int(.18*SR))/SR;beep=np.sin(2*np.pi*2525*x)*.05
    for at in (T[1]-.2,T[8]-.2):add(at,beep)
    y=np.arange(int(1.6*SR))/SR;wh=np.convolve(r.standard_normal(len(y)),np.ones(24)/24,mode="same")*np.sin(np.pi*y/1.6)**2*.5
    add(T[5]+.5,wh)
    z=np.arange(int(.08*SR))/SR;click=r.standard_normal(len(z))*np.exp(-z*70)*.35
    add(T[3]+durs[3]*.7,click);add(T[3]+durs[3]*.7+.11,click*.6)
    q=np.arange(int(.5*SR))/SR
    for j,f in enumerate((.18,.34,.52,.75)):add(T[6]+durs[6]*f,np.sin(2*np.pi*(520+110*j)*q)*np.exp(-q*9)*.09)
    sf.write(path,(np.tanh(mix+v)*.95)[:int(L*SR)],SR)
def chunk(a_):
    a,b,out=a_
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","20","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for fi in range(a,b):p.stdin.write(frame(fi/FPS).tobytes())
    p.stdin.close();return p.wait()
if __name__=="__main__":
    m=sys.argv[1];print("L",L)
    if m=="sheet":
        ts=[0,T[1]+1.5,T[1]+durs[1]*.8,T[2]+durs[2]*.8,T[3]+1.5,T[4]+2,T[5]+1.2,T[5]+durs[5]*.95,T[6]+durs[6]*.9,T[7]+3,T[8]+1.5,E_[8]]
        sh=Image.new("RGB",(2160,1280))
        for k,x in enumerate(ts):sh.paste(frame(x).resize((360,640)),((k%6)*360,(k//6)*640))
        sh.save("work/sheet.png")
    elif m=="audio":build_audio("work/mix.wav")
    else:
        os.makedirs("work/chunks",exist_ok=True)
        jobs=[(a,min(NF,a+150),f"work/chunks/c{k:03d}.mp4") for k,a in enumerate(range(0,NF,150))]
        with Pool(4) as p:print(set(p.map(chunk,jobs,chunksize=1)))
        open("work/list.txt","w").write("".join(f"file '{os.path.abspath(j[2])}'\n" for j in jobs))
