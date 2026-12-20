import numpy as np, json, math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS=1080,1920,30
GD="/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/"
_f={}
def F(n,s):
    k=(n,s)
    if k not in _f:_f[k]=ImageFont.truetype(GD+n+".ttf",s)
    return _f[k]
GOLD=(236,196,92); WHITE=(240,236,226); PAPER=(228,214,182); INK=(46,34,24); RED=(150,40,34)
marks=json.load(open('work/marks.json'))
T=[m[0] for m in marks]; E=[m[1] for m in marks]
L=round((E[-1]+1.5)*FPS)/FPS; NF=int(L*FPS)
random.seed(4); rng=np.random.default_rng(4)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
photo=Image.open('cache/truce_photo.jpg').convert('RGB')   # 1280x799
PW,PH=photo.size
CREDIT_PHOTO="Photo: Imperial War Museums (Q 50719), public domain via Wikimedia Commons"
def photo_layer(box, y0=250):
    """blurred bg + sharp window of photo crop (box=(x0,x1) in photo px)"""
    x0,x1=box
    bg=photo.crop((int(PW*0.3),0,int(PW*0.3)+449,PH)).resize((W,H),Image.BILINEAR).filter(ImageFilter.GaussianBlur(30))
    bg=Image.eval(bg,lambda v:int(v*0.35))
    cw=x1-x0; ch=int(cw*674/1080)
    cy=max(0,min(PH-ch,int(PH*0.5-ch/2)+10))
    win=photo.crop((x0,cy,x1,cy+ch)).resize((1080,674),Image.LANCZOS)
    bg.paste(win,(0,y0)); return bg
def paper_layer(lines, title=None, rot=-1.2, y0=250, sub=None, size=64):
    bg=photo.crop((int(PW*0.3),0,int(PW*0.3)+449,PH)).resize((W,H),Image.BILINEAR).filter(ImageFilter.GaussianBlur(34))
    bg=Image.eval(bg,lambda v:int(v*0.30))
    cw,ch=900,640
    card=Image.new('RGB',(cw,ch),PAPER)
    a=np.array(card).astype(np.int16); a+=rng.integers(-9,9,a.shape[:2])[...,None]; card=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    d=ImageDraw.Draw(card); d.rectangle((14,14,cw-15,ch-15),outline=(120,96,70),width=3)
    y=50
    if title:
        f=F("CrimsonText-SemiBold",34); w=d.textlength(title,font=f); d.text(((cw-w)/2,y),title,font=f,fill=RED); y+=70
        d.line((80,y-10,cw-80,y-10),fill=(120,96,70),width=2)
    f=F("CrimsonText-Bold",size)
    tot=len(lines)*(size+16); y=max(y,(ch-tot)//2+ (30 if title else 0))
    for ln in lines:
        w=d.textlength(ln,font=f); d.text(((cw-w)/2,y),ln,font=f,fill=INK); y+=size+16
    if sub:
        f2=F("CrimsonText-Italic",30); 
        for i,s in enumerate(sub):
            w=d.textlength(s,font=f2); d.text(((cw-w)/2,ch-80+i*34-(34 if len(sub)>1 else 0)),s,font=f2,fill=(90,70,50))
    card=card.convert('RGBA').rotate(rot,expand=True,resample=Image.BICUBIC)
    sh=Image.new('RGBA',card.size,(0,0,0,0)); 
    bg=bg.convert('RGBA'); bg.alpha_composite(Image.new('RGBA',bg.size,(0,0,0,0)))
    bg.paste(card,((W-card.width)//2,y0+ (674-card.height)//2),card)
    return bg.convert('RGB')
GEO=json.load(open('/home/claude/media/pipeline/geo.json'))
LON0,LON1,LAT0,LAT1=0.0,8.6,47.2,51.6
MX,MY,MW,MH=90,250,900,674
def proj(lon,lat): return (MX+(lon-LON0)/(LON1-LON0)*MW, MY+(LAT1-lat)/(LAT1-LAT0)*MH)
FRONT=[(2.75,51.13),(2.89,50.85),(2.86,50.70),(2.83,50.45),(2.78,50.29),(2.65,49.97),(2.95,49.60),(3.55,49.42),(4.03,49.25),(5.05,49.15),(5.38,49.16),(6.1,48.8),(6.9,47.7),(7.3,47.45)]
def map_layer(frac):
    img=Image.new('RGB',(W,H),(24,26,28)); d=ImageDraw.Draw(img)
    d.rectangle((MX,MY,MX+MW,MY+MH),fill=(52,58,62))
    for c in GEO:
        pts=[proj(x,y) for x,y in c['c']]
        col=(92,92,84) if c['n'] in('Belgium','France','Germany','Luxembourg','Netherlands','Switzerland','United Kingdom') else (70,72,70)
        if len(pts)>2: d.polygon(pts,fill=col,outline=(130,126,112))
    img2=img.crop((MX,MY,MX+MW,MY+MH)); bgfull=img.filter(ImageFilter.GaussianBlur(0))
    img=Image.new('RGB',(W,H),(14,15,16)); img.paste(img2,(MX,MY))
    d=ImageDraw.Draw(img)
    pts=[proj(*p) for p in FRONT]
    n=max(2,int(1+frac*(len(pts)-1)))
    seg=pts[:n]
    if frac<1 and n<len(pts):
        f=frac*(len(pts)-1)-(n-1); a=pts[n-1]; b=pts[n]; seg=pts[:n]+[(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)]
    d.line(seg,fill=(170,50,40),width=9,joint='curve')
    for nm,(lo,la),off in [("Ypres",(2.89,50.85),(-130,-40)),("Ploegsteert",(2.88,50.73),(-250,0))]:
        x,y=proj(lo,la); d.ellipse((x-9,y-9,x+9,y+9),fill=GOLD); d.text((x+off[0]+(120 if off[0]<-200 else 30) if False else x+22,y+off[1]*0+ (-30 if nm=="Ypres" else 6)),nm,font=F("CrimsonText-SemiBold",34),fill=WHITE)
    d.text((MX+14,MY+MH-44),"Approximate front line, Dec 1914 (illustration)",font=F("CrimsonText-Italic",28),fill=(220,214,196))
    d.text((MX+14,MY+10),"BELGIUM · FRANCE · GERMANY",font=F("CrimsonText-SemiBold",26),fill=(200,196,180))
    return img
def score_layer(k):
    bg=paper_layer(["SAXONS   3","BRITISH   2"],title="ILLUSTRATION · NOT A REAL SCOREBOARD",rot=0,size=90)
    return bg
def ball_layer(t):
    img=photo_layer((0,640)); return img
def vignette():
    yy,xx=np.mgrid[0:H,0:W]; r=np.sqrt(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)
    return np.clip(1.05-0.55*np.clip(r-0.35,0,1)**1.4,0.35,1.0).astype(np.float32)
VIG=vignette()
# scenes: (t0,t1,layer-maker,pan, zoom0, zoom1, loc label)
def S(t0,t1,img,z0=1.0,z1=1.09,pan=(0,0),loc=None,frac=None):
    return dict(t0=t0,t1=t1,img=img,z0=z0,z1=z1,pan=pan,loc=loc,frac=frac)
Lphoto={k:photo_layer(b) for k,b in {'wide':(0,1280),'left':(0,700),'mid':(300,980),'right':(580,1280),'g':(0,900)}.items()}
sc=[
 S(0,2.7,Lphoto['wide'],1.0,1.10,loc="CHRISTMAS 1914"),
 S(2.7,T[1],Lphoto['left'],1.0,1.10,pan=(10,0),loc="CHRISTMAS 1914"),
 S(T[1],8.2,None,loc="WESTERN FRONT · DEC 1914",frac=True),
 S(8.2,T[2],Lphoto['mid'],1.0,1.10,loc="CHRISTMAS DAY · 1914"),
 S(T[2],12.7,paper_layer(["Cigarettes,","buttons, hats"],title="WHAT THE SOLDIERS SWAPPED",rot=-1.4,size=74,sub=["Gifts reported by TIME, 2014"]),1.0,1.08,loc="NO MAN'S LAND"),
 S(12.7,T[3],Lphoto['right'],1.0,1.10,loc="NO MAN'S LAND"),
 S(T[3],16.7,Lphoto['wide'],1.08,1.0,loc="THE LEGEND"),
 S(16.7,T[4],paper_layer(["A full match","in no man's land"],title="THE LEGEND",rot=1.2,size=74),1.0,1.08,loc="THE LEGEND"),
 S(T[4],21.4,paper_layer(["Mostly rumours","of games elsewhere"],title="IN SOLDIERS' LETTERS HOME",rot=-1.0,size=70,sub=["Per The New Republic, 2015"]),1.0,1.08,loc="LETTERS HOME"),
 S(21.4,T[5],Lphoto['left'],1.1,1.0,loc="LETTERS HOME"),
 S(T[5],26.5,paper_layer(["\u201cawfully keen to get","up a football match\u201d"],title="CAPT. AIDAN LIDDELL, 1914",rot=0.8,size=62,sub=["2nd Argyll & Sutherland Highlanders","as quoted by The New Republic"]),1.0,1.08,loc="DEC 1914"),
 S(26.5,T[6],Lphoto['mid'],1.0,1.10,loc="IT NEVER HAPPENED"),
 S(T[6],32.3,paper_layer(["\u201cplayed a game with the","Saxons and lost 3\u20132\u201d"],title="THE TIMES \u00b7 1 JANUARY 1915",rot=-0.9,size=60,sub=["As quoted by Sports Illustrated, 2018","Typeset illustration, not the original page"]),1.0,1.08,loc="LONDON · 1915"),
 S(32.3,34.2,score_layer(0),1.0,1.07,loc="LONDON · 1915"),
 S(34.2,T[7],Lphoto['right'],1.1,1.0,loc="LONDON · 1915"),
 S(T[7],38.8,Lphoto['g'],1.0,1.10,loc="A KICK-ABOUT"),
 S(38.8,T[8],paper_layer(["A few hundred,","at most"],title="WHO ACTUALLY PLAYED",rot=1.0,size=82,sub=["Per The New Republic, 2015"]),1.0,1.08,loc="A KICK-ABOUT"),
 S(T[8],L,Lphoto['wide'],1.0,1.10,loc="CHRISTMAS 1914"),
]
for s in sc:
    if s['img'] is not None: s['img']=s['img']
CAPS=[
 ("The most famous football match in history may never have been played.",'hook'),
 ("Christmas, 1914. British and German soldiers stopped shooting.",''),
 ("They swapped cigarettes, buttons and hats.",''),
 ("Then the legend grew. A full match, in no man's land.",''),
 ("But in letters home, most games are rumours about somewhere else.",''),
 ("One captain wrote that the Germans wanted a match. It never happened.",''),
 ("Yet The Times, New Year's Day 1915, reported a game. The British lost 3\u20132.",''),
 ("So some men kicked a ball about. A few hundred, at most.",''),
 ("A match, or a kick-about? Which part do you believe?",'end'),
]
def chunks(text,t0,t1):
    words=text.split();g=[];cur=[]
    for w in words:
        cur.append(w);n=sum(len(x) for x in cur)+len(cur)-1
        if len(cur)>=5 or n>=26 or (w[-1] in ".?!" and len(cur)>=2) or (w[-1] in ",:;" and n>=14): g.append(cur);cur=[]
    if cur:g.append(cur)
    wts=[sum(len(x) for x in q)+len(q)+(3 if q[-1][-1] in ".,:;?!" else 0) for q in g];tot=sum(wts);out=[];a=t0
    for q,w in zip(g,wts):
        b=a+(t1-t0)*w/tot;out.append((a,b," ".join(q)));a=b
    return out
CH=[]
for i,(c,kind) in enumerate(CAPS):
    t1=E[i]+(0.9 if i==len(CAPS)-1 else 0.35)
    for a,b,tx in chunks(c,T[i],t1):CH.append((a,b,tx,kind))
def wrap(d,text,font,maxw):
    words=text.split();lines=[];cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if d.textlength(t,font=font)<=maxw:cur=t
        else:lines.append(cur);cur=w
    if cur:lines.append(cur)
    return lines
CX=489; MAXW=840
def draw_caption(img,text,col,size=60,cy=1130,a=1.0):
    ov=Image.new('RGBA',img.size,(0,0,0,0));d=ImageDraw.Draw(ov);f=F("CrimsonText-Bold",size)
    ls=wrap(d,text,f,MAXW);lh=int(size*1.18);y=cy-lh*len(ls)//2
    for ln in ls:
        w=d.textlength(ln,font=f)
        d.text((CX-w/2+3,y+3),ln,font=f,fill=(0,0,0,int(200*a)));d.text((CX-w/2,y),ln,font=f,fill=col+(int(255*a),));y+=lh
    img.paste(ov,(0,0),ov)
def draw_loc(img,text,a):
    ov=Image.new('RGBA',img.size,(0,0,0,0));d=ImageDraw.Draw(ov);f=F("CrimsonText-SemiBold",40)
    w=d.textlength(text,font=f);d.text((CX-w/2,150),text,font=f,fill=(236,230,214,int(255*a)))
    d.line((CX-w/2,202,CX+w/2,202),fill=(236,196,92,int(255*a)),width=2);img.paste(ov,(0,0),ov)
def render_scene(s,t):
    if s['frac']:
        fr=ease((t-s['t0'])/ (s['t1']-s['t0']-0.4)); img=map_layer(fr); z=1.0+0.05*(t-s['t0'])/(s['t1']-s['t0'])
    else:
        img=s['img']; z=s['z0']+(s['z1']-s['z0'])*(t-s['t0'])/(s['t1']-s['t0'])
    cw,chh=W/z,H/z; x0=(W-cw)/2+s['pan'][0]*(t-s['t0']); y0=(H-chh)/2
    return img.resize((W,H),Image.BILINEAR,box=(x0,y0,x0+cw,y0+chh)) if z!=1 else img
def grade(img):
    a=np.asarray(img).astype(np.float32)
    g=a.mean(2,keepdims=True); a=g+(a-g)*0.55
    a=a*np.array([1.04,1.0,0.90],np.float32)*VIG[...,None]
    a+=rng.normal(0,3.2,(H,W,1)).astype(np.float32)
    return np.clip(a,0,255).astype(np.uint8)
def frame(i):
    t=i/FPS
    cur=[s for s in sc if s['t0']<=t<s['t1']] or [sc[-1]]
    s=cur[0]; img=render_scene(s,t).copy()
    ft=t-s['t0']
    if ft<0.2 and s is not sc[0]:
        prev=sc[sc.index(s)-1]; pi=render_scene(prev,prev['t1']-1/FPS); img=Image.blend(pi,img,ease(ft/0.2))
    img=Image.fromarray(grade(img)); img=img.convert('RGB')
    if s['loc'] and t>0.3: draw_loc(img,s['loc'],ease((t-s['t0'])/0.5) if t>s['t0'] else 1)
    # captions
    for a,b,tx,kind in CH:
        if a<=t<b:
            if kind=='hook' and t<T[1]-0.8:
                if t<4.5: draw_caption(img,"A FAMOUS FOOTBALL MATCH THAT MAY NEVER HAVE HAPPENED" if t<2.7 else tx,GOLD,size=78 if t<2.7 else 64,cy=1130)
                continue
            col=GOLD if kind in('hook','end') else WHITE
            draw_caption(img,tx,col,size=64,cy=1130,a=min(1,(t-a)/0.12+0.4))
            break
    # credit
    if s['img'] is not None and (s['img'] in Lphoto.values()):
        ov=ImageDraw.Draw(img);f=F("CrimsonText-Italic",26);ov.text((50,1440),"Photo: Imperial War Museums (Q 50719)",font=f,fill=(190,186,172));ov.text((50,1472),"Public domain, via Wikimedia Commons",font=f,fill=(190,186,172))
    return img
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=='sheet':
        idx=[int(x*FPS) for x in [0.1,2.0,4.5,6.5,9,11.5,15,19.5,24.5,30.5,33,37,39.5,44.5]]
        tiles=[frame(min(i,NF-1)).resize((270,480)) for i in idx]
        sh=Image.new('RGB',(270*7,480*2));
        for k,t in enumerate(tiles):sh.paste(t,((k%7)*270,(k//7)*480))
        sh.save('work/sheet.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','23','-maxrate','7M','-bufsize','14M','-pix_fmt','yuv420p','work/silent.mp4'],stdin=subprocess.PIPE)
        for i in range(NF):
            p.stdin.write(np.asarray(frame(i)).tobytes())
        p.stdin.close();p.wait();print('frames',NF,'len',L)
