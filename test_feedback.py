"""Offline protocol tests. No requests leave this process."""
from report_mail import payload, deliver
import json

class Response:
    def __init__(self,status,state):
        self.status=status
        self.state=state
    def read(self,n):
        return json.dumps({'ok':True,'state':self.state}).encode()
    def __enter__(self):return self
    def __exit__(self,*args):pass

message=payload('test@example.org','中文 & 日本語','0.3.0')
assert len(message['request_id'])==48
assert not message['diagnostics'] and not message['log_attachment_base64']
for initial,last,expected in [('pending','sent','sent'),('pending','failed','failed'),('sent',None,'sent'),('bad',None,'unknown'),(None,'sent','sent'),(None,None,'unknown')]:
    calls=[]
    def stub(req,timeout):
        method=req.get_method()
        calls.append(method)
        if method=='POST':
            assert json.loads(req.data)['description']=='中文 & 日本語'
            if initial is None:raise TimeoutError()
            return Response(202,initial)
        assert req.full_url.endswith(message['request_id'])
        if last is None:raise TimeoutError()
        return Response(200,last)
    assert deliver(message,stub,lambda seconds:None)==expected
    assert calls.count('POST')==1
print('Relay receipt and no duplicate POST: OK')

