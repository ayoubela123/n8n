import numpy as np, soundfile as sf, json
m=json.load(open("work/meta.json")); sr=m["sr"]; S=m["starts"]
v,_=sf.read("work/voice.wav"); T=50.2; n=int(T*sr)
v=np.pad(v,(0,max(0,n-len(v))))[:n].astype(np.float64)
rng=np.random.default_rng(7)
t=np.arange(n)/sr
def lp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); X[f>fc]=0; return np.fft.irfft(X,len(x))
def hp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); X[f<fc]=0; return np.fft.irfft(X,len(x))
def sm(x,w): k=np.ones(w)/w; return np.convolve(x,k,'same')
def env(a,b,t0,t1): 
    return np.clip(np.minimum((t-a)/max(t0,1e-3),(b-t)/max(t1,1e-3)),0,1)
# drone
drone=(np.sin(2*np.pi*55*t)+.6*np.sin(2*np.pi*82.4*t+1)+.3*np.sin(2*np.pi*110*t))*(0.7+0.3*np.sin(2*np.pi*t/9))
drone*=0.05
# wind
w=lp(rng.standard_normal(n),600); w/= np.abs(w).max(); wind=w*(0.5+0.5*np.sin(2*np.pi*t/7+1))*0.13
# sea swell
sb=lp(rng.standard_normal(n),900); sb/=np.abs(sb).max(); sea=sb*(0.5+0.5*np.sin(2*np.pi*t/6.5))**2*0.12*env(S[1]-1,S[3],1.5,2)
# engine putter
eng=np.zeros(n); e0,e1=S[2]-0.8,S[4]
rate=18
ph=np.cumsum(np.where((t>e0)&(t<e1),rate*(1+0.15*np.sin(2*np.pi*t*1.3)),0))/sr
pulse=((ph%1.0)<0.18).astype(float)
nz=lp(rng.standard_normal(n),420)
eng=sm(pulse,40)*nz*30*env(e0,e1,0.6,2.5)*0.06
eng+=np.sin(2*np.pi*95*t)*0.012*env(e0,e1,0.6,2.5)
# clock ticks in beat 1 and beat 7
def tick(tt,f=1800,amp=0.2):
    i=int(tt*sr); L=int(0.03*sr)
    if i+L<n: eng_t=np.sin(2*np.pi*f*np.arange(L)/sr)*np.exp(-np.arange(L)/(0.006*sr))*amp; return i,eng_t
ticks=np.zeros(n)
for tt in list(np.arange(0.2,S[1]-0.3,1.0))+list(np.arange(S[6]+0.2,S[7]-0.3,1.0)):
    r=tick(tt)
    if r: ticks[r[0]:r[0]+len(r[1])]+=r[1]
# telegraph clicks beat 6
tg=np.zeros(n); pat=[0,.12,.3,.42,.6,.72,.78,1.0,1.12,1.3,1.42,1.62,1.9,2.0,2.2,2.5,2.62,2.9,3.1]
for p in pat:
    tt=S[5]-0.1+p
    for (dt,f) in ((0,1500),(0.05,900)):
        r=tick(tt+dt,f,0.16)
        if r: tg[r[0]:r[0]+len(r[1])]+=r[1]
# ducking
ve=sm(np.abs(v),int(0.15*sr)); ve=ve/ (ve.max()+1e-9); duck=1-0.55*np.clip(ve*3,0,1)
bed=(drone+wind+sea+eng+ticks*0.5+tg)*duck
# reverb voice
L=int(0.9*sr); ir=rng.standard_normal(L)*np.exp(-np.arange(L)/(0.25*sr)); ir[0]=0; ir/=np.abs(ir).sum()
rv=np.convolve(v,ir*8,mode='full')[:n]
voice=v*0.9+rv*0.16
mix=voice*0.9+bed
mix/=max(1,np.abs(mix).max()/0.9)
# fade in/out
mix*=np.clip(t/0.15,0,1)*np.clip((T-t)/0.8,0,1)
sf.write("work/mix.wav",mix.astype(np.float32),sr)
print("ok",np.abs(mix).max())
