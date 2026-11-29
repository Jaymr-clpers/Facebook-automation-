import numpy as np, wave, json
sr=44100; DUR=193.3; A=np.zeros(int(sr*DUR)); rng=np.random.default_rng(1)
def tone(t0,f0,f1,dur,vol=.1,w="sq",dec=6):
    n=int(sr*dur); tt=np.arange(n)/sr; f=np.linspace(f0,f1,n); ph=2*np.pi*np.cumsum(f)/sr
    x={"sq":np.sign(np.sin(ph))*.6,"sin":np.sin(ph),"tri":2*np.abs(2*(ph/(2*np.pi)%1)-1)-1}[w]
    s=int(t0*sr); e=min(len(A),s+n)
    if e>s: A[s:e]+=(x*vol*np.exp(-tt*dec))[:e-s]
def noise(t0,dur,vol,dec=8):
    n=int(sr*dur); s=int(t0*sr); e=min(len(A),s+n)
    if e>s: A[s:e]+=(rng.standard_normal(n)*vol*np.exp(-np.arange(n)/sr*dec))[:e-s]
def loop(a,b,bpm,mel,bass,vm=.02,vb=.04,w="sq",drum=0):
    st=60/bpm/2; t=a; k=0
    while t<b-.1:
        m=mel[k%len(mel)]
        if m: tone(t,m,m,st*.9,vm,w,8)
        if k%2==0: bb=bass[(k//8)%len(bass)]; tone(t,bb,bb,st*1.8,vb,"tri",3)
        if drum and k%4==0: noise(t,.07,drum,40)
        t+=st; k+=1
D=[293,349,392,440,523,587]  # D minor pentatonic-ish (silk road feel)
loop(0,23.7,92,[440,0,523,440,392,0,349,392],[73,73,65,58],vm=.018,drum=.04)          # caravan
loop(23.7,52.5,100,[293,0,311,0,293,262,0,247],[73,69,65,62],vm=.018,drum=.05)          # tension: spies, killing, insult
loop(52.5,67.4,84,[587,523,440,0,523,440,392,0],[73,87,98,73],vm=.016)                  # empire
for t in np.arange(67.4,70.4,1.0): tone(t,55,50,.9,.1,"sin",2)                           # who is this man
loop(70.4,93.3,76,[392,0,440,0,523,440,392,0],[98,87,82,98],vm=.014,w="tri")            # birth/source: calm steppe
loop(93.3,115.3,88,[294,0,349,330,294,0,262,0],[73,65,58,55],vm=.016,drum=.03)          # hardship
loop(115.3,139.2,112,[440,523,587,523,440,587,659,0],[110,98,87,98],vm=.02,drum=.05)    # rise
loop(139.2,193.3,124,[587,659,698,659,587,523,440,523],[73,73,87,65],vm=.02,drum=.06)   # army
for t in np.arange(178,193,.24): noise(t,.03,.03,60)                                     # hoofbeats
W=json.load(open('wordtimes.json'))
pops=[2.5,4.7,8.5,14.21,14.86,15.71,20.6,23.9,27.97,29.9,32.1,35.5,38,42.87,45.19,47.69,49.7,50.9,52.6,56.38,58.2,58.92,61.5,65.4,67.6,71,73.6,75.5,81.5,89.9,91.3,93.5,95.78,98.5,101.69,102.3,104.4,106.5,107.42,110.57,113.95,117.6,119.4,123,124.44,125.7,128.61,131.4,135,138,139.3,144.5,148.5,151.6,152.4,153.7,155,157.36,159.5,162,165.4,166.6,170.2,176.6,178.1,180.55,183.5,188,190.59]
for t in pops: tone(t,880,1320,.1,.04)
tone(32.1,80,40,1.0,.12,"sin",3); tone(45.19,80,40,1.0,.12,"sin",3); tone(124.44,90,45,.8,.1,"sin",3)
tone(171.2,70,35,.8,.12,"sin",3); noise(171.25,.5,.08,8)
fade=np.ones_like(A); fade[-sr*2:]=np.linspace(1,0,sr*2); A=np.clip(A*fade,-1,1)
with wave.open("music.wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((A*30000).astype(np.int16).tobytes())
