import asio_audio
from PySide6.QtWidgets import (QFrame,QVBoxLayout,QHBoxLayout,QComboBox,QPlainTextEdit,
    QProgressBar,QSizePolicy,QWidget)
from PySide6.QtGui import QPainter,QColor,QFont,QIcon,QPixmap,QPen,QShortcut,QKeySequence
from PySide6.QtCore import Qt,QTimer,QSize,QRectF,QTime
from rack_dialogs import output, feedback, VERSION
from monitor_languages import QLabel,QPushButton,LANGS

STYLE="""
QWidget {color:#e0e0df;font:13px 'Microsoft YaHei UI'}
QWidget#console {background:#202122}
QLabel {background:transparent;color:#bfbfbc}
QLabel#name {font:bold 19px 'Segoe UI';color:#f0f0ed}
QLabel#meta {font:13px Consolas;color:#b9bab9}
QLabel#small {font:12px 'Microsoft YaHei UI'}
QWidget#strip {background:#303132;border-top:1px solid #4b4c4d;border-bottom:1px solid #151616}
QPushButton,QComboBox {background:#3c3d3f;border:1px solid #18191a;border-top-color:#545557;border-radius:2px;padding:0 10px;min-height:27px}
QComboBox {background:#1b1c1e;border:1px solid #151516;border-bottom-color:#535455;padding-right:23px}
QComboBox::drop-down {width:24px;border:none}
QComboBox QAbstractItemView {background:#292a2c;selection-background-color:#56534b;color:white;outline:none}
QPushButton:hover,QComboBox:hover {background:#505153}
QPushButton:pressed,QPushButton:checked {background:#171819;color:#ffbf61}
QComboBox:disabled {color:#a1a1a0}
QPlainTextEdit {background:#151617;border:none;padding:6px;font:13px Consolas;color:#c2c4c5;selection-background-color:#534a3c}
QScrollBar:vertical {background:#202122;width:10px}
QScrollBar::handle:vertical {background:#525354;min-height:22px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
"""
from PySide6.QtGui import QPolygonF
from PySide6.QtCore import QPointF

class Display(QLabel):
    segments=('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg')
    def __init__(self,color):
        super().__init__('--:--:--:--')
        self.setEnabled(False)
        self.setMinimumSize(340,130)
        self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Expanding)
    def mouseDoubleClickEvent(self,event):
        self.window().focus_btn.toggle()
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor('#101111'))
        value,_,rate=self.text().partition('   ')
        if '冲突' in self.source:value='--:--:--:--'
        scale=min((self.width()-32)/605,(self.height()-42)/92)
        p.translate((self.width()-605*scale)/2,(self.height()-92*scale)/2)
        p.scale(scale,scale)
        lit=QColor('#ffbe55' if self.isEnabled() else '#918775')
        dim=QColor('#231f19')
        p.setPen(Qt.PenStyle.NoPen)
        x=0
        for ch in value:
            if ch==':':
                p.setBrush(lit)
                for y in (26,66):p.drawRect(QRectF(x+4,y-4,8,8))
                x+=23
                continue
            active=self.segments[int(ch)] if ch.isdigit() else 'g'
            for key,u,v,angle in [('a',6,0,0),('b',52,6,90),('c',52,52,90),('d',6,92,0),('e',0,52,90),('f',0,6,90),('g',6,46,0)]:
                p.save()
                p.translate(x+u+5,v)
                p.rotate(angle)
                n=34 if angle else 40
                p.setBrush(lit if key in active else dim)
                p.drawPolygon(QPolygonF([QPointF(a,b) for a,b in [(-4,0),(1,-5),(n-1,-5),(n+4,0),(n-1,5),(1,5)]]))
                p.restore()
            x+=67

class Meter(QProgressBar):
    def paintEvent(self,event):
        p=QPainter(self)
        large=self.height()>=45
        bar=21 if large else 9
        p.setFont(QFont('Menlo' if asio_audio.MAC else 'Consolas',11 if large else 8))
        width=self.width()-18
        for i in range(60):
            c='#86bc81' if i<48 else '#e5b760' if i<57 else '#ec6756'
            p.fillRect(QRectF(9+i*width/60,2,width/60-1,bar),QColor(c if i<self.value() else ('#313537' if large else '#191a1a')))
        p.setPen(QColor('#a7a7a5'))
        for db in (-60,-48,-36,-24,-12,-6,0):
            x=int(9+(60+db)*width/60)
            p.drawLine(x,bar+3,x,bar+5)
            p.drawText(QRectF(x-15,bar+5,30,20 if large else 14),Qt.AlignmentFlag.AlignCenter,str(db))


class Selector(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#9eb1c9'),1.6))
        x,y=self.width()-16,self.height()//2
        painter.drawLine(x-4,y-2,x,y+2)
        painter.drawLine(x,y+2,x+4,y-2)

def label(text,name='small'):
    w=QLabel(text)
    w.setObjectName(name)
    return w

def row(layout,*items):
    line=QHBoxLayout()
    line.setSpacing(10)
    for item in items:
        if item is None:line.addStretch()
        elif isinstance(item,tuple):line.addWidget(*item)
        else:line.addWidget(item)
    layout.addLayout(line)
    return line

def build(w):
    from pathlib import Path
    icon=QIcon(str(Path(__file__).with_name('Timecode-Rack.png' if asio_audio.MAC else 'Timecode-Rack.ico')))
    w.setWindowIcon(icon)
    w.setObjectName('console')
    w.setStyleSheet(STYLE.replace('Consolas','Menlo').replace('Microsoft YaHei UI','Helvetica Neue').replace('Segoe UI','Helvetica Neue') if asio_audio.MAC else STYLE)
    w.resize(1040,662)
    root=QVBoxLayout(w)
    root.setContentsMargins(0,0,0,0)
    root.setSpacing(1)
    w.languages=Selector()
    w.languages.addItems(LANGS)
    w.languages.setAccessibleName('语言 / Language / 言語')
    w.focus_btn=QPushButton('大屏模式')
    w.ports,w.inputs,w.channel,w.mode=[Selector() for _ in range(4)]
    for box in (w.ports,w.inputs):
        box.setMinimumContentsLength(6)
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.currentTextChanged.connect(box.setToolTip)
    w.channel.addItems(['左 / 1','右 / 2'])
    w.mode.addItems(['自动','23.976','24','25','29.97 DF','29.97 NDF','30'])
    w.connect_btn=QPushButton('开始监听')
    w.connect_btn.clicked.connect(w.toggle)
    w.listen=QPushButton('启动 LTC')
    w.listen.clicked.connect(w.toggle_audio)
    w.status=label('未连接')
    w.hint=label('选择发送端对应的 MIDI 输入端口。')
    w.lstate=label('48 kHz')
    for item in (w.status,w.hint,w.lstate):item.setWordWrap(True)
    w.meter=Meter()
    w.meter.setFixedHeight(30)
    w.meter.setRange(0,60)
    w.meter.setTextVisible(False)
    w.level=label('输入峰值    −∞ dBFS')
    colors=['#abd799']*2
    w.clock,w.lclock=map(Display,colors)
    from PySide6.QtWidgets import QStackedWidget
    w.counter_stacks=[]
    w.tx_clocks=[]
    badges=[]
    rates=[]
    controls=[]
    for i,(name,clock,combo,button) in enumerate(zip(('MTC','LTC'),(w.clock,w.lclock),(w.ports,w.inputs),(w.connect_btn,w.listen))):
        strip=QFrame()
        strip.setObjectName('strip')
        root.addWidget(strip,4)
        line=QHBoxLayout(strip)
        line.setContentsMargins(0,0,0,0)
        line.setSpacing(0)
        screen=QFrame()
        screen.setStyleSheet('QFrame {background:#101111}')
        body=QVBoxLayout(screen)
        body.setContentsMargins(16,6,16,10)
        body.setSpacing(0)
        line.addWidget(screen,1)
        badge=label('')
        badges.append(badge)
        rate=label('— FPS','meta')
        rates.append(rate)
        row(body,label(name,'name'),badge,None,rate)
        stack=QStackedWidget()
        stack.addWidget(clock)
        tx=Display(colors[i])
        tx.setEnabled(True)
        stack.addWidget(tx)
        w.counter_stacks.append(stack)
        w.tx_clocks.append(tx)
        body.addWidget(stack,1)
        section=QWidget()
        section.setFixedWidth(390)
        controls.append(section)
        line.addWidget(section)
        sub=QVBoxLayout(section)
        sub.setContentsMargins(14,10,14,10)
        sub.setSpacing(6)
        refresh=QPushButton('刷新设备' if i else '刷新端口')
        refresh.clicked.connect(w.scan if i else w.refresh)
        row(sub,label('LTC 输入' if i else 'MIDI 输入'),None,refresh,button)
        if i:
            sub.addWidget(combo)
        else:
            w.details=QPushButton('详情')
            w.details.setCheckable(True)
            row(sub,(combo,1),w.details)
        if i:
            row(sub,(w.channel,1),(w.mode,1))
            sub.addWidget(w.lstate,1)
            sub.addWidget(w.level)
            sub.addWidget(w.meter)
        else:
            sub.addWidget(w.status,1)
            sub.addWidget(w.hint,1)
            w.protocol=label('MIDI   /   F1   ·   SysEx','meta')
            sub.addWidget(w.protocol)
            sub.addStretch()
            def show_stats(*args):
                opened=w.details.isChecked()
                w.status.setVisible(opened or w.status.source.startswith(('无法','连接失败')))
                w.hint.setVisible(opened or w.hint.source.startswith(('无法','同一端口','收到 MIDI','等待有效')))
                w.protocol.setVisible(opened)
            w.refresh_stats=show_stats
            w.details.toggled.connect(show_stats)
            show_stats()
    toolbar=QFrame()
    toolbar.setObjectName('strip')
    w.transport_bar=bar=QHBoxLayout(toolbar)
    bar.setContentsMargins(12,5,10,5)
    bar.setSpacing(6)
    root.addWidget(toolbar)
    from PySide6.QtWidgets import QLabel as IconLabel
    mark=IconLabel()
    mark.setPixmap(icon.pixmap(24,24))
    mark.setToolTip('Timecode Rack '+VERSION)
    bar.addWidget(mark)
    clear=QPushButton('清空记录')
    clear.clicked.connect(w.clear)
    export=QPushButton('导出 CSV')
    export.clicked.connect(w.save)
    w.tx_btn=QPushButton('发送')
    w.tx_btn.clicked.connect(lambda:output(w))
    report=QPushButton('错误反馈')
    report.clicked.connect(lambda:feedback(w))
    from main_cues import Deck,show_deck
    w.deck_btn=QPushButton('节目表')
    w.deck_btn.setCheckable(True)
    w.deck_btn.setStyleSheet('QPushButton:checked{color:#ffbf69;border:1px solid #b7823c}')
    w.deck_btn.clicked.connect(lambda on:show_deck(w,on))
    w.log_actions=[label('事件日志'),clear,export]
    for item in [w.deck_btn,*w.log_actions,None,w.tx_btn,report,w.focus_btn,w.languages]:
        if item is None:bar.addStretch()
        else:bar.addWidget(item)
    w.log=QPlainTextEdit()
    w.log.setReadOnly(True)
    w.log.setMaximumBlockCount(1500)
    w.footer=QStackedWidget()
    w.deck=Deck(w)
    w.footer.addWidget(w.log)
    w.footer.addWidget(w.deck)
    root.addWidget(w.footer,2)
    logs=w.footer
    controls.append(toolbar)
    w.focus_btn.setToolTip("F11  /  Esc")

    # Always meter the incoming samples, even while the LTC counter displays TX.
    w.live_strip=QFrame()
    w.live_strip.setStyleSheet('QFrame {background:#101111}')
    live=QHBoxLayout(w.live_strip)
    live.setContentsMargins(20,8,24,8)
    live.setSpacing(20)
    live.addWidget(label('LTC IN','name'))
    w.live_meter=Meter()
    w.live_meter.setRange(0,60)
    w.live_meter.setValue(0)
    w.live_meter.setFixedHeight(48)
    w.live_meter.setTextVisible(False)
    w.meter.valueChanged.connect(w.live_meter.setValue)
    live.addWidget(w.live_meter,1)
    w.live_peak=IconLabel('−∞ dBFS')
    w.live_peak.setAlignment(Qt.AlignCenter)
    w.live_peak.setMinimumWidth(140)
    mono='Menlo' if asio_audio.MAC else 'Consolas'
    w.live_peak.setStyleSheet(f'font:22px {mono};color:#cdd6cb')
    live.addWidget(w.live_peak)
    w.wall_time=IconLabel()
    w.wall_time.setStyleSheet(f'font:bold 56px {mono};color:#f2f3f4;border-left:1px solid #414447;padding-left:24px')
    live.addWidget(w.wall_time)
    root.addWidget(w.live_strip)
    w.live_strip.hide()
    def tick():
        value=QTime.currentTime().toString('HH:mm:ss')
        if value!=w.wall_time.text():w.wall_time.setText(value)
    w.wall_timer=QTimer(w)
    w.wall_timer.timeout.connect(tick)

    def focus(on):
        w.live_strip.setVisible(on)
        if on:
            tick()
            w.wall_timer.start(100)
        else:w.wall_timer.stop()
        for widget in controls+[logs]:widget.setVisible(not on)
        w.focus_btn.setText('退出大屏' if on else '大屏模式')
        if on:
            w.was_max=w.isMaximized()
            w.showFullScreen()
        elif w.was_max:w.showMaximized()
        else:w.showNormal()
    w.focus_btn.setCheckable(True)
    w.focus_btn.toggled.connect(focus)
    QShortcut(QKeySequence('Esc'),w,activated=lambda:w.focus_btn.setChecked(False))
    QShortcut(QKeySequence('F11'),w,activated=w.focus_btn.toggle)
    def indicators():
        for i,(badge,clock,running,stamp,color) in enumerate(zip(badges,(w.clock,w.lclock),(w.midi is not None,w.dev is not None),(w.good,getattr(w,'stamp',None)),colors)):
            state='已停止' if not running else '接收中' if clock.isEnabled() else '信号中断' if stamp else '等待信号'
            if not i and running and w.rate_conflict:state='帧率冲突'
            transmitting=w.counter_stacks[i].currentIndex()==1
            if transmitting:
                clock=w.tx_clocks[i]
                state='TX  ·  发送中'
            else:
                state='RX  ·  '+state
            fps=clock.text().partition('   ')[2] or '—'
            if rates[i].text()!=fps+' FPS':rates[i].setText(fps+' FPS')
            if badge.source=='●  '+state:continue
            badge.setText('●  '+state)
            ink='#ffbf69' if transmitting else color if state.endswith('接收中') else '#ffbf69' if running else '#a0afc2'
            badge.setStyleSheet('background:transparent;color:'+ink)
    def show_output(code=None,rate=None,mtc=False,ltc=False):
        for i,active in enumerate((mtc,ltc)):
            if active:
                w.tx_clocks[i].setText(code+'   '+rate)
            w.counter_stacks[i].setCurrentIndex(int(active))
        indicators()
    w.show_output=show_output
    w.indicators=QTimer(w)
    w.indicators.timeout.connect(indicators)
    w.indicators.start(120)
    indicators()
from PySide6.QtWidgets import QLabel as QWidgetLabel


