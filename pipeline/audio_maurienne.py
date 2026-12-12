import json, numpy as np, soundfile as sf
T=json.load(open('timing.json')); S=T['S'];B=T['B'];TOT=T['TOTAL'];SH=T['shots']
SR=48000; N=int(TOT*SR); rng=np.random.default_rng(12)
def tt(d): return np.arange(int(d*SR))/SR
def lp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=1/(1+(f/fc)**4); return np.fft.irfft(X,len(x))
def bp(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=(f/lo)**4/(1+(f/lo)**4)/(1+(f/hi)**4); return np.fft.irfft(X,len(x))
def nrm(x,a=1.0): return x/(np.max(np.abs(x))+1e-9)*a
def add(mix,x,at,g=1.0):
    i=int(at*SR)
    if i>=len(mix) or i<0: return
    x=x[:len(mix)-i]; mix[i:i+len(x)]+=x*g
fx=np.zeros(N)
def fade(x,a=.3,b=.3):
    n1,n2=int(a*SR),int(b*SR); x=x.copy(); x[:n1]*=np.linspace(0,1,n1); x[-n2:]*=np.linspace(1,0,n2); return x
# mountain wind + low drone
w=nrm(lp(rng.normal(0,1,N),420)); w*=0.6+0.4*np.sin(2*np.pi*0.11*tt(TOT)[:N]+1)
fx+=fade(w,0.02,1.0)*0.09
t=tt(TOT)[:N]; dr=np.sin(2*np.pi*55*t)+0.6*np.sin(2*np.pi*82.4*t)+0.35*np.sin(2*np.pi*65.4*t*1.002)
fx+=fade(dr*(0.7+0.3*np.sin(2*np.pi*0.07*t)),0.5,1.5)*0.028
def bell(f=196,d=3.5):
    t=tt(d); x=sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for m,a,k in ((1,1,1.1),(2.0,.6,1.6),(2.4,.45,2.2),(3.0,.3,2.8),(4.2,.2,4)))
    return nrm(x)
def boom(d=1.8):
    t=tt(d); x=np.sin(2*np.pi*(70*t-18*t*t))*np.exp(-t*2.6)+nrm(lp(rng.normal(0,1,len(t)),900))*np.exp(-t*5)*0.9
    return nrm(x)
def clack():
    t=tt(.09); x=bp(rng.normal(0,1,len(t)),300,2600)*np.exp(-t*60); x=nrm(x)+0.6*np.sin(2*np.pi*110*t)*np.exp(-t*40); return nrm(x)
def chuff():
    t=tt(.22); x=bp(rng.normal(0,1,len(t)),250,1800)*np.minimum(t*60,1)*np.exp(-t*16); return nrm(x)
def whistle(d=1.6):
    t=tt(d); v=1+0.006*np.sin(2*np.pi*5*t)
    x=sum(np.sin(2*np.pi*f*np.cumsum(v)/SR) for f in (466,587,698))+0.5*nrm(bp(rng.normal(0,1,len(t)),900,3000))
    return fade(nrm(x),.08,.6)
def screech(d):
    t=tt(d); base=2350+260*np.sin(2*np.pi*1.7*t)+90*np.sin(2*np.pi*11*t)
    ph=2*np.pi*np.cumsum(base)/SR
    x=np.sin(ph)+0.5*np.sin(1.51*ph)+nrm(bp(rng.normal(0,1,len(t)),2000,5200))*0.8
    return fade(nrm(x),.5,.3)
def tick():
    t=tt(.05); return nrm(bp(rng.normal(0,1,len(t)),1500,6000)*np.exp(-t*120))
def thud():
    t=tt(.5); return nrm(np.sin(2*np.pi*90*t)*np.exp(-t*14)+nrm(lp(rng.normal(0,1,len(t)),1500))*np.exp(-t*30))
def fire(d):
    n=int(d*SR); x=nrm(lp(rng.normal(0,1,n),700))*0.35
    for _ in range(int(d*28)):
        i=rng.integers(0,n-800); x[i:i+600]+=tick()[:600]*rng.uniform(.2,.9)
    return fade(nrm(x),.2,.6)
# cues
add(fx,bell(174),0.0,0.30); add(fx,boom(),0.0,0.22)
add(fx,whistle(),B[1]+0.1,0.085)
def run(a,b,r0,r1,g0,g1):
    t=a
    while t<b:
        k=(t-a)/(b-a); r=r0+(r1-r0)*k; g=g0+(g1-g0)*k
        add(fx,chuff(),t,g); add(fx,clack(),t+0.5/r,g*0.8); add(fx,clack(),t+0.5/r+0.09,g*0.6); t+=1/r
run(B[1]+1.5,B[3],1.4,1.6,0.05,0.07)          # steady journey
add(fx,whistle(1.3),B[3]+0.05,0.07)
run(B[3]+1.0,B[5],1.5,2.0,0.05,0.08)           # setting off
run(B[5],SH[14][0],2.2,8.5,0.10,0.24)           # runaway
add(fx,screech(SH[14][0]-B[5]-0.6),B[5]+0.6,0.075)
crash=SH[14][0]                                  # fire shot = derailment
add(fx,boom(2.4),crash,0.55)
for k in range(14): add(fx,clack(),crash+rng.uniform(0,.9),rng.uniform(.08,.22))
add(fx,fire(B[7]-crash+0.4),crash+0.2,0.13)
add(fx,bell(147),B[7],0.22); add(fx,bell(147),B[7]+(B[8]-B[7])*0.55,0.18)
for i in range(21): add(fx,tick(),B[8]+i*(B[9]-B[8])/1.6/21,0.16)
add(fx,thud(),B[9]+(B[9+1]-B[9])*0.5*0.46,0.38)
add(fx,bell(196),B[10],0.22)
for k in range(int(TOT-B[10])): add(fx,tick(),B[10]+0.5+k,0.07)
add(fx,whistle(1.0),B[11]-0.2,0.035)
# short whoosh on cuts
for a,b in SH[1:]:
    t_=tt(.35); wh=nrm(bp(rng.normal(0,1,len(t_)),300,1800))*np.sin(np.pi*t_/.35)**2
    add(fx,wh,a-0.17,0.028)
# reverb
ir_t=tt(1.4); ir=rng.normal(0,1,len(ir_t))*np.exp(-ir_t*4.2); ir=lp(ir,3500); ir/=np.sqrt(np.sum(ir**2))
L=N+len(ir); wet=np.fft.irfft(np.fft.rfft(fx,L)*np.fft.rfft(ir,L),L)[:N]
fx=fx+0.22*wet
# voice
vo=np.zeros(N)
for i,(a,b) in enumerate(S):
    x,sr=sf.read(f'vo/{i:02d}.wav')
    n=int(len(x)*SR/sr); x=np.interp(np.arange(n)/SR,np.arange(len(x))/sr,x)
    add(vo,nrm(x,0.75),a)
# ducking
env=np.convolve(np.abs(vo),np.ones(4800)/4800,'same'); env=np.clip(env/0.05,0,1)
env=np.convolve(env,np.ones(9600)/9600,'same')
mix=vo+fx*(1-0.45*env)
mix/=max(1,np.max(np.abs(mix))/0.97)
mix[-int(.3*SR):]*=np.linspace(1,0,int(.3*SR))
sf.write('mix.wav',mix,SR)
