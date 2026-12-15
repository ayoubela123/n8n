import numpy as np, soundfile as sf, json
from kokoro_onnx import Kokoro
k=Kokoro("/home/claude/tts/kokoro-v1.0.onnx","/home/claude/tts/voices-v1.0.bin")
BEATS=[
 "The first airplane flight lasted just twelve seconds.",
 "December seventeenth, nineteen oh three. Kitty Hawk, ten thirty-five in the morning.",
 "Orville Wright lifted off, eight feet above the sand, and flew one hundred and twenty feet.",
 "Three more flights followed. Wilbur's was the longest: eight hundred and fifty-two feet, in fifty-nine seconds.",
 "That afternoon, they walked four miles to send a telegram to their father.",
 "It began: Success. Four flights Thursday morning.",
 "But the telegram gave the longest flight as fifty-seven seconds. Not fifty-nine.",
 "So which do you trust, the telegram or the museum? Tell me below. Next: the glider behind those twelve seconds.",
]
PAUSE=[0.8,0.9,0.9,1.1,0.8,0.8,1.2,0]
sr=24000; wavs=[]; durs=[]; starts=[]; t=0
out=[]
for b,p in zip(BEATS,PAUSE):
    s,sr=k.create(b,voice="bm_george",speed=0.97,lang="en-us")
    idx=np.where(np.abs(s)>0.01)[0]
    s=s[max(0,idx[0]-int(.03*sr)):idx[-1]+int(.08*sr)]
    starts.append(t); durs.append(len(s)/sr)
    out.append(s); out.append(np.zeros(int(p*sr),dtype=np.float32)); t+=len(s)/sr+p
v=np.concatenate(out).astype(np.float32)
sf.write("work/voice.wav",v,sr)
json.dump({"sr":sr,"starts":starts,"durs":durs,"total":len(v)/sr},open("work/meta.json","w"))
print([round(x,2) for x in starts],[round(x,2) for x in durs],len(v)/sr)
