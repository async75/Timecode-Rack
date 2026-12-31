import asio_audio
import platform
import threading
from PySide6.QtCore import Qt,QTimer
from report_mail import RECIPIENT, payload, deliver
from PySide6.QtWidgets import (QApplication,QDialog,QLabel,QPushButton,QVBoxLayout,
    QHBoxLayout,QFormLayout,QLineEdit,QSpinBox,QCheckBox,QPlainTextEdit,QMessageBox)
from tc_send import Sender,Timeline,RATES,MTC,audio,rtmidi

VERSION='0.5.0'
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
        self.setStyleSheet(STYLE.replace('Consolas','Menlo') if asio_audio.MAC else STYLE)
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
        self.use_asio=False
        self.asio_btn=button(asio_audio.BACKEND,lambda:asio_audio.select_backend(self,self.asio_btn,self.scan))
        self.asio_btn.setCheckable(True)
        self.asio_btn.setStyleSheet('QPushButton:checked{color:#ffbf69;border:1px solid #b7823c}')
        self.fields.append(self.asio_btn)
        self.audio.currentIndexChanged.connect(lambda i:asio_audio.channels(self,i-1,'output'))
        line.addWidget(self.refresh)
        line.addWidget(self.asio_btn)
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
        if not self.use_asio:self.channel.setItemText(0,t('左 / 1','Left / 1','左 / 1'))
        if not self.use_asio:self.channel.setItemText(1,t('右 / 2','Right / 2','右 / 2'))
        for box in (self.midi,self.audio):
            box.setItemText(0,t('关闭','Off','オフ'))
        self.refresh.setText(t('刷新输出','Refresh outputs','出力を更新'))
        self.go.setText(t('开始发送','Start','送信開始'))
        self.stop.setText(t('停止发送','Stop','送信停止'))
        self.note.setText(t('独立发生器，不跟随输入。LTC 只接专用线路，请勿接入音箱或耳机。开始后返回主计数器，点击「停止发送」结束。',
            'Free-running generator. Route LTC only to a dedicated line, never to speakers or headphones. The main counters show output. Click Stop TX to finish.',
            '入力には追従しません。LTC は専用回線に接続し、スピーカーやヘッドホンには送らないでください。送信開始後はメインカウンターで確認し、送信停止を押してください。'))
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
            self.channel.clear()
            if not self.use_asio:self.channel.addItems(['1','2'])
            self.devices=asio_audio.discover('output') if self.use_asio else audio.Devices().get_playbacks()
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
        if ai>=0 and self.use_asio:
            self.owner.settings.setValue('asio/output',self.audio.currentText())
            self.owner.settings.setValue('asio/outputChannel',self.channel.currentText())
        self.owner.runtime.event('TX START',mtc=mi>=0,ltc=ai>=0,rate=rate,
                                 channel=self.channel.currentIndex()+1 if ai>=0 else '-',db=self.gain.value() if ai>=0 else '-')
        for widget in self.fields+[self.go,self.refresh]:widget.setEnabled(False)
        self.stop.setEnabled(True)
        self.stop.setFocus()
        self.translate()
        self.owner.append_log('TX  ▶  '+('MTC ' if mi>=0 else '')+('LTC ' if ai>=0 else '')+self.start.text()+'  '+rate)
        self.hide()
        self.owner.raise_()
        self.owner.activateWindow()
        self.timer.start(15)
        self.update_time()

    def failure(self,exc):
        self.owner.runtime.failure('TX ERROR',exc)
        self.owner.append_log('TX  !  '+str(exc))
        QMessageBox.warning(self,self.tr3('发送失败','Output error','送信エラー'),str(exc))

    def update_time(self):
        e=self.engine
        if not e:return
        try:
            if e.error:raise RuntimeError(e.error)
            value=e.tc.at(int(e.position()*e.tc.fps))
            code='%02d:%02d:%02d:%02d'%value
            if code!=self.clock.text():self.clock.setText(code)
            self.owner.show_output(code,e.tc.rate,e.port is not None,e.device is not None)
        except Exception as exc:
            self.end()
            self.failure(exc)

    def end(self):
        if not self.engine:return
        self.timer.stop()
        self.engine.close()
        if self.engine.error:self.owner.append_log('TX  !  '+self.engine.error)
        self.engine=None
        self.owner.show_output()
        self.owner.runtime.event('TX STOP')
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


class Feedback(QDialog):
    def __init__(self,owner):
        super().__init__(owner)
        self.setStyleSheet(STYLE.replace('Consolas','Menlo') if asio_audio.MAC else STYLE)
        self.resize(570,440)
        self.lang=owner.language
        self.worker=None
        self.result=None
        t=self.local
        self.setWindowTitle(t('错误反馈','Report a bug','不具合報告'))
        layout=QVBoxLayout(self)
        warning=QLabel(t('点击发送后，回复邮箱和下方报告将通过 CueAxis 转发到 ',
            'Send forwards your reply address and the report below via CueAxis to ',
            '送信すると返信先と下記の内容が CueAxis 経由で次の宛先に届きます。')+RECIPIENT+
            t('。请勿填写密码等敏感信息。','. Do not include passwords or secrets.','。パスワード等は入力しないでください。'))
        warning.setWordWrap(True)
        warning.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(warning)
        self.reply=QLineEdit()
        self.reply.setPlaceholderText(t('你的回复邮箱（必填）','Your email for replies (required)','返信先メールアドレス（必須）'))
        layout.addWidget(self.reply)
        self.text=QPlainTextEdit()
        tx=getattr(getattr(owner,'tx_window',None),'engine',None)
        info=[f'Timecode Rack {VERSION} / {platform.system()} {platform.release()}',
              f'MTC RX: {owner.midi is not None} | LTC RX: {owner.dev is not None} | TX: {bool(tx)}']
        info+=['',t('问题描述','Problem','現象'),'',t('复现步骤','Steps to reproduce','再現手順'),'',t('预期结果','Expected result','期待する結果'),'',t('实际结果 / 错误提示','Actual result / error','実際の結果 / エラー'),'']
        self.template='\n'.join(info)
        self.text.setPlainText(self.template)
        layout.addWidget(self.text,1)
        self.attach=QCheckBox(t('附带运行日志（本次最多 300 条）','Attach session log (up to 300 events)','実行ログを添付（最大 300 件）'))
        self.attach.setChecked(True)
        self.preview=QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMaximumHeight(135)
        self.refresh_btn=button(t('刷新预览','Refresh preview','プレビュー更新'),self.refresh_log)
        options=QHBoxLayout()
        options.addWidget(self.attach)
        options.addStretch()
        options.addWidget(self.refresh_btn)
        layout.addLayout(options)
        layout.addWidget(self.preview)
        self.attach.toggled.connect(self.preview.setVisible)
        self.attach.toggled.connect(self.refresh_btn.setEnabled)
        self.resize(590,600)
        self.refresh_log()
        self.status=QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        line=QHBoxLayout()
        layout.addLayout(line)
        self.copy_btn=button(t('复制报告','Copy report','コピー'),self.copy)
        self.send_btn=button(t('发送邮件','Send email','メール送信'),self.submit)
        line.addWidget(self.copy_btn)
        line.addStretch()
        line.addWidget(self.send_btn)
        line.addWidget(button(t('关闭','Close','閉じる'),self.reject))
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.check)

    def local(self,*args):
        return args[self.lang]

    def refresh_log(self):
        self.preview.setPlainText(self.parent().runtime.snapshot(self.parent(),VERSION))

    def copy(self):
        QApplication.clipboard().setText(self.text.toPlainText())
        self.copy_btn.setText(self.local('已复制','Copied','コピー済み'))

    def submit(self):
        if self.worker or not self.send_btn.isEnabled():return
        t=self.local
        report=self.text.toPlainText()
        try:
            log=self.preview.toPlainText() if self.attach.isChecked() else ''
            data=payload(self.reply.text(),report,VERSION,log)
        except ValueError as exc:
            self.status.setText(t('请填写有效的回复邮箱。','Enter a valid email address.','有効なメールアドレスを入力してください。') if str(exc)=='reply' else
                t('报告长度应为 1～4000 字。','Use 1–4000 characters.','1～4000 文字で入力してください。'))
            return
        if report.strip()==self.template.strip():
            self.status.setText(t('请先填写问题描述。','Please describe the problem.','現象を入力してください。'))
            return
        self.send_btn.setEnabled(False)
        self.attach.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.reply.setReadOnly(True)
        self.text.setReadOnly(True)
        self.status.setText(t('发送中…','Sending…','送信中…'))
        self.result=None
        def run():
            try:self.result=deliver(data)
            except Exception:self.result='unknown'
        self.worker=threading.Thread(target=run,daemon=True)
        self.worker.start()
        self.timer.start(150)

    def check(self):
        if not self.worker or self.worker.is_alive():return
        self.timer.stop()
        self.worker=None
        t=self.local
        messages={
            'sent':t('邮件服务器已接收，谢谢反馈。','Mail server accepted your report. Thank you.','メールサーバーが受け付けました。'),
            'unknown':t('未能确认投递，请勿重复发送。','Delivery unconfirmed. Please do not resend.','送信結果は不明です。再送しないでください。'),
            'limited':t('请求过于频繁，请稍后再试。','Rate limit reached. Try later.','時間をおいて再試行してください。'),
            'failed':t('发送失败。可复制报告发至 ','Delivery failed. Copy the report and email it to ','送信失敗。コピーして次の宛先に送信してください。')+RECIPIENT}
        self.status.setText(messages[self.result])
        if self.result in ('failed','limited'):
            self.reply.setReadOnly(False)
            self.text.setReadOnly(False)
            self.send_btn.setEnabled(True)
            self.attach.setEnabled(True)
            self.refresh_btn.setEnabled(self.attach.isChecked())


def feedback(owner):
    old=getattr(owner,'report_dialog',None)
    if old is None or (not old.isVisible() and not old.worker and old.result in (None,'sent','unknown')):
        if old:old.deleteLater()
        owner.report_dialog=Feedback(owner)
    dialog=owner.report_dialog
    dialog.showNormal()
    dialog.raise_()
    dialog.activateWindow()

