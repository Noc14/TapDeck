import queue
import traceback
def dump(s):
    with open('probe.txt','a',encoding='utf8') as f: f.write(str(s)+'\n')
def exception(*a):
    dump(''.join(traceback.format_exception(*a)))
    os._exit(4)
sys.excepthook=exception
assert ROOT.name=="qa" and SCRIPTS==ROOT/"scripts"
Recorder.setuphook=lambda *a,**k:None
import win32api
out=[]
win32api.keybd_event=lambda *a:out.append(a)
win32api.mouse_event=lambda *a:out.append(a)
(SCRIPTS/'one.json5').write_text('{"scripts":[{"type":"event","event_type":"EK","delay":0,"action_type":"key down","action":[65,"A",0]},{"type":"event","event_type":"EK","delay":5000,"action_type":"key up","action":[65,"A",0]}]}')
(SCRIPTS/'two.json5').write_text((SCRIPTS/'one.json5').read_text().replace('65,"A"','66,"B"'))
(SCRIPTS/'blank.json5').write_bytes(EMPTY)
sample='ABCDEFGHIJKLMNOPQRSTUVWX'
device="a"*32
mouse=dict(type="event",event_type="EM",delay=50,action_type="mouse move",action=["0.5%","0.75%"])
steps=[mouse,dict(type="event",event_type="EM",delay=90,action_type="mouse left down",action=[514,370]),dict(type="event",event_type="EM",delay=55,action_type="mouse left up",action=[514,370])]
for n,c in [(17,"Ctrl"),(67,"C"),(67,"C"),(17,"Ctrl")]:
    steps.append(dict(type="event",event_type="EK",delay=110+len(steps)*10,action_type="key down" if len(steps)<5 else "key up",action=[n,c,0]))
steps+= [dict(mouse,delay=380,action=[675,412])]
(SCRIPTS/"复制内容.json5").write_bytes(encode_steps(steps))
save({"one.json5":"F6","two.json5":"F7","复制内容.json5":"F8"})
_init=ui.UIFunc.__init__
class Channel:
    def __init__(self,msg):
        self.msg=msg
        self.reply=None
    def settimeout(self,t):pass
    def sendall(self,b):
        if b.startswith(b"KMG5"):
            self.nonce=b[4:].decode()
            if self.msg is None:self.buf=Path("request.bin").read_bytes()
            else:self.buf=frame(seal(derive(sample,"request/"+self.nonce),json.dumps(self.msg).encode()).encode())
        else:
            assert len(b)==struct.unpack("!I",b[:4])[0]+4
            if self.msg is None:Path("response.bin").write_bytes(b"KMG5"+self.nonce.encode()+b)
            self.reply=json.loads(unseal(derive(sample,"reply/"+self.nonce),b[4:]))
    def recv(self,n):
        n=min(7,n)
        packet,self.buf=self.buf[:n],self.buf[n:]
        return packet

def check(w,app):
    _init(w,app)
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.choice_script.setCurrentText("复制内容.json5")
    k=w.script_keys
    l=k.remote
    s=w.studio
    w.player.setVolume(0)
    def call(op,seq,sid="",phone=device,**kw):
        c=Channel(dict(op=op,seq=seq,id=sid,phone=phone,**kw))
        l.exchange(l.generation,c)
        return c.reply
    def tests():
        global session_ready,direct_addresses
        assert not l.active
        assert w.windowTitle()=="TapDeck",w.windowTitle()
        assert s.name=="复制内容.json5" and len(s.rows)==8
        w.grab().save("preview.png")
        orig_show=W.QDialog.show
        def hide(d):
            d.setAttribute(Qt.WA_DontShowOnScreen)
            orig_show(d)
        W.QDialog.show=hide
        direct_addresses=lambda:["2001:db8::44","192.168.1.42"]
        opened=[]
        def inspect_manager():
            popup=W.QApplication.activeModalWidget()
            if popup:
                opened.append(type(popup).__name__)
                popup.reject()
        QTimer.singleShot(120,inspect_manager)
        w.bt_open_script_files.click()
        assert opened==["LibraryDialog"],opened
        dump('TapDeck title and actual management button OK')
        l.show()
        l.panel.grab().save("link.png")
        l.mode.setCurrentIndex(1)
        l.panel.hide()
        assert not w.windowIcon().isNull() and w.windowIcon().actualSize(QSize(128,128)).width()==128
        assert not l.lease
        network=interfaces()
        dump(("Addresses",[(data[2],data[0]) for data in sorted(network.values()) if data[3]]))
        # Use real listeners, restricted to loopback and ephemeral ports in this harness.
        originalSocket=socket.socket
        class Loop(originalSocket):
            def bind(self,dest):
                return super().bind(('::1' if self.family==socket.AF_INET6 else '127.0.0.1',0))
        socket.socket=Loop
        l.start()
        socket.socket=originalSocket
        assert l.active and l.listeners and not l.lease
        dump(("Listening on loopback",len(l.listeners)))
        l.turn()
        l.active=True
        l.secret="ABCDEFGHIJKLMNOPQRSTUVWX"
        l.expires=time.monotonic()+300
        localRoute=(0,25,'公网 IPv6','fe80::1',30,'test')
        l.routes={'2001:db8::44':localRoute}
        l.addr.setItemText(0,"公网 IPv6   2001:db8::44")
        l.note="监听中  ·  IPv6 / IPv4  ·  TCP 48326"
        l.refresh()
        assert l.allow.isEnabled()
        l.panel.grab().save("network.png")
        l.turn()
        # Only construct packets here. No message is sent to the actual router.
        lease=GatewayLease("2001:db8::44",PORT,localRoute,lambda *args:None)
        req=lease.packet(600)
        assert len(req)==64 and req[40:44]==struct.pack("!HH",48326,48326) and req[-4:]==b"\x02\0\0\0"
        reply=b"\x02\x81\0\0"+req[4:8]+bytes(16)+req[24:60]
        assert lease.decode(reply)==600
        assert lease.decode(reply[:24]+bytes(12)+reply[36:]) is None
        assert lease.decode(reply[:40]+bytes(4)+reply[44:]) is None
        assert len(lease.packet(0))==60
        dump("Windows icon, listener, address selection and PCP packet checks OK")
        s.settings()
        s.prefs.grab().save("settings.png")
        s.prefs.hide()
        for d in (StepDialog(w,mouse),KeyDialog(k),CreateDialog(k)):
            d.show()
            d.grab().save(type(d).__name__+".png")
            d.hide()
        d=StepDialog(w,mouse)
        d.delay.setValue(125)
        d.submit()
        assert d.value==dict(mouse,delay=125)
        s.rows[0]=d.value
        s.changed(0)
        assert s.dirty and not w.btrun.isEnabled() and s.save()
        assert s.rows[0]["delay"]==125
        assert (SCRIPTS/"复制内容.json5.bak").read_bytes()==encode_steps(steps)
        s.tab(1)
        s.source.setPlainText("invalid{")
        assert not s.save() and s.dirty
        s.source.setPlainText(encode_steps(steps).decode())
        assert s.save() and not s.dirty and s.rows[0]["delay"]==50
        s.files.setCurrentRow(w.scripts.index('one.json5'))
        assert s.name=='one.json5'
        assert s.rows[0]["action"][0]==65
        dump("Windows action edit / backup / source validation / selection OK")
        l.request.disconnect()
        l.request.connect(l.handle,Qt.DirectConnection)
        l.active=True
        l.secret=sample
        l.expires=time.monotonic()+300
        orig=secrets.token_hex
        secrets.token_hex=lambda n:"f"*(2*n)
        c=Channel(None)
        l.exchange(l.generation,c)
        secrets.token_hex=orig
        assert l.peer==device,l.note
        ids={i["name"]:i["id"] for i in c.reply["scripts"]}
        dump(("Java pairing + encrypted list",len(ids)))
        sid=ids["one.json5"]
        assert "error" in call('run',1,sid)
        assert call('run',2,sid,phone='b'*32) is None
        assert call('upload',3,sid) is None
        assert "error" in call("read",4,"../file")
        session_ready=lambda:False
        assert "error" in call('read',5,sid) and "error" in call('run',6,sid)
        session_ready=lambda:True
        assert not out
        recd=call('read',7,sid)
        assert recd['steps']==s.rows
        update=dict(revision=recd['revision'],steps=recd['steps'])
        update['steps'][0]['delay']=1024
        s.move(1)
        assert 'error' in call('save',8,sid,**update)
        s.load("one.json5")
        new=call('save',9,sid,**update)
        assert new['steps']==s.rows and s.rows[0]['delay']==1024,new
        assert 'error' in call('save',10,sid,**update)
        assert 'error' in call('save',11,sid,revision=new["revision"],steps=[{"type":"plugin"}])
        dump("Replay, bad device, locked PC, invalid target, remote read/write, conflicts and bad actions OK")
        assert "error" not in call('run',12,sid)
        yield 200
        assert out[-1][0]==65 and w.state==State.RUNNING
        assert "error" not in call('run',13,ids["two.json5"])
        yield 180
        assert out[-1][0]==66 and out[-2][2]==2 and w.state==State.RUNNING
        call('stop',14)
        yield 180
        assert out[-1][2]==2 and w.state==State.IDLE
        l.turn()
        assert call('run',15,sid) is None
        assert not l.active and w.state==State.IDLE and out[-1][2]==2
        dump("Fast playback, switch, release, stop and disable OK")
        l.request.disconnect()
        l.request.connect(l.handle,Qt.QueuedConnection)
        ch=Channel(dict(op="list",seq=16,phone=device))
        l.active=True
        worker=threading.Thread(target=l.exchange,args=(l.generation,ch))
        worker.start()
        yield 180
        assert not worker.is_alive() and ch.reply["scripts"]
        l.turn()
        dump("Worker -> GUI event queue -> encrypted reply OK")
        class Key:
            Injected=False
        def press(name):
            h=Key()
            h.Key=name
            h.MessageName="key down"
            assert k.route(h)==False
            h.MessageName="key up"
            assert k.route(h)==False
        press("F6")
        yield 200
        assert w.state==State.RUNNING and out[-1][0]==65
        press("F7")
        yield 200
        assert w.state==State.RUNNING and out[-1][0]==66
        press("F9")
        yield 160
        assert w.state==State.IDLE and out[-1][2]==2
        dump("F6 to F7 to F9 OK")
        def submit_new():
            d=k.dialog
            d.setAttribute(Qt.WA_DontShowOnScreen)
            d.name.setText("qa录制")
            d.finish_capture("F11")
            d.commit(False)
            if not d.result_name:d.reject()
        path=SCRIPTS/'qa录制.json5'
        if path.exists():path.unlink()
        QTimer.singleShot(0,submit_new)
        k.create()
        yield 100
        assert s.name==path.name and k.mapping[s.name]=="F11" and s.rows==[]
        w.recordMethod()
        assert w.state==State.RECORDING
        w.record=list(steps)
        w.recordMethod()
        yield 180
        assert s.rows==steps and s.name==path.name and w.state==State.IDLE,(s.name,s.rows)
        path.unlink()
        dump("Create, bind F11, record synthetic events, auto reload OK")
        class FakeSocket:
            def close(self):self.closed=True
        def bind(d,local,peer):
            d.local=public6(local)
            d.remote=public6(peer)
            d.sock=FakeSocket()
        Dual.bind=bind
        Dual.loop=lambda d,alive:None
        l.request.disconnect()
        l.request.connect(l.handle,Qt.DirectConnection)
        l.mode.setCurrentIndex(0)
        l.peer=l.secret=""
        l.mobile.setText("192.168.1.2")
        l.turn()
        assert not l.active
        l.mobile.setText("2001:db8:2::1")
        l.turn()
        assert l.active and l.dual and not l.listeners,l.note
        d=l.dual
        assert not d.handle(dict(op='list',seq=99,phone=device))
        assert json.loads(d.handle(dict(op='pair',seq=100,phone=device)))['scripts']
        msg=dict(op='list',seq=101,phone=device)
        assert json.loads(d.handle(msg))['scripts']
        assert 'error' in json.loads(d.handle(msg))
        session_ready=lambda:True
        book=k.book
        assert not book.broken
        work=ROOT/'test space'
        work.mkdir(exist_ok=True)
        import os
        python=os.environ['TAPDECK_TEST_PYTHON']
        for ident in list(book.entries):book.revoke(ident)
        aa=LibraryDialog(w,False)
        aa.show()
        aa.grab().save("library.png")
        aa.search.setText("one.")
        assert len(aa.rows)==1
        aa.hide()
        for ext in ['py','bat','cmd']:
            path=work/('样例 '+ext+'.'+ext)
            check=work/('result.'+ext)
            if check.exists():check.unlink()
            if ext=='py':path.write_text("from pathlib import Path\nPath('result.py').write_text('ok')",encoding='utf8')
            else:path.write_bytes(('@echo off\r\necho ok>result.'+ext+'\r\n').encode())
            key=book.allow(check_task(path,python))
            if book.sessionOnly:assert not TASK_FILE.exists()
            else:assert key in TaskBook(w).entries
            pub=next(t for t in l.dispatch('list','')['scripts'] if t['id']==key)
            assert set(pub)=={'name','kind','key','id','empty'} and pub['kind']==ext.upper()
            assert 'error' in l.dispatch('save',key,{})
            assert 'error' in l.dispatch('read',key,{})
            assert 'error' in l.dispatch('run',key,{'args':['test']})
            assert 'error' in l.dispatch('run',str(path))
            session_ready=lambda:False
            assert 'error' in l.dispatch('run',key)
            session_ready=lambda:True
            rr=json.loads(d.handle(dict(op='run',id=key,seq=201+len(book.entries),phone=device)))
            assert 'error' not in rr,rr
            for unused in range(80):
                if not book.active:break
                yield 65
            dump((ext,book.last))
            assert not book.active and check.read_text().strip()=='ok'
            path.write_bytes(b'')
            assert 'error' in l.dispatch('run',key)
        aa.switch(True)
        aa.show()
        aa.info.setText("在手机刷新列表，打开「桌面数字键」选择任务。\n更换文件后重新授权，撤销授权不会删除原文件。")
        aa.grab().save("tasks.png")
        aa.hide()
        aa.deleteLater()
        for ident in list(book.entries):book.revoke(ident)
        assert 'error' in l.dispatch('run',key)
        assert not TaskBook(w).entries
        bad=work/'name&test.bat'
        bad.write_bytes(b'@echo off')
        try:check_task(bad)
        except ValueError:pass
        else:raise AssertionError('Batch metacharacter allowed')
        slow=work/'slow.py'
        slow.write_text("import time;time.sleep(8)")
        kid=book.allow(check_task(slow,python))
        book.launch(kid)
        assert book.active and 'error' in l.dispatch('run',kid)
        l.dispatch('stop','')
        for count in range(30):
            if not book.active:break
            yield 40
        assert not book.active
        book.revoke(kid)
        dump('Concurrent runs rejected, stop and unsafe filename checks OK')
        dump("Local allowlist, file changes, revoke, no remote code or arguments, PY/BAT/CMD OK")
        l.turn()
        assert not l.active and d.sock.closed and not d.handle(msg)
        dump("Dual endpoint validation, pairing, list, replay, close OK")
        l.peer=l.secret=""
        l.persist()
        dump("PASS")
    seq=tests()
    def step():
        try: QTimer.singleShot(next(seq),step)
        except StopIteration: app.quit()
        except BaseException: exception(*sys.exc_info())
    QTimer.singleShot(180,step)
ui.UIFunc.__init__=check



