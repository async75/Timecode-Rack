"""Optional Windows ASIO routes. Open only the selected physical channel."""
import os
import sys

MAC = sys.platform == 'darwin'
BACKEND = 'Core Audio' if MAC else 'ASIO'

import numpy as np


def discover(direction):
    if not MAC:
        os.environ['SD_ENABLE_ASIO'] = '1'
    import sounddevice as sd
    devices = []
    for api in sd.query_hostapis():
        if api['name'] != BACKEND:
            continue
        for index in api['devices']:
            info = sd.query_devices(index)
            count = info['max_' + direction + '_channels']
            sr = round(info['default_samplerate'])
            if count and sr >= 32000:
                devices.append(dict(name=f"{BACKEND} · {info['name']} · {sr} Hz",
                                    core=MAC, asio=index, sr=sr, count=count, sd=sd))
    return devices


def registered():
    if sys.platform!='win32':
        return []
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\ASIO') as key:
            return [winreg.EnumKey(key,i) for i in range(winreg.QueryInfoKey(key)[0])]
    except OSError:
        return []


def populate(owner,direction,standard):
    """Keep the device array aligned with the combo, except for output Off."""
    from PySide6.QtCore import Qt
    rx=direction=='input'
    box=owner.inputs if rx else owner.audio
    previous=box.currentText() if rx else ''
    devices=[]
    errors=[]
    try:
        prefix='Core Audio 2ch' if MAC else 'Windows'
        for item in standard():
            devices.append(dict(item,name=f"{prefix} · {item['name']}",original=item['name']))
    except Exception as exc:
        errors.append(str(exc))
    try:
        native=discover(direction)
        devices.extend(native)
    except Exception as exc:
        native=[]
        errors.append(str(exc))
    active={d['name'].split(' · ',1)[-1].rsplit(' · ',1)[0].casefold() for d in native}
    for name in registered():
        if name.casefold() not in active:
            devices.append(dict(name='ASIO · '+name,unavailable=True))
    owner.devices=devices
    if rx:box.clear()
    for device in devices:
        box.addItem(device['name'])
        idx=box.count()-1
        if device.get('unavailable'):
            from PySide6.QtGui import QColor
            box.model().item(idx).setEnabled(False)
            box.model().item(idx).setForeground(QColor('#92989e'))
        box.setItemData(idx,device['name'],Qt.ToolTipRole)
    if rx:
        saved=previous or owner.settings.value('audio/inputName','') or owner.settings.value('input','')
        chosen=next((i for i,d in enumerate(devices) if not d.get('unavailable')
                     and saved in (d['name'],d.get('original'))),None)
        if chosen is None:chosen=next((i for i,d in enumerate(devices) if not d.get('unavailable')),-1)
        box.setCurrentIndex(chosen)
    channels(owner,box.currentIndex()-(not rx),direction)
    update_labels(owner,direction)
    return errors


def update_labels(owner,direction):
    rx=direction=='input'
    box=owner.inputs if rx else owner.audio
    lang=owner.language if rx else owner.owner.language
    suffix=('不可用','Unavailable','使用不可')[lang]
    for i,d in enumerate(getattr(owner,'devices',[])):
        if d.get('unavailable'):
            box.setItemText(i+(not rx),d['name']+' · '+suffix)
    width=max((box.fontMetrics().horizontalAdvance(box.itemText(i)) for i in range(box.count())),default=0)
    box.view().setMinimumWidth(min(width+52,720))


def channels(owner,index,direction):
    rx=direction=='input'
    device=owner.devices[index] if 0<=index<len(owner.devices) else {}
    owner.use_asio='asio' in device
    owner.channel.clear()
    settings=owner.settings if rx else owner.owner.settings
    if device.get('unavailable'):return
    if owner.use_asio:
        owner.channel.addItems([f'CH {i+1:02}' for i in range(device['count'])])
        if settings.value('asio/'+direction)==device['name']:
            owner.channel.setCurrentText(settings.value('asio/'+direction+'Channel',''))
    else:
        lang=owner.language if rx else owner.owner.language
        owner.channel.addItems([('左 / 1','Left / 1','左 / 1')[lang],('右 / 2','Right / 2','右 / 2')[lang]])
        if rx:owner.channel.setCurrentIndex(int(settings.value('channel')=='右 / 2'))


class Route:
    def __init__(self, device, channel, direction):
        if not 0 <= channel < device['count']:
            raise ValueError(BACKEND+' channel')
        self.device, self.channel, self.direction = device, channel, direction

    def start(self, generator):
        self.generator = generator
        session.add(self)

    def close(self):
        session.remove(self)


class Session:
    """One PortAudio ASIO driver at a time. Never interrupt a running TX to add RX."""
    stream = rx = tx = None

    def stop(self):
        old, self.stream = self.stream, None
        if old is not None:
            old.close()

    def open(self):
        rx, tx = self.rx, self.tx
        if not (rx or tx):
            return
        device = (rx or tx).device
        sd = device['sd']
        def settings(route):
            if device.get('core'):
                if route.direction == 'input':
                    mapping = [route.channel]
                else:
                    mapping = [-1] * route.device['count']
                    mapping[route.channel] = 0
                return sd.CoreAudioSettings(channel_map=mapping)
            return sd.AsioSettings(channel_selectors=[route.channel])
        def receive(data, frames, timing, status):
            rx.generator.send(data)
        def send(data, frames, timing, status):
            data.fill(0)
            if self.tx is tx:
                data[:, 0] = np.frombuffer(tx.generator.send(frames), np.float32)[::2]
        def duplex(src, dst, frames, timing, status):
            send(dst, frames, timing, status)
            if self.rx is rx:
                receive(src, frames, timing, status)
        opts = dict(device=device['asio'], samplerate=device['sr'], dtype='float32',
                    channels=1, blocksize=0)
        if rx and tx:
            stream = sd.Stream(callback=duplex, extra_settings=(settings(rx), settings(tx)), **opts)
        elif rx:
            stream = sd.InputStream(callback=receive, extra_settings=settings(rx), **opts)
        else:
            stream = sd.OutputStream(callback=send, extra_settings=settings(tx), **opts)
        try:
            stream.start()
        except Exception:
            stream.close()
            raise
        self.stream = stream

    def add(self, route):
        if self.tx or (self.rx and route.direction == 'input'):
            raise RuntimeError(BACKEND+': stop TX first / 请先停止发送 / 先に送信を停止してください')
        if self.rx and self.rx.device['asio'] != route.device['asio']:
            raise RuntimeError(BACKEND+': RX & TX must use the same driver / 收发请使用同一驱动 / 同じドライバーを選択してください')
        previous = self.rx
        self.stop()
        if route.direction == 'input':
            self.rx = route
        else:
            self.tx = route
        try:
            self.open()
        except Exception:
            self.rx, self.tx = previous, None
            self.open()
            raise

    def remove(self, route):
        if route is self.rx:
            self.rx = None
            if self.tx:
                return
        elif route is self.tx:
            self.tx = None
        else:
            return
        self.stop()
        self.open()


session = Session()

