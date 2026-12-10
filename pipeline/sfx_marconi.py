import numpy as np, soundfile as sf, json
m=json.load(open('work/meta.json')); v,sr=sf.read('work/voice.wav'); T=m['total']+0.35; N=int(T*sr); t=np.arange(N)/sr
rng=np.random.default_rng(3)
def lp(x,a): 
    y=np.zeros_like(x); acc=0.
    for i in range(0,len(x)): acc+=a*(x[i]-acc); y[i]=acc
    return y
sfx=np.zeros(N)
# drone score: low fifths with slow swell
dr=0.05*np.sin(2*np.pi*55*t)+0.035*np.sin(2*np.pi*82.4*t+0.5)+0.02*np.sin(2*np.pi*110*t)*(0.5+0.5*np.sin(2*np.pi*0.07*t))
dr*=np.minimum(1,t/1.5)*np.minimum(1,(T-t)/0.8)
sfx+=dr
# static crackle bed (radio)
noise=rng.normal(0,1,N); hiss=np.convolve(noise,np.ones(6)/6,'same')*0.012
cr=np.zeros(N); idx=rng.integers(0,N,int(T*25)); cr[idx]=rng.normal(0,0.25,len(idx)); cr=np.convolve(cr,np.exp(-np.arange(200)/30),'same')
bed=hiss+cr*0.5
env=np.full(N,0.5); 
def seg(a,b,g): env[int(a*sr):int(b*sr)]=g
seg(16.0,17.8,1.6); seg(0,2.6,0.8)
sfx+=bed*env
def add(x,at,g=1.0):
    i=int(at*sr); x=x[:max(0,N-i)]; sfx[i:i+len(x)]+=g*x
def beep(d=0.09,f=820):
    n=int(d*sr); tt=np.arange(n)/sr; e=np.minimum(1,np.minimum(tt/0.005,(d-tt)/0.005)); return 0.22*np.sin(2*np.pi*f*tt)*e
def thump():
    n=int(0.45*sr); tt=np.arange(n)/sr; return 0.6*np.sin(2*np.pi*(60+80*np.exp(-tt*20))*tt)*np.exp(-tt*9)+0.15*rng.normal(0,1,n)*np.exp(-tt*40)
def whoosh(d=0.45):
    n=int(d*sr); tt=np.arange(n)/sr; x=rng.normal(0,1,n); x=np.convolve(x,np.ones(12)/12,'same'); return 0.25*x*np.sin(np.pi*tt/d)**2
for s in [0.0]: [add(beep(),0.05+k*0.22) for k in range(3)]
add(thump(),0.0,0.9)
cuts=[2.6,5.54,8.36,10.6,11.96,13.7,16.01,17.8,20.04,22.3,24.69,27.3,29.04,31.4]
for c in cuts: add(whoosh(),c-0.2,0.8)
add(thump(),5.54+0.35,0.9); add(thump(),24.69+1.4,0.9)
for td in [14.25,14.7,15.15]: add(beep(),td,0.9)
for k in range(3): add(beep(0.07,700),16.5+k*0.35,0.35)   # faint, buried in static
for k in range(3): add(beep(),31.5+k*0.22)
add(thump(),31.5,0.8)
# tape printer ticks
for k in range(14): add(beep(0.012,2400)*1.5,20.1+k*0.15,0.5)
# ducking
ve=np.convolve(np.abs(v),np.ones(2400)/2400,'same'); ve=np.pad(ve,(0,max(0,N-len(ve))))[:N]; duck=1-0.55*np.clip(ve*12,0,1)
vv=np.pad(v,(0,max(0,N-len(v))))[:N]
mix=vv+sfx*duck
mix=mix/np.max(np.abs(mix))*0.9
sf.write('work/mix.wav',mix,sr)
print('ok',T)
