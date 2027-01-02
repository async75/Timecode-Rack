"""Test Core Audio input/output maps without opening audio hardware."""
from unittest.mock import Mock
import numpy as np
from asio_audio import Route, Session

sd = Mock()
sd.CoreAudioSettings.side_effect = lambda channel_map: channel_map
device = dict(sd=sd, core=True, asio=2, count=32, sr=48000)
session = Session()
session.rx = Route(device, 17, 'input')
session.tx = Route(dict(device,count=8), 6, 'output')
session.rx.generator = Mock()
session.tx.generator = Mock()
session.tx.generator.send.return_value = np.array([.1,0,.2,0],np.float32).tobytes()
session.open()
options = sd.Stream.call_args.kwargs
assert options['extra_settings'] == ([17],[-1,-1,-1,-1,-1,-1,0,-1])
out = np.zeros((2,1),np.float32)
src = out.copy()
options['callback'](src,out,2,None,None)
np.testing.assert_allclose(out[:,0],[.1,.2])
session.rx.generator.send.assert_called_once_with(src)
session.stop()
print('Core Audio routing OK')
