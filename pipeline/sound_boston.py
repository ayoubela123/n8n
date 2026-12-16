import numpy as np, soundfile as sf, json
m=json.load(open("work/meta.json")); sr=m["sr"]; S=m["starts"]; T=46.0; n=int(T*sr)
B=S+[T]
v,_=sf.read("work/voice.wav"); v=np.pad(v,(0,max(0,n-len(v))))[:n].astype(np.float64)
rng=np.random.default_rng(11); t=np.arange(n)/sr
def lp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); X[f>fc]=0; return np.fft.irfft(X,len(x))
def hp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); X[f<fc]=0; return np.fft.irfft(X,len(x))
def sm(x,w): return np.convolve(x,np.ones(w)/w,'same')
def env(a,b,t0,t1): return np.clip(np.minimum((t-a)/max(t0,1e-3),(b-t)/max(t1,1e-3)),0,1)
drone=(np.sin(2*np.pi*49*t)+.6*np.sin(2*np.pi*73.4*t+1)+.3*np.sin(2*np.pi*98*t))*(0.7+0.3*np.sin(2*np.pi*t/8))*0.05
w=lp(rng.standard_normal(n),500); w/=np.abs(w).max(); wind=w*(0.5+0.5*np.sin(2*np.pi*t/7))*0.10
sb=lp(rng.standard_normal(n),1100); sb/=np.abs(sb).max()
sea=sb*(0.5+0.5*np.sin(2*np.pi*t/5.5))**2*0.17*env(B[1]-1,B[3]+3,1.5,2)
# crowd murmur (band noise, modulated) beats 1-2
cr=hp(lp(rng.standard_normal(n),1800),300); cr/=np.abs(cr).max(); crowd=cr*(0.6+0.4*np.sin(2*np.pi*t*3.1))*0.07*env(B[1]-0.5,B[3],1,1.5)
def hit(tt,f=140,amp=0.5,dec=0.07,noise=0.6):
    i=int(tt*sr); L=int(0.4*sr); out=np.zeros(n)
    if i+L<n:
        x=np.arange(L)/sr; sig=(np.sin(2*np.pi*f*x*np.exp(-x*8))+noise*lp(rng.standard_normal(L),2500))*np.exp(-x/dec)*amp; out[i:i+L]=sig
    return out
thud=np.zeros(n)
for tt in np.arange(B[1]+0.6,B[3]-0.4,0.55)+rng.uniform(-.1,.1,len(np.arange(B[1]+0.6,B[3]-0.4,0.55))): thud+=hit(tt,rng.uniform(90,170),0.35)
splash=np.zeros(n)
for tt in np.arange(B[2]+0.4,B[3]-0.3,0.45):
    i=int(tt*sr); L=int(0.5*sr)
    if i+L<n: x=np.arange(L)/sr; splash[i:i+L]+=hp(lp(rng.standard_normal(L),3500),500)*np.exp(-x/0.15)*0.22
# padlock click + break (beat 3, second shot)
pt=B[3]+(B[4]-B[3])/3
click=hit(pt,900,0.5,0.02,1.0)+hit(pt+0.12,500,0.4,0.03,0.8)
# quill scratch during quote card
qt0=B[3]+2*(B[4]-B[3])/3; q=hp(lp(rng.standard_normal(n),5000),1800)*env(qt0,qt0+1.8,0.1,0.2)*(0.5+0.5*np.sin(2*np.pi*t*7))**2*0.06
# bell on beat 0 start and clock ticks beat 4 timeline
def bell(tt,f=392,amp=0.2):
    i=int(tt*sr); L=int(3*sr); out=np.zeros(n)
    if i+L<n:
        x=np.arange(L)/sr; sig=sum(a*np.sin(2*np.pi*f*r*x) for a,r in ((1,1),(.5,2.76),(.3,5.4)))*np.exp(-x/0.9)*amp; out[i:i+L]=sig
    return out
bells=bell(0.2)+bell(B[5]-0.1,330,0.14)
ticks=np.zeros(n)
for tt in np.arange(B[4]+(B[5]-B[4])/2,B[5]-0.2,0.5):
    i=int(tt*sr); L=int(.03*sr)
    if i+L<n: ticks[i:i+L]+=np.sin(2*np.pi*1700*np.arange(L)/sr)*np.exp(-np.arange(L)/(.006*sr))*0.15
ve=sm(np.abs(v),int(0.15*sr)); ve/=ve.max()+1e-9; duck=1-0.55*np.clip(ve*3,0,1)
bed=(drone+wind+sea+crowd+thud+splash+click+q+bells+ticks)*duck
L=int(0.9*sr); ir=rng.standard_normal(L)*np.exp(-np.arange(L)/(0.25*sr)); ir[0]=0; ir/=np.abs(ir).sum()
rv=np.convolve(v,ir*8,mode='full')[:n]
mix=(v*0.9+rv*0.16)*0.9+bed
mix/=max(1,np.abs(mix).max()/0.9); mix*=np.clip(t/0.15,0,1)*np.clip((T-t)/0.8,0,1)
sf.write("work/mix.wav",mix.astype(np.float32),sr); print("ok",np.abs(mix).max())
