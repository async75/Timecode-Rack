import platform
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication,QDialog,QLabel,QPushButton,QVBoxLayout,
    QHBoxLayout,QFormLayout,QLineEdit,QSpinBox,QPlainTextEdit,QMessageBox)
from tc_send import Sender,Timeline,RATES,MTC,audio,rtmidi

VERSION='0.2.0'
ISSUES='https://github.com/async75/Timecode-Rack/issues/new'
STYLE="""
QDialog{background:#242526}
QLineEdit,QSpinBox{background:#111314;color:#ffc16b;padding:5px;border:1px solid #494a48}
QLabel#readout{background:#101111;color:#ffb845;font:bold 34px Consolas;padding:10px}
QPushButton#stop{color:#ffbf69;border:1px solid #b7823c}
"""

def button(text,fn):
    b=QPushButton(text)
    b.setAutoDefault(False)
    b.clicked.connect(fn)
    return b

class Output(QDialog):
    def __init__(self,owner):
        super().__init__(owner)
        self.owner=owner
        self.engine=None
        self.setStyleSheet(STYLE)
        self.resize(530,420)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        layout.setSpacing(12)
        self.clock=QLabel('01:00:00:00')
        self.clock.setObjectName('readout')
        self.clock.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.clock)
        form=QFormLayout()
        layout.addLayout(form)
        from monitor_panel import Selector
        self.fields=[]
        self.labels=[]
        for name,widget in [('start',QLineEdit('01:00:00:00')),('rate',Selector()),
                            ('midi',Selector()),('audio',Selector()),
                            ('channel',Selector()),('gain',QSpinBox())]:
            setattr(self,name,widget)
            label=QLabel()
            self.labels.append(label)
            self.fields.append(widget)
            form.addRow(label,widget)
        self.start.setInputMask('99:99:99:99;_')
        self.start.setText('01:00:00:00')
        self.start.textChanged.connect(self.clock.setText)
        self.rate.addItems(list(RATES))
        self.rate.setCurrentText('25')
        self.channel.addItems(['1','2'])
        self.gain.setRange(-48,-6)
        self.gain.setValue(-24)
        self.gain.setSuffix(' dBFS')
        self.note=QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        line=QHBoxLayout()
        layout.addLayout(line)
        self.refresh=button('',self.scan)
        self.go=button('',self.begin)
        self.stop=button('',self.end)
        self.stop.setObjectName('stop')
        self.stop.setEnabled(False)
        line.addWidget(self.refresh)
        line.addStretch()
        line.addWidget(self.go)
        line.addWidget(self.stop)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.scan()

    def tr3(self,*strings):
        return strings[self.owner.language]

    def translate(self):
        t=self.tr3
        self.setWindowTitle(t('时间码发送','Timecode output','タイムコード送信'))
        for label,values in zip(self.labels,[
            ('起始时间码','Start timecode','開始タイムコード'),('帧率','Frame rate','フレームレート'),
            ('MTC 输出','MTC output','MTC 出力'),('LTC 输出','LTC output','LTC 出力'),
            ('声道','Channel','チャンネル'),('输出电平','Output level','出力レベル')]):
            label.setText(t(*values))
        self.channel.setItemText(0,t('左 / 1','Left / 1','左 / 1'))
        self.channel.setItemText(1,t('右 / 2','Right / 2','右 / 2'))
        for box in (self.midi,self.audio):
            box.setItemText(0,t('关闭','Off','オフ'))
        self.refresh.setText(t('刷新输出','Refresh outputs','出力を更新'))
        self.go.setText(t('开始发送','Start','送信開始'))
        self.stop.setText(t('停止发送','Stop','送信停止'))
        self.note.setText(t('独立发生器，不跟随输入。LTC 只接专用线路，请勿接入音箱或耳机。关闭本窗口将停止发送。',
            'Free-running generator. Route LTC only to a dedicated line, never to speakers or headphones. Closing this window stops output.',
            '入力には追従しません。LTC は専用回線に接続し、スピーカーやヘッドホンには送らないでください。閉じると送信を停止します。'))
        self.owner.tx_btn.setText('停止发送' if self.engine else '发送')
        self.owner.tx_btn.setStyleSheet('color:#ffbf69;border:1px solid #b7823c' if self.engine else '')
        self.owner.setWindowTitle('Timecode Rack '+VERSION+'  |  MTC + LTC'+('  |  TX ON' if self.engine else ''))

    def scan(self):
        self.devices=[]
        errors=[]
        for box in (self.midi,self.audio):
            box.clear()
            box.addItem('Off')
        try:
            self.midi.addItems(rtmidi.MidiOut().get_ports())
        except Exception as exc:
            errors.append(str(exc))
        try:
            self.devices=audio.Devices().get_playbacks()
            self.audio.addItems([d['name'] for d in self.devices])
        except Exception as exc:
            errors.append(str(exc))
        self.translate()
        if errors:self.owner.append_log('TX  '+' / '.join(errors))

    def begin(self):
        if self.engine:return
        t=self.tr3
        mi=self.midi.currentIndex()-1
        ai=self.audio.currentIndex()-1
        rate=self.rate.currentText()
        try:
            if mi<0 and ai<0:
                raise ValueError(t('请选择 MTC 或 LTC 输出。','Choose an MTC or LTC output.','MTC または LTC 出力を選択してください。'))
            if mi>=0 and rate not in MTC:
                raise ValueError(t('MTC 仅支持 ','MTC supports only ','MTC 対応レート：')+', '.join(MTC))
            tc=Timeline(self.start.text(),rate)
            if ai>=0:
                route=f"{self.audio.currentText()}\n{self.channel.currentText()}   {self.gain.text()}"
                prompt=t('确认只接到 LTC 专用线路，未接入监听或扩声系统？',
                         'Confirm this is a dedicated LTC line with no speakers or headphones connected.',
                         'モニターや PA に接続されていない LTC 専用回線ですか？')
                if QMessageBox.question(self,'LTC',route+'\n\n'+prompt,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
                    return
            engine=Sender(tc)
            engine.start((mi,self.midi.currentText()) if mi>=0 else None,
                         self.devices[ai] if ai>=0 else None,self.channel.currentIndex(),self.gain.value())
        except Exception as exc:
            self.failure(exc)
            return
        self.engine=engine
        for widget in self.fields+[self.go,self.refresh]:widget.setEnabled(False)
        self.stop.setEnabled(True)
        self.stop.setFocus()
        self.translate()
        self.owner.append_log('TX  ▶  '+('MTC ' if mi>=0 else '')+('LTC ' if ai>=0 else '')+self.start.text()+'  '+rate)
        self.timer.start(20)
        self.update_time()

    def failure(self,exc):
        self.owner.append_log('TX  !  '+str(exc))
        QMessageBox.warning(self,self.tr3('发送失败','Output error','送信エラー'),str(exc))

    def update_time(self):
        e=self.engine
        if not e:return
        try:
            if e.error:raise RuntimeError(e.error)
            value=e.tc.at(int(e.position()*e.tc.fps))
            self.clock.setText('%02d:%02d:%02d:%02d'%value)
        except Exception as exc:
            self.end()
            self.failure(exc)

    def end(self):
        if not self.engine:return
        self.timer.stop()
        self.engine.close()
        if self.engine.error:self.owner.append_log('TX  !  '+self.engine.error)
        self.engine=None
        self.owner.append_log('TX  ■')
        for widget in self.fields+[self.go,self.refresh]:widget.setEnabled(True)
        self.stop.setEnabled(False)
        self.translate()

    def done(self,result):
        self.end()
        super().done(result)

    def closeEvent(self,event):
        self.end()
        super().closeEvent(event)


def output(owner):
    if not hasattr(owner,'tx_window'):owner.tx_window=Output(owner)
    win=owner.tx_window
    if win.engine:
        win.end()
        return
    win.translate()
    win.showNormal()
    win.raise_()
    win.activateWindow()


def feedback(owner):
    t=lambda *a:a[owner.language]
    dialog=QDialog(owner)
    dialog.setStyleSheet(STYLE)
    dialog.setWindowTitle(t('错误反馈','Report a bug','不具合報告'))
    dialog.resize(560,390)
    layout=QVBoxLayout(dialog)
    warning=QLabel(t('报告只保存在此窗口。复制后可粘贴到 GitHub，提交后内容将公开。请先删除隐私信息。',
        'Copy the report and paste it into GitHub. Submitted issues are public. Remove private details first.',
        'レポートをコピーし GitHub に貼り付けてください。投稿内容は公開されます。個人情報を削除してください。'))
    warning.setWordWrap(True)
    layout.addWidget(warning)
    text=QPlainTextEdit()
    tx=getattr(getattr(owner,'tx_window',None),'engine',None)
    info=[f'Timecode Rack {VERSION} / {platform.system()} {platform.release()}',
          f'MTC RX: {owner.midi is not None} | LTC RX: {owner.dev is not None} | TX: {bool(tx)}']
    info+=['',t('问题描述','Problem','現象'),'',t('复现步骤','Steps to reproduce','再現手順'),'',t('预期结果','Expected result','期待する結果'),'',t('实际结果 / 错误提示','Actual result / error','実際の結果 / エラー'),'']
    text.setPlainText('\n'.join(info))
    layout.addWidget(text)
    line=QHBoxLayout()
    layout.addLayout(line)
    def copy():
        QApplication.clipboard().setText(text.toPlainText())
        copy_btn.setText(t('已复制','Copied','コピー済み'))
    def open_page():
        if not QDesktopServices.openUrl(QUrl(ISSUES)):
            QMessageBox.information(dialog,'GitHub',ISSUES)
    copy_btn=button(t('复制报告','Copy report','コピー'),copy)
    line.addWidget(copy_btn)
    line.addWidget(button(t('打开 GitHub 反馈页','Open GitHub Issues','GitHub を開く'),open_page))
    line.addStretch()
    line.addWidget(button(t('关闭','Close','閉じる'),dialog.reject))
    dialog.exec()

