"""Install prebuilt PNG icon resources into the verified Windows bootloader."""
import ctypes as ct,struct,tempfile
from pathlib import Path

def with_icon(boot,ico):
    marker,kind,count=struct.unpack_from('<HHH',ico)
    assert marker==0 and kind==1 and count==10
    group=bytearray(ico[:6])
    with tempfile.TemporaryDirectory() as d:
        stub=Path(d)/'link.exe'
        stub.write_bytes(boot)
        lib=ct.WinDLL("kernel32",use_last_error=True)
        lib.BeginUpdateResourceW.restype=ct.c_void_p
        handle=ct.c_void_p(lib.BeginUpdateResourceW(str(stub),False))
        if not handle.value:raise ct.WinError(ct.get_last_error())
        def put(t,n,data):
            if not lib.UpdateResourceW(handle,t,n,0,data,len(data)):
                raise ct.WinError(ct.get_last_error())
        try:
            for i in range(count):
                pos=6+i*16
                size,start=struct.unpack_from('<II',ico,pos+8)
                group+=ico[pos:pos+12]+struct.pack("<H",i+1)
                data=ico[start:start+size]
                assert len(data)==size and data.startswith(b'\x89PNG')
                put(3,i+1,data)
            put(14,1,bytes(group))
        except:
            lib.EndUpdateResourceW(handle,True)
            raise
        if not lib.EndUpdateResourceW(handle,False):raise ct.WinError(ct.get_last_error())
        return stub.read_bytes()
