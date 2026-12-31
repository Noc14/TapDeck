import socket, ctypes, secrets, hashlib, hmac, base64, struct
from PySide6.QtCore import Signal

# Use the operating system AES-GCM provider. No app-specific block cipher.
P=ctypes.c_void_p
U=ctypes.c_uint32
class AuthInfo(ctypes.Structure):
    _fields_=[('size',U),('version',U),('iv',P),('iv_len',U),('aad',P),('aad_len',U),
              ('tag',P),('tag_len',U),('ctx',P),('ctx_len',U),('used',U),
              ('total',ctypes.c_uint64),('flags',U)]
def checked(code):
    if code!=0: raise ValueError("Windows AES-GCM operation failed")
def cipher(key,iv,body,tag=None):
    if len(key)!=32 or len(iv)!=12 or (tag is not None and len(tag)!=16): raise ValueError()
    api=ctypes.windll.bcrypt
    alg=P()
    handle=P()
    checked(api.BCryptOpenAlgorithmProvider(ctypes.byref(alg),"AES",None,0))
    try:
        mode=ctypes.create_unicode_buffer("ChainingModeGCM")
        checked(api.BCryptSetProperty(alg,"ChainingMode",mode,ctypes.sizeof(mode),0))
        checked(api.BCryptGenerateSymmetricKey(alg,ctypes.byref(handle),None,0,key,len(key),0))
        ivbuf=ctypes.create_string_buffer(iv,12)
        tagbuf=ctypes.create_string_buffer(tag if tag is not None else bytes(16),16)
        ai=AuthInfo(ctypes.sizeof(AuthInfo),1,ctypes.addressof(ivbuf),12,None,0,ctypes.addressof(tagbuf),16)
        out=ctypes.create_string_buffer(len(body))
        used=U()
        op=api.BCryptDecrypt if tag is not None else api.BCryptEncrypt
        checked(op(handle,body,len(body),ctypes.byref(ai),None,0,out,len(body),ctypes.byref(used),0))
        return out.raw[:used.value]+(tagbuf.raw if tag is None else b"")
    finally:
        if handle.value:api.BCryptDestroyKey(handle)
        api.BCryptCloseAlgorithmProvider(alg,0)

def derive(secret,label):
    return hmac.new(secret.encode('ascii'),("KMG5/"+label).encode('ascii'),hashlib.sha256).digest()
def seal(key,data):
    iv=secrets.token_bytes(12)
    return base64.b64encode(iv+cipher(key,iv,data)).decode("ascii")
def unseal(key,text):
    data=base64.b64decode(text,validate=True)
    if len(data)<29:raise ValueError()
    return cipher(key,data[:12],data[12:-16],data[-16:])

class Blob(ctypes.Structure):
    _fields_=[("size",ctypes.c_ulong),("data",ctypes.c_void_p)]
def vault(data,seal):
    src=ctypes.create_string_buffer(data)
    inp=Blob(len(data),ctypes.addressof(src))
    out=Blob()
    lib=ctypes.windll.crypt32
    fn=lib.CryptProtectData if seal else lib.CryptUnprotectData
    if not fn(ctypes.byref(inp),None,None,None,None,1,ctypes.byref(out)):
        raise OSError("Windows DPAPI")
    try:return ctypes.string_at(out.data,out.size)
    finally: ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))
def session_ready():
    u=ctypes.windll.user32
    u.OpenInputDesktop.restype=ctypes.c_void_p
    handle=u.OpenInputDesktop(0,False,1)
    if not handle:return False
    try:
        name=ctypes.create_unicode_buffer(128)
        needed=ctypes.c_ulong()
        return bool(u.GetUserObjectInformationW(ctypes.c_void_p(handle),2,name,ctypes.sizeof(name),ctypes.byref(needed))) and name.value.lower()=="default"
    finally:u.CloseDesktop(ctypes.c_void_p(handle))

PORT=48326
STATE_FILE=ROOT/"KeymouseGo-Direct.dat"
def readexact(c,n,end):
    if n<1 or n>2200000:raise ValueError()
    out=bytearray()
    while len(out)<n:
        left=end-time.monotonic()
        if left<=0:raise TimeoutError()
        c.settimeout(left)
        b=c.recv(min(n-len(out),65536))
        if not b:raise EOFError()
        out+=b
    return bytes(out)
def frame(payload):return struct.pack('!I',len(payload))+payload
class Link(QObject):
    request=Signal(object)
    gatewayResult=Signal(object,str,bool)
    def __init__(self,keys):
        super().__init__(keys)
        self.keys=keys
        self.peer=self.secret=""
        self.dual=None
        self.dualPreferred=True
        self.expires=0
        self.active=self.volatile=False
        self.panel=None
        self.listeners=[]
        self.slots=threading.BoundedSemaphore(5)
        self.generation=0
        self.last=0
        self.note="未开启"
        self.lease=None
        self.routes={}
        self.arrived=0
        self.accepted=0
        self.latest=""
        self.networkNote=""
        self.gatewayResult.connect(self.gateway_status,Qt.QueuedConnection)
        self.request.connect(self.handle,Qt.QueuedConnection)
        self.btn=W.QPushButton("手机直连")
        self.btn.setMinimumSize(98,32)
        self.btn.clicked.connect(self.show)
        try:
            saved=json.loads(vault(STATE_FILE.read_bytes(),False))
            if re.fullmatch("[a-f0-9]{32}",saved["peer"]) and re.fullmatch("[A-Z2-7]{24}",saved["key"]):
                self.secret=saved["key"]
                self.peer=saved["peer"]
                self.dualPreferred=bool(saved.get("dual",False))
                self.note="已配对 · 直连关闭"
                if saved["on"] and not self.dualPreferred:QTimer.singleShot(100,self.restore)
        except Exception:pass
        W.QApplication.instance().aboutToQuit.connect(self.shutdown)
    def restore(self):
        if self.peer and not self.active:self.start()
    def persist(self):
        if not self.peer:
            STATE_FILE.unlink(missing_ok=True)
            self.volatile=False
            return
        data=json.dumps(dict(peer=self.peer,key=self.secret,on=self.active and not self.dualPreferred,dual=self.dualPreferred)).encode()
        tmp=STATE_FILE.with_suffix(".tmp")
        tmp.write_bytes(vault(data,True))
        os.replace(tmp,STATE_FILE)
        self.volatile=False
    def shutdown(self):
        if self.lease:self.lease.stop.set()
        if self.dual:
            self.dual.sock.close()
            self.dual=None
        self.generation+=1
        self.active=False
        for s in self.listeners:s.close()
        self.listeners=[]
    def turn(self):
        if self.active:
            self.shutdown()
            self.note="已关闭"
            if not self.peer:self.secret=""
            try:self.persist()
            except OSError:self.note="已关闭，但设置未能保存，请检查目录写入权限"
            self.refresh()
        elif self.panel and self.mode.currentIndex()==0:self.start_dual()
        else:self.start()
    def start_dual(self):
        if self.active:return
        try:
            local=self.addr.currentData()
            if not local or ':' not in local or local not in direct_addresses():
                raise ValueError("请刷新地址并选择这台电脑的公网 IPv6")
            addr=public6(self.mobile.text())
            key=self.secret if self.peer else base64.b32encode(secrets.token_bytes(15)).decode("ascii")
            gen=self.generation+1
            def incoming(msg):
                if self.generation!=gen:return
                self.arrived+=1
                self.latest=time.strftime("%H:%M:%S")
                return self.answer(gen,msg)
            link=Dual(key,incoming)
            link.bind(local,addr)
        except ValueError as e:
            self.note=str(e)
            self.refresh()
            return
        except OSError as e:
            self.note="双向启动失败，请检查手机 IPv6 与本机 UDP 48327。系统错误 "+str(getattr(e,"winerror",None) or e.errno)
            self.refresh()
            return
        self.dualPreferred=True
        self.dual=link
        self.generation=gen
        self.secret=key
        self.active=True
        self.arrived=self.accepted=0
        self.latest=self.networkNote=""
        if not self.peer:self.expires=time.monotonic()+600
        else:
            try:self.persist()
            except OSError:self.volatile=True
        self.note="双向已开启  ·  请在手机点配对或刷新"
        threading.Thread(target=link.loop,args=(lambda:self.active and self.generation==gen,),daemon=True).start()
        self.refresh()
    def forget(self):
        if W.QMessageBox.question(self.panel,"解除配对","关闭直连，并让原配对码立即失效？")!=W.QMessageBox.Yes:return
        self.shutdown()
        self.peer=self.secret=""
        self.last=0
        self.note="已解除配对"
        if self.keys.book.entries:self.note+=" · 更换手机前请在脚本管理中核对外部任务授权"
        try:self.persist()
        except OSError:self.note="无法删除旧凭证，请检查目录写入权限"
        self.refresh()
    def start(self):
        if self.active:return
        for family,bind in [(socket.AF_INET6,"::"),(socket.AF_INET,"0.0.0.0")]:
            s=None
            try:
                s=socket.socket(family,socket.SOCK_STREAM)
                s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                if family==socket.AF_INET6:s.setsockopt(socket.IPPROTO_IPV6,socket.IPV6_V6ONLY,1)
                s.bind((bind,PORT))
                s.listen(8)
                s.settimeout(.5)
                self.listeners.append(s)
            except OSError:
                if s:s.close()
        if not self.listeners:
            self.note="监听失败，请检查 TCP 48326 端口占用"
            self.refresh()
            return
        if not self.peer:
            self.secret=base64.b32encode(secrets.token_bytes(15)).decode("ascii")
            self.expires=time.monotonic()+300
        self.generation+=1
        self.dualPreferred=False
        self.active=True
        self.arrived=self.accepted=0
        self.latest=""
        self.networkNote=""
        if self.panel:self.refresh_addresses()
        self.note="监听中  ·  "+" / ".join("IPv6" if s.family==socket.AF_INET6 else "IPv4" for s in self.listeners)+"  ·  TCP 48326"
        if self.peer:
            try:self.persist()
            except OSError:self.volatile=True
        for s in self.listeners:
            threading.Thread(target=self.accept,args=(self.generation,s),daemon=True).start()
        self.refresh()
    def accept(self,gen,server):
        while self.active and gen==self.generation:
            try:c,_=server.accept()
            except socket.timeout:continue
            except OSError:break
            if gen!=self.generation:
                c.close()
                return
            self.arrived+=1
            self.latest=time.strftime("%H:%M:%S")
            if not self.slots.acquire(False):
                c.close()
                continue
            threading.Thread(target=self.worker,args=(gen,c),daemon=True).start()
    def worker(self,gen,c):
        try:
            with c:self.exchange(gen,c)
        except Exception:pass
        finally:self.slots.release()
    def exchange(self,gen,c):
        secret=self.secret
        if not self.active or gen!=self.generation or not secret:return
        c.settimeout(4)
        nonce=secrets.token_hex(24)
        c.sendall(b"KMG5"+nonce.encode("ascii"))
        end=time.monotonic()+6
        n=struct.unpack("!I",readexact(c,4,end))[0]
        body=readexact(c,n,end)
        msg=json.loads(unseal(derive(secret,"request/"+nonce),body).decode('utf8'))
        raw=self.answer(gen,msg)
        if raw is None:return
        c.settimeout(4)
        c.sendall(frame(seal(derive(secret,"reply/"+nonce),raw).encode("ascii")))
    def answer(self,gen,msg):
        if not isinstance(msg,dict):return
        device=msg.get("phone")
        if not isinstance(device,str) or not re.fullmatch("[a-f0-9]{32}",device):return
        done=threading.Event()
        e=[gen,device,msg,time.monotonic()+2.5,done,None]
        self.request.emit(e)
        if not done.wait(2.7) or e[5] is None or gen!=self.generation:return
        raw=json.dumps(e[5],ensure_ascii=False,separators=(',',':')).encode('utf8')
        if len(raw)>1550000:raw=b'{"error":"Script is too large"}'
        return raw
    @Slot(object)
    def handle(self,e):
        gen,device,msg,deadline,done,_=e
        try:
            if gen!=self.generation or not self.active or time.monotonic()>deadline:return
            if self.peer and not hmac.compare_digest(self.peer,device):return
            action=msg.get("op")
            seq=msg.get("seq")
            if type(seq)!=int or action not in ("pair","list","run","stop","read","save"):return
            if not self.peer and (action!="pair" or time.monotonic()>self.expires):return
            if seq<=self.last:
                e[5]={"error":"过期请求已丢弃，请刷新"}
                return
            if not self.peer:
                self.peer=device
                try:self.persist()
                except OSError:self.volatile=True
            self.last=seq
            self.accepted+=1
            self.note="手机已连接  ·  "+time.strftime("%H:%M:%S")
            self.refresh()
            e[5]=self.dispatch(action,msg.get("id",""),msg)
        except (ValueError,OSError) as err:
            e[5]={"error":str(err)[:220]}
        except Exception:
            e[5]={"error":"电脑端处理失败，请检查脚本"}
        finally:done.set()

    def dispatch(self,op,sid,msg=None):
        k=self.keys
        w=k.w
        if op not in ("pair","list","run","stop","read","save"):return {"error":"不支持的操作"}
        if op=="stop":
            k.stop()
        if w.state==State.IDLE and not k.dialog and not k.busy and not (hasattr(w,"studio") and w.studio.dirty):
            k.reload_list()
        items=[]
        target=None
        for name in list(w.scripts):
            p=SCRIPTS/name
            if p.is_symlink() or not p.is_file() or p.resolve().parent!=SCRIPTS.resolve():continue
            ident=hashlib.sha256(name.encode("utf8")).hexdigest()
            item=dict(id=ident,name=name,key=k.mapping.get(name,""),empty=blank(p))
            items.append(item)
            if sid==ident:target=item
        tasks=k.book.public()
        items.extend(tasks)
        job=next((t for t in tasks if t["id"]==sid),None)
        if job and op in ("read","save"):
            return {"error":"外部任务只能在电脑上修改和授权"}
        if job and op=="run":
            if msg is not None and set(msg)-{"id","op","seq","phone","time"}:
                return {"error":"外部任务不接受参数"}
            if not session_ready():return {"error":"请先解锁 Windows 桌面"}
            if k.busy or k.dialog or W.QApplication.activeModalWidget() or k.pending or k.next_script:
                return {"error":"请先结束电脑端编辑或设置"}
            k.ticket+=1
            try:k.book.launch(sid)
            except (ValueError,OSError) as e:return {"error":str(e)}
            self.note="手机启动 · "+job["name"]
            self.refresh()
            return dict(scripts=items,status=k.book.last,computer=socket.gethostname())
        if k.book.active and op in ("run","save"):return {"error":"请先停止正在运行的外部任务"}
        if op in ("read","save"):
            if not target:return {"error":"脚本已改名或删除，请刷新"}
            if not session_ready():return {"error":"请先解锁电脑"}
            name=target["name"]
            if op=="save":
                if w.state!=State.IDLE or k.busy or k.dialog or W.QApplication.activeModalWidget():
                    return {"error":"电脑正忙，请结束录制、编辑或运行后再保存"}
                if hasattr(w,"studio") and w.studio.unsaved(name):
                    return {"error":"电脑端有未保存的修改，请先处理"}
                write_steps(name,msg.get("revision"),msg.get("steps"))
                if hasattr(w,"studio"):w.studio.reload_saved(name)
                self.note="手机已保存 · "+name
                self.refresh()
            doc=read_script(name)
            return dict(name=name,revision=doc["revision"],steps=doc["steps"],text=doc["text"] if doc["steps"] is None else "")
        if op=="run":
            if hasattr(w,"studio") and w.studio.dirty:return {"error":"请先保存或取消电脑上的编辑"}
            if not target:return {"error":"脚本已改名或删除，请刷新后重新绑定"}
            if target["empty"]:return {"error":"这是空白脚本，请先在电脑录制"}
            if not session_ready():return {"error":"电脑未解锁，请先登录 Windows 桌面"}
            if k.busy or k.dialog or W.QApplication.activeModalWidget() or w.state not in (State.IDLE,State.RUNNING,State.PAUSE_RUNNING):
                return {"error":"电脑端正在录制或设置，请稍后操作"}
            k.ticket+=1
            k.pending=None
            name=target["name"]
            if w.state in (State.RUNNING,State.PAUSE_RUNNING):
                k.stop((name,k.mapping.get(name)))
            else:
                k.run(name,k.mapping.get(name))
                if w.state!=State.RUNNING:return {"error":"脚本未启动，请检查电脑端"}
            self.note="手机启动 · "+name
            self.refresh()
        if op=="stop":
            self.note="手机已请求停止"
            self.refresh()
        state=k.book.last or "空闲"
        if w.state in (State.RUNNING,State.PAUSE_RUNNING):
            state=("已暂停" if w.state==State.PAUSE_RUNNING else "正在运行")+" · "+Path(w.runthread.script_path).name
        elif w.state!=State.IDLE:state="录制或设置中"
        if op=="run": state="已接收 · "+target["name"]
        if op=="stop": state="已请求停止"
        return dict(scripts=items,status=state,computer=socket.gethostname())
    def show(self):
        if not self.panel:
            p=self.panel=W.QDialog(self.keys.w)
            p.setWindowTitle("TapDeck  ·  手机直连")
            p.setMinimumWidth(638)
            layout=W.QVBoxLayout(p)
            layout.setContentsMargins(24,20,24,22)
            layout.setSpacing(10)
            label(layout,"TAPDECK   /   CONNECT","mono")
            head=W.QLabel("手机直连")
            head.setStyleSheet("font-weight:bold;font-size:19px;color:#5be4c4")
            layout.addWidget(head)
            self.msg=W.QLabel()
            self.msg.setTextFormat(Qt.PlainText)
            self.msg.setWordWrap(True)
            layout.addWidget(self.msg)
            form=W.QFormLayout()
            form.setSpacing(10)
            layout.addLayout(form)
            self.mode=W.QComboBox()
            self.mode.addItems(["双向直连    /    IPv6 UDP 48327","普通直连    /    TCP 48326"])
            self.mode.setCurrentIndex(0 if self.dualPreferred else 1)
            form.addRow("连接方式",self.mode)
            self.mobile=W.QLineEdit()
            self.mobile.setPlaceholderText("从手机端复制「本机 IPv6」到这里")
            self.mobile.setMaxLength(80)
            self.mobileLabel=W.QLabel("手机地址")
            form.addRow(self.mobileLabel,self.mobile)
            self.addr=W.QComboBox()
            self.addr.setMinimumContentsLength(35)
            self.code=W.QLineEdit()
            self.code.setReadOnly(True)
            addrRow=W.QHBoxLayout()
            addrRow.addWidget(self.addr,1)
            reloadBtn=self.reloadBtn=W.QPushButton("刷新地址")
            reloadBtn.clicked.connect(self.refresh_addresses)
            addrRow.addWidget(reloadBtn)
            form.addRow("电脑地址",addrRow)
            form.addRow("配对码",self.code)
            self.hint=W.QLabel()
            self.hint.setWordWrap(True)
            layout.addWidget(self.hint)
            self.stats=W.QLabel()
            self.stats.setStyleSheet("background:#1b2a34;color:#89dfca;padding:10px;border-radius:5px;")
            layout.addWidget(self.stats)
            helptext=self.intro=W.QLabel("手机使用 4G / 5G 时选「公网 IPv6」，复制连接码后点手机上的「测试直连」。\n若入站计数不变，请检查地址和入站规则。程序可最小化，退出后将无法直连。\n配对手机可编辑录制脚本并运行授权任务，请勿分享连接码。")
            helptext.setWordWrap(True)
            layout.addWidget(helptext)
            network=W.QHBoxLayout()
            self.allow=W.QPushButton("申请临时放行")
            self.allow.clicked.connect(self.toggle_gateway)
            network.addWidget(self.allow)
            self.help=W.QLabel()
            self.help.setWordWrap(True)
            self.help.setMinimumHeight(50)
            self.help.setTextFormat(Qt.PlainText)
            network.addWidget(self.help,1)
            layout.addLayout(network)
            self.addr.currentIndexChanged.connect(self.refresh)
            self.mode.currentIndexChanged.connect(self.refresh_addresses)
            row=W.QHBoxLayout()
            layout.addLayout(row)
            self.power=W.QPushButton()
            self.power.setObjectName("accent")
            self.power.clicked.connect(self.turn)
            self.reset=W.QPushButton("解除配对")
            self.reset.clicked.connect(self.forget)
            self.copy=W.QPushButton("复制连接码")
            self.copy.clicked.connect(self.copy_code)
            back=W.QPushButton("完成")
            back.clicked.connect(p.hide)
            for b in (self.power,self.copy,self.reset,back):row.addWidget(b)
            timer=QTimer(p)
            timer.setInterval(1000)
            timer.timeout.connect(self.tick)
            timer.start()
        if not self.active or not self.dual:self.refresh_addresses()
        else:self.refresh()
        self.panel.show()
        self.panel.raise_()
    def refresh_addresses(self,*_):
        was=self.addr.currentData()
        self.addr.blockSignals(True)
        self.addr.clear()
        try:self.routes=interfaces()
        except Exception:self.routes={}
        families={s.family for s in self.listeners}
        for a in direct_addresses():
            if self.mode.currentIndex()==0 and ":" not in a:continue
            if self.active and not self.dual and (socket.AF_INET6 if ':' in a else socket.AF_INET) not in families:continue
            label=self.routes[a][2] if a in self.routes else ("IPv6" if ":" in a else "IPv4")
            self.addr.addItem(label+"   "+a,a)
        if was and self.addr.findData(was)>=0:self.addr.setCurrentIndex(self.addr.findData(was))
        self.addr.blockSignals(False)
        self.refresh()
    def toggle_gateway(self):
        if self.lease:
            self.lease.stop.set()
            self.networkNote="正在请求撤销…"
            self.refresh()
            return
        ip=self.addr.currentData()
        if not self.active or self.dual or ip not in self.routes:return
        if W.QMessageBox.question(self.panel,"仅限你有权管理的路由器",
           "申请在本机默认 IPv6 网关临时允许外网访问这台电脑的 TCP 48326？\n\n"
           "使用 PCP 申请 10 分钟租期，实际时长由路由器决定。当前会话将自动续期，停止或退出时尝试撤销。"
           "不会更改 Windows 防火墙。其他网络上的设备也可尝试连接，操作需要配对凭证。",W.QMessageBox.Yes|W.QMessageBox.No,W.QMessageBox.No)!=W.QMessageBox.Yes:return
        if not self.active or self.addr.currentData()!=ip:return
        try:
            self.lease=GatewayLease(ip,PORT,self.routes[ip],self.gatewayResult.emit)
            self.networkNote="正在向本地 IPv6 网关申请 TCP 48326…"
            threading.Thread(target=self.lease.run,daemon=True).start()
        except ValueError as e:self.networkNote=str(e)
        self.refresh()
    @Slot(object,str,bool)
    def gateway_status(self,lease,note,done):
        if self.lease is not lease:return
        if done:self.lease=None
        self.networkNote=note
        self.refresh()
    def copy_code(self):
        a=self.addr.currentData()
        if not a:return
        value=a if self.peer else ("KMG52|" if self.dual else "KMG5|")+a+"|"+self.secret
        W.QApplication.clipboard().setText(value)
        if not self.peer:
            digest=hashlib.sha256(value.encode()).digest()
            def expire_copy():
                clipboard=W.QApplication.clipboard()
                if hashlib.sha256(clipboard.text().encode()).digest()==digest:clipboard.clear()
            QTimer.singleShot(300000,expire_copy)
        self.note="已复制地址" if self.peer else "已复制，请妥善保管。5 分钟后会清空仍在剪贴板上的连接码。"
        self.refresh()
    def tick(self):
        if self.dual and self.peer and time.monotonic()-self.dual.lastSeen>=86400:
            self.turn()
            self.note="24 小时无验证请求，双向直连已关闭"
        if self.active and not self.peer and time.monotonic()>=self.expires:
            self.turn()
            self.note="配对码已过期，请重新开启"
        self.refresh()
    def refresh(self,*_):
        self.btn.setText(("已配对" if self.peer else "待配对") if self.active else "手机直连")
        self.btn.setStyleSheet("color:#5be4c4" if self.active else "")
        if not self.panel:return
        code=" ".join(self.secret[i:i+4] for i in range(0,24,4))
        value="手机已配对" if self.peer else (code if self.active else "开启后显示")
        if self.code.text()!=value:self.code.setText(value)
        both=self.mode.currentIndex()==0
        self.mode.setEnabled(not self.active)
        self.addr.setEnabled(not self.dual)
        self.reloadBtn.setEnabled(not self.dual)
        self.mobile.setVisible(both)
        self.mobileLabel.setVisible(both)
        self.mobile.setReadOnly(bool(self.dual))
        self.allow.setVisible(not both)
        self.help.setVisible(not both)
        self.intro.setText("① 将手机显示的本机 IPv6 粘贴到「手机地址」。保持两端网络不变。\n② 点「开启双向」，复制电脑连接码到手机，点「配对并读取脚本」。\n手机换网后，关闭双向，更新手机地址再开启。配对手机可编辑录制脚本并运行授权任务。" if both else
            "在手机关闭双向模式，输入本机地址和配对码。普通模式需电脑允许 TCP 48326 入站。\n同一 Wi-Fi 可用局域网 IPv4。配对手机可编辑录制脚本并运行授权任务。")
        self.msg.setText((self.dual.warning if self.dual and self.dual.warning else self.note)+(" · 凭证仅在本次运行有效" if self.volatile else ""))
        ip=self.addr.currentData() or ""
        route=self.routes.get(ip)
        self.allow.setEnabled(bool(self.lease or (self.active and route and ':' in ip and route[3].lower().startswith("fe80:"))))
        self.allow.setText("停止临时放行" if self.lease else "申请临时放行")
        if both:
            hello=self.dual.hellos if self.dual else 0
            when=self.dual.lastHello if self.dual else ""
            self.stats.setText("UDP 48327   /   握手请求 %d 次   /   已受理 %d 次   /   最近握手  %s"%(hello,self.accepted if self.dual else 0,when or "暂无"))
        else:
            self.stats.setText("TCP 48326   /   入站 %d 次   /   已验证 %d 次   /   最近请求  %s"%(self.arrived,self.accepted,self.latest or "暂无"))
        hint="路由器需支持 PCP。仅在移动网络连接超时且入站计数未变化时使用。"
        if not ip:hint="未发现可用地址，请联网后刷新。"
        elif ':' not in ip:hint="局域网地址仅适用于同一路由器。手机使用移动数据时请改选公网 IPv6。"
        elif route and route[0]==1:hint="此为临时地址，会自动过期。请优先使用公网 IPv6。"
        self.help.setText(self.networkNote or hint)
        self.reset.setEnabled(bool(self.peer))
        self.copy.setEnabled(bool(self.addr.currentData() and self.active))
        self.copy.setText("复制地址" if self.peer else "复制连接码")
        self.power.setText(("关闭双向" if self.active else "开启双向") if both else ("关闭直连" if self.active else "开启直连"))
        self.hint.setText(("双向模式 24 小时无请求会关闭，电脑重启后需重新开启。" if both else "更换手机前请解除配对。") if self.peer else ("配对码剩余 %d 秒，请勿分享。"%max(0,self.expires-time.monotonic()) if self.active else "同时仅允许配对一部手机。"))
