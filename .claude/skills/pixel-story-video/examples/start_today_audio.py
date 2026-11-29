import numpy as np, wave
sr=44100; DUR=110.03; A=np.zeros(int(sr*DUR)); rng=np.random.default_rng(2)
def tone(t0,f0,f1,dur,vol=.1,w="sq",dec=6):
    n=int(sr*dur); tt=np.arange(n)/sr; f=np.linspace(f0,f1,n); ph=2*np.pi*np.cumsum(f)/sr
    x={"sq":np.sign(np.sin(ph))*.6,"sin":np.sin(ph),"tri":2*np.abs(2*(ph/(2*np.pi)%1)-1)-1}[w]
    s=int(t0*sr); e=min(len(A),s+n)
    if e>s: A[s:e]+=(x*vol*np.exp(-tt*dec))[:e-s]
def loop(a,b,bpm,mel,bass,vm=.016,vb=.035,w="tri"):
    st=60/bpm/2; t=a; k=0
    while t<b-.1:
        m=mel[k%len(mel)]
        if m: tone(t,m,m,st*.9,vm,w,6)
        if k%2==0: bb=bass[(k//8)%len(bass)]; tone(t,bb,bb,st*1.8,vb,"tri",2.5)
        t+=st; k+=1
loop(0,21.8,80,[523,0,659,0,784,659,523,0],[131,110,87,98],w="sq")             # hopeful night
loop(21.8,50.4,72,[392,0,349,0,330,0,294,0],[98,87,82,73])                     # flat morning
loop(50.4,92.6,66,[330,0,311,0,294,0,0,0],[82,78,73,69],vm=.012)               # heavy carrying
loop(92.6,110.03,84,[523,587,659,0,784,659,587,0],[131,147,165,131],vm=.018,w="sq")  # release + hope
for t in [3.0,5.47,7.7,9.28,11.32,16.29,17.73,20.3,23.3,24.6,26.13,31.5,34.8,37,41.43,43.51,56.11,58.12,59.63,70.81,76.48,78.45,79.92,96.14,102.76,104.97,107.4]:
    tone(t,880,1320,.1,.04)
for t in np.arange(21.9,23.3,.12): tone(t,1800,1800,.06,.03)   # alarm ring
for t in np.arange(24.5,26.5,.25): tone(t,1200,1500,.05,.025)  # message pings
for t in np.arange(46,50.4,1/6): tone(t,160,120,.05,.03,"sq",20)  # stamps
fade=np.ones_like(A); fade[-sr*2:]=np.linspace(1,0,sr*2); A=np.clip(A*fade,-1,1)
with wave.open("music.wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((A*30000).astype(np.int16).tobytes())
