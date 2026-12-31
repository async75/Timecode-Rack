"""No real audio output. Exercise physical selectors, duplex, rollback and clock."""
import numpy as np
from tc_reader_audio import Decoder
from tc_send import Timeline, Wave, Sender, RATES
import asio_audio as asio

for sr in (32000, 44100, 48000, 88200, 96000, 192000):
    for rate in RATES:
        tc = Timeline('23:59:59:00', rate)
        wave = Wave(tc, 0, -24, sr)
        decoder = Decoder(rate, sr)
        frames = []
        while wave.pos < sr * 2:
            frames.extend(decoder.feed(wave.render(511)[:, 0]))
        assert len(frames) == int(wave.pos*tc.fps/sr)-1, (sr,rate,len(frames))
        assert all(f[:4] == tc.at(i+1) for i,f in enumerate(frames))

class MockDriver:
    fail = False
    @staticmethod
    def AsioSettings(channel_selectors):
        return channel_selectors[0]
    def __init__(self, callback, extra_settings, **kwargs):
        self.callback = callback
        self.channels = extra_settings
        assert kwargs['channels'] == 1 and kwargs['samplerate'] == 44100
    def start(self):
        if isinstance(self.channels, tuple):
            assert self.channels == (31, 15)
            if MockDriver.fail:
                raise RuntimeError('busy')
            data = np.zeros((256,1),np.float32)
            self.callback(data,data,256,None,None)
            assert data.any()
        elif self.channels == 15:
            self.callback(np.zeros((256,1),np.float32),256,None,None)
    def close(self):
        self.closed = True

MockDriver.Stream = MockDriver.InputStream = MockDriver.OutputStream = MockDriver
device = dict(sd=MockDriver, asio=4, count=32, sr=44100)
blocks = []
def capture():
    while True:
        blocks.append(bytes((yield)))
stream = capture()
next(stream)
rx = asio.Route(device,31,'input')
rx.start(stream)
MockDriver.fail = True
try:
    Sender(tc).start(device=device,channel=15)
except RuntimeError as exc:
    assert 'busy' in str(exc)
else:
    raise AssertionError
assert asio.session.stream.channels == 31
MockDriver.fail = False
for first in ('tx','rx'):
    tx = Sender(tc)
    tx.start(device=device,channel=15)
    assert len(blocks[-1]) == 256*4
    if first == 'rx':
        rx.close()
    tx.close()
rx.close()
assert asio.session.stream is None
tx = Sender(tc)
tx.start(device=device,channel=15)
tx.close()
print('36 LTC loopbacks, ASIO channels 32/16, busy rollback, TX and duplex OK')
