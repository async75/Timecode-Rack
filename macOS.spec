# Native build on each runner. Keep the application version in sync with Windows.
from pathlib import Path
import ast
import platform

version = next(ast.literal_eval(n.value) for n in ast.parse(Path('rack_dialogs.py').read_text()).body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'VERSION')
assert version == '0.5.0'
a = Analysis(['mtc_monitor.py'], datas=[('Timecode-Rack.png','.'), ('notices','notices')],
             hiddenimports=['_cffi_backend','_sounddevice_data','_sounddevice'])
pyz = PYZ(a.pure)
exe = EXE(pyz,a.scripts,[],exclude_binaries=True,name='Timecode Rack',
          console=False,target_arch=platform.machine(),upx=False)
coll = COLLECT(exe,a.binaries,a.datas,name='Timecode Rack',upx=False)
app = BUNDLE(coll,name='Timecode Rack.app',icon='Timecode-Rack.icns',
             bundle_identifier='com.async75.TimecodeRack',version=version,
             info_plist={'CFBundleVersion':version,'LSMinimumSystemVersion':'13.0',
                         'NSHighResolutionCapable':True,
                         'NSMicrophoneUsageDescription':'Timecode Rack uses the selected audio input to decode LTC timecode.'})
