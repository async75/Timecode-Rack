"""Main-window cue deck. Share the sender, routing widgets and cue model."""
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,
                               QPushButton,QFormLayout)
from PySide6.QtCore import Qt


class Deck(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner=owner
        self.panel=None
        self.setObjectName('cueDeck')
        self.setStyleSheet('#cueDeck{background:#232527} QSpinBox{background:#151719;color:#ffc16b;padding:4px}')
        self.body=QVBoxLayout(self)
        self.body.setContentsMargins(10,6,10,6)
        self.body.setSpacing(5)
        self.route=QHBoxLayout()
        self.body.addLayout(self.route)
        self.play=QPushButton()
        self.play.setStyleSheet('QPushButton:enabled{border:1px solid #c2924d;color:#ffc36b;font-weight:bold}')
        self.play.clicked.connect(self.trigger)
        self.stop=QPushButton()
        self.stop.clicked.connect(lambda:self.panel.end())
        self.routeLabels=[]

    def attach(self,d):
        if self.panel is d:return
        self.panel=d
        d.hide()
        d.program.setChecked(True)
        d.cues.disarm()
        d.cues.held=False
        self.body.addWidget(d.cues,1)
        self.owner.transport_bar.insertWidget(2,d.cues.status,10)
        d.cues.tree.setMinimumHeight(135)
        d.cues.show()
        for i,control in enumerate((d.rate,d.midi,d.audio,d.channel,d.gain),1):
            if i<=3:
                label=QLabel(('FPS','MTC','LTC')[i-1])
                self.routeLabels.append(label)
                self.route.addWidget(label)
            if control in (d.audio,d.midi):
                control.setMinimumContentsLength(6)
                control.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                control.setToolTip(control.currentText())
            self.route.addWidget(control,1 if i in (2,3) else 0)
            control.show()
        for control in (d.refresh,self.play,self.stop):
            self.route.addWidget(control)
            control.show()
        if not hasattr(d,'deckLinked'):
            d.deckLinked=True
            for box in (d.midi,d.audio):box.currentTextChanged.connect(box.setToolTip)
            d.cues.mode.currentIndexChanged.connect(self.sync)
            d.cues.tree.currentItemChanged.connect(self.sync)
        d.translate()
        self.sync()

    def detach(self):
        d=self.panel
        if d is None or d.engine:return
        self.panel=None
        for label in self.routeLabels:
            self.route.removeWidget(label)
            label.deleteLater()
        self.routeLabels=[]
        for control in (self.play,self.stop):
            self.route.removeWidget(control)
            control.hide()
        for i,control in enumerate((d.rate,d.midi,d.audio,d.channel,d.gain),1):
            d.form.setWidget(i,QFormLayout.FieldRole,control)
            control.show()
        d.line.insertWidget(1,d.refresh)
        d.cues.layout().addWidget(d.cues.status)
        d.layout().insertWidget(2,d.cues)
        d.program.setChecked(False)
        d.toggle_program()

    def trigger(self):
        d=self.panel
        if not d:return
        if d.engine:d.advance()
        else:d.begin()

    def sync(self,*args):
        d=self.panel
        if not d:return
        t=d.tr3
        active=d.engine is not None
        automatic=bool(d.cues.mode.currentIndex())
        self.play.setEnabled(not active or not automatic)
        self.play.setText(t('下一条','Next','次へ') if active else t('播放','Play','再生'))
        if automatic and active:self.play.setText(t("连播中","Playing","再生中"))
        if active and not automatic and d.cue_index+1>=d.cues.tree.topLevelItemCount():
            self.play.setText(t('结束','Finish','終了'))
        self.stop.setEnabled(active)
        self.stop.setText(t('停止','Stop','停止'))
        d.refresh.setText(t('刷新','Refresh','更新'))
        d.cues.hint()
        if active:d.cues.playing(d.cue_index)
        self.owner.tx_btn.setVisible(not self.owner.deck_btn.isChecked())
        self.owner.deck_btn.setEnabled(not active or d.program.isChecked())

def show_deck(w,on):
    from rack_dialogs import Output
    if on:
        if not hasattr(w,'tx_window'):w.tx_window=Output(w)
        d=w.tx_window
        if d.engine and not d.program.isChecked():
            w.deck_btn.setChecked(False)
            return
        w.deck.attach(d)
        w.deck.sync()
    w.footer.setCurrentIndex(int(on))
    if w.deck.panel:w.deck.panel.cues.status.setVisible(on)
    for item in w.log_actions:item.setVisible(not on)
    w.tx_btn.setVisible(not on)
    if on:
        w.raise_()
        w.activateWindow()
        w.tx_window.cues.tree.setFocus()
    else:
        w.deck_btn.setFocus()

