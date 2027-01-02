import os, time, re, tempfile
from PySide6.QtCore import Qt,QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
import mtc_monitor as m
from collections import deque
from tc_reader_audio import Decoder
import numpy as np
app=QApplication([])
tmp=tempfile.TemporaryDirectory()
m.QSettings=lambda *a:QSettings(tmp.name+'/prefs.ini',QSettings.Format.IniFormat)
m.Monitor.auto_connect=lambda s:None
m.Monitor.refresh=lambda s:None
m.Monitor.scan=lambda s:None
w=m.Monitor()
if os.getenv('PREVIEW'):w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
app.processEvents()
assert not w.live_strip.isVisible()
assert not any(x.isVisible() for x in [w.status,w.hint,w.protocol])
w.details.click()
assert all(x.isVisible() for x in [w.status,w.hint,w.protocol])
w.details.click()
w.midi=object()
w.show_mtc(time.monotonic(),1,2,3,4,'25',1)
w.poll()
assert not w.status.isVisible() and not w.hint.isVisible()
w.rate_conflict=True
w.last=time.monotonic()
w.poll()
assert w.hint.isVisible()
w.rate_conflict=False
w.poll()
w.decoder=Decoder('25')
w.total=w.drops=0
w.stamp=w.prev=None
w.last_block=0
w.blocks=deque()
w.focus_btn.click()
app.processEvents()
assert w.live_strip.isVisible() and w.wall_timer.isActive()
first=w.wall_time.text()
assert re.fullmatch('[0-2][0-9]:[0-5][0-9]:[0-5][0-9]',first)
QTest.qWait(1150)
assert first!=w.wall_time.text()
for peak,db,level in [(.5,'-6.0 dBFS',53),(.25,'-12.0 dBFS',47),(0,'−∞ dBFS',0),(.125,'-18.1 dBFS',41)]:
    w.blocks.append((time.monotonic(),np.full(960,peak,np.float32).tobytes()))
    w.process_audio()
    assert w.live_peak.text()==db and w.live_meter.value()==level
w.show_output('01:02:03:04','25',True,True)
assert w.live_meter.value()==41 and w.live_peak.text()=='-18.1 dBFS'
if os.getenv('PREVIEW'):
    w.showNormal()
    w.resize(1440,810)
    app.processEvents()
    w.grab().save('../screen070.png')
w.last_block-=1
w.process_audio()
assert w.live_meter.value()==0 and w.live_peak.text()=='−∞ dBFS'
w.focus_btn.click()
assert not w.live_strip.isVisible() and not w.wall_timer.isActive()
w.midi=None
w.close()
print('Details, warnings, local time, RX levels during TX, silence and exit OK')
