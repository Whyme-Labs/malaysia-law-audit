# Scored film reproduction

The original UI capture states and production scripts are unchanged from the supplied visual production archive. Follow the original production README to build the 90-second visual master. This is an edited motion film built from actual browser-rendered interaction states, not one uninterrupted live-screen capture.

From the extracted sound/ directory, run:

    python score.py
    ffmpeg -y -i scope-score-original.wav -af 'loudnorm=I=-16:TP=-1.8:LRA=7' -ar 48000 scope-score-master.wav
    ffmpeg -y -i ../Malaysia-Law-Audit-Traceable-Reasoning.mp4 -i scope-score-master.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -movflags +faststart -t 90 Malaysia-Law-Audit-Traceable-Reasoning-Scored.mp4

Dependencies: Python, NumPy, SciPy, FFmpeg. Font and browser capture details are in the production README. Exact encoded output may differ by tool version. Score is original instrumental electronic music with cues tied to proof, mutation, and release-gate reveals; no voiceover, external music, or samples.
