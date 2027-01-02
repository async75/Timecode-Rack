"""Render both cue editors without starting live input or output."""
import tempfile,os
from unittest.mock import patch
from PySide6.QtCore import Qt,QSettings
from PySide6.QtWidgets import QApplication,QDialog,QDialogButtonBox,QLineEdit
from PySide6.QtGui import QPalette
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
c=w.tx_window.cues
def check(d):
    d.setAttribute(Qt.WA_DontShowOnScreen)
    d.show()
    app.processEvents()
    fields=d.findChildren(QLineEdit)
    assert len(fields)==3
    buttons=d.findChild(QDialogButtonBox)
    assert buttons.button(QDialogButtonBox.Cancel).text()==['取消','Cancel','キャンセル'][w.language]
    for f in fields:
        assert f.palette().color(QPalette.Base).lightness()<60
        assert f.palette().color(QPalette.Text).lightness()>130
    fields[2].setFocus()
    fields[0].deselect()
    snap=d.grab()
    assert snap.toImage().pixelColor(4,4).lightness()<65
    if os.getenv('PREVIEW') and not w.language:snap.save('../editor071.png')
    d.hide()
    return QDialog.Accepted
with patch.object(QDialog,'exec',check):
    for i in (0,1,2):
        w.switch_language(i)
        c.add()
        c.edit()
        assert len(c.rows())==i+1
w.close()
print('Add/edit contrast and buttons passed in all 3 languages')
