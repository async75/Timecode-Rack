"""Editable show order and local show files. Never persist permission to transmit."""
import json
from pathlib import Path
from PySide6.QtCore import Qt, QEvent, QSaveFile, QIODevice
from rack_messages import QMessageBox, DIALOG_STYLE
from PySide6.QtWidgets import (QApplication,QWidget,QTreeWidget,QTreeWidgetItem,
    QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QHeaderView,QAbstractItemView,
    QDialog,QFormLayout,QDialogButtonBox,QLineEdit,QFileDialog)
from tc_send import Program,Timeline,RATES



class CueTree(QTreeWidget):
    def dropEvent(self,event):
        # Only flat, internal moves. Refresh after Qt has completed the drop.
        if event.source() is not self:
            event.ignore()
            return
        super().dropEvent(event)
        if event.isAccepted():
            self.panel.changed()


class CueList(QWidget):
    def __init__(self, output):
        super().__init__(output)
        self.d = output
        self.t = output.tr3
        self.approved = None
        self.running = None
        self.finished = False
        self.loading = False
        self.held = False
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        line=QHBoxLayout()
        layout.addLayout(line)
        from monitor_panel import Selector
        self.mode=Selector()
        self.mode.addItems(['',''])
        self.mode.currentIndexChanged.connect(self.changed)
        line.addWidget(self.mode)
        line.addStretch()
        self.buttons=[]
        for action in (self.add,self.edit,lambda:self.move_row(-1),lambda:self.move_row(1),
                       self.remove,self.rewind,self.load,self.save):
            b=QPushButton()
            b.setAutoDefault(False)
            b.clicked.connect(action)
            line.addWidget(b)
            self.buttons.append(b)
        self.tree=tree=CueTree()
        tree.panel=self
        tree.setColumnCount(4)
        tree.setRootIsDecorated(False)
        tree.setMinimumHeight(170)
        tree.setDragDropMode(QAbstractItemView.InternalMove)
        tree.setDefaultDropAction(Qt.MoveAction)
        tree.setSelectionMode(QAbstractItemView.SingleSelection)
        tree.setStyleSheet('QTreeWidget{background:#161819;color:#eee;border:1px solid #555;outline:none} QTreeWidget::item{height:25px} QTreeWidget::item:selected{background:#55432d;color:#ffca80} QHeaderView::section{background:#343638;color:#ccc;padding:4px;border:0}')
        tree.header().setStretchLastSection(False)
        tree.header().setSectionResizeMode(1,QHeaderView.Stretch)
        for col,width in [(0,50),(2,141),(3,141)]:tree.setColumnWidth(col,width)
        tree.itemDoubleClicked.connect(self.edit)
        tree.currentItemChanged.connect(self.selected)
        layout.addWidget(tree)
        from PySide6.QtWidgets import QSizePolicy
        self.status=QLabel()
        self.status.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setStyleSheet('color:#ffc16b')
        layout.addWidget(self.status)
        output.rate.currentIndexChanged.connect(self.changed)
        output.audio.currentIndexChanged.connect(self.disarm)
        output.channel.currentIndexChanged.connect(self.disarm)
        output.gain.valueChanged.connect(self.disarm)
        self.restore()
        QApplication.instance().installEventFilter(self)

    def disarm(self,*args):
        self.approved=None

    def translate(self):
        t=self.t
        self.mode.setItemText(0,t('手动 · 空格','Manual · Space','手動 · スペース'))
        self.mode.setItemText(1,t('自动连播','Auto follow','自動連続再生'))
        self.tree.setHeaderLabels(['#',t('节目名称','Cue','番組名'),t('起始码','In','開始'),t('结束码（不含）','Out (exclusive)','終了（含まず）')])
        for b,s in zip(self.buttons,[('新增','Add','追加'),('编辑','Edit','編集'),('↑',)*3,('↓',)*3,
                ('删除','Delete','削除'),('回到首条','Top','先頭'),('打开','Open','開く'),('保存','Save','保存')]):
            b.setText(t(*s))
        self.hint()

    def index(self):
        return self.tree.indexOfTopLevelItem(self.tree.currentItem())

    def rows(self):
        return [[self.tree.topLevelItem(i).text(j) for j in (1,2,3)]
                for i in range(self.tree.topLevelItemCount())]

    def select(self,i):
        item=self.tree.topLevelItem(i)
        if item:
            self.tree.setCurrentItem(item)
            self.tree.scrollToItem(item)

    def selected(self,*args):
        if self.running is None:
            self.finished=False
            self.hint()

    def names(self,i):
        name=self.tree.topLevelItem(i).text(1)[:20]
        nxt=self.tree.topLevelItem(i+1)
        if nxt:
            name+='     /     '+self.t('下一条','Next','次へ')+f'  {i+2}  '+nxt.text(1)[:20]
        return name

    def playing(self,i):
        if i<0:return
        self.status.setText(self.t('播放中','Playing','再生中')+f'  {i+1} / {self.tree.topLevelItemCount()}    '+self.names(i))

    def hint(self):
        t=self.t
        i=self.index()
        if self.running is not None:return
        if self.finished:
            text=t('节目表已结束，点击「回到首条」重新准备。','End of list. Click Top to reset.','終了しました。「先頭」でリセット。')
        elif i<0:
            text=t('点击「新增」建立节目表，拖动行可调整顺序。','Add cues, then drag rows to reorder.','追加後、行をドラッグして並べ替えます。')
        else:
            text=t('待播','Ready','待機')+f'  {i+1} / {self.tree.topLevelItemCount()}   ·   '+self.names(i)
            if not self.mode.currentIndex():text+=t('    空格播放 / 切下一条','    Space to play / advance','    スペースで再生 / 次へ')
        self.status.setText(text)
        if self.d.program.isChecked() and not self.finished and i>=0:
            self.d.clock.setText(self.tree.currentItem().text(2))

    def changed(self,*args):
        if self.loading:return
        self.finished=False
        self.disarm()
        for i in range(self.tree.topLevelItemCount()):self.tree.topLevelItem(i).setText(0,str(i+1))
        self.hint()
        if self.d.program.isChecked():self.persist()

    def data(self):
        return json.dumps(dict(version=1,rate=self.d.rate.currentText(),auto=bool(self.mode.currentIndex()),cues=self.rows()),ensure_ascii=False,indent=2)

    def persist(self):
        self.d.owner.settings.setValue('show/v1',self.data())

    def restore(self):
        raw=self.d.owner.settings.value('show/v1','')
        if raw:
            try:self.replace(raw)
            except (ValueError,TypeError,KeyError,AttributeError):pass

    def replace(self,raw):
        data=json.loads(raw)
        rows=data['cues']
        if (data['version']!=1 or data['rate'] not in RATES or type(data['auto'])!=bool
            or not isinstance(rows,list) or not all(isinstance(r,list) and len(r)==3 and
            all(isinstance(s,str) for s in r) for r in rows)):raise ValueError('Invalid show file')
        if rows:Program(rows,data['rate'])
        self.loading=True
        self.tree.clear()
        self.d.rate.setCurrentText(data['rate'])
        self.mode.setCurrentIndex(int(data['auto']))
        for row in rows:self.insert(row)
        self.loading=False
        self.rewind()
        self.changed()

    def insert(self,row):
        item=QTreeWidgetItem(['',*row])
        item.setFlags(item.flags() & ~Qt.ItemIsDropEnabled)
        self.tree.addTopLevelItem(item)
        return item

    def add(self):self.editor(None)
    def edit(self,*args):
        if self.running is None and self.tree.currentItem():self.editor(self.tree.currentItem())

    def editor(self,item):
        t=self.t
        dlg=QDialog(self)
        # The editor can be opened from the deck or the output dialog.
        # Own its palette so moving the cue widget never changes contrast.
        dlg.setObjectName('cueEditor')
        dlg.setStyleSheet(DIALOG_STYLE)
        dlg.setWindowTitle(t('节目','Cue','番組')+'   ·   '+self.d.rate.currentText()+' FPS')
        form=QFormLayout(dlg)
        form.setContentsMargins(16,16,16,14)
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(14)
        n=self.tree.topLevelItemCount()
        start=self.tree.topLevelItem(n-1).text(3) if n else '01:00:00:00'
        try:tc=Timeline(start,self.d.rate.currentText())
        except ValueError:
            start='01:00:00:00'
            tc=Timeline(start,self.d.rate.currentText())
        values=[item.text(i) for i in (1,2,3)] if item else [t('节目','Cue','番組')+f' {n+1}',start,'%02d:%02d:%02d:%02d'%tc.at(round(60*tc.fps))]
        fields=[]
        for i,value in enumerate(values):
            entry=QLineEdit()
            if i:entry.setInputMask('99:99:99:99;_')
            entry.setText(value)
            entry.setMinimumWidth(230)
            fields.append(entry)
            form.addRow(self.tree.headerItem().text(i+1),entry)
        fields[0].selectAll()
        form.addRow(QLabel(t('结束码不播放。例：00:00:00:00 到 00:00:10:00 播放 10 秒。','Playback stops before the Out frame.','終了フレームの直前で停止します。')))
        ok=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        ok.button(QDialogButtonBox.Ok).setText(t('确定','OK','確定'))
        ok.button(QDialogButtonBox.Cancel).setText(t('取消','Cancel','キャンセル'))
        form.addRow(ok)
        ok.accepted.connect(dlg.accept)
        ok.rejected.connect(dlg.reject)
        while dlg.exec():
            row=[x.text().strip() for x in fields]
            try:
                if not row[0]:raise ValueError(self.tree.headerItem().text(1))
                Program([row],self.d.rate.currentText())
            except ValueError as exc:
                QMessageBox.warning(dlg,'IN / OUT',str(exc))
                continue
            if item:
                for j,s in enumerate(row,1):item.setText(j,s)
            else:self.insert(row)
            if not item and not n:self.select(0)
            self.changed()
            self.tree.setFocus()
            break
        dlg.deleteLater()

    def move_row(self,offset):
        i=self.index()
        if i<0 or not 0<=i+offset<self.tree.topLevelItemCount():return
        item=self.tree.takeTopLevelItem(i)
        self.tree.insertTopLevelItem(i+offset,item)
        self.select(i+offset)
        self.changed()

    def remove(self):
        if self.index()>=0:
            self.tree.takeTopLevelItem(self.index())
            self.changed()

    def rewind(self):
        self.finished=False
        self.disarm()
        self.select(0)
        self.hint()

    def load(self):
        path,_=QFileDialog.getOpenFileName(self,self.buttons[6].text(),'','Timecode Rack (*.json)')
        if not path:return
        try:self.replace(Path(path).read_text('utf-8-sig'))
        except Exception as exc:QMessageBox.warning(self,'Timecode Rack',str(exc))

    def save(self):
        path,_=QFileDialog.getSaveFileName(self,self.buttons[7].text(),'show.json','Timecode Rack (*.json)')
        if not path:return
        try:
            Program(self.rows(),self.d.rate.currentText())
            f=QSaveFile(path)
            data=self.data().encode()
            if not f.open(QIODevice.WriteOnly) or f.write(data)!=len(data) or not f.commit():raise OSError(f.errorString())
        except Exception as exc:QMessageBox.warning(self,'Timecode Rack',str(exc))

    def eventFilter(self,obj,event):
        if event.type()==QEvent.ApplicationDeactivate:
            self.held=False
        if event.type() not in (QEvent.KeyPress,QEvent.KeyRelease) or event.key()!=Qt.Key_Space:return False
        if event.type()==QEvent.KeyRelease:
            if not event.isAutoRepeat():self.held=False
            return False
        if self.mode.currentIndex() or event.modifiers()!=Qt.NoModifier:return False
        # Fullscreen hides the footer but keeps the selected cue deck armed.
        owner=self.d.owner
        fullscreen_deck=(owner.focus_btn.isChecked() and owner.deck_btn.isChecked()
                         and owner.deck.panel is self.d and owner.footer.currentWidget() is owner.deck)
        if not self.isVisible() and not fullscreen_deck:return False
        app=QApplication.instance()
        if app.activeModalWidget() or app.activePopupWidget() or app.activeWindow() not in (self.d,self.d.owner):return False
        if isinstance(app.focusWidget(),QLineEdit) or self.d.gain.hasFocus():return False
        if not self.held and not event.isAutoRepeat():
            self.held=True
            self.d.advance()
        return True

    def lock(self,on):
        for widget in self.buttons+[self.mode]:widget.setEnabled(not on)
        self.tree.setDragEnabled(not on)
        self.tree.setAcceptDrops(not on)
        self.tree.setAttribute(Qt.WA_TransparentForMouseEvents,on)
        self.tree.setFocusPolicy(Qt.NoFocus if on else Qt.StrongFocus)

