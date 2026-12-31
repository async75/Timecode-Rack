import mtc_monitor as mod
from mtc_monitor import *
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
tmp=TemporaryDirectory()
mod.QSettings=lambda *args:QSettings(tmp.name+'/prefs.ini',QSettings.Format.IniFormat)
app=QApplication([])
Monitor.auto_connect=lambda self:None
w=Monitor()
w.show()
app.processEvents()
assert valid(0,1,0,0,'29.97 NDF') and not valid(0,1,0,1,'29.97 DF')
assert valid(0,10,0,0,'29.97 DF') and valid(23,59,59,29,'30')
assert not valid(24,0,0,0,'25') and not valid(0,0,0,25,'25')
for _ in range(10):
    w.focus_btn.click()
    app.processEvents()
    assert not w.log.isVisible()
    w.focus_btn.click()
    app.processEvents()
    assert w.log.isVisible()
class Midi:
    def cancel_callback(self):raise OSError('disconnect')
    def close_port(self):pass
w.midi=Midi()
q=[4,0,3,0,2,0,1,2]
for j in range(30000):
    for i in (range(8) if j%2==0 else reversed(range(8))):
        w.receive(j*.08,[241,i*16+q[i]])
assert w.frames_received==30000 and len(w.rows)==200000
print('240000 QF events passed')
w.receive(2401,[241,114])
w.receive(2401.01,[241,116])
assert w.rate_conflict
w.receive(2403,[240,127,127,1,1,33,2,3,4,247])
assert not w.rate_conflict
w.good=time.monotonic()-.6
w.receive(time.monotonic(),[144,60,80])
w.poll()
assert not w.clock.isEnabled()
w.clock.setEnabled(True)
w.stop()
assert not w.clock.isEnabled() and w.midi is None
path=Path(tmp.name)/'log.csv'
with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path),'')):w.save()
with path.open(encoding='utf-8-sig') as f:assert sum(1 for _ in csv.reader(f))==200001
w.clear()
assert not w.rows and not w.history
w.close()
print('MIDI CSV UI OK')
rng=np.random.default_rng(6)
for rate in ('23.976','24','25','29.97 DF','29.97 NDF','30'):
    hz=float(rate.split()[0])
    bits=[]
    for j in range(6000):
        sec,f=divmod(j,round(hz))
        m,s=divmod(sec,60)
        if rate=='29.97 DF' and m and not s and f<2:continue
        b=[0]*64
        for k,v in [(0,f%10),(8,f//10),(10,int(' DF' in rate)),(16,s%10),(24,s//10),(32,m)]:
            for n,d in enumerate(bin(v)[:1:-1]):b[k+n]=int(d)
        bits.extend(b+[int(v) for v in '0011111111111101'])
    edges=np.cumprod(np.array([a for b in bits for a in (-1,-1 if b else 1)],dtype=np.int8),dtype=np.int8)
    dec=Decoder(rate)
    count=0
    for start in range(0,int(len(edges)*300/hz)-479,479):
        x=edges[(np.arange(start,start+479)*hz/300).astype(int)]*.23+rng.normal(0,.006,479)
        count+=sum(1 for frame in dec.feed(x))
    print(rate,count,len(bits)//80,flush=True)
    assert count>=len(bits)//80-3
print('PASS')
