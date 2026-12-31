import mtc_monitor as mod
from mtc_monitor import *
app=QApplication([])
from tempfile import TemporaryDirectory
tmp=TemporaryDirectory()
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,tmp.name)
mod.QSettings=lambda *args:QSettings(tmp.name+'/prefs.ini',QSettings.Format.IniFormat)
Monitor.scan=lambda self:(setattr(self,'devices',[{'id':None}]),self.inputs.addItem('Test'))
Monitor.auto_connect=lambda self:None
w=Monitor()
w.show()
app.processEvents()
w.stop()
for r in (24,25,29.97,30):
 bits=''
 for f in range(20):
    a=['0']*64
    for j,v in [(0,f%10),(8,f//10),(10,int(r==29.97)),(48,1)]:
        for k,b in enumerate(bin(v)[2:][::-1]):a[j+k]=b
    bits+=''.join(a)+'0011111111111101'
 z=np.cumprod([v for b in bits for v in (-1,-1 if b=='1' else 1)])
 x=z[(np.arange(int(len(z)*300/r))*r/300).astype(int)]*.3
 for y in (x,x[::-1]):
    dec=Decoder()
    frames=[v for i in range(0,len(y),473) for v in dec.feed(y[i:i+473])]
    print(r,len(frames),frames[-1])
    assert len(frames)>=18
w.receive(1,[240,127,127,1,1,33,2,3,4,247])
assert w.clock.text().startswith('01:02:03:04')
for i,v in enumerate([4,0,3,0,2,0,1,2]):w.receive(2+i*.01,[241,i*16+v])
assert w.frames_received==2
class Fake:
    def __init__(self,**kwargs):pass
    def start(self,stream):
        self.stream=stream
    def close(self):pass
audio.CaptureDevice=Fake
w.mode.setCurrentText('自动')
w.toggle_audio()
for i in range(0,len(x),480):
    w.dev.stream.send(np.repeat(x[i:i+480],2).astype('f').tobytes())
    w.process_audio()
assert w.total>=18 and w.lclock.isEnabled() and not w.drops
w.stamp-=1
w.process_audio()
assert not w.lclock.isEnabled()
w.end_audio()
w.close()
print('OK')
