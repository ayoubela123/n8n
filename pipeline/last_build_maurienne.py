import json, math, sys, random, subprocess, os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
W,H,FPS=1080,1920,30
GF='/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-'
def F(sz,w='SemiBold'): return ImageFont.truetype(GF+w+'.ttf',sz)
GOLD=(236,192,92); CREAM=(240,234,220); RED=(196,70,52); GREY=(150,146,138)

d=json.load(open('vo/dur.json'))
LEAD,GAP,TAIL=0.2,0.7,0.9
S=[];t=LEAD
for x in d: S.append((t,t+x)); t+=x+GAP
TOTAL=round((S[-1][1]+TAIL)*FPS)/FPS
# segment = sentence plus following pause
B=[0.0]+[S[i][0]-0.25 for i in range(1,len(S))]+[TOTAL]

def grade(im,sat=0.3,con=1.12,bri=0.92):
    im=im.convert('RGB')
    im=ImageEnhance.Color(im).enhance(sat)
    im=ImageEnhance.Contrast(im).enhance(con)
    im=ImageEnhance.Brightness(im).enhance(bri)
    a=np.asarray(im,dtype=np.float32)*np.array([1.04,1.0,0.92],np.float32)
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
def load(n,**k): return grade(Image.open(f'../img/{n}.jpg'),**k)
IM={'wreck':load('wreck'),'wreck2':load('wreck2',con=1.1),'town':load('town'),'luce':load('luce',sat=0.55,bri=0.9),
    'loco230':load('loco230',bri=0.85),'locorol':load('locorol',bri=0.95),'mcbey':load('mcbey',sat=0.45,bri=0.82),
    'poilus3':load('poilus3'),'polheim':load('polheim',bri=0.9)}
# trim scan borders
def trim(n,l,t_,r,b):
    im=IM[n];w,h=im.size;IM[n]=im.crop((int(l*w),int(t_*h),int(r*w),int(b*h)))
trim('locorol',.03,.04,.95,.93); trim('mcbey',.08,.07,.92,.93); trim('poilus3',.03,.04,.96,.93); trim('town',.015,.05,.985,.87); trim('polheim',.02,.02,.98,.98)

def cover(im,p,z0,z1,c0,c1):
    iw,ih=im.size
    bh=min(ih,iw*H/W)
    z=z0+(z1-z0)*p
    h=bh/z; w=h*W/H
    cx=(c0[0]+(c1[0]-c0[0])*p)*iw; cy=(c0[1]+(c1[1]-c0[1])*p)*ih
    x=min(max(cx-w/2,0),iw-w); y=min(max(cy-h/2,0),ih-h)
    return im.resize((W,H),Image.BICUBIC,box=(x,y,x+w,y+h))

rng=np.random.default_rng(3)
def paper_bg(base=(26,23,20)):
    n=rng.normal(0,1,(240,135))
    n=np.asarray(Image.fromarray(((n*28)+128).clip(0,255).astype(np.uint8)).resize((W,H),Image.BILINEAR),np.float32)-128
    a=np.array(base,np.float32)+n[...,None]*0.35
    return Image.fromarray(a.clip(0,255).astype(np.uint8))
DARK=paper_bg()

def framed(im,p,y,width=960,z0=1.0,z1=1.07,bg=None):
    # print mounted on dark board, slow push
    canvas=(bg or DARK).copy()
    z=z0+(z1-z0)*p
    w=width*z; h=w*im.size[1]/im.size[0]
    pr=im.resize((int(w),int(h)),Image.BICUBIC)
    pr=ImageOps.expand(pr,border=16,fill=(226,218,200))
    x=int(540-pr.width/2); yy=int(y-pr.height/2)
    sh=Image.new('L',(pr.width+80,pr.height+80),0); ImageDraw.Draw(sh).rectangle((40,40,pr.width+40,pr.height+40),fill=190)
    sh=sh.filter(ImageFilter.GaussianBlur(18)); canvas.paste((0,0,0),(x-25,yy-15),sh)
    canvas.paste(pr,(x,yy))
    return canvas

def ctext(dr,xy,text,font,fill,anchor='mm',sw=0):
    dr.text(xy,text,font=font,fill=fill,anchor=anchor,stroke_width=sw,stroke_fill=(0,0,0))

def wrap(dr,text,font,maxw):
    lines=[];cur=''
    for wd in text.split():
        t_=(cur+' '+wd).strip()
        if dr.textlength(t_,font=font)<=maxw: cur=t_
        else: lines.append(cur);cur=wd
    return lines+[cur]

def block(frame,text,cy,size,color,maxw=744,alpha=1.0,shade=True):
    f=F(size,'Bold' if size>=80 else 'SemiBold')
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    ls=wrap(dr,text,f,maxw); lh=int(size*1.12); top=cy-lh*len(ls)/2
    if shade:
        sh=Image.new('L',(W//8,H//8),0); ImageDraw.Draw(sh).rounded_rectangle((60//8,(top-50)//8,1020//8,(top+lh*len(ls)+50)//8),radius=8,fill=150)
        sh=sh.filter(ImageFilter.GaussianBlur(6)).resize((W,H),Image.BILINEAR)
        ov.paste((0,0,0,255),(0,0),sh); dr=ImageDraw.Draw(ov)
    for i,l in enumerate(ls):
        dr.text((540,top+lh*i+lh/2),l,font=f,fill=color+(255,),anchor='mm',stroke_width=3,stroke_fill=(0,0,0,255))
    if alpha<1: ov.putalpha(ov.getchannel('A').point(lambda v:int(v*alpha)))
    frame.paste(ov,(0,0),ov)

def label(frame,text,y,a=1.0,size=46):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov); f=F(size)
    s=' '.join(text) if False else text
    w=dr.textlength(s,font=f)
    dr.rectangle((540-w/2-30,y-38,540+w/2+30,y+38),fill=(10,9,8,int(200*a)))
    dr.line((540-w/2-30,y+38,540+w/2+30,y+38),fill=GOLD+(int(255*a),),width=3)
    dr.text((540,y-3),s,font=f,fill=CREAM+(int(255*a),),anchor='mm')
    frame.paste(ov,(0,0),ov)

def credit(frame,text):
    dr=ImageDraw.Draw(frame); f=F(27,'Regular')
    ls=wrap(dr,text,f,800)
    bk=Image.new('RGBA',(int(max(dr.textlength(l,font=f) for l in ls))+28,len(ls)*32+14),(0,0,0,165)); frame.paste(bk,(34,95),bk); dr=ImageDraw.Draw(frame)
    for i,l in enumerate(ls):
        dr.text((48,118+i*32),l,font=f,fill=(222,216,204),anchor='lm',stroke_width=2,stroke_fill=(0,0,0))

# ---------- graphics ----------
def footage(kind,p,cx0,cx1,t0,t1,z=1.0):
    files=sorted(glob.glob(f'ft/{kind}/*.jpg'))
    i=min(int((t0+(t1-t0)*p)*FPS),len(files)-1)
    im=grade(Image.open(files[i]),sat=0.0,con=1.1,bri=0.9)
    w,h=im.size; im=im.crop((int(w*.04),int(h*.04),int(w*.96),int(h*.96)))
    return cover(im,p,z,z+0.08,(cx0,.5),(cx1,.5))

def train_diagram(p):
    c=DARK.copy(); dr=ImageDraw.Draw(c)
    n=19
    ctext(dr,(540,330),'19 CARRIAGES · 1 ENGINE',F(62,'Bold'),CREAM)
    # train descends diagonally
    x0,y0,x1,y1=130,500,850,1000
    dr.line((x0-60,y0-20,x1+90,y1+75),fill=(92,84,72),width=6)
    show=int(min(1,p*1.8)*n)
    ang=math.atan2(y1-y0,x1-x0)
    def car(cx,cy,w,h,col):
        ca,sa=math.cos(ang),math.sin(ang)
        pts=[(cx+dx*ca-dy*sa,cy+dx*sa+dy*ca) for dx,dy in ((-w/2,-h),(w/2,-h),(w/2,0),(-w/2,0))]
        dr.polygon(pts,fill=col,outline=(10,9,8))
    # engine at the front (bottom)
    car(x1+45,y1+31,64,58,(225,220,208))
    for i in range(show):
        k=i+1; cx=x1+45-k*44.5; cy=y1+31-k*44.5*math.tan(ang)
        car(cx,cy,42,40,GOLD if i<3 else (104,99,92))
    if p>0.45:
        dr.rectangle((170,1420-10,200,1420+20),fill=GOLD); ctext(dr,(220,1425),'air brakes: 3',F(46),GOLD,'lm')
        dr.rectangle((540,1420-10,570,1420+20),fill=(104,99,92)); ctext(dr,(590,1425),'the other 16: no',F(46),CREAM,'lm')
    return c

def map_scene(p):
    c=paper_bg((34,31,26)); dr=ImageDraw.Draw(c)
    # schematic: Italy (right) -> Modane -> Saint-Michel (left)
    def P(lon,lat): return (540+(lon-6.62)*1700, 760-(lat-45.19)*2600)
    rnd=random.Random(5)
    for _ in range(120):
        x=rnd.randint(20,1060); y=rnd.randint(280,1150); s=rnd.randint(18,42)
        dr.line((x-s,y+s*.6,x,y-s*.5,x+s,y+s*.6),fill=(70,63,52),width=3)
    path=[(6.90,45.10),(6.78,45.13),(6.70,45.17),(6.665,45.200),(6.63,45.195),(6.60,45.21),(6.54,45.215),(6.50,45.225),(6.47,45.218)]
    pts=[P(*q) for q in path]
    seg=[math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1)]; total=sum(seg)
    L=total*min(1,p*1.15); done=[pts[0]]
    for i,s in enumerate(seg):
        if L>=s: done.append(pts[i+1]); L-=s
        else:
            a,b=pts[i],pts[i+1]; done.append((a[0]+(b[0]-a[0])*L/s,a[1]+(b[1]-a[1])*L/s)); break
    dr.line(pts,fill=(110,100,84),width=5,joint='curve')
    dr.line(done,fill=GOLD,width=11,joint='curve')
    ex,ey=done[-1]; dr.ellipse((ex-17,ey-17,ex+17,ey+17),fill=GOLD,outline=(0,0,0),width=3)
    for name,q,dy in (('MODANE',(6.665,45.200),70),('SAINT-MICHEL',(6.47,45.218),-60)):
        x,y=P(*q); dr.ellipse((x-12,y-12,x+12,y+12),outline=CREAM,width=5)
        ctext(dr,(min(max(x,240),780),y+dy),name,F(54,'Bold'),CREAM,sw=3)
    ctext(dr,(850,P(6.78,45.13)[1]+80),'from Italy',F(42,'Regular'),GREY,sw=2)
    ctext(dr,(48,150),'Our schematic map of the Maurienne valley',F(27,'Regular'),(190,184,172),'lm')
    return c

def descent(p):
    c=paper_bg((22,22,26)); dr=ImageDraw.Draw(c)
    x0,y0,x1,y1=110,520,890,900
    def yy(u): return y0+(y1-y0)*(u**0.95)+14*math.sin(u*9)
    prof=[(x0+(x1-x0)*i/80,yy(i/80)) for i in range(81)]
    dr.polygon(prof+[(x1,1010),(x0,1010)],fill=(58,52,44))
    dr.line(prof,fill=(170,158,136),width=6)
    u=min(1,p**1.7)
    px,py=x0+(x1-x0)*u,yy(u)
    dr.ellipse((px-22,py-34,px+22,py+10),fill=GOLD,outline=(0,0,0),width=4)
    ctext(dr,(x0,y0-75),'Modane 1,040 m',F(40),CREAM,'lm')
    ctext(dr,(x1,968),'Saint-Michel 710 m',F(40),CREAM,'rm')
    v=int(round(10+125*min(1,p*1.35)**1.6))
    col=CREAM if v<40 else (GOLD if v<100 else RED)
    ctext(dr,(540,335),f'{v}',F(230,'Bold'),col,sw=3)
    ctext(dr,(540,470),'km/h',F(52),col)
    return c

def limit_sign(frame,p):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    cx,cy=300,500
    dr.ellipse((cx-150,cy-150,cx+150,cy+150),fill=(238,232,220,255),outline=RED+(255,),width=30)
    dr.text((cx,cy-6),'40',font=F(150,'Bold'),fill=(15,14,12,255),anchor='mm')
    dr.text((cx,cy+190),'the limit',font=F(48),fill=CREAM+(255,),anchor='mm',stroke_width=3,stroke_fill=(0,0,0,255))
    if p>0.3:
        dr.text((720,cy-20),'102',font=F(190,'Bold'),fill=RED+(255,),anchor='mm',stroke_width=5,stroke_fill=(0,0,0,255))
        dr.text((720,cy+100),'km/h at derailment',font=F(42),fill=CREAM+(255,),anchor='mm',stroke_width=3,stroke_fill=(0,0,0,255))
    frame.paste(ov,(0,0),ov)

def embers(frame,t,amt=1.0):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    # warm glow from below
    g=np.zeros((192,108,4),np.uint8); yy_=np.linspace(0,1,192)[:,None]
    fl=0.85+0.15*math.sin(t*13)*math.sin(t*7.3)
    g[...,0]=255; g[...,1]=95; g[...,2]=20; g[...,3]=(np.clip((yy_-0.45)/0.55,0,1)**1.5*120*amt*fl).astype(np.uint8)
    glow=Image.fromarray(g,'RGBA').resize((W,H),Image.BILINEAR)
    frame.paste(glow,(0,0),glow)
    rnd=random.Random(11)
    for i in range(90):
        x=rnd.uniform(0,W); sp=rnd.uniform(120,380); y=(1920-(t*sp+rnd.uniform(0,1920))%1500)
        x+=28*math.sin(t*2+i); r=rnd.uniform(1.5,4.5)
        dr.ellipse((x-r,y-r,x+r,y+r),fill=(255,rnd.randint(120,200),50,int(210*amt)))
    frame.paste(ov,(0,0),ov)

def figaro(p):
    c=DARK.copy()
    pg=Image.new('RGB',(820,1180),(214,204,178)); dr=ImageDraw.Draw(pg)
    ctext(dr,(410,90),'LE FIGARO',F(120,'Bold'),(24,21,17))
    dr.line((40,165,780,165),fill=(40,35,28),width=5)
    ctext(dr,(410,200),'17 December 1917',F(40,'Regular'),(40,35,28))
    dr.line((40,232,780,232),fill=(40,35,28),width=2)
    rnd=random.Random(2)
    def bars(x,y,w,n,col,step):
        for i in range(n): dr.rectangle((x,y+i*step,x+w*rnd.uniform(.75,1),y+i*step+7),fill=col)
    for col in (50,310,570): bars(col,265,200,8,(160,150,128),24); bars(col,900,200,10,(160,150,128),24)
    n=int(min(1,p*1.6)*21)
    dr.rectangle((160,480,660,875),outline=(150,40,30),width=6)
    for i in range(21):
        y=495+i*17.6
        dr.rectangle((185,y,185+450*(0.8+0.2*((i*7)%5)/4),y+9),fill=(30,26,20) if i<n else (185,175,152))
    c.paste(pg.rotate(-1.6,expand=True,resample=Image.BICUBIC,fillcolor=(26,23,20)),(115,230))
    d2=ImageDraw.Draw(c)
    ctext(d2,(540,1500),f'{n} lines',F(96,'Bold'),GOLD,sw=3)
    return c

def stamp(frame,p):
    if p<0.45: return
    k=min(1,(p-0.45)/0.08)
    st=Image.new('RGBA',(760,230),(0,0,0,0)); dr=ImageDraw.Draw(st)
    dr.rectangle((8,8,752,222),outline=RED+(255,),width=14)
    dr.text((380,108),'ACQUITTED',font=F(128,'Bold'),fill=RED+(255,),anchor='mm',stroke_width=2,stroke_fill=(236,226,206,255))
    st=st.rotate(9,expand=True,resample=Image.BICUBIC)
    z=1.6-0.6*k; st=st.resize((int(st.width*z),int(st.height*z)),Image.BICUBIC)
    frame.paste(st,(540-st.width//2,600-st.height//2),st)

# ---------- shot list: (start, end, fn(p, t_abs) ) ----------
def seg(i,a,b): return (B[i]+(B[i+1]-B[i])*a, B[i]+(B[i+1]-B[i])*b)
WC='Photo: wreck at Saint-Michel, Dec 1917, unknown author, public domain'
SHOTS=[]
def shot(i,a,b,cred=None,lab=None):
    def deco(fn): SHOTS.append((*seg(i,a,b),fn,cred,lab)); return fn
    return deco
shot(0,0,.52,WC)(lambda p,t:cover(IM['wreck'],p,1.0,1.09,(.28,.5),(.38,.55)))
shot(0,.52,1,WC)(lambda p,t:cover(IM['wreck2'],p,1.08,1.2,(.62,.5),(.48,.55)))
shot(1,0,.47,'Painting: Maximilien Luce, soldiers at the Gare de l\'Est, 1917, public domain','12 DECEMBER 1917')(lambda p,t:cover(IM['luce'],p,1.0,1.13,(.45,.5),(.4,.42)))
shot(1,.47,.73,'Painting: James McBey, On the Troop Train, 1917 (IWM), public domain. British troops')(lambda p,t:cover(IM['mcbey'],p,1.05,1.18,(.2,.55),(.3,.6)))
shot(1,.73,1,'Footage: Edison, 1897 (Library of Congress), public domain. Illustrative, not this station')(lambda p,t:footage('over',p,.42,.46,1.0,3.3))
shot(2,0,.36,'Photo: PLM 4-6-0 locomotive (same railway), public domain')(lambda p,t:framed(IM['loco230'],p,760,940,1.0,1.1))
shot(2,.36,1,'Our diagram, not to scale')(lambda p,t:train_diagram(p))
shot(3,0,.48,'Photo: PLM locomotive, Agence Rol, 1923, public domain. Not the engine that night')(lambda p,t:cover(IM['locorol'],p,1.0,1.12,(.55,.5),(.62,.52)))
shot(3,.48,1)(lambda p,t:map_scene(p))
shot(4,0,.5,'Photo: soldiers in the Marne, Agence Rol, 1917, public domain')(lambda p,t:cover(IM['poilus3'],p,1.15,1.35,(.45,.6),(.5,.64)))
shot(4,.5,1,'Photo: Saint-Michel-de-Maurienne, c. 1910, public domain','SAINT-MICHEL-DE-MAURIENNE')(lambda p,t:framed(IM['town'],p,720,1000,1.0,1.12))
shot(5,0,.62,'Our graphic, profile not to scale')(lambda p,t:descent(p))
shot(5,.62,1,'Footage: Edison, 1897 (Library of Congress), public domain. Illustrative')(lambda p,t:footage('phila',p,.34,.3,1.6,4.6,1.05))
def s_lim(p,t):
    f=cover(IM['wreck'],p,1.5,1.6,(.8,.35),(.75,.4)); f=ImageEnhance.Brightness(f).enhance(.5); limit_sign(f,p); return f
shot(6,0,.58,WC)(s_lim)
def s_fire(p,t):
    f=cover(IM['wreck2'],p,1.15,1.3,(.3,.5),(.36,.45)); f=ImageEnhance.Brightness(f).enhance(.72); embers(f,t); return f
shot(6,.58,1,WC+'. Fire effect added')(s_fire)
def s_dead(p,t):
    f=cover(IM['wreck'],p,1.0,1.07,(.68,.5),(.62,.5)); f=ImageEnhance.Brightness(f).enhance(.62)
    dr=ImageDraw.Draw(f); ctext(dr,(540,470),'435+',F(250,'Bold'),CREAM,sw=5); ctext(dr,(540,625),'official toll',F(50),CREAM,sw=3); return f
shot(7,0,.55,WC)(s_dead)
def s_dead2(p,t):
    f=cover(IM['wreck2'],p,1.3,1.42,(.75,.5),(.7,.55)); f=ImageEnhance.Brightness(f).enhance(.62)
    dr=ImageDraw.Draw(f); ctext(dr,(540,470),'~700',F(250,'Bold'),GOLD,sw=5); ctext(dr,(540,625),'some estimates',F(50),CREAM,sw=3); return f
shot(7,.55,1,WC)(s_dead2)
shot(8,0,1,'Our illustration of the column length, not the real page')(lambda p,t:figaro(p))
def s_court(p,t):
    f=cover(IM['wreck'],p,1.2,1.32,(.12,.5),(.18,.45)); f=ImageEnhance.Brightness(f).enhance(.45)
    dr=ImageDraw.Draw(f)
    ctext(dr,(540,330),'COURT-MARTIAL',F(84,'Bold'),CREAM,sw=4)
    for k in range(6):
        x=190+k*140; y=900
        if p>k*0.05:
            dr.ellipse((x-34,y-120,x+34,y-52),fill=(214,206,190)); dr.pieslice((x-60,y-44,x+60,y+120),180,360,fill=(214,206,190))
    stamp(f,p); return f
shot(9,0,.5,WC)(s_court)
def s_court2(p,t):
    f=s_court(0.5+p*0.5,t); return f.resize((W,H),Image.BICUBIC,box=(70*p+40,120*p*0.6+60,W-70*p-40,H-120*p*0.6-160))
shot(9,.5,1,WC)(s_court2)
shot(10,0,1,'Painting: Maximilien Luce, 1917, public domain (detail)')(lambda p,t:cover(IM['luce'],p,1.7,1.95,(.33,.36),(.33,.34)))
shot(11,0,.5,'Photo: Scott\'s party at Amundsen\'s South Pole tent, Jan 1912, H. Bowers, public domain','NEXT · 1911')(lambda p,t:framed(IM['polheim'],p,720,980,1.0,1.1))
shot(11,.5,1,'Photo: Scott\'s party at Amundsen\'s South Pole tent, Jan 1912, H. Bowers, public domain')(lambda p,t:cover(IM['polheim'],p,1.0,1.14,(.5,.5),(.5,.55)))

CAPS={0:[],1:['December 1917.','About a thousand soldiers','are riding home on leave.'],
2:['19 carriages. One engine.','Air brakes on only three.'],3:['The driver refuses','to take them down the mountain.'],
4:['An officer threatens him.','So he goes.'],5:['The brakes can\'t hold.','135 km/h.'],
6:['Where the limit is forty,','it jumps the rails, and burns.'],7:['At least 435 people die.','Some say 700.'],
8:['Days later, Le Figaro','gives it 21 lines.'],9:['Six railway men are court-martialled.','All six walk free.'],
10:['So who should have answered for it?'],11:['Next: a letter left at the South Pole,','for a rival.']}
def capat(t):
    for i,(a,b) in enumerate(S):
        if a-0.05<=t<b+0.35 and CAPS.get(i):
            ls=CAPS[i]; w=[len(x)+6 for x in ls]; acc=a
            for x,wi in zip(ls,w):
                e=acc+(b-a)*wi/sum(w)
                if t<e: return i,x,t-acc
                acc=e
            return i,ls[-1],1.0
    return None

# vignette + grain
yy_,xx=np.mgrid[0:H,0:W].astype(np.float32)
r=((xx-540)/760)**2+((yy_-930)/1250)**2
VIG=(1-0.55*np.clip(r-0.25,0,1))[...,None].astype(np.float32)
GR=[np.asarray(Image.fromarray((rng.normal(128,26,(960,540))).clip(0,255).astype(np.uint8)).resize((W,H),Image.BILINEAR),np.float32)[...,None]-128 for _ in range(8)]

def render(t,n):
    for k,(a,b,fn,cred,lab) in enumerate(SHOTS):
        if a<=t<b or (k==len(SHOTS)-1 and t>=a): break
    p=min(max((t-a)/(b-a),0),1)
    f=fn(p,t).convert('RGB')
    if b-a>3.0 and p>0.52:
        z,fx_,fy_={12.73:(1.12,540,900),23.89:(1.14,540,660),33.77:(1.22,540,800),39.52:(1.25,530,1180)}.get(round(a,2),(1.18,540,800))
        x0=min(max(fx_-W/z/2,0),W-W/z); y0=min(max(fy_-H/z/2,0),H-H/z)
        f=f.resize((W,H),Image.BICUBIC,box=(x0,y0,x0+W/z,y0+H/z))
    arr=np.asarray(f,np.float32)*VIG+GR[n%8]*0.2
    f=Image.fromarray(arr.clip(0,255).astype(np.uint8))
    if cred: credit(f,cred)
    if lab:
        label(f,lab,1330 if lab.startswith('SAINT') or lab.startswith('NEXT') else 420,a=min(1,(t-a)/0.5),size=50)
    if t<B[1]:
        # hook: full claim from frame 0
        block(f,"FRANCE'S DEADLIEST TRAIN CRASH",760,108,GOLD,maxw=760)
        block(f,'was hushed up by the army',1130,66,CREAM,maxw=790)
        label(f,'SAINT-MICHEL-DE-MAURIENNE · 1917',1400,size=38)
    else:
        c=capat(t)
        if c:
            i,txt,dt=c
            gold=i>=10
            y=1190 if i not in (7,8) else 1200
            if i==8: y=1250
            if i==2 and t>seg(2,.36,1)[0]: y=1180
            block(f,txt,y,72,GOLD if gold else CREAM,alpha=min(1,0.35+dt/0.15))
    # tiny dip on sentence boundaries
    for bb in B[1:-1]:
        if abs(t-bb)<0.07: f=ImageEnhance.Brightness(f).enhance(0.45+abs(t-bb)/0.07*0.55)
    return f

if __name__=='__main__':
    print('total',TOTAL,'shots',len(SHOTS),'max shot',max(b-a for a,b,*_ in SHOTS))
    for a,b,*_ in SHOTS: print(round(a,2),round(b-a,2),end='; ')
    print()
    if sys.argv[1]=='sheet':
        ts=[0]+[a+(b-a)*0.75 for a,b,*_ in SHOTS]
        sh=Image.new('RGB',(360*7,640*math.ceil(len(ts)/7)))
        for j,t in enumerate(ts): sh.paste(render(t,j).resize((360,640)),((j%7)*360,(j//7)*640))
        sh.save('sheet.jpg',quality=85)
    else:
        k,m=int(sys.argv[2]),int(sys.argv[3]); N=round(TOTAL*FPS)
        lo,hi=N*k//m,N*(k+1)//m
        p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','23','-maxrate','7M','-bufsize','14M','-pix_fmt','yuv420p',f'part{k}.mp4'],stdin=subprocess.PIPE)
        for n in range(lo,hi): p.stdin.write(render(n/FPS,n).tobytes())
        p.stdin.close(); p.wait()
    json.dump(dict(S=S,B=B,TOTAL=TOTAL,shots=[(a,b) for a,b,*_ in SHOTS]),open('timing.json','w'))
