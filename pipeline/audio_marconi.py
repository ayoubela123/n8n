import numpy as np, soundfile as sf, json
from kokoro_onnx import Kokoro
k=Kokoro("/home/claude/tts/kokoro-v1.0.onnx","/home/claude/tts/voices-v1.0.bin")
BEATS=[
 "The first radio message across the Atlantic was three clicks. Only two men ever heard them.",
 "Newfoundland. December twelfth, nineteen-oh-one.",
 "Marconi flies a kite, trailing five hundred feet of wire.",
 "In Cornwall, a station taps one letter. S. Dot, dot, dot.",
 "Through an earpiece, he says he hears it. Can you hear anything, Mister Kemp?",
 "Nothing recorded it. Too weak for tape. The only witness? His own assistant.",
 "A radio researcher in Canada later concluded it was impossible.",
 "Marconi proved it two months later. But those first three clicks? Only two men ever heard them.",
]
durs=[];wavs=[]
for b in BEATS:
    s,sr=k.create(b,voice="bm_george",speed=1.2,lang="en-us")
    a=np.abs(s); idx=np.where(a>0.01)[0]
    s=s[max(0,idx[0]-int(.03*sr)):idx[-1]+int(.08*sr)]
    wavs.append(s); durs.append(len(s)/sr)
print([round(d,2) for d in durs],"sum",round(sum(durs),2))
gap=0.15; out=[]; starts=[]; t=0
for w in wavs:
    starts.append(t); out.append(w); out.append(np.zeros(int(gap*sr))); t+=len(w)/sr+gap
v=np.concatenate(out); sf.write("work/voice.wav",v,sr)
json.dump({"sr":sr,"durs":durs,"starts":starts,"total":t},open("work/meta.json","w"))
print("total",round(t,2))
