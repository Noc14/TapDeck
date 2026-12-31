"""Local, explicit file approvals. A remote request supplies only an opaque ID."""
from PySide6.QtCore import QProcess, QProcessEnvironment
TASK_FILE=ROOT/"TapDeck-tasks.dat"

def regular_local(raw):
    p=Path(raw)
    if not p.is_absolute() or len(p.drive)!=2 or ':' in str(p)[2:] or p.is_symlink():
        raise ValueError("请选择本地磁盘上的普通文件")
    if ctypes.windll.kernel32.GetDriveTypeW(p.anchor)!=3:
        raise ValueError("仅支持本机固定磁盘")
    path=p.resolve(strict=True)
    if path!=p or not path.is_file() or path.stat().st_size>32*1024*1024:
        raise ValueError("不支持链接、目录或超过 32 MB 的文件")
    return path

def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check_task(raw,interpreter=""):
    path=regular_local(raw)
    ext=path.suffix.lower()
    if ext not in ('.py','.cmd','.bat'):
        raise ValueError("只支持 .py、.bat 和 .cmd 文件")
    if ext=='.py':
        exe=regular_local(interpreter)
        if exe.name.lower() not in ('python.exe','python3.exe'):
            raise ValueError("请选择本机 Python 环境中的 python.exe")
    else:
        if not re.fullmatch(r'[\w .-]+',path.name) or path.name.startswith(('.', ' ')):
            raise ValueError("批处理文件名只能包含中英文、数字、空格、点、横线和下划线")
        buf=ctypes.create_unicode_buffer(512)
        if not 0<ctypes.windll.kernel32.GetSystemDirectoryW(buf,512)<512:raise ValueError('系统目录不可用')
        exe=regular_local(Path(buf.value)/'cmd.exe')
    return dict(name=path.name,path=str(path),digest=file_hash(path),kind=ext[1:].upper(),
                engine=str(exe),engineHash=file_hash(exe))

def find_python():
    for part in os.environ.get('PATH','').split(os.pathsep):
        p=Path(part.strip('"'))/'python.exe'
        if p.is_absolute() and len(p.drive)==2 and 'windowsapps' not in str(p).lower() and p.is_file():
            return str(p)
    return ''

class TaskBook(QObject):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        self.entries={}
        self.active=''
        self.last=''
        self.process=QProcess(self)
        self.process.setStandardOutputFile(QProcess.nullDevice())
        self.process.setStandardErrorFile(QProcess.nullDevice())
        self.process.setStandardInputFile(QProcess.nullDevice())
        self.process.finished.connect(self.complete)
        self.process.errorOccurred.connect(self.failure)
        self.broken=False
        self.sessionOnly=False
        if TASK_FILE.exists():
            try:
                data=json.loads(vault(TASK_FILE.read_bytes(),False))
                if not isinstance(data,dict) or not all(re.fullmatch(r'[0-9a-f]{64}',i) and isinstance(t,dict) and all(isinstance(t.get(k),str) for k in ('name','path','digest','engine','engineHash','kind')) for i,t in data.items()):raise ValueError()
                self.entries=data
            except Exception:
                self.broken=True
                self.last='任务授权文件不可用。请先在电脑备份并移走 TapDeck-tasks.dat。'
    def commit(self,new):
        if self.broken:raise ValueError(self.last)
        tmp=TASK_FILE.with_suffix('.tmp')
        try:
            tmp.write_bytes(vault(json.dumps(new,ensure_ascii=False).encode('utf8'),True))
            os.replace(tmp,TASK_FILE)
            self.sessionOnly=False
        except OSError:
            if TASK_FILE.exists():raise ValueError('无法写入现有授权文件，设置未更改')
            self.sessionOnly=True
        self.entries=new
    def allow(self,task):
        if self.active:raise ValueError('请先停止当前任务')
        changed=dict(self.entries)
        for old,row in self.entries.items():
            if Path(row['path'])==Path(task['path']):del changed[old]
            elif row['name'].casefold()==task['name'].casefold():raise ValueError('已有同名任务，请先在电脑更改文件名')
        ident=secrets.token_hex(32)
        changed[ident]=task
        self.commit(changed)
        return ident
    def revoke(self,ident):
        if self.active:raise ValueError('请先停止当前任务')
        new=dict(self.entries)
        del new[ident]
        self.commit(new)
    def public(self):
        return [dict(id=i,name=v['name'],key='',empty=False,kind=v['kind']) for i,v in self.entries.items()]
    def announce(self,msg):
        self.last=msg
        self.w.tnumrd.setText(msg)
        self.w.textlog.append(time.strftime('%H:%M:%S  ')+msg)
        if hasattr(self.w,'studio'):self.w.studio.sync_state()
    def launch(self,ident):
        if self.active or self.w.state!=State.IDLE or self.w.studio.dirty:raise ValueError('电脑正在执行或编辑，请先停止或保存')
        t=self.entries.get(ident)
        if not t:raise ValueError("授权已失效，请刷新")
        try:current=check_task(t['path'],t['engine'])
        except (OSError,ValueError):raise ValueError('任务文件或解释器不可用，请在电脑重新授权')
        if t!=current:raise ValueError("文件或解释器已改变，请在电脑重新授权并重新绑定数字")
        env=QProcessEnvironment.systemEnvironment()
        for key in ('PYTHONHOME','PYTHONPATH','_MEIPASS2','QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH'):
            env.remove(key)
        self.process.setProcessEnvironment(env)
        self.process.setWorkingDirectory(str(Path(t['path']).parent))
        args=[t['path']] if t['kind']=='PY' else ['/d','/q','/v:off','/c','.\\'+t['name']]
        self.active=ident
        self.announce("正在运行 · "+t['name'])
        self.process.start(t['engine'],args)
        if not self.process.waitForStarted(1200):
            self.active=''
            self.announce('启动失败，请检查本机任务和解释器')
            raise ValueError(self.last)
    def failure(self,err):
        if err==QProcess.FailedToStart:
            self.active=''
            self.announce('任务未能启动')
    def complete(self,code,status):
        name=self.entries.get(self.active,{}).get('name','任务')
        self.active=''
        self.announce(('已停止' if status==QProcess.CrashExit else '已完成' if not code else '退出码 '+str(code))+' · '+name)
    def stop(self):
        if self.active:self.process.kill()

