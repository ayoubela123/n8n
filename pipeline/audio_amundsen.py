import json, numpy as np, soundfile as sf
T=json.load(open('timing.json')); S=T['S'];B=T['B'];TOT=T['TOTAL'];SH=T['shots']
SR=48000; N=int(TOT*SR); rng=np.random.default_rng(1912)
def tt(d): return np.arange(int(d*SR))/SR
def filt(x,lo=None,hi=None):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR)
    if lo: X*=(f/lo)**4/(1+(f/lo)**4)
    if hi: X*=1/(1+(f/hi)**4)
    return np.fft.irfft(X,len(x))
def nrm(x): return x/(np.max(np.abs(x))+1e-9)
def fade(x,a=.3,b=.3):
    n1,n2=int(a*SR),int(b*SR); x=x.copy(); x[:n1]*=np.linspace(0,1,n1); x[-n2:]*=np.linspace(1,0,n2); return x
fx=np.zeros(N)
def add(x,at,g):
    i=int(at*SR)
    if 0<=i<N: x=x[:N-i]; fx[i:i+len(x)]+=x*g
t=tt(TOT)[:N]
# polar wind: two gusting bands, stronger on the death march
gust=0.55+0.3*np.sin(2*np.pi*0.13*t)+0.15*np.sin(2*np.pi*0.41*t+1.3)
storm=np.interp(t,[0,B[5],B[6],B[6]+1,B[8],B[8]+0.6,TOT],[1,0.7,1,1.9,1.8,0.7,0.9])
w=nrm(filt(rng.normal(0,1,N),90,520)); wh=nrm(filt(rng.normal(0,1,N),650,1100))
fx+=fade(w*gust*storm,0.02,1.0)*0.10+fade(wh*gust**3*storm,0.5,1.0)*0.022
dr=np.sin(2*np.pi*49*t)+0.55*np.sin(2*np.pi*73.4*t)+0.4*np.sin(2*np.pi*58.3*t*1.002)
fx+=fade(dr*(0.7+0.3*np.sin(2*np.pi*0.08*t)),0.4,1.5)*0.03
def bell(f,d=3.8):
    t=tt(d); return nrm(sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for m,a,k in ((1,1,1.0),(2.0,.55,1.5),(2.4,.4,2.1),(3.0,.25,2.7),(4.2,.15,3.8))))
def boom(d=2.0):
    t=tt(d); return nrm(np.sin(2*np.pi*(62*t-13*t*t))*np.exp(-t*2.4)+nrm(filt(rng.normal(0,1,len(t)),None,500))*np.exp(-t*6)*0.6)
def crunch():
    t=tt(.19); x=filt(rng.normal(0,1,len(t)),700,4200)*np.minimum(t*70,1)*np.exp(-t*19)
    x*=0.5+0.5*(rng.random(len(t)//240+1).repeat(240)[:len(t)]); return nrm(x)
def hiss(d):
    n=int(d*SR); return fade(nrm(filt(rng.normal(0,1,n),2200,6000)),.4,.4)
def scratch(d):
    n=int(d*SR); t=tt(d); am=np.clip(np.sin(2*np.pi*6.3*t)+0.4*np.sin(2*np.pi*2.1*t),0,1)
    return fade(nrm(filt(rng.normal(0,1,n),2500,7000))*am,.05,.1)
def paper():
    t=tt(.5); x=filt(rng.normal(0,1,len(t)),1200,6500)*np.sin(np.pi*t/.5)**2
    x*=rng.random(len(t)//600+1).repeat(600)[:len(t)]; return nrm(x)
def thud():
    t=tt(.5); return nrm(np.sin(2*np.pi*85*t)*np.exp(-t*13)+nrm(filt(rng.normal(0,1,len(t)),None,1600))*np.exp(-t*34))
def press():
    t=tt(.14); return nrm(np.sin(2*np.pi*130*t)*np.exp(-t*30)+nrm(filt(rng.normal(0,1,len(t)),400,3000))*np.exp(-t*45))
def tick():
    t=tt(.05); return nrm(filt(rng.normal(0,1,len(t)),1500,6000)*np.exp(-t*120))
def steps(a,b,rate,g):
    x=a; k=0
    while x<b: add(crunch(),x,g*(1.0 if k%2==0 else 0.72)*rng.uniform(.8,1.1)); x+=1/rate*rng.uniform(.94,1.06); k+=1
add(boom(),0.0,0.33); add(bell(146.8),0.0,0.16)
steps(B[1]+.2,B[2]+2.6,1.9,0.07); add(hiss(B[2]+2.5-B[1]),B[1],0.018)
add(bell(196),B[1]+2.0,0.09)                      # arrival
add(paper(),B[2]+(B[3]-B[2])*.52,0.10); add(scratch(1.9),B[2]+(B[3]-B[2])*.54,0.07)
steps(B[3]+.1,B[3]+3.0,1.5,0.085)                 # Scott's approach
add(boom(1.6),B[4]-0.35,0.20)                     # he has lost
add(paper(),B[4]+(B[5]-B[4])*.55,0.12)
for k in range(9): add(press(),B[5]+.05+k*0.14,0.09-0.005*k)
add(thud(),B[5]+(B[6]-B[5])*.45,0.16)
steps(B[6]+.1,B[6]+2.6,1.0,0.085)                  # slowing march
add(bell(98,4.5),B[6]+(B[7]-B[6])*.68,0.26)        # last camp
add(paper(),B[7]+(B[8]-B[7])*.5,0.11)
stamp=B[8]+(B[9]-B[8])*.65*0.36
add(thud(),stamp,0.42); add(bell(196),stamp+.05,0.13)
x=B[9]
while x<B[10]-0.1: add(tick(),x,0.12); x+=0.6
for h in (B[9]+.3,B[9]+1.5,B[9]+2.7): add(thud(),h,0.10); add(thud(),h+.25,0.07)
add(bell(261.6),B[10]+.1,0.07); add(boom(),TOT-2.0,0.14)
for a in SH[1:]:
    t_=tt(.34); wsh=nrm(filt(rng.normal(0,1,len(t_)),300,1700))*np.sin(np.pi*t_/.34)**2
    add(wsh,a-0.16,0.03)
ir_t=tt(1.6); ir=filt(rng.normal(0,1,len(ir_t))*np.exp(-ir_t*3.8),None,3200); ir/=np.sqrt(np.sum(ir**2))
L=N+len(ir); wet=np.fft.irfft(np.fft.rfft(fx,L)*np.fft.rfft(ir,L),L)[:N]
fx=fx+0.2*wet
vo=np.zeros(N)
for i,(a,b) in enumerate(S):
    x,sr=sf.read(f'vo/{i:02d}.wav'); n=int(len(x)*SR/sr); x=np.interp(np.arange(n)/SR,np.arange(len(x))/sr,x)
    x=nrm(x)*0.75; j=int(a*SR); x=x[:N-j]; vo[j:j+len(x)]+=x
env=np.convolve(np.abs(vo),np.ones(4800)/4800,'same'); env=np.clip(env/0.05,0,1)
env=np.convolve(env,np.ones(9600)/9600,'same')
mix=vo+fx*(1-0.45*env); mix/=max(1,np.max(np.abs(mix))/0.97); mix[-int(.3*SR):]*=np.linspace(1,0,int(.3*SR))
sf.write('mix.wav',mix,SR)
