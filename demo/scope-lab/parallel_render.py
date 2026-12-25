"""Repeatable parallel output of the very same deterministic editorial renderer.
Only one frame range per worker, each encoded separately, no source mutation."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import os, subprocess, sys, json
import render_film as F
ROOT=Path(__file__).resolve().parent
FPS=F.FPS
TOTAL=F.DURATION*FPS
def interval(a,b):
    out=ROOT/f'part-{a:04d}-{b:04d}.mp4'
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','1','-movflags','+faststart',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for n in range(a,b):
            ff.stdin.write(F.frame(n/FPS).tobytes())
            if (n-a)%150==0:print(f'{a:04d}-{b:04d}: {n-a}/{b-a}',flush=True)
        ff.stdin.close()
        if ff.wait():raise RuntimeError('ffmpeg failed for '+str(out))
    return str(out)
if __name__=='__main__':
    workers=int(os.environ.get('WORKERS','6'));ranges=[(n,min(n+450,TOTAL)) for n in range(0,TOTAL,450)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        active={ex.submit(interval,a,b):(a,b) for a,b in ranges}
        outputs={}
        for q in as_completed(active):
            r=active[q];outputs[r]=q.result();print('finished',r,flush=True)
    pieces=[outputs[r] for r in ranges]
    manifest=ROOT/'concat.txt';manifest.write_text(''.join("file '"+Path(p).name+"'\n" for p in pieces))
    output=ROOT/'Malaysia-Law-Audit-Traceable-Reasoning.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(manifest),'-c','copy','-movflags','+faststart',str(output)],check=True)
    print(output,flush=True)
