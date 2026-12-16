import numpy as np, soundfile as sf, json
from kokoro_onnx import Kokoro
k=Kokoro("/home/claude/tts/kokoro-v1.0.onnx","/home/claude/tts/voices-v1.0.bin")
BEATS=[
 "On sixteenth December, seventeen seventy-three, Boston rebels destroyed three hundred and forty-two chests of tea. Then somebody replaced a padlock.",
 "Hundreds of men boarded three ships in Boston Harbor.",
 "They emptied ninety thousand pounds of East India Company tea into the sea.",
 "They left the rest of the cargo untouched. But one captain's padlock was broken, and an observer wrote: another was procured, and sent to him.",
 "And nobody even called it the Boston Tea Party until eighteen twenty-five.",
 "Vandalism, or a very careful protest? Tell me below. Next: the Wright brothers' glider.",
]
PAUSE=[1.0,0.8,1.0,1.2,1.2,0]
sr=24000; out=[]; starts=[]; durs=[]; t=0
for b,p in zip(BEATS,PAUSE):
    s,sr=k.create(b,voice="bm_george",speed=0.97,lang="en-us")
    idx=np.where(np.abs(s)>0.01)[0]
    s=s[max(0,idx[0]-int(.03*sr)):idx[-1]+int(.08*sr)]
    starts.append(t); durs.append(len(s)/sr); out+= [s,np.zeros(int(p*sr),dtype=np.float32)]; t+=len(s)/sr+p
v=np.concatenate(out).astype(np.float32); sf.write("work/voice.wav",v,sr)
json.dump({"sr":sr,"starts":starts,"durs":durs,"total":len(v)/sr},open("work/meta.json","w"))
print([round(x,2) for x in starts],[round(x,2) for x in durs],len(v)/sr)
