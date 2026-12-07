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
NAVY=(22,38,66);RED=(198,36,28);GREY=(84,92,104);PAPER=(232,234,224);WHITE=(252,250,244);AMB=(255,190,60)
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
meta=json.load(open("work/meta.json"));durs=meta["durs"];SR=meta["sr"];N=len(durs)
T=[];t=0.05
for d in durs:T.append(t);t+=d+0.2
E_=[T[i]+durs[i] for i in range(N)]
L=round((E_[-1]+1.2)*FPS)/FPS;NF=int(round(L*FPS))
CAPS=["Radar saw the Pearl Harbor attack coming. The answer was: “Don't worry about it.”",
"85 years ago today, two privates, Lockard and Elliott, sat at a radar station on Oahu.",
"Their shift was over, but the breakfast truck was late. So they kept practising.",
"At 7:02, a huge blip appeared, about 130 miles north.",
"They phoned it in. Lt. Tyler was only on his 2nd shift at the command center.",
"He knew American B-17 bombers were due that morning. So he said: “Don't worry about it.”",
"It was the Japanese attack. The two men tracked it until 7:40.",
"Before 8 o'clock, the bombs fell. Investigators later put no blame on Tyler.",
"Would you have trusted the blip?"]
def chunks(text,t0,t1):
    g=[];cur=[]
    for w in text.split():
        cur.append(w);n=len(" ".join(cur))
        if len(cur)>=3 or n>=15 or w[-1] in ".,:;?!”":g.append(" ".join(cur));cur=[]
    if cur:g.append(" ".join(cur))
    wt=[len(x)+(5 if x[-1] in ".,?!”" else 1) for x in g];tot=sum(wt);a=t0;o=[]
    for x,w in zip(g,wt):b=a+(t1-t0)*w/tot;o.append((a,b,x));a=b
    return o
CH=[]
for i,s in enumerate(CAPS):CH+=chunks(s,T[i],E_[i])
# plotting-paper background
rng=np.random.default_rng(1941)
a=np.clip(np.array(PAPER)[None,None,:]+rng.normal(0,2.5,(H,W))[:,:,None],0,255).astype(np.uint8)
BG=Image.fromarray(a);d=ImageDraw.Draw(BG)
for x in range(0,W,45):d.line([(x,0),(x,H)],fill=(176,200,210) if x%225==0 else (204,216,216),width=3 if x%225==0 else 1)
for y in range(0,H,45):d.line([(0,y),(W,y)],fill=(176,200,210) if y%225==0 else (204,216,216),width=3 if y%225==0 else 1)
def P(n):return Image.open(f"ph/{n}.png").convert("RGB")
def card(src,cap,cred,rot,w=780):return photo_card(src,w=w,caption=cap,credit=cred,rot=rot)
from PIL import ImageEnhance
plot=ImageEnhance.Contrast(ImageOps.grayscale(P("plot"))).enhance(2.1).convert("RGB")
plot=ImageEnhance.Brightness(plot).enhance(.97)
CARD={"attack":card(P("attack").crop((20,20,1260,880)),"PEARL HARBOR, 7 DEC 1941","Japanese Navy photo · US Navy NH 50930, public domain",-2.5),
"station":card(P("station"),"SAME RADAR TYPE (NOT OPANA)","SCR-270 · US National Park Service, public domain",2.6),
"truck":card(P("truck").crop((10,20,830,590)),"INSIDE AN SCR-270 TRUCK","US Army photo (H. Zahl), public domain",-2.2),
"oper":card(P("oper").crop((0,0,724,500)),"SCR-270 OPERATOR CONSOLE","US Army manual TM 11-1510, public domain",2.2),
"plot":card(plot.crop((170,330,1110,970)),"THE REAL OPANA PLOT, 7 DEC 1941","US National Park Service, public domain",-1.8,w=800),
"plot2":card(plot.crop((40,1160,1240,1850)),"PLOT OF OAHU, STATION OPANA","US National Park Service, public domain",2.0,w=800)}
def put(base,im,cx,cy,a=1.0,s=1.0):
    if a<=0:return
    if s!=1:im=im.resize((int(im.width*s),int(im.height*s)),Image.BICUBIC)
    m=im.split()[3]
    if a<1:m=m.point(lambda v:int(v*a))
    base.paste(im.convert("RGB"),(int(cx-im.width/2),int(cy-im.height/2)),m)
def tape(d,cx,y):d.polygon([(cx-90,y-6),(cx+88,y-24),(cx+94,y+22),(cx-84,y+40)],fill=(214,196,140))
def txt(d,y,s,font,size,col,x=CX,maxw=800,stroke=0,sc=WHITE):
    while d.textlength(s,font=F(font,size))>maxw:size-=2
    d.text((x,y),s,font=F(font,size),fill=col,anchor="mm",stroke_width=stroke,stroke_fill=sc)
def label(d,y,s,size=30,col=GREY,font=SN):
    w=d.textlength(s,font=F(font,size));d.rectangle([CX-w/2-14,y-size*.75,CX+w/2+14,y+size*.75],fill=PAPER);txt(d,y,s,font,size,col)
def stamp(d,y,s,size=64):
    w=d.textlength(s,font=F(MONOB,size))
    while w>760:size-=2;w=d.textlength(s,font=F(MONOB,size))
    d.rectangle([CX-w/2-26,y-size*.8,CX+w/2+26,y+size*.8],fill=PAPER,outline=RED,width=7);txt(d,y,s,MONOB,size,RED)
# A-scope illustration (range trace with a rising spike)
def scope(im,cx,cy,r,t,amp):
    d=ImageDraw.Draw(im)
    d.ellipse([cx-r-22,cy-r-22,cx+r+22,cy+r+22],fill=(52,58,62));d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(8,26,18))
    rr=np.random.default_rng(int(t*15))
    pts=[]
    for i in range(0,201):
        x=cx-r*.88+i*(1.76*r/200);u=i/200
        y=cy+r*.38-abs(rr.normal(0,r*.018))
        if u<.07:y-=r*.75*(1-abs(u-.035)/.035)*(1 if u<.07 else 0)
        y-=amp*r*.95*math.exp(-((u-.753)/.035)**2)*(0.9+0.1*math.sin(t*23+i))
        pts.append((x,y))
    d.line(pts,fill=(150,255,170),width=5,joint="curve")
    for j,m in enumerate(["0","50","100","150"]):
        x=cx-r*.62+j*r*.41;d.line([(x,cy+r*.46),(x,cy+r*.52)],fill=(110,180,130),width=3);d.text((x,cy+r*.62),m,font=F(MONO,int(r*.09)),fill=(110,180,130),anchor="mm")
def s0(t):
    im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,200,"RADAR SAW",COND,130,NAVY);txt(d,340,"PEARL HARBOR",COND,150,RED);txt(d,475,"COMING",COND,130,NAVY)
    put(im,CARD["plot"],CX,850,1,.90+.008*t);d=ImageDraw.Draw(im);tape(d,CX,590)
    d.ellipse([CX-30,650,CX+150,900],outline=RED,width=9)
    stamp(d,1235,"“DON'T WORRY ABOUT IT”",56)
    return im
def s1(t):
    k=t-T[1];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,200,"7 DECEMBER 1941",SER,76,NAVY);txt(d,310,"OPANA POINT, OAHU",COND,80,RED)
    if k<durs[1]*.55:put(im,CARD["station"],CX,760,1,.98+.02*k);d=ImageDraw.Draw(im)
    else:put(im,CARD["truck"],CX,760,1,.97+.015*(k-durs[1]*.55));d=ImageDraw.Draw(im)
    if k>durs[1]*.4:label(d,1180,"PVT. LOCKARD + PVT. ELLIOTT",44,NAVY,MONOB)
    return im
def clock(d,cx,cy,r,hh,mm,col=NAVY):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=WHITE,outline=col,width=12)
    for i in range(12):
        a=i*math.pi/6;d.line([(cx+math.sin(a)*r*.8,cy-math.cos(a)*r*.8),(cx+math.sin(a)*r*.92,cy-math.cos(a)*r*.92)],fill=col,width=7)
    for ang,ln,wd in (((hh%12+mm/60)*math.pi/6,.5,18),(mm*math.pi/30,.76,10)):
        d.line([(cx,cy),(cx+math.sin(ang)*r*ln,cy-math.cos(ang)*r*ln)],fill=RED if wd==10 else col,width=wd)
    d.ellipse([cx-14,cy-14,cx+14,cy+14],fill=col)
def s2(t):
    k=t-T[2];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,210,"SHIFT OVER",COND,130,NAVY)
    clock(d,CX,620,270,7,min(2,k*0.7))
    if k>durs[2]*.38:stamp(d,1010,"BREAKFAST TRUCK: LATE",56)
    if k>durs[2]*.7:txt(d,1160,"SO THEY KEPT PRACTISING",COND,66,NAVY)
    return im
def s3(t):
    k=t-T[3];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,200,"7:02 A.M.",MONOB,140,RED)
    scope(im,CX,660,330,t,ease((k-1.2)/.8));d=ImageDraw.Draw(im)
    if k>durs[3]*.55:txt(d,1110,"≈130 MILES NORTH",COND,100,NAVY)
    label(d,1215,"Radar screen: simplified illustration")
    return im
def s4(t):
    k=t-T[4];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,200,"THE PHONE CALL",COND,110,NAVY)
    if k<durs[4]*.42:
        put(im,CARD["oper"],CX,730,1,.98+.02*k)
    else:
        d.rectangle([110,370,890,1080],fill=WHITE,outline=NAVY,width=6)
        txt(d,455,"INFORMATION CENTER",MONOB,48,NAVY);d.line([(150,510),(850,510)],fill=NAVY,width=3)
        txt(d,600,"ON DUTY:",MONO,48,GREY);txt(d,690,"LT. KERMIT TYLER",MONOB,66,NAVY)
        txt(d,830,"TIMES ON THIS DUTY:",MONO,46,GREY);txt(d,960,"2",SER,170,RED)
        if k>durs[4]*.7:d.ellipse([390,860,610,1065],outline=RED,width=12)
        label(d,1150,"Typed card: illustration, not a real document")
    return im
def bomber(d,x,y,s,col):
    d.polygon([(x-8*s,y-60*s),(x+8*s,y-60*s),(x+10*s,y+55*s),(x-10*s,y+55*s)],fill=col)
    d.polygon([(x-90*s,y+5*s),(x,y-22*s),(x+90*s,y+5*s),(x+88*s,y+14*s),(x-88*s,y+14*s)],fill=col)
    d.polygon([(x-34*s,y+58*s),(x,y+40*s),(x+34*s,y+58*s)],fill=col)
def s5(t):
    k=t-T[5];im=BG.copy();d=ImageDraw.Draw(im)
    if k<durs[5]*.62:
        txt(d,210,"HE EXPECTED",COND,100,NAVY);txt(d,330,"U.S. B-17 BOMBERS",COND,100,RED)
        for i,(x,y) in enumerate([(500,560),(300,730),(700,730),(180,940),(500,900),(820,940)]):
            yy=y+130-k*55
            bomber(d,x,yy,1.0,NAVY)
        label(d,1200,"Aircraft shapes: illustration")
    else:
        j=k-durs[5]*.62;sc=1+.6*(1-ease(j/.18))
        for n,(s,y) in enumerate((("“DON'T",470),("WORRY",660),("ABOUT IT.”",850))):
            txt(d,y,s,COND,int(180*sc),RED,maxw=800)
        label(d,1100,"Lt. Tyler's reply",46,NAVY,MONOB)
    return im
def s6(t):
    k=t-T[6];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,220,"IT WAS THE",COND,90,NAVY);txt(d,340,"JAPANESE ATTACK",COND,110,RED)
    if k<durs[6]*.45:put(im,CARD["plot2"],CX,770,1,.97+.02*k)
    else:
        put(im,CARD["plot"],CX,770,1,1.0+.035*(k-durs[6]*.45));d=ImageDraw.Draw(im)
        label(d,1180,"TRACKED UNTIL 7:40",56,RED,MONOB)
    return im
def s7(t):
    k=t-T[7];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,230,"BEFORE 8:00",MONOB,110,RED)
    put(im,CARD["attack"],CX,730,1,.96+.025*k);d=ImageDraw.Draw(im)
    if k>durs[7]*.5:stamp(d,1150,"TYLER: NO BLAME ASSIGNED",56)
    return im
def s8(t):
    k=t-T[8];im=BG.copy();d=ImageDraw.Draw(im)
    txt(d,230,"WOULD YOU HAVE",COND,90,NAVY);txt(d,350,"TRUSTED THE BLIP?",COND,100,RED)
    scope(im,CX,760,300,t,1.0);d=ImageDraw.Draw(im)
    label(d,1170,"Radar screen: simplified illustration")
    return im
SC=[s0,s1,s2,s3,s4,s5,s6,s7,s8]
SRC=["National Park Service · Wikipedia","National Park Service","NPS history slides · Wikipedia","National Park Service timeline","NPS history slides (npshistory.com)",
"NPS timeline · Wikipedia","NPS history slides · Wikipedia","NPS history slides · Wikipedia","National Park Service"]
def frame(t):
    i=0
    for k in range(1,N):
        if t>=T[k]-0.08:i=k
    im=SC[i](max(t,T[i]) if i else t)
    d=ImageDraw.Draw(im)
    for a,b,s in CH:
        if a<=t<b:
            k=clamp(1-(t-a)/.09);sz=int(72*(1+.1*k))
            while d.textlength(s,font=F(SB,sz))>750:sz-=2
            w=d.textlength(s,font=F(SB,sz))
            d.rounded_rectangle([CX-w/2-26,1370-sz*.8,CX+w/2+26,1370+sz*.8],18,fill=NAVY)
            txt(d,1370,s,SB,sz,AMB if (any(c.isdigit() for c in s) or "worry" in s) else WHITE)
    label(d,1470,"Source: "+SRC[i],26)
    d.rectangle([100,1505,900,1511],fill=(190,196,196));d.rectangle([100,1505,100+int(800*clamp(t/L)),1511],fill=RED)
    return im
def build_audio(path):
    import soundfile as sf
    wavs=np.load("work/wavs.npy",allow_pickle=True);n=int(L*SR);v=np.zeros(n,np.float32);m=np.zeros(n,np.float32)
    for i,w in enumerate(wavs):
        s=int(T[i]*SR);v[s:s+len(w)]+=w.astype(np.float32)
    v*=0.85/np.abs(v).max()
    tt=np.arange(n)/SR;r=np.random.default_rng(7)
    m+=(sum(np.sin(2*np.pi*f*tt) for f in (55,82.4))*.016*np.clip((L-tt)/1.0,0,1)).astype(np.float32)
    def add(at,sig):
        s=int(at*SR)
        if 0<=s<n:k=min(len(sig),n-s);m[s:s+k]+=sig[:k].astype(np.float32)
    def tone(f,d,a,dec):x=np.arange(int(d*SR))/SR;return np.sin(2*np.pi*f*x)*np.exp(-x*dec)*a
    def boom(a):x=np.arange(int(1.4*SR))/SR;nz=np.convolve(r.standard_normal(len(x)),np.ones(200)/200,"same");return (nz*3+np.sin(2*np.pi*48*x))*np.exp(-x*3)*a
    add(0,tone(1050,.7,.16,7))
    for j in range(int(durs[2])*2):add(T[2]+j*.5,tone(2400,.04,.12,130))
    for j in range(4):add(T[3]+1.2+j*.9,tone(1050,.7,.14,7))
    for j in range(2):
        x=np.arange(int(.35*SR))/SR;add(T[4]+.05+j*.5,np.sin(2*np.pi*440*x)*np.sin(2*np.pi*20*x)*.12)
    add(T[5]+durs[5]*.62,boom(.18))
    add(T[7]+.1,boom(.3));add(T[7]+1.1,boom(.18))
    add(T[8]+.2,tone(1050,.8,.18,6))
    sf.write(path,np.tanh(v+m)*.95,SR)
def chunk(a):
    a0,b0,out=a
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for f in range(a0,b0):p.stdin.write(frame(f/FPS).tobytes())
    p.stdin.close();return p.wait()
if __name__=="__main__":
    print("L",L,[round(x,2) for x in T])
    if sys.argv[1]=="sheet":
        ts=[0,T[0]+durs[0]*.8,T[1]+2,T[1]+durs[1]*.85,T[2]+durs[2]*.9,T[3]+durs[3]*.9,T[4]+1,T[4]+durs[4]*.9,T[5]+2.5,T[5]+durs[5]*.9,T[6]+1,T[6]+durs[6]*.9,T[7]+durs[7]*.85,T[8]+1]
        sh=Image.new("RGB",(2520,1280),"black")
        for k,x in enumerate(ts):sh.paste(frame(x).resize((360,640)),((k%7)*360,(k//7)*640))
        sh.save("work/sheet.png")
    else:
        build_audio("work/mix.wav");os.makedirs("work/ch",exist_ok=True)
        jobs=[(a,min(a+150,NF),f"work/ch/c{a:05d}.mp4") for a in range(0,NF,150)]
        with Pool(4) as p:print(set(p.map(chunk,jobs)))
        open("work/list.txt","w").write("".join(f"file '{os.path.abspath(j[2])}'\n" for j in jobs))
