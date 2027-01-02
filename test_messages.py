import tempfile,os
from unittest.mock import patch
from PySide6.QtCore import Qt,QSettings
from PySide6.QtWidgets import QApplication,QLabel
from PySide6.QtGui import QPalette
from rack_messages import QMessageBox as Box
import mtc_monitor as m
app=QApplication([])
tmp=tempfile.TemporaryDirectory()
m.QSettings=lambda *a:QSettings(tmp.name+'/prefs.ini',QSettings.Format.IniFormat)
m.Monitor.auto_connect=lambda s:None
m.Monitor.refresh=lambda s:None
m.Monitor.scan=lambda s:None
w=m.Monitor()
w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
with patch('rack_dialogs.audio.Devices.get_playbacks',return_value=[]),patch('rack_dialogs.rtmidi.MidiOut') as midi:
    midi.return_value.get_ports.return_value=[]
    w.deck_btn.click()
d=w.tx_window
c=d.cues
c.insert(['Demo','01:00:00:00','01:01:00:00'])
c.changed()
c.rewind()
seen=[]
def inspect(box):
    box.setAttribute(Qt.WA_DontShowOnScreen)
    box.show()
    app.processEvents()
    snap=box.grab()
    assert snap.toImage().pixelColor(5,5).lightness()<65
    label=next(x for x in box.findChildren(QLabel) if x.text()==box.text())
    assert label.palette().color(QPalette.WindowText).lightness()>190
    if box.button(Box.Ok):
        assert box.button(Box.Ok).text()==['确定','OK','確定'][i]
        if not i and not seen and os.getenv('PREVIEW'):snap.save('../warning072.png')
        box.button(Box.Ok).click()
    else:
        assert box.defaultButton()==box.button(Box.No)
        assert box.button(Box.Yes).text()==['是','Yes','はい'][i]
        box.button(choice).click()
    seen.append(box.text())
with patch.object(Box,'exec',inspect):
    for i in (0,1,2):
        w.switch_language(i)
        d.begin()
        Box.warning(c,'IN / OUT','OUT > IN')
        for choice in (Box.Yes,Box.No):
            assert Box.question(d,'LTC','LTC',Box.Yes|Box.No,Box.No)==choice
assert len(seen)==12 and 'MTC' in seen[0] and 'LTC' in seen[0], seen
w.close()
print('12 message checks passed')

