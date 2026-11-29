# Untaught History: daily short pipeline

Owner: Ayoub. Goal: one sourced vertical history short per day (global topics, not only Canada), posted to YouTube, TikTok and Facebook through Metricool (blogId 8129469, timezone America/Toronto).

## Setup in a fresh session
1. `pip install --break-system-packages kokoro-onnx soundfile pillow numpy`
2. Model files (GitHub release model-files-v1.0 of thewh1teagle/kokoro-onnx): `kokoro-v1.0.onnx` and `voices-v1.0.bin` into /home/claude/tts/.
3. Copy pipeline/build_template.py -> vid/build.py, audio_template.py -> vid/audio.py, geo.json -> vid/. `mkdir vid/work`.

## Per-topic routine
1. Pick the next topic from topics.md (not already in done.md). Global topics welcome. Research with 2+ reliable sources, write a short brief, flag conflicts, and claim only what sources support.
2. Script: 10 beats, about 125-150 spoken words, ~55-65 s. Spell risky names phonetically in the SPOKEN text only (e.g. Glindoor for Glyndwr). Captions use real spelling.
3. Edit audio.py BEATS and build.py (CAPS, scenes, SRC lines, KF camera, geo points) for the topic. Do not just swap text: vary the scenes so every video is different (this keeps the channel eligible for monetisation later).
4. `python3 audio.py` (voice bm_george, speed 1.15), `python3 build.py sheet`, LOOK at work/sheet.png, fix, then `python3 build.py audio`, `python3 build.py render 4`, concat chunks, mux with `-af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 160k`.
5. Put the MP4 in the media branch of this repo (public, so Metricool can fetch the raw URL), push, confirm the raw URL returns HTTP 200.
6. Schedule with Metricool createScheduledPost: providers youtube + tiktok + facebook, AI-content labels ON (youtubeData.isAiGeneratedContent, tiktokData.isAigc), YouTube type short, public. No #shorts. Description lists sources and says voice and visuals are AI-generated.
7. Append the topic to done.md and push.

## Rules
- Never invent facts, quotes or countdowns. Never draw a likeness of a real person. No photos unless public domain and saved by Ayoub.
- Metricool free plan: 20 posts per month. Check how many are already scheduled before adding more.
