import numpy as np
from collections import deque

def valid(h,m,s,f,rate):
    return (0<=h<24 and 0<=m<60 and 0<=s<60 and 0<=f<round(float(rate.split()[0]))
            and not (' DF' in rate and m%10 and s==0 and f<2))

class Decoder:
    # Normalize edge intervals to 48 kHz, 80 bits per frame. Schmitt crossings survive block boundaries.
    def __init__(self, mode='自动', sr=48000):
        self.sr=sr
        self.mode=mode
        self.pos=0
        self.sign=0
        self.edge=None
        self.short=False
        self.bits=deque(maxlen=96)
        self.sync=0
        self.level=0
        self.errors=0

    def feed(self,x):
        peak=float(np.max(np.abs(x)))
        self.level=max(peak,self.level*.85)
        threshold=max(.002,self.level*.18)
        idx=np.flatnonzero(np.abs(x)>threshold)
        start=self.pos
        self.pos+=len(x)
        if not len(idx): return
        signs=np.sign(x[idx])
        changes=idx[np.flatnonzero(np.diff(signs,prepend=self.sign))]
        self.sign=signs[-1]
        for i in changes:
            t=start+int(i)
            dt=(t-self.edge)*48000/self.sr if self.edge is not None else 0
            self.edge=t
            if not 7<=dt<=30 or (dt>=16 and self.short):
                self.short=False
                self.bits.clear()
                self.sync=0
                if dt: self.errors+=1
                if dt>30 or dt<7: continue
            b=int(dt<16)
            if b:
                self.short=not self.short
                if self.short: continue
            self.bits.append((b,t))
            self.sync=((self.sync<<1)|b)&65535
            if self.sync not in (0x3ffd,0xbffc) or len(self.bits)<81: continue
            seq=list(self.bits)
            reverse=self.sync==0xbffc
            data=[p[0] for p in seq[-80:-16]]
            if reverse: data.reverse()
            hz=self.sr/(t-seq[-81][1])
            nominal=min((24,25,30),key=lambda r:abs(hz-r))
            if abs(hz-nominal)>.6: continue
            rate='29.97 DF' if data[10] else str(nominal)
            if data[10] and nominal!=30: continue
            if self.mode!='自动':
                if round(float(self.mode.split()[0]))!=nominal or (' DF' in self.mode)!=bool(data[10]): continue
                rate=self.mode
            def read(i,n): return sum(data[i+j]<<j for j in range(n))
            units=[read(i,4) for i in (0,16,32,48)]
            if max(units)>9: continue
            f,s,m,h=[u+10*read(i,n) for u,i,n in zip(units,(8,24,40,56),(2,3,3,2))]
            if valid(h,m,s,f,rate):
                yield h,m,s,f,rate,(-1 if reverse else 1),hz,t
