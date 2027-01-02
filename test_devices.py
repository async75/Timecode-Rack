"""Test both device pickers without opening a physical stream."""
import tempfile
from unittest.mock import patch
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
import mtc_monitor as m
import asio_audio as a
app=QApplication([])
tmp=tempfile.TemporaryDirectory()
m.QSettings=lambda *args:QSettings(tmp.name+'/test.ini',QSettings.Format.IniFormat)
m.Monitor.auto_connect=lambda s:None
m.Monitor.refresh=lambda s:None
def native(direction):
    return [dict(name='ASIO · Stage · 48000 Hz',asio=6,sr=48000,count=32 if direction=='input' else 16)]
standard=[dict(name='Stage',id=1),dict(name='USB',id=2)]
with patch.object(a,'discover',side_effect=native),patch.object(a,'registered',return_value=['Stage','Offline']),patch('miniaudio.Devices.get_captures',return_value=standard),patch('miniaudio.Devices.get_playbacks',return_value=standard),patch('rack_dialogs.rtmidi.MidiOut') as midi:
    midi.return_value.get_ports.return_value=[]
    w=m.Monitor()
    w.show()
    w.deck_btn.click()
    d=w.tx_window
    assert w.inputs.count()==4 and d.audio.count()==5 and d.audio.currentIndex()==0
    assert not w.inputs.model().item(3).isEnabled() and not d.audio.model().item(4).isEnabled()
    for view,box,offset,count in [(w,w.inputs,0,32),(d,d.audio,1,16)]:
        box.setCurrentIndex(2+offset)
        assert view.use_asio and view.channel.count()==count
        view.channel.setCurrentIndex(count-1)
        for lang in (1,2,0):
            w.switch_language(lang)
            assert view.channel.currentText()==f'CH {count}'
        box.setCurrentIndex(1+offset)
        assert not view.use_asio and view.channel.count()==2
        assert view.devices[1]['id']==2
    d.scan()
    assert d.audio.currentIndex()==0
    with patch.object(a,'discover',side_effect=RuntimeError('offline')):
        w.scan()
        d.scan()
        assert w.inputs.count()==4 and d.audio.count()==5
        assert not w.inputs.model().item(2).isEnabled()
    with patch('miniaudio.Devices.get_captures',side_effect=RuntimeError('offline')):
        w.scan()
        assert w.use_asio and w.channel.count()==32
    w.close()
print('Unified device selectors, backend fallback, channel switching and labels OK')
