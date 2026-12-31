"""Optional, user-confirmed local PCP lease for this app only (RFC 6887)."""
import socket,struct,time,secrets,threading

class GatewayLease:
    def __init__(self,addr,port,info,report):
        self.address=addr
        self.packed=socket.inet_pton(socket.AF_INET6,addr)
        gateway=info[3]
        if self.packed[0]&0xe0!=0x20 or not gateway.lower().startswith("fe80:") or not info[4]:
            raise ValueError('无可用的本地 IPv6 网关')
        self.gateway=(gateway,5351,0,info[4])
        self.port=port
        self.nonce=secrets.token_bytes(12)
        self.stop=threading.Event()
        self.notify=report
    def packet(self,ttl):
        hdr=struct.pack("!BBHI16s",2,1,0,ttl,self.packed)
        body=struct.pack("!12sB3xHH16s",self.nonce,6,self.port,self.port,self.packed)
        return hdr+body+(b'\x02\0\0\0' if ttl else b'')
    def decode(self,data):
        if len(data)<24 or data[:2]!=b'\x02\x81':return None
        if data[3]:raise ValueError('路由器未授权此规则（PCP %d）'%data[3])
        if len(data)<60 or data[24:36]!=self.nonce or data[36]!=6:return None
        if struct.unpack('!HH',data[40:44])!=(self.port,self.port) or data[44:60]!=self.packed:return None
        return struct.unpack('!I',data[4:8])[0]
    def request(self,ttl):
        with socket.socket(socket.AF_INET6,socket.SOCK_DGRAM) as s:
            s.bind((self.address,0))
            s.connect(self.gateway)
            data=self.packet(ttl)
            for delay in ([1.1,2.1] if ttl else [.35]):
                if ttl and self.stop.is_set():return 0
                s.send(data)
                end=time.monotonic()+delay
                while time.monotonic()<end:
                    s.settimeout(max(.02,end-time.monotonic()))
                    try:d=s.recv(1100)
                    except socket.timeout:break
                    remaining=self.decode(d)
                    if remaining is not None:return remaining
            raise TimeoutError()
    def run(self):
        msg="已停止续期，已申请撤销临时规则。"
        try:
            while not self.stop.is_set():
                if interfaces().get(self.address,('',)*5)[3:5]!=(self.gateway[0],self.gateway[3]):
                    raise ValueError("网络已变化，请刷新地址。")
                ttl=self.request(600)
                if self.stop.is_set():break
                if ttl<2:raise ValueError("路由器未分配有效租期。")
                self.notify(self,'路由器已确认临时放行，租期 %d 秒，当前会话自动续期。请用手机测试。'%ttl,False)
                if self.stop.wait(max(1,ttl*.5)):break
        except ValueError as e:msg=str(e)
        except OSError:msg='路由器未确认 PCP，可能不支持。请仅对这台电脑手动放行 IPv6 TCP 48326。'
        finally:
            try:
                if interfaces().get(self.address,('',)*5)[3:5]==(self.gateway[0],self.gateway[3]):
                    self.request(0)
            except Exception:
                if self.stop.is_set():msg="已停止续期，未收到撤销确认，请等待规则过期。"
            self.notify(self,msg,True)

