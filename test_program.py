"""Offline cue transport tests, isolated preferences and mock ports."""
import time
import tempfile
from unittest.mock import patch
import numpy as np
from PySide6.QtCore import QSettings,Qt
from PySide6.QtTest import QTest
from rack_messages import QMessageBox
from PySide6.QtWidgets import QApplication
import mtc_monitor as mod
import rack_dialogs as ui
from tc_send import Program,Wave,Timeline,Sender
from tc_reader_audio import Decoder

rows=[[name,f'0{i}:00:00:00',f'0{i}:00:01:00'] for i,name in enumerate(['开场','序曲','主秀','谢幕'],1)]
for rate in ['24','25','30','29.97 DF','29.97 NDF','23.976']:
    p=Program(rows,rate)
    size=round(p.fps)
    assert p.length==4*size
    for i in range(4):
        assert p.at(i*size)==(i+1,0,0,0)
        assert p.at(i*size+size-1)==(i+1,0,0,size-1)
    for sr in [44100,48000]:
        wave=Wave(p,1,-24,sr)
        end=(p.length*sr*p.den+p.num-1)//p.num
        out=np.concatenate([wave.render(511) for _ in range(end//511+2)])
        assert not out[:,0].any() and not out[end:].any() and np.all(out[:end,1]!=0)
        codes=[v[:4] for v in Decoder(rate,sr).feed(out[:,1])]
        assert codes==[p.at(i) for i in range(1,p.length-1)],(rate,len(codes))
assert Program([['df','00:00:59:29','00:01:00:02']],'29.97 DF').length==1
for end in ['01:00:00:00','00:59:59:24','01:00:00:25']:
    try:Program([['invalid','01:00:00:00',end]],'25')
    except ValueError:pass
    else:raise AssertionError

class Port:
    def __init__(self):self.data=[]
    def get_ports(self):return ['fake']
    def open_port(self,i):pass
    def send_message(self,m):self.data.append(m)
    def close_port(self):self.closed=True

class Card:
    def __init__(self,**kwargs):pass
    def start(self,g):self.g=g;g.send(480)
    def close(self):pass

app=QApplication([])
tmp=tempfile.TemporaryDirectory()
mod.QSettings=lambda *args:QSettings(tmp.name+'/test.ini',QSettings.Format.IniFormat)
mod.Monitor.auto_connect=lambda s:None
mod.Monitor.refresh=lambda s:None
mod.Monitor.scan=lambda s:None
with patch('tc_send.rtmidi.MidiOut',Port),patch('tc_send.audio.PlaybackDevice',Card),patch('tc_send.audio.Devices.get_playbacks',return_value=[dict(name='Line 1',id=1)]):
    w=mod.Monitor()
    w.show()
    w.deck_btn.click()
    d=w.tx_window
    c=d.cues
    for row in rows:c.insert(row)
    c.changed()
    c.rewind()
    c.move_row(1)
    assert c.rows()[1]==rows[0]
    c.move_row(-1)
    assert c.rows()==rows
    c.replace(c.data())
    d.midi.setCurrentIndex(1)
    w.activateWindow()
    c.tree.setFocus()
    app.processEvents()
    if __import__('os').getenv('SHOW_PREVIEW'):
        w.grab().save('../cue-preview.png')
    def space():
        QTest.keyClick(w,Qt.Key_Space)
        app.processEvents()
    # A hidden deck is intentional in fullscreen, but log-only mode must not send.
    w.deck_btn.click()
    w.focus_btn.click()
    app.processEvents()
    space()
    assert not d.engine
    w.focus_btn.click()
    w.deck_btn.click()
    w.focus_btn.click()
    app.processEvents()
    assert w.isFullScreen() and not c.isVisible()
    space()
    assert d.engine and c.running==0, 'Fullscreen Space did not start cue 1' 
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtCore import QEvent
    QApplication.sendEvent(w,QKeyEvent(QEvent.KeyPress,Qt.Key_Space,Qt.NoModifier,' ',True,2))
    assert c.running==0
    space()
    assert c.running==1 and d.engine.tc.at(0)==(2,0,0,0)
    d.engine.position=lambda:1.01
    d.update_time()
    assert not d.engine and c.index()==2
    space()
    assert c.running==2
    space()
    assert c.running==3
    space()
    assert c.finished and not d.engine
    space()
    assert not d.engine
    w.focus_btn.click()
    app.processEvents()
    assert c.isVisible()
    c.rewind()
    c.mode.setCurrentIndex(1)
    w.deck.play.click()
    e=d.engine
    assert e.tc.length==100
    w.focus_btn.click()
    app.processEvents()
    space()
    assert d.engine is e and c.running==0
    w.focus_btn.click()
    app.processEvents()
    w.deck_btn.click()
    assert w.log.isVisible() and d.engine is e
    w.deck_btn.click()
    assert w.deck.isVisible() and d.engine is e
    e.position=lambda:2.01
    d.update_time()
    assert '主秀' in c.status.text() and '谢幕' in c.status.text()
    assert d.cue_index==2 and d.clock.text()=='03:00:00:00'
    e.position=lambda:4.0
    d.update_time()
    assert c.finished and not d.engine
    c.rewind()
    c.mode.setCurrentIndex(0)
    d.audio.setCurrentIndex(1)
    with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes) as confirm:
        space()
        w.focus_btn.click()
        app.processEvents()
        space()
        assert w.isFullScreen()
        w.focus_btn.click()
        app.processEvents()
        assert c.running==1 and confirm.call_count==1
        w.deck.stop.click()
        assert c.running is None and not d.engine
    for index in (1,2,0):w.switch_language(index)
    assert c.rows()==rows
    assert not d.isVisible() and w.deck.isVisible()
    w.deck_btn.click()
    assert w.log.isVisible()
    ui.output(w)
    assert d.isVisible() and d.rate.window() is d and not d.program.isChecked()
    d.close()
    w.deck_btn.click()
    assert c.isVisible() and d.rate.window() is w
    assert c.rows()==rows
    w.deck_btn.click()
    other=ui.Output(w)
    assert other.cues.rows()==rows and not other.engine
    w.close()
    e=Sender(Program([['A','00:00:00:00','00:00:00:05'],['B','03:00:00:00','03:00:00:07']],'25'))
    # A delayed tick at 191 ms would normally resync at 240 ms.
    # Cue B starts at 200 ms and must take precedence.
    delayed=Sender(e.tc)
    delayed.port=Port()
    with patch.object(delayed,'position',side_effect=[.191,.191,.200,.480]), patch.object(delayed.halt,'wait') as wait:
        delayed.run()
        assert not delayed.error and abs(wait.call_args_list[0].args[0]-.009)<1e-6,wait.call_args_list
        assert delayed.port.data==[e.tc.cues[1].full(),[241,0]]
    delayed.close()
    e.start((0,'fake'))
    port=e.port
    e.worker.join(2)
    assert not e.worker.is_alive()
    assert [m for m in port.data if m[0]==240]==[c.full() for c in e.tc.cues]
    assert port.data[port.data.index(e.tc.cues[1].full())+1]==[241,0]
    e.close()
print('Program transport, 12 LTC loopbacks, MTC boundaries, UI and persistence OK')

