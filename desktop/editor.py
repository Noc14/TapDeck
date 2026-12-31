import json5
from PySide6.QtCore import QSize, QEvent
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap, QPainter, QPen
OPS={'key down':'按键按下','key up':'按键松开','mouse move':'鼠标移动','mouse left down':'左键按下','mouse left up':'左键松开','mouse right down':'右键按下','mouse right up':'右键松开','mouse middle down':'中键按下','mouse middle up':'中键松开','mouse wheel up':'滚轮向上','mouse wheel down':'滚轮向下'}
def category(kind):
    return 'EK' if kind.startswith('key ') else 'EM'

def parse_source(text):
    try:return json.loads(text)
    except ValueError:
        try:
            if not any(x in text for x in ("//","/*","'")):
                return json.loads(TOKENS.sub(lambda m:'"'+m[1]+'"' if m[1] else (m[0] if m[0].startswith('"') else ''),text))
        except ValueError:pass
        return json5.loads(text)

def validate_steps(rows):
    if not isinstance(rows,list) or len(rows)>10000:raise ValueError('动作列表无效或超过 10000 步')
    for i,x in enumerate(rows,1):
        def require(test,reason):
            if not test:raise ValueError('第 %d 步 · '%i+reason)
        require(isinstance(x,dict) and set(x)=={'type','delay','event_type','action_type','action'} and x['type']=='event','仅支持录制的键盘及鼠标动作')
        kind=x['action_type']
        require(isinstance(kind,str) and kind in OPS and category(kind)==x['event_type'],'动作类型无效')
        require(type(x['delay'])==int and 0<=x['delay']<=86400000,'等待应为 0 到 86400000 毫秒')
        a=x['action']
        require(isinstance(a,list),'参数应为数组')
        if x['event_type']=='EK':
            require(len(a)==3 and type(a[0])==int and 1<=a[0]<=254 and isinstance(a[1],str) and 0<len(a[1])<=64 and type(a[2])==int and a[2] in (0,1),'按键应为 [键码, 键名, 扩展位]')
        else:
            require(len(a)==2 and (all(type(v)==int and -65535<=v<=65535 for v in a) or all(isinstance(v,str) and re.fullmatch(r'(?:0|1)\.\d{1,16}%',v) and float(v[:-1])<=1 for v in a)),'坐标应为整数像素，或原始相对坐标')
    return rows

def safe_path(name):
    if not isinstance(name,str) or Path(name).name!=name or not name.endswith(('.json5','.txt')):raise ValueError('无效脚本名')
    path=SCRIPTS/name
    if path.is_symlink() or not path.is_file() or path.resolve().parent!=SCRIPTS.resolve():raise ValueError('脚本已移走或不可用')
    return path

def decode_legacy(d):
    if not all(isinstance(x,list) and len(x)==4 and isinstance(x[1],str) and isinstance(x[2],str) for x in d):
        raise ValueError('旧格式每一步需要 [等待, 事件, 动作, 参数]')
    return validate_steps([dict(type='event',delay=x[0],event_type=x[1].upper(),action_type=x[2].lower(),action=x[3]) for x in d])

def read_script(name):
    path=safe_path(name)
    if path.stat().st_size>2000000:raise ValueError('超过 2 MB，请在电脑文件管理中编辑')
    content=path.read_bytes()
    try:text=content.decode('utf-8-sig')
    except UnicodeError:text=content.decode('gbk')
    steps=None
    try:
        d=parse_source(text)
        if isinstance(d,list):
            rows=decode_legacy(d)
        elif set(d)=={'scripts'}:rows=d['scripts']
        else:rows=None
        steps=validate_steps(rows)
    except Exception:pass
    return dict(text=text,steps=steps,revision=hashlib.sha256(content).hexdigest())

def encode_steps(rows):
    validate_steps(rows)
    if not rows:return EMPTY
    return ('{\n  "scripts": [\n    '+',\n    '.join(json.dumps(e,ensure_ascii=False) for e in rows)+'\n  ]\n}\n').encode('utf8')
def replace_script(name,rev,data):
    if len(data)>2000000:raise ValueError('脚本过大，无法保存')
    path=safe_path(name)
    before=path.read_bytes()
    if hashlib.sha256(before).hexdigest()!=rev:raise ValueError('脚本已被另一端修改，请先重新加载')
    if before==data:return
    temp=path.with_name('.kmg-'+secrets.token_hex(10)+'.tmp')
    backup=path.with_name(path.name+'.bak')
    try:
        with temp.open("xb") as f:
            f.write(before)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp,backup)
        with temp.open("xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if safe_path(name).read_bytes()!=before:raise ValueError("文件已更改，请重新加载")
        os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)
def write_steps(name,rev,steps):
    current=read_script(name)
    if current['steps'] is None:raise ValueError('高级脚本需要在电脑源码页编辑')
    data=encode_steps(steps)
    if current["text"].lstrip().startswith("[") and steps:
        data=(json.dumps([[x['delay'],x['event_type'],x['action_type'],x['action']] for x in steps],ensure_ascii=False)+"\n").encode('utf8')
    replace_script(name,rev,data)
def coord(v):
    return ('%.2f%%'%(float(v[:-1])*100)) if isinstance(v,str) else str(v)
def param_label(x):
    a=x['action']
    return (a[1]+'    ·    VK '+str(a[0])) if x['event_type']=='EK' else ('当前位置' if a==[-1,-1] else 'X  '+coord(a[0])+'      Y  '+coord(a[1]))

class StepDialog(W.QDialog):
    def __init__(self,parent,x):
        super().__init__(parent)
        self.setWindowTitle("编辑动作")
        self.setMinimumWidth(390)
        self.value=None
        layout=W.QVBoxLayout(self)
        header(layout,"EDITOR","编辑动作")
        layout.setContentsMargins(22,20,22,20)
        layout.setSpacing(14)
        form=W.QFormLayout()
        form.setSpacing(12)
        layout.addLayout(form)
        self.delay=W.QSpinBox()
        self.delay.setRange(0,86400000)
        self.delay.setSuffix(" ms")
        self.delay.setValue(x['delay'])
        self.kind=W.QComboBox()
        for op,t in OPS.items():self.kind.addItem(t,op)
        self.kind.setCurrentIndex(self.kind.findData(x['action_type']))
        form.addRow("等待",self.delay)
        form.addRow("动作",self.kind)
        self.stack=W.QStackedWidget()
        layout.addWidget(self.stack)
        keypage=W.QWidget()
        k=W.QFormLayout(keypage)
        k.setContentsMargins(0,0,0,0)
        self.vk=W.QComboBox()
        self.vk.setMaxVisibleItems(12)
        a=x['action']
        self.original=a if x['event_type']=='EK' else [65,'A',0]
        for i in range(1,255):
            name=rec.HookConstants.IDToName(i)
            if i==self.original[0]:name=self.original[1]
            self.vk.addItem("%03d     %s"%(i,name or ("VK "+str(i))),i)
        self.vk.setCurrentIndex(self.original[0]-1)
        k.addRow('按键',self.vk)
        self.ext=W.QCheckBox('扩展键')
        self.ext.setChecked(bool(self.original[2]))
        k.addRow('',self.ext)
        self.stack.addWidget(keypage)
        mouse=W.QWidget()
        m=W.QFormLayout(mouse)
        m.setContentsMargins(0,0,0,0)
        pair=a if x['event_type']=='EM' else [-1,-1]
        self.x=W.QLineEdit(str(pair[0]))
        self.y=W.QLineEdit(str(pair[1]))
        m.addRow('X',self.x)
        m.addRow('Y',self.y)
        m.addRow(W.QLabel('整数像素，或原始比例（0.5% 表示一半）。'))
        self.stack.addWidget(mouse)
        self.kind.currentIndexChanged.connect(self.mode)
        self.mode()
        self.info=W.QLabel('')
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        bar=W.QHBoxLayout()
        bar.addStretch()
        for title,fn in [('取消',self.reject),('应用',self.submit)]:
            b=W.QPushButton(title)
            b.clicked.connect(fn)
            if title=='应用':b.setObjectName('accent')
            bar.addWidget(b)
        layout.addLayout(bar)
    def mode(self,*args):
        self.stack.setCurrentIndex(0 if category(self.kind.currentData())=='EK' else 1)
    def submit(self):
        try:
            op=self.kind.currentData()
            if category(op)=='EK':
                i=self.vk.currentData()
                name=self.original[1] if i==self.original[0] else rec.HookConstants.IDToName(i)
                a=[i,name or ('VK '+str(i)),int(self.ext.isChecked())]
            else:
                a=[s if s.endswith('%') else int(s) for s in [self.x.text().strip(),self.y.text().strip()]]
            x=dict(delay=self.delay.value(),action=a,type='event',event_type=category(op),action_type=op)
            validate_steps([x])
            self.value=x
            self.accept()
        except Exception as e:self.info.setText(str(e))
