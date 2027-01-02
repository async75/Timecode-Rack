"""Race independent Windows processes, never touch active show windows."""
import sys
if sys.platform!='win32':
    sys.exit(0)
import subprocess, tempfile, time, uuid
from pathlib import Path
from unittest.mock import patch
import single_instance as si

if len(sys.argv)>1:
    _, name, folder=sys.argv
    path=Path(folder)
    (path/('ready-'+str(si.os.getpid()))).touch()
    while not (path/'start').exists():
        time.sleep(.01)
    si.find_window=lambda legacy: None
    if si.first_launch(name,.15):
        print("primary",flush=True)
        while not (path/'stop').exists():
            time.sleep(.02)
    else:
        print("secondary",flush=True)
    sys.exit(0)

def race(crash):
    name=si.NAME+'.test.'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)
        def launch():
            return subprocess.Popen([sys.executable,__file__,name,folder],
                                    stdout=subprocess.PIPE,text=True)
        children=[launch() for _ in range(12)]
        try:
            deadline=time.monotonic()+12
            while len(list(path.glob('ready-*')))<12:
                assert time.monotonic()<deadline
                time.sleep(.02)
            (path/'start').touch()
            winners=[p for p in children if p.stdout.readline().strip()=='primary']
            assert len(winners)==1
            if crash:winners[0].kill()
            else:(path/'stop').touch()
            for child in children:child.wait(timeout=5)
            (path/'stop').touch()
            again=launch()
            children.append(again)
            assert again.communicate(timeout=5)[0].strip()=='primary'
        finally:
            (path/'stop').touch()
            for child in children:
                if child.poll() is None:child.kill()
                child.wait()

race(False)
race(True)
with patch.object(si,'minimized',return_value=True),patch.object(si,'show_async') as restore, \
     patch.object(si,'popup',return_value=11),patch.object(si,'visible',return_value=True), \
     patch.object(si,'foreground',return_value=True) as focus:
    si.activate(10)
    restore.assert_any_call(10,9)
    focus.assert_called_once_with(11)
with patch.object(si,'find_window',return_value=1234),patch.object(si,'activate') as wake:
    assert not si.first_launch(si.NAME+'.legacy-test.'+uuid.uuid4().hex)
    wake.assert_called_once_with(1234)
print('2 x 12 launches: one primary each; clean exit, crash recovery, legacy and restore paths OK')
