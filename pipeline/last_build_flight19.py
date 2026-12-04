import numpy as np, json, math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool
from photos import photo_card
W,H,FPS=1080,1920,30; CX=500
FD="/usr/share/fonts/truetype/dejavu/";_fc={}
def F(n,s):
    k=(n,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(FD+n+".ttf",int(s))
    return _fc[k]
SB,COND,MONO,MONOB,SN="DejaVuSans-Bold","DejaVuSansCondensed-Bold","DejaVuSansMono","DejaVuSansMono-Bold","DejaVuSans"
NAVY=(9,24,40);SEA=(14,38,60);LAND=(184,166,122);BRASS=(240,184,70);WHITE=(240,244,246);RED=(240,82,62);CYAN=(110,210,220);PAPER=(238,228,198);INK=(35,32,28)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
meta=json.load(open("work/meta.json"));durs=meta["durs"];SR=meta["sr"]
T=[];t=0.05
for d in durs:T.append(t);t+=d+0.24
E_=[T[i]+durs[i] for i in range(10)]
L=round((E_[-1]+1.4)*FPS)/FPS;NF=int(round(L*FPS))
CAPS=["5 Navy bombers vanished off Florida. Then a plane sent to search vanished too.",
"December 5, 1945. Flight 19 takes off on a training run, with 14 men.",
"90 minutes later, a voice on the radio: “We must have got lost after that last turn.”",
"The leader, Lt. Charles Taylor, says both his compasses are out. He thinks they're over the Florida Keys.",
"On the ground, officers decide they're almost certainly over the Bahamas. Their order: fly west.",
"But the flight keeps changing course. Radio stations get a rough position, and nobody sends it to them.",
"As fuel runs low: “When the first plane drops below 10 gallons, we all go down together.”",
"A flying boat with 13 men heads out to search. Soon it's gone too. A tanker crew sees flames.",
"No wreck was ever confirmed. The Navy first blamed Taylor, then changed the cause to unknown.",
"They most likely ditched in a rough sea. Which way would you have flown?"]
def chunks(text,t0,t1):
    g=[];cur=[]
    for w in text.split():
        cur.append(w);n=len(" ".join(cur))
        if len(cur)>=3 or n>=16 or w[-1] in ".,:;?!”":g.append(" ".join(cur));cur=[]
    if cur:g.append(" ".join(cur))
    wt=[len(x)+(4 if x[-1] in ".,?!" else 1) for x in g];tot=sum(wt);a=t0;o=[]
    for x,w in zip(g,wt):b=a+(t1-t0)*w/tot;o.append((a,b,x));a=b
    return o
CH=[c for i,s in enumerate(CAPS) for c in chunks(s,T[i],E_[i])]
P={k:Image.open(f"ph/{k}.png").convert("RGB") for k in ("form","vt88","doc","pbm","sol")}
P["form"]=P["form"].crop((60,90,P["form"].width-90,P["form"].height-90))
PD="Photo: US National Archives, public domain"
CARD={"vt88":photo_card(P["vt88"],w=760,caption="NAVY AVENGERS (not Flight 19)",credit="Photo: Wikimedia Commons, public domain",rot=-2.5),
"form":photo_card(P["form"],w=780,caption="AVENGERS, FORT LAUDERDALE",credit=PD,rot=2.2),
"doc":photo_card(P["doc"],w=780,caption="NAVY CHART: THE ROUTE",credit="Image: DPLA / Wikimedia, public domain",rot=-2),
"pbm":photo_card(P["pbm"],w=780,caption="SAME TYPE: PBM-5 MARINER",credit="Photo: Wikimedia Commons, public domain",rot=2.4),
"sol":photo_card(P["sol"],w=560,caption="USS SOLOMONS",credit="Photo: Wikimedia Commons, public domain",rot=-3)}
def put(base,im,cx,cy,a=1.0,s=1.0):
    if a<=0:return
    if s!=1:im=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    m=im.split()[3]
    if a<1:m=m.point(lambda v:int(v*a))
    base.paste(im.convert("RGB"),(int(cx-im.width/2),int(cy-im.height/2)),m)
def txt(d,y,s,font,size,col,x=CX,maxw=820,stroke=5):
    while d.textlength(s,font=F(font,size))>maxw:size-=2
    d.text((x,y),s,font=F(font,size),fill=col,anchor="mm",stroke_width=stroke,stroke_fill=(4,10,18))
def navy(t):
    im=Image.new("RGB",(W,H),NAVY);d=ImageDraw.Draw(im)
    off=(t*8)%90
    for x in range(0,W+90,90):d.line([(x-off,0),(x-off,H)],fill=(20,44,66),width=2)
    for y in range(0,H,90):d.line([(0,y),(W,y)],fill=(20,44,66),width=2)
    return im
# ---- map ----
LANDS=json.load(open("fl.json"))
def mapimg(t,lon0,lat0,ppd,cy=720):
    k=math.cos(math.radians(26.5))
    pr=lambda lo,la:(CX+(lo-lon0)*k*ppd,cy-(la-lat0)*ppd)
    im=Image.new("RGB",(W,H),SEA);d=ImageDraw.Draw(im)
    for lo in range(-86,-70):x=pr(lo,lat0)[0];d.line([(x,0),(x,H)],fill=(30,62,88),width=2)
    for la in range(18,36):y=pr(lon0,la)[1];d.line([(0,y),(W,y)],fill=(30,62,88),width=2)
    for r in LANDS:
        pts=[pr(*p) for p in r]
        if len(pts)>2:d.polygon(pts,fill=LAND,outline=(110,96,66))
    return im,d,pr
def dot(d,p,col,r=14):d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=col,outline=WHITE,width=3)
def lab(d,p,s,col=WHITE,sz=36):d.text(p,s,font=F(MONOB,sz),fill=col,anchor="mm",stroke_width=5,stroke_fill=(4,10,18))
def dashed(d,a,b,col,u=1,w=8):
    n=24
    for i in range(n):
        if i/n>u:break
        if i%2==0:
            p=lambda f:(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f);d.line([p(i/n),p(min((i+1)/n,u))],fill=col,width=w)
FTL=(-80.14,26.12);KEYS=(-81.1,24.75);BAH=(-78.4,26.65)
def plane(d,x,y,s,col):
    d.polygon([(x,y-s),(x+s*.16,y-s*.25),(x+s,y+s*.05),(x+s,y+s*.25),(x+s*.14,y+s*.2),(x+s*.1,y+s*.7),(x+s*.4,y+s*.9),(x-s*.4,y+s*.9),(x-s*.1,y+s*.7),(x-s*.14,y+s*.2),(x-s,y+s*.25),(x-s,y+s*.05),(x-s*.16,y-s*.25)],fill=col)
def radar(im,t,cx,cy,R,blips=True,fade=0):
    d=ImageDraw.Draw(im)
    d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=(6,34,36),outline=CYAN,width=5)
    for f in (.33,.66):d.ellipse([cx-R*f,cy-R*f,cx+R*f,cy+R*f],outline=(40,100,104),width=3)
    d.line([(cx-R,cy),(cx+R,cy)],fill=(40,100,104),width=2);d.line([(cx,cy-R),(cx,cy+R)],fill=(40,100,104),width=2)
    a=t*2.2
    for i in range(26):
        b=a-i*.035;g=int(190*(1-i/26))
        d.line([(cx,cy),(cx+R*math.cos(b),cy+R*math.sin(b))],fill=(10,60+g,60+g//2),width=8)
    if blips:
        for i,(x,y) in enumerate([(0,-.35),(-.14,-.22),(.14,-.22),(-.28,-.09),(.28,-.09),(.1,.4)]):
            gone=fade>0 and i/6<fade
            if not gone:plane(d,cx+x*R,cy+y*R,26,RED if i==5 else BRASS)
            else:lab(d,(cx+x*R,cy+y*R),"×",(120,150,150),44)
def s_hook(t):
    im=navy(t);d=ImageDraw.Draw(im)
    txt(d,200,"FLORIDA · DECEMBER 1945",MONOB,44,CYAN)
    txt(d,330,"6 NAVY PLANES",COND,118,WHITE,stroke=7)
    txt(d,465,"NEVER CAME",COND,128,RED,stroke=7)
    txt(d,600,"BACK",COND,150,RED,stroke=7)
    if t<2.5:
        radar(im,t,CX,950,280,fade=clamp((t-1.0)/1.4))
        txt(d,1250,"Radar graphic: illustration",SN,26,(160,190,195),stroke=2)
    else:put(im,CARD["vt88"],CX,970,ease((t-2.5)/.25),0.95+.03*ease((t-2.5)/2))
    return im
def s_take(t):
    k=t-T[1];im=navy(t);d=ImageDraw.Draw(im)
    txt(d,210,"5 DECEMBER 1945 · 2:10 PM",MONOB,50,BRASS)
    txt(d,310,"FLIGHT 19",COND,130,WHITE)
    if k<2.9:
        put(im,CARD["form"],CX,800+(1-ease(k/.35))*60,ease(k/.25),0.98+.03*k/3)
    else:put(im,CARD["doc"],CX,800,ease((k-2.9)/.25),0.98)
    txt(d,1195,"5 bombers · 14 men",MONOB,52,CYAN)
    return im
def s_radio(t):
    k=t-T[2];im=navy(t);d=ImageDraw.Draw(im)
    txt(d,260,"RADIO · ABOUT 3:40 PM",MONOB,50,BRASS)
    for i in range(56):
        x=90+i*15;amp=20+190*abs(math.sin(i*.7+t*11)*math.sin(i*.23-t*5))*(1 if k>1.4 else .25)
        d.line([(x,620-amp),(x,620+amp)],fill=CYAN,width=8)
    if k>1.8:
        a=ease((k-1.8)/.3)
        c=Image.new("RGBA",(780,330),PAPER+(255,));cd=ImageDraw.Draw(c)
        for j,s in enumerate(["“I don't know","where we are.","We must have got lost","after that last turn.”"]):cd.text((390,50+j*62),s,font=F(MONOB,44),fill=INK,anchor="mm")
        cd.text((390,302),"Radio quote · US Navy history office",font=F(MONO,22),fill=(100,90,70),anchor="mm")
        put(im,c.rotate(-2,expand=True,resample=Image.BICUBIC),CX,1030,a)
    txt(d,1240,"Waveform: illustration",SN,26,(160,190,195),stroke=2)
    return im
def s_compass(t):
    k=t-T[3]
    if t-T[3]<durs[3]*.6:
        im=navy(t);d=ImageDraw.Draw(im);cx,cy,R=CX,720,350
        txt(d,230,"BOTH COMPASSES OUT",COND,84,RED)
        d.ellipse([cx-R-20,cy-R-20,cx+R+20,cy+R+20],fill=BRASS);d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=PAPER)
        for i in range(72):
            a=math.radians(i*5);r0=R-(40 if i%6==0 else 20)
            d.line([(cx+r0*math.sin(a),cy-r0*math.cos(a)),(cx+(R-6)*math.sin(a),cy-(R-6)*math.cos(a))],fill=INK,width=4)
        for s,a in (("N",0),("E",90),("S",180),("W",270)):
            a=math.radians(a);d.text((cx+(R-85)*math.sin(a),cy-(R-85)*math.cos(a)),s,font=F(SB,60),fill=INK,anchor="mm")
        a=k*5.5+1.4*math.sin(k*9)
        for sg,col in ((1,RED),(-1,INK)):
            d.polygon([(cx+sg*230*math.sin(a),cy-sg*230*math.cos(a)),(cx+28*math.cos(a),cy+28*math.sin(a)),(cx-28*math.cos(a),cy-28*math.sin(a))],fill=col)
        txt(d,1170,"Compass: illustration",SN,26,(160,190,195),stroke=2)
    else:
        u=t-T[3]-durs[3]*.6
        im,d,pr=mapimg(t,-80.0,26.0,170+u*6)
        p=pr(*KEYS);dot(d,p,RED,18);r=60+14*math.sin(t*6);d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],outline=RED,width=7)
        lab(d,(p[0]+40,p[1]+105),"FLORIDA KEYS?",RED,46)
        f=pr(*FTL);dot(d,f,BRASS);lab(d,(f[0]-150,f[1]-35),"Fort Lauderdale",WHITE,32)
        txt(d,230,"WHERE HE THOUGHT",COND,70,WHITE);txt(d,310,"THEY WERE",COND,70,WHITE)
    return im
def s_west(t):
    k=t-T[4];im,d,pr=mapimg(t,-79.4,26.4,215+k*5)
    b=pr(*BAH);f=pr(*FTL)
    r=95;d.ellipse([b[0]-r,b[1]-r,b[0]+r,b[1]+r],outline=CYAN,width=8);lab(d,(b[0],b[1]+135),"BAHAMAS",CYAN,48)
    dot(d,f,BRASS);lab(d,(f[0]-60,f[1]+55),"Base",BRASS,38)
    u=ease((k-durs[4]*.55)/1.2)
    if u>0:
        a=(b[0]-r,b[1]);e=(a[0]+(f[0]+30-a[0])*u,a[1])
        d.line([a,e],fill=WHITE,width=16);d.polygon([(e[0]-40,e[1]),(e[0]+5,e[1]-32),(e[0]+5,e[1]+32)],fill=WHITE)
        lab(d,(400,a[1]-165),"FLY WEST 270°",WHITE,54)
    txt(d,230,"WHAT BASE THOUGHT",COND,74,BRASS)
    txt(d,1215,"Positions approximate",SN,28,WHITE,stroke=4)
    return im
def s_turns(t):
    k=t-T[5];im,d,pr=mapimg(t,-79.2,27.3,190,cy=820)
    txt(d,200,"HEADINGS THE LEADER CALLED",COND,60,WHITE)
    for i,h in enumerate(["030°","090°","270°","090°"]):
        if k>i*.65:
            x=150+i*230;d.rounded_rectangle([x-95,265,x+95,365],14,fill=PAPER);d.text((x,315),h,font=F(MONOB,50),fill=RED if h=="090°" else INK,anchor="mm")
    f=pr(*FTL);dot(d,f,BRASS);lab(d,(f[0]-10,f[1]+50),"Fort Lauderdale",WHITE,32)
    if k>durs[5]*.5:
        p=pr(-79.0,28.4);r=150+10*math.sin(t*5)
        for i in range(0,360,20):d.arc([p[0]-r,p[1]-r,p[0]+r,p[1]+r],i+t*20,i+t*20+11,fill=RED,width=8)
        lab(d,p,"RADIO FIX",WHITE,44);lab(d,(p[0],p[1]+55),"never sent to them",RED,32)
        d.rounded_rectangle([150,1190,850,1240],10,fill=(4,10,18));txt(d,1215,"Fix area approximate (radius about 100 miles)",SN,28,WHITE,stroke=0)
    return im
def s_fuel(t):
    k=t-T[6];im=navy(t);d=ImageDraw.Draw(im);cx,cy,R=CX,640,330
    txt(d,200,"FUEL",COND,100,BRASS)
    d.pieslice([cx-R,cy-R,cx+R,cy+R],180,360,fill=PAPER,outline=BRASS,width=10)
    d.pieslice([cx-R,cy-R,cx+R,cy+R],180,215,fill=(230,150,130))
    lab(d,(cx-250,cy+55),"E",RED,70);lab(d,(cx+250,cy+55),"F",WHITE,70)
    a=math.radians(335-140*ease(k/durs[6]))
    d.line([(cx,cy),(cx+(R-40)*math.cos(a),cy+(R-40)*math.sin(a))],fill=RED,width=16);d.ellipse([cx-30,cy-30,cx+30,cy+30],fill=INK)
    if k>1.5:
        c=Image.new("RGBA",(780,360),PAPER+(255,));cd=ImageDraw.Draw(c)
        for j,s in enumerate(["“When the first plane","drops below ten gallons,","we all go down","together.”"]):cd.text((390,52+j*66),s,font=F(MONOB,46),fill=INK,anchor="mm")
        cd.text((390,330),"Last-heard radio message · US Navy history",font=F(MONO,22),fill=(100,90,70),anchor="mm")
        put(im,c.rotate(1.6,expand=True,resample=Image.BICUBIC),CX,985,ease((k-1.5)/.3))
    txt(d,1220,"Gauge: illustration",SN,26,(160,190,195),stroke=2)
    return im
def s_pbm(t):
    k=t-T[7];im=navy(t);d=ImageDraw.Draw(im)
    if k<durs[7]*.52:
        txt(d,220,"THE SEARCH PLANE",COND,80,BRASS);txt(d,320,"13 men on board",MONOB,50,WHITE)
        put(im,CARD["pbm"],CX,790,ease(k/.25),0.98+.04*k/4)
    elif k<durs[7]*.74:
        txt(d,220,"TRACKED ON RADAR",COND,80,WHITE);txt(d,320,"then the blip was gone",MONOB,46,CYAN)
        put(im,CARD["sol"],CX,780,1,1.3)
    else:
        u=k-durs[7]*.74
        im,d,pr=mapimg(t,-80.0,28.0,200+u*12)
        p=pr(-80.42,28.98)
        for j in range(3):
            r=30+((u*1.4+j/3)%1)*150;d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],outline=BRASS,width=7)
        dot(d,p,RED,22);lab(d,(p[0]+90,p[1]+190),"FLAMES SEEN",RED,56);lab(d,(p[0]+90,p[1]+255),"by tanker SS Gaines Mills",WHITE,34)
        txt(d,230,"7:50 PM",COND,100,WHITE)
    return im
def s_cause(t):
    k=t-T[8];im=navy(t);d=ImageDraw.Draw(im)
    put(im,CARD["doc"],CX,640,1,1.0+.04*k/5)
    txt(d,200,"NO CONFIRMED WRECKAGE",COND,74,WHITE)
    if k>1.8:
        c=Image.new("RGBA",(720,150),PAPER+(255,));cd=ImageDraw.Draw(c)
        cd.text((360,75),"FIRST: TAYLOR BLAMED",font=F(MONOB,48),fill=INK,anchor="mm")
        if k>2.8:cd.line([(50,75),(670,75)],fill=RED,width=10)
        put(im,c,CX,1030,ease((k-1.8)/.25))
    if k>3.4:
        c=Image.new("RGBA",(760,140),(0,0,0,0));cd=ImageDraw.Draw(c)
        cd.rectangle([6,6,754,134],fill=(250,240,214,255),outline=(190,40,30),width=12)
        cd.text((380,70),"CAUSE: UNKNOWN",font=F(MONOB,66),fill=(190,40,30),anchor="mm")
        put(im,c.rotate(-5,expand=True,resample=Image.BICUBIC),CX,1180,1,1+.25*(1-ease((k-3.4)/.2)))
    return im
def s_end(t):
    k=t-T[9];im=navy(t);d=ImageDraw.Draw(im)
    txt(d,260,"WHICH WAY WOULD",COND,90,WHITE);txt(d,370,"YOU HAVE FLOWN?",COND,90,BRASS)
    radar(im,t,CX,830,255,blips=False)
    d=ImageDraw.Draw(im)
    for s,x,y in (("N",0,-1),("E",1,0),("S",0,1),("W",-1,0)):lab(d,(CX+x*300,830+y*295),s,BRASS,56)
    lab(d,(CX,830),"?",WHITE,200)
    if k>durs[9]*.75:
        txt(d,1190,"FOLLOW FOR HISTORY",SB,52,WHITE);txt(d,1255,"THEY NEVER TAUGHT YOU",SB,52,BRASS)
    return im
SC=[s_hook,s_take,s_radio,s_compass,s_west,s_turns,s_fuel,s_pbm,s_cause,s_end]
SRC=["US Naval History & Heritage Command","Naval History & Heritage Command · National Archives","Naval History & Heritage Command","Naval History & Heritage Command · National Archives",
"Naval History & Heritage Command","Naval History & Heritage Command","Naval History & Heritage Command · National Archives","Naval History & Heritage Command","Naval History & Heritage Command","AI voice"]
SHADE=Image.fromarray(np.tile((np.clip((np.arange(H)-1250)/130,0,1)*220)[:,None],(1,W)).astype(np.uint8))
DARK=Image.new("RGB",(W,H),(4,10,18))
def frame(t):
    i=max([k for k in range(10) if t>=T[k]] or [0])
    im=SC[i](t)
    if i>0 and t-T[i]<0.2:  # sweep wipe
        d=ImageDraw.Draw(im);x=int(W*(t-T[i])/.2);d.rectangle([x,0,W,H],fill=NAVY);d.line([(x,0),(x,H)],fill=CYAN,width=14)
    im=Image.composite(DARK,im,SHADE);d=ImageDraw.Draw(im)
    for a,b,s in CH:
        if a<=t<b:txt(d,1360,s,SB,int(76*(1+.1*clamp(1-(t-a)/.09))),BRASS if any(c.isdigit() for c in s) else WHITE,maxw=760,stroke=10)
    txt(d,1465,SRC[i] if i==9 else "Source: "+SRC[i],SN,26,(170,195,205),maxw=820,stroke=3)
    d.rectangle([90,1505,90+int(820*clamp(t/L)),1511],fill=BRASS)
    return im
def build_audio(path):
    import soundfile as sf
    wavs=np.load("work/wavs.npy",allow_pickle=True);n=int((L+.5)*SR);mix=np.zeros(n,np.float32);v=np.zeros(n,np.float32)
    for i,w in enumerate(wavs):s=int(T[i]*SR);v[s:s+len(w)]+=w.astype(np.float32)
    v*=0.85/np.abs(v).max();tt=np.arange(n)/SR;rng=np.random.default_rng(19)
    eng=(np.sin(2*np.pi*55*tt)+.6*np.sin(2*np.pi*82.5*tt+1)+.3*np.sin(2*np.pi*110.7*tt))*(.8+.2*np.sin(2*np.pi*7*tt))
    sea=np.convolve(rng.standard_normal(n),np.ones(60)/60,mode="same")*(.5+.5*np.sin(2*np.pi*.17*tt))
    env=np.clip(tt/.6,0,1)*np.clip((L-tt)/1.2,0,1)
    duck=np.where((tt>T[7]+durs[7]*.74-.7)&(tt<T[7]+durs[7]*.74),.1,1.)
    mix+=((eng*.022+sea*.16)*env*duck).astype(np.float32)
    def add(at,x):s=int(at*SR);m=min(len(x),n-s);mix[s:s+m]+=x[:m].astype(np.float32)
    x=np.arange(int(.5*SR))/SR;ping=np.sin(2*np.pi*880*x)*np.exp(-x*10)*.12
    for at in (0.0,1.45,T[9],T[9]+1.45):add(at,ping)
    y=np.arange(int(.35*SR))/SR;st=np.convolve(rng.standard_normal(len(y)),np.ones(4)/4,mode="same")*np.exp(-y*8)*.22
    add(T[2]-.1,st);add(T[6]-.1,st)
    z=np.arange(int(1.1*SR))/SR;boom=np.sin(2*np.pi*(70-25*z)*z)*np.exp(-z*3.5)*.4
    add(T[7]+durs[7]*.74,boom);add(T[8]+3.4,boom*.6)
    sf.write(path,(np.tanh(mix+v)*.95)[:int(L*SR)],SR)
def chunk(a_):
    a,b,out=a_
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for fi in range(a,b):p.stdin.write(frame(fi/FPS).tobytes())
    p.stdin.close();return p.wait()
if __name__=="__main__":
    m=sys.argv[1];print("L",L)
    if m=="sheet":
        ts=[0,3.6,T[1]+2,T[2]+4,T[3]+2,T[3]+durs[3]*.85,T[4]+durs[4]*.9,T[5]+durs[5]*.9,T[6]+4,T[7]+durs[7]*.65,T[7]+durs[7]*.9,T[8]+4.3]
        sh=Image.new("RGB",(2160,1280))
        for k,x in enumerate(ts):sh.paste(frame(x).resize((360,640)),((k%6)*360,(k//6)*640))
        sh.save("work/sheet.png")
    elif m=="audio":build_audio("work/mix.wav")
    else:
        os.makedirs("work/chunks",exist_ok=True)
        jobs=[(a,min(NF,a+150),f"work/chunks/c{k:03d}.mp4") for k,a in enumerate(range(0,NF,150))]
        with Pool(4) as p:print(set(p.map(chunk,jobs,chunksize=1)))
        open("work/list.txt","w").write("".join(f"file '{os.path.abspath(j[2])}'\n" for j in jobs))
