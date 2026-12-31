from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QImage,QPainter
from PySide6.QtCore import QBuffer,QIODevice
import struct
from pathlib import Path
svg=QSvgRenderer('Timecode-Rack.svg')
assert svg.isValid()
images=[]
for n in (16,20,24,32,40,48,64,96,128,256):
    img=QImage(n*4,n*4,QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p=QPainter(img)
    svg.render(p)
    p.end()
    img=img.smoothScaled(n,n) if hasattr(img,'smoothScaled') else img.scaled(n,n,mode=__import__('PySide6.QtCore',fromlist=['Qt']).Qt.SmoothTransformation)
    buf=QBuffer()
    buf.open(QIODevice.WriteOnly)
    assert img.save(buf,'PNG')
    images.append((n,bytes(buf.data())))
header=struct.pack('<HHH',0,1,len(images))
data=b''
for n,png in images:
    header+=struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(png),6+16*len(images)+len(data))
    data+=png
Path('Timecode-Rack.ico').write_bytes(header+data)
Path('Timecode-Rack.png').write_bytes(images[-1][1])
