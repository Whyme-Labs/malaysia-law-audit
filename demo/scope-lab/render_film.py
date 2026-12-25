"""Render a continuous motion-graphic edit of verified browser UI states.
Actual click capture and source geometry are in states/ and clip-* receipts.
The 30fps camera, cursor and typography motion are editorial reconstruction.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json, math, subprocess, hashlib, bisect, sys
import numpy as np

ROOT=Path(__file__).resolve().parent
W,H,FPS=1920,1080,30
C={'ink':'#102923','forest':'#18382c','line':'#436750','cream':'#f1f5ed','lime':'#dafa79','muted':'#9fc7b3','amber':'#ffd18a','paper':'#f3f3ec','deep':'#112b24'}
FONT=Path('/usr/share/fonts/truetype/artifacts')
font_paths={'head':FONT/'space-grotesk/SpaceGrotesk_700Bold.ttf','normal':FONT/'inter/Inter_400Regular.ttf','bold':FONT/'inter/Inter_700Bold.ttf','mono':FONT/'dm-mono/DMMono_400Regular.ttf'}
if not font_paths['head'].is_file(): font_paths['head']=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
for k in ('normal','bold','mono'):
    if not font_paths[k].is_file():font_paths[k]=Path('/usr/share/fonts/truetype/dejavu/'+('DejaVuSans-Bold.ttf' if k=='bold' else 'DejaVuSansMono.ttf' if k=='mono' else 'DejaVuSans.ttf'))
fonts={}
def fnt(sz,kind='normal'):
    k=(round(sz),kind)
    if k not in fonts:fonts[k]=ImageFont.truetype(str(font_paths[kind]),k[0])
    return fonts[k]
def rgb(h):return tuple(bytes.fromhex(h[1:]))
def mix(a,b,p):return tuple(round(x+(y-x)*p) for x,y in zip(a,b))
def lerp(a,b,p):return a+(b-a)*p
def ease(t):t=max(0,min(1,t));return t*t*(3-2*t)
def spring(t):t=max(0,min(1,t));return 1-(1-t)**3*math.cos(5.7*t)
def tint(c,p,bg):return mix(rgb(bg),rgb(c),max(0,min(1,p)))
def tup(a,b,p):return tuple(lerp(x,y,p) for x,y in zip(a,b))
def text(d,pos,s,size,col,kind='normal'):d.text(pos,s,font=fnt(size,kind),fill=col,anchor='lt')
def wrap(d,pos,s,maxw,size,col,kind='normal',leading=1.28):
    x,y=pos;font=fnt(size,kind);line=''
    for w in s.split():
        n=(line+' '+w).strip()
        if font.getlength(n)>maxw and line:
            text(d,(x,y),line,size,col,kind);y+=size*leading;line=w
        else:line=n
    if line:text(d,(x,y),line,size,col,kind);y+=size*leading
    return y
STATES={}
for p in sorted((ROOT/'states').glob('*.json')):
    q=json.loads(p.read_text()); png=p.with_suffix('.png');raw=png.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=q['byte_receipt']['sha256']:raise ValueError(p)
    im=Image.open(png).convert('RGB')
    if im.size!=(q['width'],q['height']):raise ValueError(p)
    STATES[p.stem]=(im,q)
assert len(STATES)==13

# start, state, source-region, requested scale, title words before/accent/after,
# metric, label, short callouts, kind/colour
SCENES=[
 (0,'hero','#heroRows',1.40,'THREE','MATCHES.','','3','identical phrase occurrences',['The old phrase appears in subsections (1), (2) and (3).','Text matching does not establish amendment scope.'],'matrix','green'),
 (5,'hero','#heroRows .target',1.70,'','ONE','RECORDED TARGET.','1','subsection to edit',['The recorded target is Act 53 s110C(1).','Subsections (2) and (3) are outside the recorded edit.'],'matrix','green'),
 (9.2,'insert','#sourceDetail',1.45,'TRACE THE','SOURCE.','','s16','Act 764 insertion',['Physical pages 13–14 record four subsection counts.','Manual page observations; PDF bytes not authenticated.'],'source','green'),
 (14.6,'edit','#sourceDetail',1.48,'EXACT','EDIT','ADDRESS.','s21','Act 785 substitution',['Recorded target: s110C(1), page 24.','Old phrase “an operator” → “a takaful operator” only within that target.'],'source','green'),
 (20.4,'obs2023','#sourceDetail',1.40,'','TWO','DATED OBSERVATIONS.','2023','first observed text',['Physical page 350.','The old phrase remains in (2) and (3).'],'source','green'),
 (24.0,'obs2026','#sourceDetail',1.40,'','TWO','DATED OBSERVATIONS.','2026','second observed text',['Physical pages 374–375.','The same four-row count vector matches the first observed text.'],'source','green'),
 (27.6,'scoped','.lab-main',1.48,'REPLAY THE','SCOPE.','','4/4','rows match',['Only subsection (1) changes in this model.','Both retained page observations agree with the scoped projection.'],'matrix','green'),
 (35.4,'global','#compareRows',1.66,'TRY TO','BREAK','IT.','2/4','global replacement matches',['A global replacement changes all three occurrences.','Two sibling rows disagree: a real counterexample in the finite model.'],'matrix','amber'),
 (42.6,'wrong','#compareRows',1.66,'','WRONG','SCOPE.','2/4','wrong subsection matches',['Editing subsection (2) leaves the recorded target unchanged.','Two rows disagree even though the phrase replacement is valid.'],'matrix','amber'),
 (47.1,'omit','#compareRows',1.66,'','OMISSION','IS VISIBLE.','3/4','no-edit matches',['If the edit is omitted, one row still disagrees with both observations.'],'matrix','amber'),
 (51.4,'repeat','#resultBox',1.54,'EDIT','TWICE?','','0','old anchors after first edit',['A second attempt finds no exact old phrase in the target.','The model refuses it, preserving the existing state.'],'matrix','amber'),
 (56.2,'global','#resultBox',1.43,'PROVE THE','PROPERTY.','','Lean','actual pinned theorem',['The global mutant is routed into the actual proof drawer.','Historical CI, not a fresh browser kernel run.'],'proof','green'),
 (58.2,'proof','.code-wrap',1.93,'PROVE THE','PROPERTY.','','Lean','actual pinned theorem',['The exact theorem checks the global-mutant vector is unequal.','Historical CI passed on this pinned head. The browser is not executing Lean.'],'proof','green'),
 (65.1,'anchor','.token-panel',1.22,'ONE','ANCHOR.','OR NONE.','REFUSE','ambiguous input',['Two exact matches cannot be silently changed.','The token guard preserves both target and sibling.'],'proof','amber'),
 (71.7,'anchor','.check-panel',1.65,'','REPRODUCIBLE','EVIDENCE.','19,532','bounded synthetic checks',['Fresh Python replay: zero oracle disagreements.','The exact formal source and replay receipts remain inspectable.'],'proof','green'),
 (77.4,'hold','.timeline',1.20,'PROOF IS','NOT','PERMISSION.','HOLD','legal authority unresolved',['Assessment year 2015 and a deemed calendar date use different axes.','No current-law determination or independent legal signoff.'],'hold','amber'),
 (83.7,'hold','.final',1.21,'','TRACEABLE','REASONING.','WITHHELD','review status',['Source lineage. Finite model. Visible counterexamples.','The moat: expose what can be proved and what still needs review.'],'hold','amber')
]
START=[v[0] for v in SCENES]
DURATION=90
def stage_for(k):return {'matrix':(56,213,1392,792),'source':(56,213,1360,792),'proof':(56,213,1430,792),'hold':(56,213,1355,792)}[k]
def rec(name,key):
    r=STATES[name][1]['rects'][key];return tuple(r[z] for z in ('x','y','w','h'))
def click_for(i):
    s=SCENES[i];name=s[1]
    if i==0 or name==SCENES[i-1][1]:return None
    # This deliberate return to the globally-failed model was an actual preceding click
    # in the recorded proof drawer interaction.
    info=STATES[name][1]['click']
    if name=='global' and SCENES[i-1][1]=='repeat':
        info=STATES['proof'][1]['click']['preceding']
    if name=='anchor': info=STATES['anchor'][1]['click']
    return tuple(info['point']) if info else None
def pose_for(i,drift=0):
    _,name,key,z,*rest=SCENES[i]
    rect=rec(name,key);st=stage_for(SCENES[i][-2]);rx,ry,rw,rh=rect
    maxz=min((st[2]-68)/rw,(st[3]-68)/rh)
    z=min(z,maxz);z*=1+drift*.013
    return (rx+rw/2,ry+rh/2,z,*st)
def prev_cursor(i):
    for j in reversed(range(i)):
        p=click_for(j)
        if p is not None:return p
    return (1090,335)
def view(name,pose):
    cx,cy,s,*stage=pose;sx,sy,sw,sh=stage;sw,sh=round(sw),round(sh)
    im=STATES[name][0];iw,ih=im.size
    # Image origin is clamped so the view cannot pan off rendered source.
    tw,th=iw*s,ih*s;x=(sw-tw)/2 if tw<sw else min(0,max(sw-tw,sw/2-cx*s));y=(sh-th)/2 if th<sh else min(0,max(sh-th,sh/2-cy*s))
    img=im.transform((sw,sh),Image.Transform.AFFINE,(1/s,0,-x/s,0,1/s,-y/s),resample=Image.Resampling.BILINEAR,fillcolor=rgb(C['paper']))
    return img,x,y
def frame(t):
    i=max(0,bisect.bisect_right(START,t)-1);s=SCENES[i];st,name,key,z,ta,tb,tc,metric,label,copy,kind,tone=s
    elapsed=t-st;dur=(START[i+1] if i+1<len(START) else DURATION)-st
    accent=C['amber' if tone=='amber' else 'lime'];prev=SCENES[i-1][1] if i else name
    current=pose_for(i,ease(elapsed/dur))
    old=pose_for(i-1,1) if i else (720,490,.90,*stage_for(kind))
    click=click_for(i);cprev=prev_cursor(i);switch=0.65 if click else 0.0
    if click and elapsed<switch:
        # Move and pan together: cursor leads the camera to the actual previous-view control point.
        q=ease(elapsed/switch)
        mid=(click[0],click[1],.94,*stage_for(kind))
        pose=tup(old,mid,q);cursor=tup(cprev,click,q)
    elif click:
        mid=(click[0],click[1],.94,*stage_for(kind))
        pose=tup(mid,current,ease((elapsed-switch)/1.0))
        cursor=click
    else:
        pose=tup(old,current,ease(elapsed/1.15))
        cursor=cprev
    sx,sy,sw,sh=map(round,pose[3:]);px0=sx+sw+25;pw=1864-px0
    im=background.copy();d=ImageDraw.Draw(im)
    # Header, exact research revision, single continuous frame.
    d.rounded_rectangle((56,22,86,52),radius=7,fill=C['forest'])
    text(d,(62,25),'§',25,C['lime'],'bold');text(d,(98,26),'MALAYSIA LAW AUDIT',21,C['cream'],'bold');text(d,(350,30),'FORMAL EVIDENCE LAB / CASE 036',16,C['muted'],'mono')
    text(d,(1588,29),'PINNED MAIN e3801a5c',15,C['muted'],'mono')
    d.line((56,70,1864,70),fill=C['line'],width=1)
    # independently animated words and large metric, no slideshow title card.
    words=[(w,col) for group,col in ((ta,C['cream']),(tb,accent),(tc,C['cream'])) for w in group.split() if w]
    size=95
    while sum(fnt(size,'head').getlength(w) for w,c in words)+len(words)*size*.20>1780:size-=1
    x=56
    # for the one contiguous two-part chapter, keep title steady during case change
    same_title=i and SCENES[i-1][4:7]==s[4:7]
    for n,(word,col) in enumerate(words):
        p=1 if same_title else min(1,max(0,(elapsed-.075*n)/.60));yy=99+int(34*(1-spring(p)))
        text(d,(x,yy),word,size,tint(col,min(1,p*3),C['ink']),'head');x+=fnt(size,'head').getlength(word)+size*.20
    # Native UI screenshot layer, continuously transformed and cross-dissolved
    # at the verified action only. No redraw of evidence text.
    state=prev if click and elapsed<switch else name
    native,ox,oy=view(state,pose)
    if click and switch<=elapsed<switch+.23:
        a,_,_=view(prev,pose);native=Image.blend(a,native,ease((elapsed-switch)/.23))
    mask=Image.new('L',(sw,sh),0);ImageDraw.Draw(mask).rounded_rectangle((0,0,sw-1,sh-1),radius=17,fill=255)
    im.paste(native,(sx,sy),mask)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((sx,sy,sx+sw,sy+sh),radius=17,outline='#729b79',width=2)
    if not click or elapsed>switch+.85:
        rx,ry,rw,rh=rec(name,key);a,b,c,dd=(sx+ox+rx*pose[2],sy+oy+ry*pose[2],sx+ox+(rx+rw)*pose[2],sy+oy+(ry+rh)*pose[2])
        # Target outline clipped to the stage, over the recorded native element.
        g=5+math.sin(t*2.5)
        if a>sx+7 and b>sy+7 and c<sx+sw-7 and dd<sy+sh-7:
            d.rounded_rectangle((a-g,b-g,c+g,dd+g),radius=10,outline=accent if tone=='amber' else '#68a346',width=4)
    # Pointer goes to measured actual DOM position; pulse indicates verified click.
    cx=sx+ox+cursor[0]*pose[2];cy=sy+oy+cursor[1]*pose[2]
    if sx+10<cx<sx+sw-32 and sy+10<cy<sy+sh-35:
        if click and switch<=elapsed<switch+.7:
            q=(elapsed-switch)/.7;r=12+28*q;d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=tint('#7bc957',1-q,C['paper']),width=5)
        points=[(cx,cy),(cx,cy+29),(cx+8,cy+22),(cx+15,cy+35),(cx+22,cy+31),(cx+15,cy+18),(cx+27,cy+16)]
        d.polygon(points,fill='#ffffff',outline='#16392a',width=2)
    # Side note continuously follows stage as it grows or shrinks.
    d.rounded_rectangle((px0,sy,1864,sy+sh),radius=17,fill=C['forest'],outline=C['line'],width=2)
    pp=ease((elapsed-max(0,switch-.05))/.60)
    oy2=round(20*(1-pp))
    text(d,(px0+23,sy+26),'CHAPTER '+str(min(i+1,17)).zfill(2),16,C['muted'],'mono')
    msize=85 if len(metric)<5 else 66 if len(metric)<8 else 47
    while fnt(msize,'head').getlength(metric)>pw-48:msize-=1
    mt=metric
    # For integer 19,532, reveal actual count as a final number rather than invented partial data.
    text(d,(px0+22,sy+70+oy2),mt,msize,tint(accent,pp,C['forest']),'head')
    y=wrap(d,(px0+23,sy+175+oy2),label,pw-46,26,tint(C['cream'],pp,C['forest']),'bold',1.13)+15
    d.line((px0+23,y,1864-23,y),fill=C['line'],width=2);y+=24
    for j,item in enumerate(copy):
        p=ease((elapsed-switch-.30-.20*j)/.55)
        off=round(15*(1-p))
        d.rounded_rectangle((px0+23,y+off+2,px0+29,y+off+24),radius=3,fill=tint(accent if j==0 else '#71a484',p,C['forest']))
        y=wrap(d,(px0+42,y+off),item,pw-65,23,tint(C['cream'],p,C['forest']),'normal',1.32)+20
    # Small evidence boundary stays readable in every frame.
    text(d,(px0+23,sy+sh-56),'RECORDED UI / EDITED MOTION',13,C['muted'],'mono')
    text(d,(px0+23,sy+sh-34),'MODEL ≠ LEGAL AUTHORITY',13,C['muted'],'mono')
    d.line((56,1031,1864,1031),fill=C['line'],width=3)
    d.line((56,1031,56+round(1808*min(1,t/DURATION)),1031),fill=C['lime'],width=3)
    text(d,(56,1045),'PRIVATE RESEARCH  •  NOT A CURRENT-LAW DETERMINATION',15,C['muted'],'mono')
    text(d,(1487,1045),'SOURCE → MODEL → PROOF → REVIEW',15,C['muted'],'mono')
    return im

# one immutable soft gradient background, no external assets
x=np.linspace(0,1,W,dtype=np.float32)[None,:,None];y=np.linspace(0,1,H,dtype=np.float32)[:,None,None];a=(.55*x+.45*y)
lo=np.array(rgb('#0d251e'),dtype=np.float32);hi=np.array(rgb('#1a382c'),dtype=np.float32)
background=Image.fromarray(np.uint8(lo+(hi-lo)*a),'RGB')
if __name__=='__main__':
    if '--sample' in sys.argv:
        for i,s in enumerate(SCENES):
            n=(START[i+1] if i+1<len(START) else DURATION)
            t=min(s[0]+2.5,n-.3);frame(t).resize((960,540)).save(ROOT/f'qa-{i+1:02d}.jpg',quality=90)
        print('Prepared 17 representative frames')
    else:
        out=ROOT/'Malaysia-Law-Audit-Traceable-Reasoning.mp4'
        command=['ffmpeg','-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','4','-movflags','+faststart',str(out)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as ff:
            for n in range(DURATION*FPS):
                im=frame(n/FPS);ff.stdin.write(im.tobytes())
                if n%300==0:print(f'{n}/{DURATION*FPS}',flush=True)
            ff.stdin.close()
            if ff.wait():raise RuntimeError('ffmpeg failed')
        print(out)
