"""Software-only output tests. Never open a real output or post an issue."""
import base64
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import mtc_monitor as mod
import rack_dialogs as ui
from tc_send import Timeline,Wave,Sender,MTC,RATES
from tc_reader_audio import Decoder
from PySide6.QtCore import QSettings,QTimer
from rack_messages import QMessageBox
from PySide6.QtWidgets import QApplication,QPlainTextEdit

assert Timeline('00:00:59:29','29.97 DF').at(1)==(0,1,0,2)
assert Timeline('00:09:59:29','29.97 DF').at(1)==(0,10,0,0)
assert Timeline('23:59:59:29','29.97 DF').at(1)==(0,0,0,0)
assert Timeline('00:00:00:00','29.97 DF').at(2589408)==(0,0,0,0)
for bad in ('00:01:00:00','00:01:00:01','24:00:00:00','00:00:00:30','::'):
    try: Timeline(bad,'29.97 DF')
    except ValueError: pass
    else: raise AssertionError(bad)
for rate in RATES:
    tc=Timeline('23:59:58:00',rate)
    for ch in (0,1):
        wave=Wave(tc,ch,-24)
        dec=Decoder(rate)
        found=[]
        for n in [1,127,512,479,1024]*120:
            x=wave.render(n)
            assert not x[:,1-ch].any()
            assert abs(np.max(abs(x[:,ch]))-10**(-24/20))<1e-6
            found.extend(dec.feed(x[:,ch]))
        assert len(found)==int(wave.pos*tc.fps/48000)-1,(rate,len(found))
        assert all(v[:4]==tc.at(i+1) and v[4]==rate and v[5]==1 for i,v in enumerate(found))
    print(rate,'LTC loopback OK')

class Port:
    def __init__(self): self.data=[]
    def get_ports(self):return ['Test port']
    def open_port(self,index):assert index==0
    def send_message(self,msg):self.data.append(msg)
    def close_port(self):self.closed=True
class Device:
    def __init__(self,**kw):assert kw['device_id']=='fake'
    def start(self,stream):
        self.stream=stream
        assert len(stream.send(480))==3840
    def close(self):self.closed=True

app=QApplication([])
tmp=TemporaryDirectory()
mod.QSettings=lambda *args:QSettings(tmp.name+'/prefs.ini',QSettings.Format.IniFormat)
mod.Monitor.auto_connect=lambda self:None
w=mod.Monitor()
w.show()
app.processEvents()
for rate in MTC:
    tc=Timeline('17:59:59:00',rate)
    w.rate_samples.clear()
    w.receive(0,tc.full())
    for tick in range(400):
        w.receive(tick/(4*tc.fps),tc.quarter(tick))
        if tick%8==7:assert w.clock.text().startswith('%02d:%02d:%02d:%02d'%tc.at(tick//8*2))
    print(rate,'MTC loopback OK')
with patch('tc_send.rtmidi.MidiOut',Port), patch('tc_send.audio.PlaybackDevice',Device), patch('tc_send.audio.Devices.get_playbacks',return_value=[{'id':'fake','name':'Test output'}]):
    ui.output(w)
    d=w.tx_window
    assert not d.engine and not d.audio.currentIndex() and not d.midi.currentIndex()
    d.midi.setCurrentIndex(1)
    d.audio.setCurrentIndex(1)
    with patch.object(QMessageBox,'question',return_value=QMessageBox.No):
        d.begin()
        assert not d.engine
    with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
        d.begin()
        e=d.engine
        assert not d.isVisible() and w.isVisible()
        assert [stack.currentIndex() for stack in w.counter_stacks]==[1,1]
        initial=w.tx_clocks[0].text()
        port=e.port
        dev=e.device
        # Advance the fake audio clock by elapsed samples, including UI render time.
        start = time.monotonic()
        samples = 480
        while time.monotonic()-start < 1.5:
            time.sleep(.01)
            target = max(samples+1, round((time.monotonic()-start)*48000)+480)
            dev.stream.send(target-samples)
            samples = target
            app.processEvents()
            if len(port.data)>15 and w.tx_clocks[0].text()!=initial:
                break
        assert not e.error, e.error
        assert len(port.data)>15, len(port.data)
        assert port.data[0]==e.tc.full(), (port.data[0],e.tc.full())
        assert initial!=w.tx_clocks[0].text()==w.tx_clocks[1].text()
        w.show_mtc(time.monotonic(),12,34,56,1,'24',1)
        assert w.counter_stacks[0].currentWidget().text().startswith('01:00:')
        w.focus_btn.click()
        assert w.tx_clocks[0].isVisible() and w.tx_clocks[1].isVisible()
        w.focus_btn.click()
        for index in (1,2,0):
            w.languages.setCurrentIndex(index)
            assert d.engine is e
        d.reject()
        assert not d.engine and port.closed and dev.closed and not e.worker.is_alive()
        assert [s.currentIndex() for s in w.counter_stacks]==[0,0]
        assert w.counter_stacks[0].currentWidget().text().startswith('12:34:56:01')
        d.midi.setCurrentIndex(0)
        d.begin()
        assert [s.currentIndex() for s in w.counter_stacks]==[0,1]
        w.tx_btn.click()
        assert d.engine is None
        d.midi.setCurrentIndex(1)
        d.audio.setCurrentIndex(0)
        for i in range(5):
            ui.output(w)
            d.begin()
            time.sleep(.04)
            assert [s.currentIndex() for s in w.counter_stacks]==[1,0]
            assert d.engine.port.data[0][0]==240
            ui.output(w)
            assert not d.engine
        w.append_log('F0 7F private@example.org C:/Users/secret')
        w.runtime.failure('MTC OPEN',ValueError('private@example.org C:/Users/secret'))
        with patch.object(ui,'deliver',return_value='sent') as send:
            for index in (0,1,2):
                w.languages.setCurrentIndex(index)
                ui.feedback(w)
                dialog=w.report_dialog
                assert dialog.lang==index and 'Test port' not in dialog.text.toPlainText()
                dialog.submit()
                assert not dialog.worker
                dialog.reply.setText('example@example.org')
                dialog.submit()
                assert not dialog.worker
                assert dialog.attach.isChecked()
                dialog.refresh_log()
                snapshot=dialog.preview.toPlainText()
                assert 'TX START' in snapshot and 'ValueError' in snapshot
                assert not any(word in snapshot for word in ('secret','Test port','@','F0 7F'))
                w.runtime.event('AFTER PREVIEW')
                if index==1:dialog.attach.setChecked(False)
                dialog.text.appendPlainText('测试 & テスト')
                dialog.submit()
                dialog.submit()
                dialog.worker.join(1)
                dialog.check()
                assert dialog.result=='sent' and send.call_count==index+1
                assert send.call_args.args[0]['description'].endswith('测试 & テスト')
                attached=base64.b64decode(send.call_args.args[0]['log_attachment_base64']).decode()
                assert attached==('' if index==1 else snapshot)
                dialog.reject()
        for n in range(450):w.runtime.event('TEST',index=n)
        assert len(w.runtime.events)==300 and 'index=150' in w.runtime.events[0]
        w.clear()
        assert not w.runtime.events
        d.begin()
        w.close()
        assert not d.engine
print('Dual output, stop, language and feedback OK')

