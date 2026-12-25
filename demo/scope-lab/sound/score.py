"""Original instrumental score and timed sound cues for the Scope Lab film."""
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
from math import pi
SR=48000; D=90; N=SR*D; rng=np.random.default_rng(63025)
m=np.zeros((N,2),np.float32); fx=np.zeros_like(m); beat=.625
def time(d):return np.arange(round(SR*d))/SR
def hz(note):return 440*2**((note-69)/12)
def put(buf,s,t,g=1,p=0):
 i=round(t*SR);l=min(len(s),N-i)
 if i<0 or l<=0:return
 buf[i:i+l,0]+=g*s[:l]*np.sqrt((1-p)/2)
 buf[i:i+l,1]+=g*s[:l]*np.sqrt((1+p)/2)
def env(t,a,r):return np.minimum(t/a,1)*np.clip((t[-1]-t)/r,0,1)
def mallet(note,d=.70):
 t=time(d);q=2*pi*hz(note)*t
 a=(1-np.exp(-t/.006))*np.exp(-t/.22)*np.clip((d-t)/.04,0,1)
 return a*(.71*np.sin(q+.14*np.exp(-t/.10)*np.sin(2.004*q))+.18*np.exp(-t/.30)*np.sin(2.003*q)+.08*np.exp(-t/.07)*np.sin(4.03*q))
def swellpad(note,d):
 t=time(d);q=2*pi*hz(note)*t
 return env(t,.62,.86)*(.43*np.sin(q)+.20*np.sin(q*1.002+.6)+.20*np.sin(q*.998+1.5)+.07*np.sin(2*q+.22*np.sin(2*pi*.27*t)))*(.94+.06*np.sin(2*pi*.11*t))
def bass(note,d):
 t=time(d);q=2*pi*hz(note)*t
 return env(t,.022,.12)*(.84*np.sin(q)+.11*np.sin(2*q)+.03*np.sin(3*q))
def kick():
 t=time(.31);q=2*pi*(44*t+44*.029*(1-np.exp(-t/.029)))
 return np.sin(q)*np.exp(-t/.076)*(1-np.exp(-t/.003))
def band(d,lo,hi):
 t=time(d);s=sosfilt(butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),rng.normal(0,1,len(t)))
 return t,s/(max(abs(s))+1e-9)
def tick():
 t,s=band(.11,4800,12000)
 return s*np.exp(-t/.024)*np.minimum(t/.003,1)
def snap():
 t,s=band(.19,900,4700)
 return s*np.exp(-t/.055)*np.minimum(t/.005,1)+.12*np.sin(2*pi*162*t)*np.exp(-t/.06)*np.minimum(t/.005,1)
# Original harmonic sequence: B minor with D major and G major colours, final suspended B.
Bm=(35,[54,57,59,62]); G=(43,[55,59,62,66]); Dm=(38,[57,61,62,66]); A=(33,[57,59,61,64]); Em=(40,[55,59,62,64]); Fsh=(42,[54,57,61,64]); C=(36,[55,59,60,64])
chords=[Bm,G,Dm,A,Bm,G,Dm,A,Bm,Em,G,A,Bm,G,Em,Fsh,Bm,G,Dm,A,Bm,Em,G,Fsh,Bm,G,Dm,A,Em,G,Bm,Fsh,Dm,G,Bm,(35,[54,59,62,66])]
for b,(root,notes) in enumerate(chords):
 at=b*2.5; lv=np.interp(at,[0,4,15,26,34,45,51,56,66,72,77,84,89],[.44,.64,.74,.87,.96,.80,.63,.91,.83,1,.51,.72,.34])
 for j,n in enumerate(notes):put(m,swellpad(n,2.9),at,.026*lv,[-.66,.36,-.30,.63][j])
 if b<2:put(m,bass(root,2.2),at,.07*lv)
 elif b not in (20,31,32,35):
  for o in ([0,2.4] if b<10 or b>=30 else [0,1.5,2.75]):put(m,bass(root,beat*.85),at+o*beat,.10*lv)
 # Four- and five-step patterns with intentionally varied note order across bars.
 fig=[notes[1]+12,notes[3]+12,notes[0]+12,notes[2]+12,notes[1]+12]
 offs=[0.5,1.5,2.25,3.25] if b<10 or b>=30 else [0,.75,1.5,2.5,3.25]
 for j,o in enumerate(offs):
  n=fig[(j+2*b)%5]
  put(m,mallet(n),at+o*beat,.065*lv*(1 if j==0 else .72),-.45 if j%2==0 else .44)
  put(m,mallet(n,.50),at+o*beat+.18,.011*lv,.56 if j%2==0 else -.56)
 if 3<=b<30 or 33<=b<35:
  for o in ([0,2] if b<10 or b>=25 else [0,1.75,2.5]):put(m,kick(),at+o*beat,.15*lv)
  for o in [1,3]:put(m,snap(),at+o*beat,.027*lv,.14)
  for j in range(8):
   if j%2 or b>=11:put(m,tick(),at+j*beat/2,.020*lv*(.60 if j%2==0 else 1),(-.38 if j%2==0 else .36))
 if b in (5,11,14,23,28,33,35):
  for j,n in enumerate(notes):put(m,mallet(n+24,1.0),at+.09*j,.018*lv,[-.42,.33,-.18,.47][j])
# Diffuse short tails, not recorded samples.
for dt,g in [(0.063,.064),(.151,.052),(.243,.035),(.331,.025)]:
 k=round(dt*SR);m[k:]+=g*m[:-k,::-1]
def sweep(t0,d=.42,g=.06):
 t,s=band(d,330,4800);put(fx,s*np.sin(pi*t/d)**1.7,t0,g)
def lowhit(t0,g=.09):
 t=time(.58);s=np.sin(2*pi*(45*t+14*.064*(1-np.exp(-t/.064))))*np.exp(-t/.15)*np.minimum(t/.006,1)
 put(fx,s,t0,g)
def ping(t0,good=True,g=.046):
 t=time(.29);f=1030 if good else 510
 a=(1-np.exp(-t/.003))*np.exp(-t/.063)
 put(fx,a*(np.sin(2*pi*f*t)+.15*np.sin(2*pi*f*1.5*t)),t0,g)
cue_times=[5,9.2,14.6,20.4,24,27.6,35.4,42.6,47.1,51.4,56.2,58.2,65.1,71.7,77.4,83.7]
for a in cue_times:sweep(a-.19,.44,.080 if a in (27.6,56.2,77.4,83.7) else .042)
for a,g in [(0.25,.11),(5,.085),(14.6,.1),(27.6,.13),(35.4,.10),(56.2,.13),(71.7,.10),(77.4,.12),(83.7,.14)]:lowhit(a,g)
for a in [9.2,14.6,20.4,24,27.6,56.2,58.2,71.7,84.2]:ping(a,g=.05)
for a in [35.4,42.6,47.1,51.4,65.1,77.4]:ping(a,False,.055)
t=np.arange(N)/SR
gain=np.interp(t,[0,.5,1.5,25,27.6,35.4,46,51,56.2,65.1,71.7,76.8,77.4,82,83.7,86.7,89.99],[0,.65,1,1,1,.93,.86,.72,.95,.91,1,.91,.57,.65,.92,.72,0])
mix=np.tanh((m*gain[:,None]+fx)*1.12);mix*=.78/max(np.abs(mix).max(),.000001)
write('scope-score-original.wav',SR,np.int16(np.clip(mix,-1,1)*32767))
print("Generated",len(mix)/SR,"s; peaks",float(np.max(np.abs(mix))),"RMS",float(np.sqrt(np.mean(mix*mix))))
