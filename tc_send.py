"""Forward timecode generator. No device is opened at import time."""
import threading
import time
import numpy as np
import miniaudio as audio
import rtmidi
from tc_reader_audio import valid

RATES = {'24':(24,1), '25':(25,1), '29.97 DF':(30000,1001), '30':(30,1),
         '23.976':(24000,1001), '29.97 NDF':(30000,1001)}
MTC = ('24','25','29.97 DF','30')


class Timeline:
    length = None
    def __init__(self, start, rate):
        self.rate = rate
        self.num, self.den = RATES[rate]
        self.fps = self.num / self.den
        self.base = round(self.fps)
        self.df = rate == '29.97 DF'
        parts = start.split(':')
        if len(parts)!=4 or any(len(x)!=2 or not x.isdecimal() for x in parts):
            raise ValueError('HH:MM:SS:FF')
        h,m,s,f = map(int, parts)
        if not valid(h,m,s,f,rate):
            raise ValueError(start+' @ '+rate)
        minute = 60*h+m
        self.start = (minute*60+s)*self.base+f
        if self.df:
            self.start -= 2*(minute-minute//10)

    def at(self, offset):
        n = self.start + offset
        if self.df:
            blocks, rest = divmod(n,17982)
            n += 18*blocks + 2*max(0,(rest-2)//1798)
        seconds,f = divmod(n,self.base)
        minutes,s = divmod(seconds,60)
        hours,m = divmod(minutes,60)
        return hours%24,m,s,f

    def full(self):
        h,m,s,f = self.at(0)
        return [240,127,127,1,1,h | (MTC.index(self.rate)<<5),m,s,f,247]

    def quarter(self, tick):
        # Each complete group carries the position at its first quarter.
        h,m,s,f = self.at((tick//8)*2)
        i = tick%8
        fields = (f,f>>4,s,s>>4,m,m>>4,h,(h>>4)|(MTC.index(self.rate)<<1))
        return [241,(i<<4)|(fields[i]&15)]

    def half_bits(self, frame):
        bits = np.zeros(80,dtype=np.int8)
        for i,value in enumerate(reversed(self.at(frame))):
            tens,units = divmod(value,10)
            for j in range(4):
                bits[16*i+j] = (units>>j)&1
                bits[16*i+8+j] = (tens>>j)&1
        bits[10] = self.df
        bits[64:] = [int(b) for b in '0011111111111101']
        bits[59 if self.base==25 else 27] = int(bits.sum())%2
        edges = np.full(160,-1,dtype=np.int8)
        edges[1::2] = 1-2*bits
        return edges.cumprod(dtype=np.int8)


class Program(Timeline):
    # Half-open ranges [IN, OUT). One physical clock for all cues.
    def __init__(self, rows, rate):
        if not rows:
            raise ValueError('Empty cue list')
        super().__init__(rows[0][1], rate)
        self.starts, self.cues = [], []
        self.length = 0
        for name, begin, end in rows:
            cue = Timeline(begin, rate)
            size = Timeline(end, rate).start - cue.start
            if size <= 0:
                raise ValueError(f'{name}: OUT > IN')
            self.starts.append(self.length)
            self.cues.append(cue)
            self.length += size

    def index(self, frame):
        from bisect import bisect_right
        return max(0, bisect_right(self.starts, frame)-1)

    def at(self, offset):
        i = self.index(offset)
        return self.cues[i].at(offset-self.starts[i])


class Wave:
    def __init__(self, timeline, channel, db, sr=48000):
        self.sr = sr
        self.tc = timeline
        self.channel = channel
        self.gain = 10**(db/20)
        self.pos = 0
        self.frame = -1
        self.samples = sr*timeline.den
        self.speed = timeline.num*160

    def render(self, count):
        out = np.zeros((count,2),dtype=np.float32)
        # Integer sample positions avoid drift at fractional frame rates.
        indices = (np.arange(count,dtype=np.int64)+self.pos)*self.speed//self.samples
        i = 0
        while i<count:
            frame = int(indices[i]//160)
            if self.tc.length is not None and frame >= self.tc.length:
                break
            if self.frame != frame:
                self.values = self.tc.half_bits(frame)*self.gain
                self.frame = frame
            end = int(indices.searchsorted((frame+1)*160))
            out[i:end,self.channel] = self.values[indices[i:end]%160]
            i = end
        self.pos += count
        return out


class Sender:
    def __init__(self,tc):
        self.tc = tc
        self.port = self.device = self.worker = None
        self.halt = threading.Event()
        self.ready = threading.Event()
        self.error = ''
        self.anchor = None

    def position(self):
        stamp = self.anchor
        if stamp is None:
            return 0
        now = time.monotonic()
        if self.device is not None and now-stamp[0]>.5:
            raise TimeoutError('LTC: audio callback timeout')
        return max(0,stamp[1]+now-stamp[0])

    def stream(self,wave):
        count = yield b''
        while True:
            try:
                pos = wave.pos
                block = wave.render(count)
                self.anchor = (time.monotonic(),pos/wave.sr)
                self.ready.set()
            except Exception as exc:
                self.error = str(exc) or type(exc).__name__
                self.halt.set()
                return
            count = yield block.tobytes()

    def start(self, midi=None, device=None, channel=0, db=-24):
        if midi is None and device is None:
            raise ValueError('MTC / LTC')
        if midi is not None and self.tc.rate not in MTC:
            raise ValueError('MTC: 24 / 25 / 29.97 DF / 30')
        asio = device is not None and "asio" in device
        if (not asio and channel not in (0,1)) or not -48<=db<=-6:
            raise ValueError('LTC: 1 / 2, -48 … -6 dBFS')
        try:
            if midi is not None:
                self.port = rtmidi.MidiOut()
                if self.port.get_ports()[midi[0]] != midi[1]:
                    raise RuntimeError('MIDI: refresh ports')
                self.port.open_port(midi[0])
            if device is not None:
                if asio:
                    from asio_audio import Route
                    self.device = Route(device, channel, 'output')
                else:
                    self.device = audio.PlaybackDevice(output_format=audio.SampleFormat.FLOAT32,
                    nchannels=2,sample_rate=48000,buffersize_msec=30,device_id=device['id'])
                stream = self.stream(Wave(self.tc,0 if asio else channel,db,device.get("sr",48000)))
                next(stream)
            if self.port is not None:
                self.port.send_message(self.tc.full())
            if self.device is not None:
                self.device.start(stream)
                if not self.ready.wait(.75):
                    raise RuntimeError(self.error or 'LTC: audio callback timeout')
            else:
                self.anchor = (time.monotonic(),0)
            if self.port is not None:
                self.worker = threading.Thread(target=self.run,daemon=True)
                self.worker.start()
        except Exception:
            self.close()
            raise

    def run(self):
        tick = 0
        hz = self.tc.fps*4
        current = 0
        try:
            while not self.halt.is_set():
                position = self.position()*hz
                if self.tc.length is not None:
                    if position >= self.tc.length*4:
                        return
                    index = self.tc.index(int(position/4))
                    if current != index:
                        current = index
                        tick = self.tc.starts[index]*4
                        self.port.send_message(self.tc.cues[index].full())
                ahead = tick-position
                if ahead>0:
                    self.halt.wait(ahead/hz)
                    continue
                if ahead < -2:
                    # Resync on a complete group instead of flooding delayed messages.
                    base = self.tc.starts[current]*4 if self.tc.length is not None else 0
                    tick = base+((int(position-base)+7)//8)*8
                    # Never sleep past the next cue while waiting for a fresh group.
                    if self.tc.length is not None and current+1 < len(self.tc.starts):
                        tick = min(tick,self.tc.starts[current+1]*4)
                    continue
                if self.tc.length is not None:
                    local = tick-self.tc.starts[current]*4
                    self.port.send_message(self.tc.cues[current].quarter(local))
                else:
                    self.port.send_message(self.tc.quarter(tick))
                tick += 1
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__
            self.halt.set()

    def close(self):
        self.halt.set()
        if self.worker:
            self.worker.join(timeout=1)
            if self.worker.is_alive():
                self.error = 'MIDI: output timeout'
                # Do not close the native port while the driver is writing.
                port,worker = self.port,self.worker
                def release():
                    worker.join()
                    port.close_port()
                threading.Thread(target=release,daemon=True).start()
                self.port = None
        for obj,method in ((self.device,'close'),(self.port,'close_port')):
            if obj is not None:
                try:
                    getattr(obj,method)()
                except Exception as exc:
                    self.error = str(exc)
        self.device = self.port = None

