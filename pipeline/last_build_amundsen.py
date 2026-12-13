import json, math, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
W,H,FPS=1080,1920,30
GF='/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-'
def F(sz,w='Bold'): return ImageFont.truetype(GF+w+'.ttf',sz)
GOLD=(232,188,88); CREAM=(240,236,226); ICE=(176,204,218); INK=(38,32,28); RED=(150,52,42)
d=json.load(open('vo/dur.json'))
GAPS=[0.85,0.7,0.75,0.8,1.1,0.75,0.8,0.75,0.95,0.7]
S=[];t=0.15
for i,x in enumerate(d): S.append((t,t+x)); t+=x+(GAPS[i] if i<len(GAPS) else 0)
TOTAL=round((S[-1][1]+1.0)*FPS)/FPS
B=[0.0]+[S[i][0]-0.3 for i in range(1,len(S))]+[TOTAL]
rng=np.random.default_rng(14)

def grade(im,con=1.1,bri=0.9,tint=(0.94,1.0,1.07)):
    g=ImageOps.grayscale(im); g=ImageOps.autocontrast(g,cutoff=0.6)
    g=ImageEnhance.Contrast(g).enhance(con); g=ImageEnhance.Brightness(g).enhance(bri)
    a=np.asarray(g,np.float32)[...,None]*np.array(tint,np.float32)
    return Image.fromarray(a.clip(0,255).astype(np.uint8))
def plate(p,box):
    im=Image.open(f'../dl/p{p}.jpg').rotate(-90,expand=True); w,h=im.size
    return grade(im.crop((int(box[0]*w),int(box[1]*h),int(box[2]*w),int(box[3]*h))))
IM={'tent':grade(Image.open('../img/tent.jpg'),bri=0.93),
    'flag':grade(Image.open('../img/flag.jpg').crop((100,120,3740,2220)),con=1.2),
    'wilson':grade(Image.open('../img/wilson.jpg'),bri=0.88,tint=(1.05,1.0,0.9)),
    'paper':grade(Image.open('../dl/paper_p1.jpg'),bri=0.97,tint=(1.05,1.0,0.9))}

def cover(im,p,z0,z1,c0,c1,size=(W,H)):
    w_,h_=size; iw,ih=im.size
    bw=min(iw,ih*w_/h_); z=z0+(z1-z0)*p; w=bw/z; h=w*h_/w_
    cx=(c0[0]+(c1[0]-c0[0])*p)*iw; cy=(c0[1]+(c1[1]-c0[1])*p)*ih
    x=min(max(cx-w/2,0),iw-w); y=min(max(cy-h/2,0),ih-h)
    return im.resize(size,Image.BICUBIC,box=(x,y,x+w,y+h))

def noise_bg(base):
    n=rng.normal(0,1,(240,135))
    n=np.asarray(Image.fromarray((n*30+128).clip(0,255).astype(np.uint8)).resize((W,H),Image.BILINEAR),np.float32)-128
    return Image.fromarray((np.array(base,np.float32)+n[...,None]*0.3).clip(0,255).astype(np.uint8))
NIGHT=noise_bg((15,21,28))

def window(im,p,z0,z1,c0,c1,h=900,y=330):
    # soft-edged full-width photo window over its own blurred copy
    bg=cover(im,p,1.1,1.14,c0,c1,(270,480)).filter(ImageFilter.GaussianBlur(9)).resize((W,H),Image.BILINEAR)
    bg=ImageEnhance.Brightness(bg).enhance(0.38)
    fg=cover(im,p,z0,z1,c0,c1,(W,h))
    m=np.ones((h,W),np.float32); r=110
    ramp=np.linspace(0,1,r); m[:r]*=ramp[:,None]; m[-r:]*=ramp[::-1,None]
    bg.paste(fg,(0,y),Image.fromarray((m*255).astype(np.uint8)))
    return bg

# ---- text ----
def wrap(dr,text,font,maxw):
    lines=[];cur=''
    for wd in text.split():
        t_=(cur+' '+wd).strip()
        if dr.textlength(t_,font=font)<=maxw: cur=t_
        else: lines.append(cur);cur=wd
    return lines+[cur]
def block(frame,text,cy,size,color,maxw=780,alpha=1.0,sh=True,weight='Bold'):
    f=F(size,weight); ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    ls=wrap(dr,text,f,maxw); lh=int(size*1.1); top=cy-lh*len(ls)/2
    if sh:
        s=Image.new('L',(W//8,H//8),0); ImageDraw.Draw(s).rounded_rectangle((90//8,(top-20)//8,990//8,(top+lh*len(ls)+20)//8),radius=8,fill=165)
        ov.paste((0,0,0,255),(0,0),s.filter(ImageFilter.GaussianBlur(5)).resize((W,H),Image.BILINEAR)); dr=ImageDraw.Draw(ov)
    for i,l in enumerate(ls):
        dr.text((540,top+lh*i+lh/2),l,font=f,fill=color+(255,),anchor='mm',stroke_width=3,stroke_fill=(0,0,0,255))
    if alpha<1: ov.putalpha(ov.getchannel('A').point(lambda v:int(v*max(alpha,0))))
    frame.paste(ov,(0,0),ov)
def datelabel(frame,text,p,y=360):
    a=min(1,p*5); ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov); f=F(40,'SemiBold')
    w=dr.textlength(text,font=f); x=540-w/2
    dr.rectangle((x-24,y-32,x+w+24,y+32),fill=(8,10,14,int(205*a)))
    dr.line((x-24,y+32,x-24+(w+48)*a,y+32),fill=GOLD+(int(255*a),),width=3)
    dr.text((540,y-3),text,font=f,fill=CREAM+(int(255*a),),anchor='mm')
    frame.paste(ov,(0,0),ov)
def credit(frame,text,y=1440):
    dr=ImageDraw.Draw(frame); f=F(29,'Regular')
    for i,l in enumerate(wrap(dr,text,f,760)):
        dr.text((60,y+i*32),l,font=f,fill=(214,214,210),anchor='lm',stroke_width=2,stroke_fill=(0,0,0))

# ---- letter tracker ----
STOPS=['THE TENT','SCOTT','THE SNOW','THE KING']
def tracker(frame,pos):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(ov)
    xs=[170,390,610,830]; y=205
    dr.rounded_rectangle((90,118,910,262),radius=22,fill=(6,9,13,185))
    dr.text((500,148),'WHERE IS THE LETTER?',font=F(30),fill=ICE+(255,),anchor='mm')
    dr.line((xs[0],y,xs[-1],y),fill=(120,126,134,255),width=4)
    if pos>0: dr.line((xs[0],y,xs[0]+220*pos,y),fill=GOLD+(255,),width=6)
    for i,(x,s) in enumerate(zip(xs,STOPS)):
        on=pos>=i-0.01
        dr.ellipse((x-9,y-9,x+9,y+9),fill=(GOLD if on else (120,126,134))+(255,))
        dr.text((x,240),s,font=F(26,'SemiBold'),fill=(CREAM if on else (140,144,150))+(255,),anchor='mm')
    # envelope marker
    ex=xs[0]+220*pos; dr.rectangle((ex-24,y-17,ex+24,y+17),fill=(236,228,208,255),outline=INK+(255,),width=2)
    dr.line((ex-24,y-17,ex,y+3,ex+24,y-17),fill=INK+(255,),width=2)
    frame.paste(ov,(0,0),ov)

# ---- graphics ----
def envelope(p,stamp=None,rot=-3,note=False,bg=None,cy=640):
    c=(bg or NIGHT).copy()
    ew,eh=820,520
    e=Image.new('RGBA',(ew,eh),(222,210,182,255)); dr=ImageDraw.Draw(e)
    n=rng.normal(0,1,(eh//4,ew//4)); n=Image.fromarray((n*14+128).clip(0,255).astype(np.uint8)).resize((ew,eh))
    a=np.asarray(e,np.float32); a[...,:3]+=(np.asarray(n,np.float32)-128)[...,None]*0.5; e=Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA'); dr=ImageDraw.Draw(e)
    dr.rectangle((14,14,ew-15,eh-15),outline=(150,132,100),width=3)
    dr.line((14,14,ew//2,190,ew-15,14),fill=(176,160,128),width=3)
    dr.text((ew/2,270),'To His Majesty',font=F(54,'Italic'),fill=INK,anchor='mm')
    dr.text((ew/2,345),'King Haakon VII',font=F(78,'BoldItalic'),fill=INK,anchor='mm')
    dr.text((ew/2,420),'Norway',font=F(46,'Italic'),fill=INK,anchor='mm')
    dr.ellipse((ew/2-46,144,ew/2+46,236),fill=(134,40,34),outline=(96,24,22),width=4)
    dr.text((ew/2,189),'RA',font=F(36),fill=(232,200,180),anchor='mm')
    if stamp and p>0.3:
        k=min(1,(p-0.3)/0.08); st=Image.new('RGBA',(430,130),(0,0,0,0)); sd=ImageDraw.Draw(st)
        sd.rectangle((4,4,425,125),outline=RED+(235,),width=7); sd.text((215,62),stamp,font=F(46),fill=RED+(235,),anchor='mm')
        st=st.rotate(11,expand=True,resample=Image.BICUBIC); z=1.5-0.5*k
        st=st.resize((int(st.width*z),int(st.height*z))); e.paste(st,(int(ew*0.73-st.width/2),int(105-st.height/2)+20),st)
    z=0.98+0.09*p
    e=e.resize((int(ew*z),int(eh*z)),Image.BICUBIC).rotate(rot+1.5*p,expand=True,resample=Image.BICUBIC)
    x=540-e.width//2; y=int(cy-e.height/2+18*math.sin(p*2))
    s=Image.new('L',(W,H),0); s.paste(e.getchannel('A').point(lambda v:v*170//255),(x+14,y+26)); c.paste((0,0,0),(0,0),s.filter(ImageFilter.GaussianBlur(20)))
    c.paste(e,(x,y),e)
    ImageDraw.Draw(c).text((540,cy+350),'ILLUSTRATION',font=F(26,'Regular'),fill=(150,160,170),anchor='mm')
    return c

# polar map
topo=json.load(open('../dl/package/land-50m.json'))
sx,sy=topo['transform']['scale']; tx,ty=topo['transform']['translate']
arcs=[]
for a in topo['arcs']:
    x=y=0; pts=[]
    for dx,dy in a: x+=dx;y+=dy; pts.append((x*sx+tx,y*sy+ty))
    arcs.append(pts)
def ring(r):
    out=[]
    for i in r: out+= arcs[i] if i>=0 else arcs[~i][::-1]
    return out
rings=[]
for g in topo['objects']['land']['geometries']:
    polys=g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]
    for poly in polys:
        r=ring(poly[0])
        if max(la for _,la in r)<-60: rings.append(r)
def proj(lon,lat,sc,cx=540,cy=700):
    r=(90+lat)*sc; a=math.radians(lon); return (cx+r*math.sin(a),cy-r*math.cos(a))
def polar(sc,cx=540,cy=700):
    c=NIGHT.copy(); dr=ImageDraw.Draw(c)
    shelf=[(163,-77.7),(170,-77.6),(180,-78.2),(-170,-78.4),(-158,-78.4),(-152,-80),(-148,-83),(-150,-85.3),(-170,-85),(180,-84.5),(170,-83.5),(165,-81),(160,-79)]
    sp=[proj(lo,la,sc,cx,cy) for lo,la in shelf]; dr.polygon(sp,fill=(148,174,194))
    for r in rings:
        pts=[proj(lo,la,sc,cx,cy) for lo,la in r if la>-89.5]
        if len(pts)>2: dr.polygon(pts,fill=(196,206,214),outline=(236,242,246))
    for la in (-80,-70):
        rr=(90+la)*sc; dr.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),outline=(128,142,156),width=2)
    return c
def seg(dr,pts,p,col,w=9):
    L=[math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1)]; rem=sum(L)*p; end=pts[0]
    for i,l in enumerate(L):
        a,b=pts[i],pts[i+1]; k=min(1,max(rem/l,0)); e=(a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k)
        if k>0: dr.line((a,e),fill=col,width=w); end=e
        rem-=l
    dr.ellipse((end[0]-13,end[1]-13,end[0]+13,end[1]+13),fill=col,outline=(0,0,0),width=3)
def tag(dr,xy,t_,col,sz=36):
    dr.text(xy,t_,font=F(sz),fill=col,anchor='mm',stroke_width=4,stroke_fill=(0,0,0))
NOR=(188,54,46); BRI=(46,92,160)
def racemap(p):
    sc=33+2*p; c=polar(sc,540,620); dr=ImageDraw.Draw(c)
    A=[proj(-164,-78.6,sc,540,620),proj(-163,-82,sc,540,620),proj(-165,-85.5,sc,540,620),(540,620)]
    Sc=[proj(166.4,-77.6,sc,540,620),proj(169,-80,sc,540,620),proj(172,-83.5,sc,540,620),(540,620)]
    seg(dr,A,min(1,p*2.2),NOR); seg(dr,Sc,min(.98,max(0,p*1.5-.1)),BRI)
    dr.ellipse((530,610,550,630),fill=GOLD); tag(dr,(540,570),'SOUTH POLE',GOLD)
    tag(dr,(A[0][0]-70,A[0][1]+46),'AMUNDSEN',(240,130,110)); tag(dr,(Sc[0][0]+90,Sc[0][1]+46),'SCOTT',(130,180,240))
    tag(dr,(540,1090),'ROUTES APPROXIMATE',(170,180,190),24)
    return c
def deathmap(p):
    sc=38+4*p; cy=490-10*p; c=polar(sc,470,cy); dr=ImageDraw.Draw(c)
    pole=(470,cy); camp=proj(169,-79.67,sc,470,cy); depot=proj(169.2,-79.48,sc,470,cy)
    mid=proj(172,-84,sc,470,cy)
    seg(dr,[pole,mid,camp],min(1,p*1.6),BRI)
    if p>0.55:
        x,y=camp; dr.line((x-20,y-20,x+20,y+20),fill=(240,240,240),width=9); dr.line((x-20,y+20,x+20,y-20),fill=(240,240,240),width=9)
        tag(dr,(x+170,y-30),'last camp',CREAM,40)
        dr.rectangle((depot[0]-14,y+40,depot[0]+14,y+68),fill=GOLD)
        tag(dr,(depot[0]+185,y+56),'supply depot',GOLD,40)
    tag(dr,(470,cy-42),'SOUTH POLE',GOLD)
    tag(dr,(330,cy+330),'ROSS ICE SHELF',(206,228,244),26)
    tag(dr,(540,1055),'MAP APPROXIMATE, DEPOT DISTANCE NOT TO SCALE',(170,180,190),24)
    return c

def buried(p):
    c=NIGHT.copy(); dr=ImageDraw.Draw(c)
    for y in range(290,1100):
        k=(y-290)/810; dr.line((0,y,W,y),fill=(int(15+70*k),int(21+78*k),int(28+86*k)))
    z=1+0.1*p; cx=540; base=900
    dr.polygon([(cx-300*z,base),(cx-20,base-360*z),(cx+330*z,base)],fill=(52,48,42))
    dr.polygon([(cx-20,base-360*z),(cx+40,base),(cx+330*z,base)],fill=(36,33,30))
    dr.line((cx-20,base-360*z,cx-20,base-430*z),fill=(30,28,26),width=8)
    drift=[(0,H),(0,880),(180,840),(360,875-20*p),(520,820-25*p),(700,865-20*p),(880,830),(W,870),(W,H)]
    dr.polygon(drift,fill=(188,200,212))
    dr.polygon([(0,H),(0,980),(300,940),(650,990),(W,930),(W,H)],fill=(150,164,180))
    dr.text((540,1060),'ILLUSTRATION',font=F(26,'Regular'),fill=(40,50,62),anchor='mm')
    return c

# ---- snow ----
NS=260
SN=np.column_stack([rng.uniform(0,W,NS),rng.uniform(0,H,NS),rng.uniform(1.2,4.5,NS),rng.uniform(0,6.28,NS)])
def snow(frame,t,amt):
    ov=Image.new('L',(W,H),0); dr=ImageDraw.Draw(ov)
    for x,y,r,ph in SN[:int(NS*min(1,amt))]:
        xx=(x+t*(60+r*55)*amt+30*math.sin(t*1.7+ph))%W; yy=(y+t*(40+r*45))%H
        dr.ellipse((xx-r,yy-r,xx+r*(1+amt),yy+r),fill=int(60+r*28))
    frame.paste((235,240,245),(0,0),ov.filter(ImageFilter.GaussianBlur(0.8)))

# ---- shots ----
def cut(i,*fr):
    a,b=B[i],B[i+1]; return [a+(b-a)*f for f in fr]
SHOTS=[]  # (start, fn, pos, snow, credit)
CB='Photo: Scott\'s party at Amundsen\'s tent, H. Bowers, 18 Jan 1912. Public domain.'
CF='Photo: Amundsen\'s party at the Pole, Dec 1911. Public domain.'
CBK='Photo: R. Amundsen, The South Pole (1912). Public domain.'
def add(t,fn,pos=0.0,sn=0.3,cr=None): SHOTS.append((t,fn,pos,sn,cr))
P153=plate(153,(0.03,0.09,0.97,0.93)); P163=None
im163=Image.open('../dl/p163.jpg'); w,h=im163.size; P163=grade(im163.crop((int(.04*w),int(.07*h),int(.92*w),int(.90*h))))
P183=plate(183,(0.05,0.11,0.96,0.89)); P65=plate(65,(0.05,0.1,0.95,0.9))
im65=Image.open('../dl/p65.jpg'); w,h=im65.size; P65=grade(im65.crop((int(.08*w),int(.09*h),int(.91*w),int(.88*h))))
P177=Image.open('../dl/p177.jpg'); w,h=P177.size; P177=grade(P177.crop((int(.04*w),int(.08*h),int(.90*w),int(.77*h))),bri=0.95,tint=(1.06,1.0,0.88))
im165=Image.open('../dl/p165.jpg'); w,h=im165.size; P165=grade(im165.crop((int(.04*w),int(.05*h),int(.95*w),int(.93*h))),tint=(1.05,1.0,0.9))
IM.update({'p153':P153,'p163':P163,'p183':P183,'p65':P65,'p177':P177,'p165':P165})
def win(n,z0,z1,c0,c1,**k): return lambda p: window(IM[n],p,z0,z1,c0,c1,**k)

# 0 hook
x=cut(0,0,.50)
add(x[0],win('tent',1.0,1.07,(.52,.5),(.54,.5),h=760,y=290),1,0.5,CB)
add(x[1],win('tent',1.7,1.9,(.62,.42),(.80,.50),h=760,y=290),1,0.5,CB)
# 1 race won
x=cut(1,0,.48)
add(x[0],win('p163',1.0,1.14,(.5,.55),(.55,.45),h=1000,y=290),0,0.35,CBK)
add(x[1],win('flag',1.25,1.45,(.28,.55),(.62,.50),h=900,y=300),0,0.35,CF)
# 2 the letter in the tent
x=cut(2,0,.27,.52,.76)
add(x[0],win('p65',1.0,1.15,(.45,.6),(.55,.5),h=1000,y=290),0,0.6,CBK)
add(x[1],win('p183',1.3,1.55,(.45,.5),(.62,.48),h=900,y=300),0,0.35,CBK)
add(x[2],lambda p: envelope(p),0,0.15)
add(x[3],win('p183',2.3,2.0,(.66,.42),(.66,.48),h=900,y=300),0,0.35,CBK)
# 3 Scott arrives
x=cut(3,0,.55)
add(x[0],lambda p: racemap(p),0,0.15,'Map: Natural Earth land data. Routes approximate.')
add(x[1],win('wilson',1.0,1.12,(.45,.5),(.48,.55),h=860,y=310),0,0.2,'Sketch of the tent by Edward Wilson, Jan 1912. Public domain.')
# 4 takes it (pos -> 1)
add(B[4],win('tent',2.1,2.45,(.52,.60),(.50,.62),h=900,y=300),('move',0,1),0.5,CB)
add(B[4]+(B[5]-B[4])*.55,lambda p: envelope(p,rot=4),1,0.6)
# 5 world knows
x=cut(5,0,.45)
add(x[0],win('paper',1.0,1.06,(.5,.38),(.55,.34),h=1050,y=290),1,0.1,'Victoria Daily Times, 9 March 1912. Public domain, via Internet Archive.')
add(x[1],lambda p: window(IM['paper'].crop((int(.665*IM['paper'].width),int(.128*IM['paper'].height),int(.945*IM['paper'].width),int(.245*IM['paper'].height))),p,1.0,1.06,(.5,.5),(.5,.5),h=600,y=420),1,0.1,'Victoria Daily Times, 9 March 1912. Public domain, via Internet Archive.')
# 6 death
x=cut(6,0,.33,.68)
add(x[0],win('tent',1.6,1.8,(.22,.55),(.28,.55),h=900,y=300),1,0.8,CB)
add(x[1],lambda p: deathmap(p*0.55+0.1),('move',1,1.5),0.6,'Map: Natural Earth land data.')
add(x[2],lambda p: deathmap(0.62+0.38*p),('move',1.5,2),0.9,'Map: Natural Earth land data.')
# 7 found
x=cut(7,0,.5)
add(x[0],lambda p: buried(p),2,1.0)
add(x[1],lambda p: envelope(p,rot=-7),2,1.0)
# 8 king
x=cut(8,0,.65)
add(x[0],lambda p: envelope(p,stamp='MAY 1913',rot=-2),('move',2,3),0.15)
add(x[1],win('p165',1.15,1.4,(.5,.56),(.5,.52),h=900,y=300),3,0.2,'Amundsen\'s chart: "King Haakon VII Plateau", The South Pole (1912). Public domain.')
# 9 question
x=cut(9,0,.55)
add(x[0],win('wilson',1.5,1.7,(.45,.42),(.5,.52),h=860,y=310),3,0.4,'Sketch by Edward Wilson, 1912. Public domain.')
add(x[1],win('p153',1.0,1.15,(.5,.5),(.45,.5),h=860,y=310),3,0.35,CBK)
# 10 tease -> loop back to hook frame
x=cut(10,0,.55)
add(x[0],win('flag',1.6,1.9,(.70,.5),(.72,.45),h=900,y=300),3,0.6,CF)
add(x[1],win('tent',1.15,1.0,(.52,.5),(.52,.5),h=760,y=290),3,0.5,CB)
SHOTS.sort(key=lambda s:s[0])

# captions: (sentence, [(text, share)], colour)
CAPS={1:['December 1911.','Amundsen wins the race','to the South Pole.'],
2:['In case he dies going home,','he leaves a letter for his king','in a tent, and asks Scott to send it.'],
3:['Five weeks later,','Scott finds that tent.','He has lost.'],
4:['He takes the letter anyway.'],
5:['Amundsen gets home,','and tells the world.'],
6:['Scott dies on the way back,','eleven miles from food and fuel.'],
7:['Months later, searchers find him.','The letter is still there.'],
8:['It reaches the king in 1913.'],
9:['Would you have carried','your rival\'s letter?'],
10:['Next: twelve seconds','that changed the sky.']}
LABELS={1:'SOUTH POLE  ·  14 DEC 1911',3:'SOUTH POLE  ·  JANUARY 1912',5:'VICTORIA, B.C.  ·  MARCH 1912',6:'ANTARCTICA  ·  MARCH 1912',7:'NOVEMBER 1912',8:'OSLO  ·  MAY 1913'}
# labels: Norway's capital was named Kristiania then
LABELS[8]='NORWAY  ·  MAY 1913'
def capspan(i,t):
    cs=CAPS[i]; a,b=S[i]; tot=sum(map(len,cs)); acc=a
    for k,c in enumerate(cs):
        e=acc+(b-a)*len(c)/tot
        if t<e or k==len(cs)-1: return c,acc
        acc=e

yy,xx=np.mgrid[0:H,0:W]
VIG=(1-0.55*np.clip((((xx-540)/760)**2+((yy-900)/1150)**2)-0.25,0,1)).astype(np.float32)[...,None]
GRAIN=[rng.normal(0,5.5,(H//2,W//2)).astype(np.float32).repeat(2,0).repeat(2,1)[...,None] for _ in range(6)]

def frame(n):
    t=n/FPS
    k=max(i for i,s in enumerate(SHOTS) if s[0]<=t+1e-6)
    t0,fn,pos,sn,cr=SHOTS[k]; t1=SHOTS[k+1][0] if k+1<len(SHOTS) else TOTAL
    p=(t-t0)/(t1-t0)
    f=fn(p).convert('RGB')
    if k>0 and t-t0<0.2:  # short dissolve
        prev=SHOTS[k-1][1](1.0).convert('RGB'); f=Image.blend(prev,f,(t-t0)/0.2)
    snow(f,t,sn)
    a=np.asarray(f,np.float32)*VIG+GRAIN[n%6]; f=Image.fromarray(a.clip(0,255).astype(np.uint8))
    i=max(j for j in range(len(S)) if B[j]<=t+1e-6)
    if isinstance(pos,tuple): pv=pos[1]+(pos[2]-pos[1])*min(1,p*1.6)
    else: pv=pos
    if i==0:
        block(f,'HIS RIVAL DIED CARRYING HIS LETTER',1160,104,GOLD,maxw=800)
        if t>S[0][0]+2.3: block(f,'Amundsen · Scott · South Pole',1350,40,CREAM,sh=False,weight='SemiBold',alpha=min(1,(t-S[0][0]-2.3)*3))
    else:
        tracker(f,pv)
        if i in LABELS: datelabel(f,LABELS[i],(t-B[i])/1.5,y=330)
        c,cs=capspan(i,t)
        col=GOLD if i>=9 else CREAM
        block(f,c,1190,66 if i<9 else 80,col,alpha=min(1,0.35+(t-cs)*6))
        if i==2 and x2a<=t<x2b:
            block(f,'“…forward this letter to King Haakon VII.”',1335,38,ICE,maxw=780,weight='Italic')
            block(f,'Amundsen\'s note to Scott',1385,28,(190,196,204),sh=False,weight='Regular')
    if cr: credit(f,cr,y=1465)
    return f
x2a,x2b=cut(2,.52,1.0)

if __name__=='__main__':
    mode=sys.argv[1]
    json.dump({'S':S,'B':B,'TOTAL':TOTAL,'shots':[s[0] for s in SHOTS]},open('timing.json','w'))
    if mode=='sheet':
        ts=[0]+[ (SHOTS[k][0]+(SHOTS[k+1][0] if k+1<len(SHOTS) else TOTAL))/2 for k in range(len(SHOTS))]
        cols=7; tw,th=360,640
        sheet=Image.new('RGB',(tw*cols,th*((len(ts)+cols-1)//cols)),'white')
        for j,t in enumerate(ts): sheet.paste(frame(int(t*FPS)).resize((tw,th)),((j%cols)*tw,(j//cols)*th))
        sheet.save('sheet.jpg',quality=85); print(TOTAL,len(SHOTS),max(np.diff([s[0] for s in SHOTS]+[TOTAL])))
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        pr=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for n in range(a,min(b,round(TOTAL*FPS))): pr.stdin.write(frame(n).tobytes())
        pr.stdin.close(); pr.wait()
