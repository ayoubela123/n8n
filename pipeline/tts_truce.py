import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro('/home/claude/tts/kokoro-v1.0.onnx','/home/claude/tts/voices-v1.0.bin')
S = [
 ("The most famous football match in history may never have been played.", 1.1),
 ("Christmas, nineteen fourteen. British and German soldiers stopped shooting.", 0.8),
 ("They swapped cigarettes, buttons and hats.", 0.8),
 ("Then the legend grew. A full match, in no man's land.", 0.8),
 ("But in letters home, most games are rumours about somewhere else.", 0.8),
 ("One captain wrote that the Germans wanted a match. It never happened.", 0.9),
 ("Yet The Times, New Year's Day, nineteen fifteen, reported a game. The British lost three two.", 0.9),
 ("So some men kicked a ball about. A few hundred, at most.", 1.0),
 ("A match, or a kick-about? Which part do you believe?", 1.5),
]
sr=24000; out=[]; marks=[]; t=0.0
for txt,pause in S:
    a,_ = k.create(txt, voice='bm_george', speed=0.97, lang='en-gb')
    a=a.astype(np.float32)
    marks.append((t, t+len(a)/sr, txt)); out.append(a)
    p=np.zeros(int(pause*sr),dtype=np.float32); out.append(p); t+=len(a)/sr+pause
y=np.concatenate(out)
sf.write('/home/claude/vid/work/vo.wav', y, sr)
json.dump(marks, open('/home/claude/vid/work/marks.json','w'))
for m in marks: print(round(m[0],2), round(m[1],2), m[2][:50])
print('total', t)
