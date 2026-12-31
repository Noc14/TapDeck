"""Paired IPv6 datagrams. Only the user-selected endpoint can participate."""
import socket,struct,time,json,hmac,secrets
DPORT=48327
CHUNK=1080
MAXPART=2048
DHEAD=struct.Struct('!4sc16sHH')
def public6(text):
    value=text.strip().replace('：',':').replace(' ','').strip('[]')
    try:packed=socket.inet_pton(socket.AF_INET6,value)
    except OSError:raise ValueError('请粘贴手机显示的公网 IPv6 地址')
    if packed[0]&224!=32:raise ValueError('双向直连需要公网 IPv6')
    return socket.inet_ntop(socket.AF_INET6,packed)

class Dual:
    def __init__(self,secret,handle):
        self.handle=handle
        self.secret=secret
        self.auth=derive(secret,"dual52/packet")
        self.sessions={}
        self.sock=None
        self.lastSeen=time.monotonic()
        self.hellos=0
        self.lastHello=""
        self.warning=''
    def bind(self,local,peer):
        self.local=public6(local)
        self.remote=public6(peer)
        if self.remote==self.local or self.remote in direct_addresses():raise ValueError('请填写手机地址，不能用本机地址')
        s=socket.socket(socket.AF_INET6,socket.SOCK_DGRAM)
        try:
            s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            s.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,1024*1024)
            s.bind((self.local,DPORT))
            s.connect((self.remote,DPORT))
            s.settimeout(.35)
            self.sock=s
        except Exception:
            s.close()
            raise
    def pack(self,k,rid,seq=0,count=1,body=b''):
        block=DHEAD.pack(b'KG52',k,rid,seq,count)+body
        return block+hmac.digest(self.auth,block,'sha256')[:16]
    def parse(self,raw):
        if not 41<=len(raw)<=41+CHUNK or raw[:4]!=b'KG52':return
        if not hmac.compare_digest(raw[-16:],hmac.digest(self.auth,raw[:-16],'sha256')[:16]):return
        _,k,rid,index,count=DHEAD.unpack_from(raw)
        if not 0<=index<count<=MAXPART:return
        return k,rid,index,count,raw[25:-16]
    def process(self,packet):
        decoded=self.parse(packet)
        if not decoded:return []
        k,rid,index,count,data=decoded
        now=time.monotonic()
        for key,s in list(self.sessions.items()):
            if now>s['end']:del self.sessions[key]
        s=self.sessions.get(rid)
        if k==b'H' and not data and count==1:
            if not s:
                self.hellos+=1
                self.lastHello=time.strftime("%H:%M:%S")
                if len(self.sessions)>=8:del self.sessions[next(iter(self.sessions))]
                s=self.sessions[rid]=dict(nonce=secrets.token_hex(24),end=now+16,parts={},count=0,reply=None)
            return [self.pack(b'C',rid,body=s['nonce'].encode('ascii'))]
        if not s:return []
        if k==b'N' and s['reply'] and len(data)<=MAXPART//8:
            return [pkt for i,pkt in enumerate(s['reply']) if i//8<len(data) and data[i//8]&(1<<(i%8))]
        if k!=b'D' or not data or s['count'] not in (0,count):return []
        if s['reply'] is not None:return s['reply'][:1]
        if index+1<count and len(data)!=CHUNK:return []
        s['count']=count
        s['parts'].setdefault(index,data)
        if len(s['parts'])!=count:
            return [self.pack(b'A',rid,index,count)]
        payload=b''.join(s['parts'][i] for i in range(count))
        s['parts'].clear()
        if len(payload)>2200000:return []
        nonce=s['nonce']
        msg=json.loads(unseal(derive(self.secret,"dual52/request/"+nonce),payload).decode("utf8"))
        # Mark this transaction complete before dispatch. Retransmissions only get cached data.
        s['reply']=[]
        self.lastSeen=now
        raw=self.handle(msg)
        if raw is None:return []
        encoded=seal(derive(self.secret,"dual52/reply/"+nonce),raw).encode("ascii")
        total=(len(encoded)+CHUNK-1)//CHUNK
        if total>MAXPART:return []
        s['reply']=[self.pack(b'R',rid,i,total,encoded[i*CHUNK:(i+1)*CHUNK]) for i in range(total)]
        return s['reply']
    def loop(self,alive):
        next_beat=0
        start=time.monotonic()
        s=self.sock
        while alive():
            try:
                now=time.monotonic()
                if now>=next_beat:
                    next_beat=now+(2 if now-start<60 else 15)
                    s.send(b'KMG52')
                record=s.recv(1300)
                for i,packet in enumerate(self.process(record)):
                    if not alive():return
                    if i and i%16==0:time.sleep(.009)
                    s.send(packet)
                self.warning=''
            except (socket.timeout,ConnectionResetError,ConnectionRefusedError):continue
            except OSError:
                self.warning='网络发生变化，请重新核对两端地址'
                time.sleep(.45)
            except (ValueError,TypeError,KeyError,OverflowError,RecursionError):continue
            except Exception:
                self.warning='数据处理失败，请重新连接'
                time.sleep(.2)

