"""Shared window styling, script management and local task approval."""
from PySide6.QtGui import QPalette

class DarkWindows(QObject):
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Show and isinstance(obj,W.QWidget) and obj.isWindow():
            try:
                flag=ctypes.c_int(1)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(obj.winId())),20,ctypes.byref(flag),4)
            except Exception:pass
        return False

def style_app(app):
    app.setApplicationDisplayName("TapDeck")
    app.setStyle("Fusion")
    pal=app.palette()
    for role,color in [(QPalette.Window,'#101419'),(QPalette.Button,'#202832'),(QPalette.Base,'#111820'),
            (QPalette.AlternateBase,'#151b22'),(QPalette.ButtonText,'#e4ecf5'),(QPalette.Highlight,'#21564c'),
            (QPalette.Text,'#e4ecf5'),(QPalette.HighlightedText,'#95f1d9'),(QPalette.WindowText,'#e4ecf5'),
            (QPalette.Link,'#65e1c2'),(QPalette.PlaceholderText,'#8699ab')]:
        pal.setColor(role,QColor(color))
    app.setPalette(pal)
    app.tint=DarkWindows(app)
    app.installEventFilter(app.tint)
    app.setStyleSheet(THEME+"""
QMenu{background:#171f28;border:1px solid #34404e;padding:5px}
QMenu::item{padding:7px 22px;border-radius:4px}
QMenu::item:selected,QComboBox QAbstractItemView::item:selected{background:#21433e}
QLineEdit:focus,QPlainTextEdit:focus,QSpinBox:focus,QComboBox:focus{border:1px solid #54c9b1}
QScrollBar:horizontal{height:10px;background:#13191e}
QScrollBar::handle:horizontal{background:#3c4c5c;border-radius:4px;min-width:30px}
QScrollBar::sub-line:horizontal,QScrollBar::add-line:horizontal{width:0}
QSlider::groove:horizontal{height:4px;background:#334150;border-radius:2px}
QSlider::sub-page:horizontal{background:#65e1c2}
QSlider::handle:horizontal{background:#65e1c2;width:14px;margin:-5px 0;border-radius:7px}
QDialog QPushButton{min-height:20px}
QDialog QLabel#title{font-size:20px}
QDialog QTableWidget QPushButton{padding:3px 8px}
QLabel#hint{background:#1a302f;color:#8ae8d2;border-radius:6px;padding:11px}
""")

def header(layout,tag,title):
    label(layout,'TAPDECK   /   '+tag,'mono')
    label(layout,title,'title')

def choose_local(parent,title,filters,location=None):
    path,_=W.QFileDialog.getOpenFileName(parent,title,str(location or ROOT),filters,options=W.QFileDialog.DontUseNativeDialog)
    return path

class ApproveTask(W.QDialog):
    def __init__(self,parent,raw):
        super().__init__(parent)
        self.book=parent.book
        self.setWindowTitle("TapDeck  ·  授权任务")
        self.setMinimumWidth(540)
        v=W.QVBoxLayout(self)
        v.setContentsMargins(24,22,24,22)
        v.setSpacing(12)
        header(v,"PERMISSIONS","允许配对手机运行这个文件？")
        label(v,"任务文件","small")
        self.path=W.QLineEdit(raw)
        self.path.setReadOnly(True)
        v.addWidget(self.path)
        self.py=W.QLineEdit()
        if Path(raw).suffix.lower()=='.py':
            label(v,"Python 解释器   /   可选择项目虚拟环境中的 python.exe","small")
            row=line(v)
            self.py.setText(find_python())
            self.py.setPlaceholderText('请选择 python.exe')
            row.addWidget(self.py,1)
            btn(row,"选择",self.select)
        self.notice=label(v,"仅授权可信文件。程序使用当前用户权限，在脚本所在目录执行。\n手机可直接触发，不能修改文件或传入参数。请确保依赖和目录可信。\n文件变化后需重新授权并重新绑定数字。","hint")
        self.notice.setWordWrap(True)
        self.ok=W.QCheckBox("我已检查此文件和依赖，允许配对手机一键运行")
        v.addWidget(self.ok)
        r=line(v)
        r.addStretch()
        btn(r,"取消",self.reject)
        b=btn(r,"授权并添加",self.submit,"accent")
        b.setEnabled(False)
        self.ok.toggled.connect(b.setEnabled)
        self.py.textChanged.connect(lambda *_:self.ok.setChecked(False))
        self.raw=raw
    def select(self):
        path=choose_local(self,"选择 Python 解释器","Python (python.exe python3.exe)")
        if path:self.py.setText(path)
    def submit(self):
        if not self.ok.isChecked():return
        try:
            self.book.allow(check_task(self.raw,self.py.text().strip()))
            self.accept()
        except (ValueError,OSError) as e:self.notice.setText(str(e))

class LibraryDialog(W.QDialog):
    def __init__(self,w,external=False):
        super().__init__(w)
        self.setWindowTitle('TapDeck  ·  脚本管理')
        self.resize(756,506)
        self.w=w
        self.k=w.script_keys
        self.book=self.k.book
        self.layoutBox=v=W.QVBoxLayout(self)
        v.setContentsMargins(24,21,24,21)
        v.setSpacing(12)
        header(v,'LIBRARY','脚本管理')
        r=line(v)
        self.tabs=[btn(r,'录制脚本',lambda:self.switch(False),'tab'),btn(r,'外部任务',lambda:self.switch(True),'tab')]
        for b in self.tabs:b.setCheckable(True)
        r.addStretch()
        self.search=W.QLineEdit()
        self.search.setPlaceholderText('搜索名称')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.fill)
        r.addWidget(self.search)
        self.table=t=W.QTableWidget(0,3)
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(43)
        t.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        t.setSelectionMode(W.QAbstractItemView.SingleSelection)
        t.setAlternatingRowColors(True)
        t.setShowGrid(False)
        t.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        t.horizontalHeader().setSectionResizeMode(0,W.QHeaderView.Stretch)
        t.setColumnWidth(1,123)
        t.setColumnWidth(2,169)
        t.itemSelectionChanged.connect(self.updateInfo)
        t.cellDoubleClicked.connect(lambda *_:self.openItem() if not self.external else None)
        v.addWidget(t,1)
        self.info=label(v,'','hint')
        self.info.setWordWrap(True)
        self.info.setMinimumHeight(55)
        self.info.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        r=line(v)
        self.addBtn=btn(r,"添加任务",self.addTask,'accent')
        self.openBtn=btn(r,'打开编辑',self.openItem,'accent')
        self.renameBtn=btn(r,'重命名',self.rename)
        self.duplicateBtn=btn(r,'创建副本',self.copy)
        self.testBtn=btn(r,'在电脑运行',self.runLocal,'soft')
        self.removeBtn=btn(r,'移到归档',self.remove,'stop')
        self.folderBtn=btn(r,'打开目录',lambda:os.startfile(str(SCRIPTS)))
        r.addStretch()
        btn(r,'完成',self.accept)
        self.switch(external)
    def switch(self,ext):
        self.external=ext
        for i,b in enumerate(self.tabs):b.setChecked(i==int(ext))
        for b in (self.openBtn,self.renameBtn,self.duplicateBtn,self.folderBtn):b.setVisible(not ext)
        self.addBtn.setVisible(ext)
        self.testBtn.setVisible(ext)
        self.addBtn.setText('＋ 添加任务')
        self.removeBtn.setText('撤销授权' if ext else '移到归档')
        self.table.setHorizontalHeaderLabels(['名称','类型','授权状态' if ext else '运行热键'])
        self.search.clear()
        self.fill()
    def fill(self,*_):
        term=self.search.text().strip().casefold()
        data=[(i,t['name'],t['kind'],'仅本次有效' if self.book.sessionOnly else '已授权') for i,t in self.book.entries.items()] if self.external else [(n,n,'录制脚本',self.k.mapping.get(n,'—')) for n in self.w.scripts]
        self.rows=[x for x in data if term in x[1].casefold()]
        self.table.clearContents()
        self.table.setRowCount(len(self.rows))
        for i,row in enumerate(self.rows):
            for j,value in enumerate(row[1:]):
                it=W.QTableWidgetItem(value)
                if j==1:it.setForeground(QColor('#65e1c2'))
                self.table.setItem(i,j,it)
        if self.rows:self.table.selectRow(0)
        self.updateInfo()
    def current(self):
        i=self.table.currentRow()
        return self.rows[i][0] if 0<=i<len(self.rows) else None
    def updateInfo(self):
        i=self.current()
        for b in (self.openBtn,self.renameBtn,self.duplicateBtn,self.testBtn,self.removeBtn):b.setEnabled(bool(i))
        if self.external:
            t=self.book.entries.get(i)
            msg=self.book.last if self.book.broken else ('已授权   /   '+t['path'] if t else '可添加 Python、BAT 和 CMD 文件。')+'\n手机刷新后，在「桌面数字键」绑定任务。更新文件后重新添加即可授权新版本。'
        else:msg="双击脚本打开动作编辑器。重命名保留电脑热键，手机数字键请重新绑定。\n移到归档的脚本保存在 scripts / archive 文件夹。"
        self.info.setText(msg)
        self.info.setToolTip(msg)
    def addTask(self):
        path=choose_local(self,'选择本机脚本','Python 与批处理 (*.py *.bat *.cmd)')
        if path and ApproveTask(self,path).exec():
            self.search.clear()
            self.fill()
            self.table.selectRow(len(self.rows)-1)
    def openItem(self):
        if self.current():
            self.w.choice_script.setCurrentText(self.current())
            self.accept()
    def runLocal(self):
        i=self.current()
        if i and self.external:
            try:
                self.book.launch(i)
                self.accept()
            except ValueError as e:self.info.setText(str(e))
    def rename(self):self.modify('rename')
    def copy(self):self.modify('copy')
    def remove(self):
        ident=self.current()
        if not ident:return
        q=W.QMessageBox
        if self.external:
            if q.question(self,"撤销授权","解除手机对该任务的运行权限？原文件会保留。",q.Yes|q.No,q.No)==q.Yes:
                try:self.book.revoke(ident)
                except (OSError,ValueError) as e:self.info.setText(str(e));return
                self.fill()
        elif q.question(self,"归档脚本","移到归档并解除电脑热键？",q.Yes|q.No,q.No)==q.Yes:self.modify('archive')
    def modify(self,action):
        name=self.current()
        if not name:return
        try:
            source=safe_path(name)
            if action=='archive':
                dest=SCRIPTS/'archive'
                dest.mkdir(exist_ok=True)
                if dest.resolve().parent!=SCRIPTS.resolve():raise ValueError('归档目录不可用')
                dest=dest/(time.strftime('%Y%m%d-%H%M%S-')+source.name)
            else:
                stem,ok=W.QInputDialog.getText(self,"创建副本" if action=='copy' else "重命名","脚本名称",W.QLineEdit.Normal,source.stem+(' - 副本' if action=='copy' else ''))
                if not ok:return
                stem=stem.strip()
                if not stem or len(stem)>100 or stem.endswith('.') or re.search(r'[<>:"/\\|?*\x00-\x1f]',stem):raise ValueError("名称不可用")
                dest=SCRIPTS/(stem+source.suffix)
                if dest.is_reserved() or dest.name.casefold() in {k.casefold() for k in self.k.mapping}:raise ValueError("名称不可用或已有绑定")
            if dest.exists():raise ValueError('名称已被占用')
            if action=='copy':
                raw=source.read_bytes()
                with dest.open('xb') as f:f.write(raw)
            else:
                source.rename(dest)
                updated=dict(self.k.mapping)
                hot=updated.pop(name,None)
                if hot and action=='rename':updated[dest.name]=hot
                try:save(updated)
                except OSError:
                    dest.rename(source)
                    raise
                self.k.mapping=updated
            self.k.reload_list()
            if action!='archive':self.w.choice_script.setCurrentText(dest.name)
            self.k.refresh()
            self.fill()
        except (ValueError,OSError) as e:self.info.setText(str(e))

def manage(w,external=False):
    k=w.script_keys
    if k.busy or k.book.active or w.state!=State.IDLE or not w.studio.confirm():return
    k.busy=True
    k.pending=None
    try:
        k.reload_list()
        d=LibraryDialog(w,external)
        d.exec()
        d.deleteLater()
    finally:
        k.busy=False
        k.refresh()
        w.studio.sync()

