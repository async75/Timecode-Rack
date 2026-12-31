"""Bounded diagnostic events only. Do not copy UI logs or exception messages."""
from collections import deque
from time import monotonic


class RuntimeLog:
    def __init__(self):
        self.events = deque(maxlen=300)
        self.states = {}
        self.started = monotonic()
        self.event('APP START')

    def event(self, label, **fields):
        details = ' '.join(f'{key}={value}' for key,value in fields.items())
        self.events.append(f'+{monotonic()-self.started:09.3f}s  {label}  {details}'.rstrip())

    def failure(self, stage, exc):
        self.event(stage, error=type(exc).__name__)

    def change(self, key, value):
        if self.states.get(key) != value:
            self.states[key] = value
            self.event(key, state=value)

    def clear(self):
        self.events.clear()
        self.states.clear()

    def snapshot(self, owner, version):
        tx = getattr(getattr(owner, 'tx_window', None), 'engine', None)
        lines = [f'Timecode Rack {version} | session log | elapsed seconds',
                 f'MTC input={owner.midi is not None} messages={owner.count} QF={owner.quarters} decoded={owner.frames_received}',
                 f'LTC input={owner.dev is not None} decoded={owner.total} jumps={owner.drops}',
                 f'Output active={tx is not None}', '']
        return '\n'.join([*lines,*self.events])

