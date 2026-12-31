from pathlib import Path
import subprocess,sys
src=Path(__file__).resolve().parents[1]/"desktop"
exec((src/'remote.py').read_text('utf-8-sig').split('class Blob')[0].replace('from PySide6.QtCore import Signal',''))
exec((src/'dual.py').read_text('utf-8-sig'))
calls=[]
def invoke(msg):
    calls.append(msg)
    assert msg['op']=='run' and msg['dummy']=='X'*4000
    return ('{"ok":true,"pad":"'+'中'*1600+'"}').encode()
p=Dual("ABCDEFGHIJKLMNOPQRSTUVWX",invoke)
with subprocess.Popen([sys.argv[1],"-cp",sys.argv[2],"app.kmg.link.DualCheck"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as j:
    def send(data):
        print(base64.b64encode(data).decode(),file=j.stdin,flush=True)
    def receive():
        line=j.stdout.readline().strip()
        assert line
        return None if line=='END' else base64.b64decode(line)
    hello=receive()
    assert not Dual('A'*24,invoke).process(hello)
    assert not p.process(hello[:-1]+bytes([hello[-1]^1]))
    challenge=p.process(hello)[0]
    assert challenge==p.process(hello)[0]
    assert p.hellos==1 and p.lastHello
    send(challenge)
    req=list(iter(receive,None))
    assert len(req)>3
    for chunk in req[:1:-1]:
        ack=p.process(chunk)
        assert len(ack)==1 and ack==p.process(chunk)
    send(ack[0])
    p.process(req[0])
    assert not calls
    reply=p.process(req[1])
    assert len(reply)>3 and len(calls)==1
    send(reply[-1])
    for chunk in req:
        assert p.process(chunk)==reply[:1]
    send(reply[0]);send(reply[0])
    retry=p.process(receive())
    assert retry==reply[1:-1]
    for chunk in retry[::-1]:send(chunk)
    assert j.stdout.readline().strip()=='PASS' and j.wait(3)==0
    next(iter(p.sessions.values()))['end']=0
    assert not p.process(req[0]) and len(calls)==1
    print("PASS",len(req),"request fragments,",len(reply),"reply fragments, loss, duplicates, reorder, expiry, wrong key, modified packet, calls",len(calls))
