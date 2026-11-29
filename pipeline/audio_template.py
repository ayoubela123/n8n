import numpy as np, soundfile as sf, json, sys
from kokoro_onnx import Kokoro
k=Kokoro("/home/claude/tts/kokoro-v1.0.onnx","/home/claude/tts/voices-v1.0.bin")
BEATS=[
 "In nineteen forty-three, Britain floated a dead man onto a Spanish beach, to fool Hitler. And it worked.",
 "The Allies planned to invade Sicily. But everyone knew Sicily was the obvious target.",
 "So two British officers found a body. A homeless man who died after eating rat poison.",
 "They gave him a new life. A name, a rank, a fiancée's photo, love letters, a ring receipt. And letters saying the real targets were Greece and Sardinia.",
 "On April thirtieth, a submarine slid him into the sea off Spain.",
 "Spain was neutral, but full of German agents. They secretly opened the letters, and photographed everything.",
 "The Germans believed it. Reinforcements went to Greece and Sardinia, and Rommel was sent to Greece.",
 "In July, about one hundred and sixty thousand Allied troops landed in Sicily.",
 "Nobody knows exactly how much it mattered. But Sicily fell faster, with fewer losses than predicted.",
 "The man was only officially named in nineteen ninety-six, as Glindoor Michael. Follow for history they never taught you.",
]
voice="bm_george"; speed=1.15
durs=[];wavs=[]
for b in BEATS:
    s,sr=k.create(b,voice=voice,speed=speed,lang="en-us")
    a=np.abs(s); idx=np.where(a>0.01)[0]
    s=s[max(0,idx[0]-int(.03*sr)):idx[-1]+int(.08*sr)]
    wavs.append(s); durs.append(len(s)/sr)
print([round(d,2) for d in durs],"sum",round(sum(durs),2))
np.save("work/wavs.npy",np.array(wavs,dtype=object),allow_pickle=True)
json.dump({"sr":sr,"durs":durs},open("work/meta.json","w"))
