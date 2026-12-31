import mtc_monitor as mod
from mtc_monitor import *
from tempfile import TemporaryDirectory
app=QApplication([])
tmp=TemporaryDirectory()
mod.QSettings=lambda *args:QSettings(tmp.name+'/prefs.ini',QSettings.Format.IniFormat)
Monitor.auto_connect=lambda self:None
w=Monitor()
w.show()
w.channel.setCurrentIndex(1)
w.append_log('LTC   码值跳变   00:00:00:04')
w.midi=object()
w.show_mtc(time.monotonic(),1,2,3,4,'25',1)
for i in [1,2,0,2]:
    w.languages.setCurrentIndex(i)
    w.poll()
    app.processEvents()
    print(w.status.text(),w.hint.text(),w.lstate.text(),w.log.toPlainText(),w.channel.currentText(),w.width())
    assert w.channel.currentIndex()==1 and w.mode.currentIndex()==0 and w.midi
    assert w.connect_btn.text()==['开始监听','Start MTC','MTC 開始'][i]
w.midi=None
w.close()
v=Monitor()
assert v.language==2 and v.mode.currentText()=='自動'
v.close()
print('OK')
