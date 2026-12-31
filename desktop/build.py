"""Rebuild a TapDeck release from the original Windows v5.2.1 bundle."""
from pathlib import Path
import struct, sys, zlib, marshal, hashlib
src=Path(__file__).resolve().parent
assert sys.version_info[:2]==(3,10), 'Use Python 3.10'
original,target=map(Path,sys.argv[1:3])
if original.resolve()==target.resolve(): raise ValueError("Choose a different destination")
data=original.read_bytes()
if hashlib.sha256(data).hexdigest()!='cc11d0ed3aae4a8ad5782386e4746cc7ce611535bc7e5b98b75eacd4b2e88f43':
    raise ValueError("Expected the original KeymouseGo_v5.2.1_win.exe")
footer=struct.Struct("!8sIIII64s")
entry=struct.Struct("!IIIIbc")
magic,size,table,tsize,version,dll=footer.unpack(data[-footer.size:])
assert magic==b'MEI\014\013\012\013\016' and version==310
base=len(data)-size
i=base+table
from winicon import with_icon
import base64
icon=(src/"link.ico").read_bytes()
body=bytearray(with_icon(data[:base],icon))
body.extend(data[base:i])
newbase=len(body)-table
records=bytearray()
found=False
while i<base+table+tsize:
    length,pos,packed,unpacked,flag,kind=entry.unpack_from(data,i)
    name=data[i+entry.size:i+length].split(b'\0')[0]
    if kind==b's' and name==b'KeymouseGo':
        code=(src/'script_keys.py').read_text(encoding='utf-8-sig')
        code+="\n"+(src/'remote.py').read_text(encoding='utf-8-sig')
        code+="\nICON_BYTES=base64.b64decode("+repr(base64.b64encode(icon))+")\n"
        for mod in ("interfaces.py","gateway.py","dual.py","editor.py","shell.py","tasks.py","library.py"): code+="\n"+(src/mod).read_text(encoding="utf-8-sig")
        if len(sys.argv)>3:
            code+='\n'+Path(sys.argv[3]).read_text(encoding='utf-8-sig')
        payload=marshal.dumps(compile(code,'script_keys.py','exec'))
        blob=zlib.compress(payload,9)
        records.extend(entry.pack(32,len(body)-newbase,len(blob),len(payload),1,b's'))
        records.extend(b'script_keys'.ljust(32-entry.size,b'\0'))
        body.extend(blob)
        found=True
    records.extend(data[i:i+length])
    i+=length
assert found and i==len(data)-footer.size
offset=len(body)-newbase
body.extend(records)
body.extend(footer.pack(magic,offset+len(records)+footer.size,offset,len(records),version,dll))
target.write_bytes(body)
print(target,len(body))

