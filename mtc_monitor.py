"""Standalone MIDI Time Code monitor. Run with Python 3.13."""
import sys

if __name__ == '__main__' and sys.platform == 'win32':
    if sys.argv[1:] not in (['--check-program'], ['--check-asio'], ['--smoke-test']):
        from single_instance import first_launch
        if not first_launch():
            sys.exit(0)

import asio_audio
from runtime_log import RuntimeLog
import time
import csv
import json
import os
from collections import deque

from PySide6.QtCore import QTimer
from rack_messages import QMessageBox
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QComboBox, QPushButton, QPlainTextEdit,
                               QFileDialog)


import miniaudio as audio
from tc_reader_audio import Decoder, valid, np
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QProgressBar

from rack_dialogs import VERSION
from monitor_languages import QLabel, QPushButton, translate, LANGS

class Monitor(QWidget):
    def local(self,text):
        return translate(text,self.language)

    def switch_language(self,index):
        self.language=index
        asio_audio.update_labels(self,"input")
        if hasattr(self,'tx_window'):self.tx_window.translate()
        self.settings.setValue('language',LANGS[index])
        for cls in (QLabel,QPushButton):
            for widget in self.findChildren(cls):
                widget.setText(widget.source)
        for i,text in enumerate(('左 / 1','右 / 2')):
            if not self.use_asio:self.channel.setItemText(i,self.local(text))
        self.mode.setItemText(0,self.local('自动'))
        self.log.setPlaceholderText(('开始监听后，这里会显示 MIDI 消息和 LTC 码值跳变记录。','MIDI messages and LTC jumps will appear here when monitoring starts.','受信を開始すると、MIDI メッセージと LTC の飛びがここに表示されます。')[index])
        self.log.setPlainText(self.local('\n'.join(self.history)))
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def append_log(self,text):
        self.history.extend(text.splitlines())
        self.log.appendPlainText(self.local(text))

    def __init__(self):
        super().__init__()
        self.runtime=RuntimeLog()
        self.language=0
        self.history=deque(maxlen=1500)
        self.setWindowTitle('Timecode Rack '+VERSION+'  |  MTC + LTC')
        self.resize(1120, 748)
        self.midi = None
        self.events = deque(maxlen=4096)
        self.rows = deque(maxlen=200000)
        self.parts = {}
        self.next_part = 0
        self.direction = 0
        self.quarters = 0
        self.frames_received = 0
        self.rate_samples = deque()
        self.rate_conflict = False
        self.last = None
        self.count = 0
        self.t0 = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(10)
        self.timer.timeout.connect(self.poll)
        self.build_audio()
        self.refresh()
        # Prefer the explicitly configured input. Never guess among multiple devices.
        try:
            if asio_audio.MAC:
                raise FileNotFoundError
            cfg_path = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'cueflow', 'timecode.json')
            with open(cfg_path, encoding='utf-8') as f:
                preferred = json.load(f).get('mtc_in', '')
            index = self.ports.findText(preferred) if preferred else -1
            if index >= 0:
                self.ports.setCurrentIndex(index)
                QTimer.singleShot(0, self.auto_connect)
        except (OSError, ValueError, TypeError):
            pass

    def auto_connect(self):
        if self.midi is None:
            self.toggle(quiet=True)

    def refresh(self):
        if self.midi is not None:
            return
        try:
            import rtmidi
            inp = rtmidi.MidiIn()
            self.ports.clear()
            self.ports.addItems(inp.get_ports())
            del inp
        except Exception as exc:
            self.runtime.failure('MTC SCAN',exc)
            self.status.setText('无法读取 MIDI 端口：' + str(exc))
            self.refresh_stats()

    def toggle(self, checked=False, quiet=False):
        if self.midi is not None:
            self.stop()
            return
        inp = None
        try:
            import rtmidi
            inp = rtmidi.MidiIn()
            # RtMidi's timing filter also suppresses MTC quarter-frame (F1).
            inp.ignore_types(sysex=False, timing=False, active_sense=True)
            idx = self.ports.currentIndex()
            if idx < 0:
                raise ValueError('请先选择 MIDI 输入端口')
            if inp.get_ports()[idx]!=self.ports.currentText():
                raise ValueError("端口已变化，请刷新")
            inp.open_port(idx)
            self.good=None
            events = self.events = deque(maxlen=4096)
            inp.set_callback(lambda event, _: events.append((time.monotonic(), event[0][:256])))
            self.midi = inp
            self.runtime.event('MTC OPEN')
            self.parts.clear()
            self.next_part = 0
            self.direction = 0
            self.quarters = 0
            self.frames_received = 0
            self.rate_samples.clear()
            self.rate_conflict = False
            self.clock.setText('--:--:--:--')
            self.last = None
            self.count = 0
            self.good=None
            self.timer.start()
            self.connect_btn.setText('停止监听')
            self.ports.setEnabled(False)
            self.hint.setText('已连接 ' + self.ports.currentText() + '，等待 MIDI 时间码。')
        except Exception as exc:
            if inp is not None:
                try:
                    inp.close_port()
                except Exception:
                    pass
            self.runtime.failure('MTC OPEN',exc)
            self.status.setText('连接失败')
            self.hint.setText('无法打开端口：' + str(exc))
            self.refresh_stats()
            if not quiet:
                QMessageBox.warning(self, self.local('连接失败'), self.local(str(exc)))

    def stop(self):
        self.timer.stop()
        self.clock.setEnabled(False)
        self.good=None
        self.rate_conflict=False
        if self.midi is not None:
            for close in (self.midi.cancel_callback,self.midi.close_port):
                try: close()
                except Exception as exc:
                    self.runtime.failure('MTC CLOSE',exc)
                    self.append_log(str(exc))
            self.midi = None
            self.runtime.change('MTC RX','stopped')
        self.connect_btn.setText('开始监听')
        self.ports.setEnabled(True)
        self.status.setText('已停止')
        self.hint.setText('监听已停止。')
        self.refresh_stats()

    def receive(self, now, msg):
        gap = (now - self.last) * 1000 if self.last is not None else 0
        if len(msg)==2 and msg[0]==241:
            gap_qf=now-getattr(self,'last_qf',now)
            self.last_qf=now
        else: gap_qf=0
        if gap>200 or gap_qf>.2:
            self.parts.clear()
            self.direction=0
        self.last = now
        self.count += 1
        kind = 'MIDI'
        if len(msg) == 2 and msg[0] == 0xF1:
            kind = 'Quarter ' + str((msg[1] >> 4) & 7)
            idx = (msg[1] >> 4) & 7
            self.quarters += 1
            if idx == 7:
                self.rate_samples.append((now, (msg[1] >> 1) & 3))
            while self.rate_samples and now - self.rate_samples[0][0] > 1.0:
                self.rate_samples.popleft()
            self.rate_conflict = len({rate for _, rate in self.rate_samples}) > 1
            if self.rate_conflict:
                self.parts.clear()
                self.direction = 0
                self.clock.setText('MTC 帧率冲突')
                raw = ' '.join(f'{b:02X}' for b in msg)
                self.rows.append((round(now - self.t0, 6), 'Rate conflict', raw))
                return f'{now-self.t0:10.4f}  {gap:7.2f} ms  帧率冲突       {raw}'
            # A forward stream starts at 0, a reverse stream at 7.
            if not self.direction or idx != self.next_part:
                self.parts.clear()
                self.direction = 1 if idx == 0 else -1 if idx == 7 else 0
                if not self.direction:
                    raw = ' '.join(f'{b:02X}' for b in msg)
                    self.rows.append((round(now - self.t0, 6), 'Quarter incomplete', raw))
                    return f'{now-self.t0:10.4f}  {gap:7.2f} ms  等待完整组       {raw}'
            self.parts[idx] = msg[1] & 15
            self.next_part = idx + self.direction
            if len(self.parts) == 8:
                p = self.parts
                f = p[0] | ((p[1] & 1) << 4)
                s = p[2] | ((p[3] & 3) << 4)
                m = p[4] | ((p[5] & 3) << 4)
                h = p[6] | ((p[7] & 1) << 4)
                rate = ['24', '25', '29.97 DF', '30'][(p[7] >> 1) & 3]
                self.show_mtc(now,h,m,s,f,rate,self.direction)
                self.parts = {}
                self.direction = 0
        elif len(msg) == 10 and msg[:2] == [0xF0, 0x7F] and msg[3:5] == [1, 1] and msg[-1]==247:
            self.parts.clear()
            self.direction=0
            self.rate_conflict=False
            self.rate_samples.clear()
            kind = 'Full frame' 
            h, m, s, f = msg[5:9]
            rate = ['24', '25', '29.97 DF', '30'][(h >> 5) & 3]
            self.show_mtc(now,h & 31,m,s,f,rate,0)
        raw = ' '.join(f'{b:02X}' for b in msg)
        self.rows.append((round(now - self.t0, 6), kind, raw))
        return f'{now-self.t0:10.4f}  {gap:7.2f} ms  {kind:14}  {raw}'

    def poll(self):
        lines = []
        if self.midi is None:
            return
        for _ in range(256):
            try:
                now, msg = self.events.popleft()
            except IndexError:
                break
            lines.append(self.receive(now, msg))
        if lines:
            self.append_log('\n'.join(lines))
        age = time.monotonic() - self.good if self.good else None
        state = '等待信号' if age is None else ('接收中' if age < .4 else '信号已停止')
        self.status.setText(f'{state}  |  MIDI {self.count} 条  |  F1 {self.quarters} 条  |  时间码 {self.frames_received} 组')
        self.runtime.change('MTC RX','rate-conflict' if self.rate_conflict else
                            'waiting' if age is None else 'active' if age<.4 else 'lost')
        self.clock.setEnabled(state=='接收中' and not self.rate_conflict)
        if self.rate_conflict and self.last and time.monotonic()-self.last<1:
            self.hint.setText('同一端口检测到不同的 MTC 帧率。请停止其他时间码发送源，或为每个发送源使用独立的 loopMIDI 端口。')
        elif age is None or age >= .4:
            self.hint.setText('等待有效 MTC · 请检查发送端和 MIDI 路由')
        elif not self.frames_received:
            self.hint.setText('收到 MIDI，但尚未解出完整时间码。请查看下方是否有连续的 F1 00～F1 7x 消息，并可导出 CSV。')
        else:
            self.hint.setText('MTC  ·  原始码值    ' + self.motion + '    /    QF 每 8 条更新一次')

        self.refresh_stats()

    def clear(self):
        self.runtime.clear()
        self.rows.clear()
        self.history.clear()
        self.log.clear()
        self.count=self.quarters=self.frames_received=0
        self.prev=None
        self.drops=self.total=0
        if hasattr(self,'report_dialog') and not self.report_dialog.worker:
            self.report_dialog.refresh_log()

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, self.local('导出记录'), 'Timecode-Rack.csv', 'CSV (*.csv)')
        if path:
            try:
                with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                    w = csv.writer(f)
                    w.writerow(['seconds', 'type', 'data'])
                    w.writerows(self.rows)
            except OSError as exc:
                self.runtime.failure('CSV EXPORT',exc)
                QMessageBox.warning(self, self.local('保存失败'), self.local(str(exc)))

    def closeEvent(self, event):
        if hasattr(self,'tx_window'):
            self.tx_window.end()
            self.tx_window.close()
        self.end_audio()
        self.stop()
        event.accept()


    def show_mtc(self,now,h,m,s,f,rate,direction):
        if not valid(h,m,s,f,rate): return
        self.motion={1:'正向',-1:'反向',0:'全帧定位'}[direction]
        self.good=now
        self.frames_received+=1
        self.runtime.change('MTC FORMAT',f'{rate} direction={direction}')
        code=f'{h:02}:{m:02}:{s:02}:{f:02}'
        self.clock.setText(code+'   '+rate)
        self.rows.append((round(now-self.t0,6),'MTC '+self.motion,code+' '+rate))

    def build_audio(self):
        self.good=self.dev=None
        self.drops=self.total=0
        from monitor_panel import build
        self.use_asio=False
        build(self)
        self.inputs.currentIndexChanged.connect(lambda i:asio_audio.channels(self,i,'input'))
        self.settings=QSettings('CueFlow','TimecodeMonitor')
        self.channel.setCurrentText(self.settings.value('channel','左 / 1'))
        self.mode.setCurrentText(self.settings.value('mode','自动'))
        self.atimer=QTimer(self)
        self.atimer.timeout.connect(self.process_audio)
        self.scan()
        self.languages.setCurrentText(self.settings.value('language',LANGS[0]))
        self.switch_language(self.languages.currentIndex())
        self.languages.currentIndexChanged.connect(self.switch_language)

    def scan(self):
        if self.dev is not None:return
        try:
            errors=asio_audio.populate(self,'input',lambda:audio.Devices().get_captures())
            if errors:self.append_log('LTC  '+' / '.join(errors))
        except Exception as e:
            self.runtime.failure('LTC SCAN',e)
            self.lstate.setText(str(e))

    def toggle_audio(self):
        if self.dev is not None:return self.end_audio()
        try:
            idx=self.inputs.currentIndex()
            if idx<0 or self.devices[idx].get("unavailable"):raise ValueError('没有可用的音频输入')
            self.decoder=Decoder(self.mode.currentText() if self.mode.currentIndex() else '自动',self.devices[idx].get('sr',48000))
            self.total=self.drops=0
            self.stamp=self.prev=None
            self.last_block=0
            self.lclock.setText('--:--:--:--')
            self.blocks=deque(maxlen=512 if self.use_asio else 64)
            def capture(q):
                while True:
                    buf=yield
                    q.append((time.monotonic(),bytes(buf)))
            stream=capture(self.blocks)
            next(stream)
            self.dev=asio_audio.Route(self.devices[idx],self.channel.currentIndex(),'input') if self.use_asio else audio.CaptureDevice(input_format=audio.SampleFormat.FLOAT32,nchannels=2,sample_rate=48000,buffersize_msec=40,device_id=self.devices[idx]['id'])
            self.dev.start(stream)
            self.settings.setValue('audio/inputName',self.inputs.currentText())
            self.runtime.event('LTC OPEN',channel=self.channel.currentIndex()+1,rate=self.decoder.mode)
            for key,w in zip(('input','channel','mode'),(self.inputs,self.channel,self.mode)):
                value=w.currentText()
                if self.use_asio and key!='mode':
                    key='asio/input' if key=='input' else 'asio/inputChannel'
                if key=='channel':value=('左 / 1','右 / 2')[w.currentIndex()]
                if key=='mode' and not w.currentIndex():value='自动'
                self.settings.setValue(key,value)
                w.setEnabled(False)
            self.listen.setText('停止 LTC')
            self.atimer.start(16)
        except Exception as e:
            self.runtime.failure('LTC OPEN',e)
            self.end_audio()
            self.lstate.setText('音频输入失败  '+str(e))

    def end_audio(self):
        self.atimer.stop()
        if self.dev is not None:
            try: self.dev.close()
            except Exception as exc:
                self.runtime.failure('LTC CLOSE',exc)
                self.append_log(str(exc))
            self.dev=None
            self.runtime.change('LTC RX','stopped')
        for w in (self.inputs,self.channel,self.mode):w.setEnabled(True)
        self.listen.setText('启动 LTC')
        self.meter.setValue(0)
        self.level.setText('输入已关闭')
        self.live_peak.setText('−∞ dBFS')
        self.lclock.setEnabled(False)
        self.lstate.setText('已停止')

    def process_audio(self):
        if self.use_asio and self.dev is not None:
            try:
                if not asio_audio.session.stream or not asio_audio.session.stream.active:
                    raise RuntimeError(asio_audio.BACKEND+' input disconnected')
            except Exception as exc:
                self.runtime.failure('ASIO RX',exc)
                self.end_audio()
                self.lstate.setText(asio_audio.BACKEND+' · '+str(exc))
                return
        peak=0
        n=len(self.blocks)
        for _ in range(n):
            now,buf=self.blocks.popleft()
            if now-self.last_block>.2:
                self.decoder=Decoder(self.decoder.mode,self.decoder.sr)
            self.last_block=now
            x=np.frombuffer(buf,np.float32)
            if not self.use_asio:x=x[self.channel.currentIndex()::2]
            if not x.size:continue
            peak=max(peak,float(np.max(np.abs(x))))
            for h,m,s,f,rate,d,hz,t in self.decoder.feed(x):
                self.total+=1
                self.runtime.change('LTC FORMAT',f'{rate} direction={d}')
                code=f'{h:02}:{m:02}:{s:02}:{f:02}'
                fps=round(float(rate.split()[0]))
                minutes=h*60+m
                number=(minutes*60+s)*fps+f
                day=fps*86400
                if ' DF' in rate:
                    number-=2*(minutes-minutes//10)
                    day-=2592
                if self.prev is not None and (number-self.prev)%day!=d%day:
                    self.drops+=1
                    self.runtime.event('LTC JUMP',count=self.drops)
                    self.append_log('LTC   码值跳变   '+code)
                self.prev=number
                self.stamp=now
                self.lclock.setText(code+'   '+rate)
                self.motion_l=('正向' if d>0 else '反向')+f'    {hz:.2f} fps'
                self.rows.append((round(now-self.t0,6),'LTC '+self.motion_l,code+' '+rate))
        if not n and time.monotonic()-self.last_block>.4:
            self.meter.setValue(0)
            self.level.setText('输入峰值    −∞ dBFS')
            self.live_peak.setText('−∞ dBFS')
        if n:
            db=20*np.log10(max(peak,1e-6))
            self.meter.setValue(max(0,min(60,int(db+60))))
            self.live_peak.setText(f'{db:.1f} dBFS' if peak>0 else '−∞ dBFS')
            self.level.setText(f'输入峰值    {db:.1f} dBFS'+('     ⚠ 接近削波' if db>-.5 else ''))
        active=self.stamp is not None and time.monotonic()-self.stamp<.4
        self.runtime.change('LTC RX','active' if active else 'lost' if self.stamp else 'waiting')
        self.lclock.setEnabled(active)
        state='接收中    '+self.motion_l if active else ('信号中断' if self.stamp else '等待有效 LTC')
        self.lstate.setText(f'{state}     /     已解码 {self.total} 帧     /     码值跳变 {self.drops} 次')


if __name__ == '__main__':
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("async75.TimecodeRack")
    if sys.argv[1:] == ['--check-asio']:
        # Diagnostic only: enumerate without opening input/output or persisting settings.
        sys.exit(0 if asio_audio.discover('input') or asio_audio.discover('output') else 2)
    if asio_audio.MAC:
        import certifi
        os.environ.setdefault('SSL_CERT_FILE',certifi.where())
    app = QApplication(sys.argv)
    if '--check-program' in sys.argv:
        import tempfile
        from rack_dialogs import Output
        from tc_send import Program
        tmp=tempfile.TemporaryDirectory()
        from PySide6.QtCore import QSettings as Settings
        QSettings=lambda *args: Settings(tmp.name+'/prefs.ini',Settings.Format.IniFormat)
        Monitor.auto_connect=lambda self:None
        window=Monitor()
        window.show()
        window.deck_btn.click()
        app.processEvents()
        panel=window.tx_window
        if not window.deck.isVisible() or panel.isVisible() or not panel.cues.tree.isVisible():
            sys.exit(2)
        panel.cues.insert(['Cue 1','01:00:00:00','01:00:01:00'])
        panel.cues.changed()
        panel.cues.rewind()
        ok=Program(panel.cues.rows(),'25').length==25 and panel.cues.index()==0
        window.close()
        sys.exit(0 if ok else 1)
    if '--smoke-test' in sys.argv:
        import rtmidi
        assert rtmidi.API_MACOSX_CORE in rtmidi.get_compiled_api()
        import sounddevice as sd
        assert any(a['name']=='Core Audio' for a in sd.query_hostapis())
        Monitor.auto_connect=lambda self:None
        window=Monitor()
        window.show()
        app.processEvents()
        if asio_audio.BACKEND!='Core Audio':
            sys.exit(2)
        window.close()
        sys.exit(0)
    app.setApplicationVersion(VERSION)
    window = Monitor()
    window.show()
    sys.exit(app.exec())

