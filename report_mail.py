"""Fixed-recipient feedback via CueAxis. No mailbox credentials on the client."""
import base64
import json
import re
import secrets
import time
from urllib import request,error

RECIPIENT='cueaxis@163.com'
ENDPOINT='https://cueaxis.serveousercontent.com/api/feedback'


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def payload(reply,report,version,log=''):
    reply=reply.strip()
    if len(reply)>254 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',reply):
        raise ValueError('reply')
    if not report.strip() or len(report)>4000:
        raise ValueError('report')
    return dict(schema=1,request_id=secrets.token_hex(24),app_name='Timecode Rack',
                app_version='Timecode-Rack-'+version,customer_email=reply,
                description=report.strip(),diagnostics='',log_attachment_base64=base64.b64encode(log.encode('utf8')).decode('ascii'))


def deliver(data,open_url=None,wait=time.sleep):
    """Submit once. Never repeat POST after a timeout or ambiguous reply."""
    open_url=open_url or request.build_opener(NoRedirect()).open
    headers={'User-Agent':data['app_version'],'Accept':'application/json'}
    def read(req):
        with open_url(req,timeout=12) as response:
            obj=json.loads(response.read(8192))
            if not isinstance(obj,dict) or obj.get('ok') is not True:
                return 'unknown'
            if response.status in (200,201) and req.get_method()=='POST':
                return obj.get('state','sent')
            return obj.get('state','unknown')
    try:
        req=request.Request(ENDPOINT,data=json.dumps(data,ensure_ascii=False).encode('utf8'),
                            headers={**headers,'Content-Type':'application/json; charset=utf-8'})
        state=read(req)
    except error.HTTPError as exc:
        if exc.code==429:return 'limited'
        if exc.code in (400,403,413,422,503):return 'failed'
        return 'unknown'
    except (OSError,ValueError):
        state='pending'
    deadline=time.monotonic()+60
    while state=='pending' and time.monotonic()<deadline:
        wait(1.5)
        try:
            state=read(request.Request(ENDPOINT+'/status/'+data['request_id'],headers=headers))
        except error.HTTPError as exc:
            if exc.code==429:return 'limited'
            return 'unknown'
        except (OSError,ValueError):
            return 'unknown'
    return state if state in ('sent','failed') else 'unknown'

