"""Select preferred, non-transient addresses on Windows adapters with a gateway."""
import ctypes as ct, socket
def interfaces():
    u=ct.c_uint32
    ptr=ct.c_void_p
    class Addr(ct.Structure):
        _fields_=[('size',u),('flags',u),('next',ptr),('sa',ptr),('length',ct.c_int)]
    class Unicast(ct.Structure):
        _fields_=Addr._fields_+[('padded',u),('prefix',u),('suffix',u),('dad',u),('valid',u),('preferred',u)]
    class Adapter(ct.Structure):
        _fields_=[('size',u),('index',u),('next',ptr),('id',ptr),('unicast',ptr),('anycast',ptr),('multicast',ptr),('dns',ptr),('suffix',ptr),('description',ptr),('name',ct.c_wchar_p),('mac',ct.c_ubyte*8),('macLen',u),('flags',u),('mtu',u),('type',u),('status',u),('v6index',u),('zones',u*16),('prefix',ptr),('tx',ct.c_uint64),('rx',ct.c_uint64),('wins',ptr),('gateway',ptr),('metric4',u),('metric6',u)]
    def rows(p,t):
        while p:
            entry=t.from_address(p)
            yield entry
            p=entry.next
    def ipaddr(item):
        if not item.sa or item.length<8:return ""
        raw=ct.string_at(item.sa,item.length)
        f=int.from_bytes(raw[:2],"little")
        if f==socket.AF_INET:return socket.inet_ntop(f,raw[4:8])
        if f==socket.AF_INET6 and len(raw)>=24:return socket.inet_ntop(f,raw[8:24])
        return ""
    n=u(16384)
    for _ in range(3):
        buf=ct.create_string_buffer(n.value)
        rc=ct.windll.iphlpapi.GetAdaptersAddresses(0,0x80|2|4|8,None,buf,ct.byref(n))
        if rc!=111:break
    if rc:raise OSError(rc)
    out={}
    for a in rows(ct.addressof(buf),Adapter):
        if a.status!=1 or a.type==24 or a.size<ct.sizeof(Adapter):continue
        gws=[ipaddr(g) for g in rows(a.gateway,Addr)]
        for item in rows(a.unicast,Unicast):
            ip=ipaddr(item)
            if not ip or item.dad!=4 or not item.preferred:continue
            v6=':' in ip
            if v6 and ip[0] not in "23":continue
            if not v6 and ip.startswith(('0.','127.','169.254.')):continue
            gateway=next((g for g in gws if g and (':' in g)==v6),'')
            temp=v6 and bool(item.flags&2 or item.suffix==5)
            rank=(0 if gateway else 4)+(1 if temp else 0 if v6 else 2)
            label=("临时 IPv6" if temp else "公网 IPv6" if v6 else "局域网 IPv4" if gateway else "其他 IPv4")
            out[ip]=(rank,a.metric6 if v6 else a.metric4,label,gateway,a.v6index,a.name)
    return out

def direct_addresses():
    try:
        info=interfaces()
        if info:
            routed=[ip for ip,x in info.items() if x[3]]
            return sorted(routed or info,key=lambda ip:info[ip][:2])
    except Exception:pass
    ips=[]
    try:
        for a in socket.getaddrinfo(socket.gethostname(),None,0,socket.SOCK_STREAM):
            ip=a[4][0]
            if ':' in ip and ip[0] not in '23':continue
            if not ip.startswith(('127.','169.254.','0.')) and ip not in ips:ips.append(ip)
    except OSError:pass
    return sorted(ips,key=lambda v:':' not in v)


