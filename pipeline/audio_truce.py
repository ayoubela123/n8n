import numpy as np, soundfile as sf, json
from scipy.signal import butter, lfilter, fftconvolve
SR=48000; rng=np.random.default_rng(7)
marks=json.load(open('/home/claude/vid/work/marks.json'))
vo,vsr=sf.read('/home/claude/vid/work/vo.wav'); 
import scipy.signal as ss
vo=ss.resample_poly(vo,SR,vsr).astype(np.float32)
L=round((marks[-1][1]+1.5)*30)/30; N=int(L*SR)
def pad(x,n): y=np.zeros(n,np.float32); m=min(n,len(x)); y[:m]=x[:m]; return y
vo=pad(vo,N)
def lp(x,f,o=2): b,a=butter(o,f/(SR/2),'low'); return lfilter(b,a,x)
def hp(x,f,o=2): b,a=butter(o,f/(SR/2),'high'); return lfilter(b,a,x)
def bp(x,f1,f2,o=2): b,a=butter(o,[f1/(SR/2),f2/(SR/2)],'band'); return lfilter(b,a,x)
t=np.arange(N)/SR
# wind
w=bp(rng.normal(0,1,N),150,900); mod=0.6+0.4*np.sin(2*np.pi*0.11*t+1)+0.2*np.sin(2*np.pi*0.27*t)
wind=(w*mod).astype(np.float32); wind/=np.abs(wind).max(); wind*=0.20
# drone D2 + A2 + soft D3
def tone(f,a): return a*np.sin(2*np.pi*f*t+0.3*np.sin(2*np.pi*0.2*t))
drone=(tone(73.4,0.5)+tone(110,0.3)+tone(146.8,0.18)+tone(220.5,0.07))*(0.75+0.25*np.sin(2*np.pi*0.07*t))
drone=lp(drone,600).astype(np.float32)*0.30
# bell
def bell(f,dur=6.0,a=1.0):
    n=int(dur*SR); tt=np.arange(n)/SR; y=np.zeros(n)
    for r,g,d in [(0.56,0.6,3.0),(0.92,0.5,2.6),(1.0,1.0,3.4),(1.19,0.7,2.2),(1.7,0.45,1.8),(2.0,0.5,1.5),(2.74,0.3,1.0),(3.0,0.2,0.8)]:
        y+=g*np.sin(2*np.pi*f*r*tt)*np.exp(-tt/ (d*0.9))
    y*=np.minimum(1,tt/0.004); return (a*y/np.abs(y).max()).astype(np.float32)
def place(sig,at,gain=1.0):
    out=np.zeros(N,np.float32); i=int(at*SR); m=min(len(sig),N-i)
    if m>0: out[i:i+m]=sig[:m]*gain
    return out
# reverb IR
irn=int(2.2*SR); ir=rng.normal(0,1,irn)*np.exp(-np.arange(irn)/SR/0.55); ir=lp(ir,4500).astype(np.float32); ir/=np.sqrt((ir**2).sum())
def reverb(x,wet=0.4): return ((1-wet)*x+wet*fftconvolve(x,ir)[:len(x)]).astype(np.float32)
bells=place(bell(392,6),0.15,0.5)+place(bell(392*0.75,6),5.2,0.55)+place(bell(392*0.75,6),T0:=40.9,0.6)
bells=reverb(bells,0.5)
# boots on frozen ground (crunch)
def crunch(dur=0.14):
    n=int(dur*SR); y=bp(rng.normal(0,1,n),500,3500)*np.exp(-np.arange(n)/SR/0.035); return y.astype(np.float32)
boots=np.zeros(N,np.float32)
for tt_ in np.arange(5.6,10.9,0.55): boots+=place(crunch(),tt_+rng.uniform(-0.04,0.04),rng.uniform(0.25,0.4))
for tt_ in np.arange(14.5,16.5,0.5): boots+=place(crunch(),tt_,0.2)
boots=reverb(boots,0.25)
# kick thumps (ball) during kick-about and 3-2
def thump(): n=int(0.25*SR); tt=np.arange(n)/SR; return (np.sin(2*np.pi*(95-40*tt/0.25)*tt)*np.exp(-tt/0.06)).astype(np.float32)
kicks=np.zeros(N,np.float32)
for tt_ in [36.6,37.5,38.3,39.0]: kicks+=place(thump(),tt_,0.35)
for tt_ in [32.4,33.1,33.8]: kicks+=place(thump(),tt_,0.25)
kicks=reverb(kicks,0.3)
# clock ticks / quill-like tick under newspaper beat
def tick(): n=int(0.04*SR); return (bp(rng.normal(0,1,n),1800,5000)*np.exp(-np.arange(n)/SR/0.008)).astype(np.float32)
ticks=np.zeros(N,np.float32)
for tt_ in np.arange(29.6,32.2,0.5): ticks+=place(tick(),tt_,0.35)
# paper rustle at cards
def rustle(): n=int(0.35*SR); return (hp(rng.normal(0,1,n),2500)*np.hanning(n)*0.15).astype(np.float32)
rus=sum(place(rustle(),a,1.0) for a in [11.0,16.7,19.0,23.9,29.4,36.3,38.8]) 
# subtle whoosh at cuts is skipped; mix with ducking
env=np.abs(vo); b,a=butter(2,6/(SR/2),'low'); env=lfilter(b,a,env); env/=env.max(); duck=1-0.55*np.clip(env*2.2,0,1)
vo_r=reverb(vo,0.08)
bed=(wind+drone)*duck+(bells*0.9+boots+kicks+ticks+rus)*(0.45+0.55*duck)
fade=np.minimum(1,t/0.3)*np.minimum(1,(L-t)/0.8)
mix=(vo_r*1.0+bed*0.55)*fade
mix/=max(1,np.abs(mix).max()/0.95)
sf.write('/home/claude/vid/work/mix.wav',mix.astype(np.float32),SR)
print('ok',L)
