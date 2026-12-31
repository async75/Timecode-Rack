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


def select_backend(owner, button, scan):
    from PySide6.QtWidgets import QMessageBox
    owner.use_asio = not owner.use_asio
    button.setChecked(owner.use_asio)
    scan()
    if owner.use_asio and not owner.devices:
        lang = getattr(owner, 'language', None)
        if lang is None:
            lang = owner.owner.language
        if MAC:
            QMessageBox.warning(owner, BACKEND, (
                '没有可用通道，请检查音频 MIDI 设置。',
                'No available channels. Check Audio MIDI Setup.',
                '使用可能なチャンネルがありません。Audio MIDI 設定を確認してください。')[lang])
            return
        QMessageBox.warning(owner, 'ASIO', (
            '没有可用的 ASIO 通道。请检查 64 位驱动和声卡连接，关闭占用设备的软件后重启。',
            'No available ASIO channels. Check the 64-bit driver and connection, close other audio apps and restart.',
            '利用可能な ASIO チャンネルがありません。64 ビットドライバーと接続を確認し、他のアプリを閉じて再起動してください。')[lang])


def channels(owner, index, direction):
    if not owner.use_asio:
        return
    owner.channel.clear()
    if index < 0 or index >= len(owner.devices):
        return
    device = owner.devices[index]
    owner.channel.addItems([f'CH {i+1:02}' for i in range(device['count'])])
    settings = owner.settings if direction == 'input' else owner.owner.settings
    if settings.value('asio/'+direction) == device['name']:
        owner.channel.setCurrentText(settings.value('asio/'+direction+'Channel',''))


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
