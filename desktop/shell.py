THEME="""
QMainWindow,QDialog,QMessageBox,QWidget#base{background:#101419;color:#e6edf4}
QWidget{font:14px 'Microsoft YaHei UI';color:#dce5ed}
QFrame#rail,QFrame#top,QFrame#bottom{background:#151b22;border:0}
QFrame#rail{border-right:1px solid #28313b}
QFrame#top{border-bottom:1px solid #28313b}
QFrame#bottom{border-top:1px solid #28313b}
QLabel{background:transparent;border:0}
QLabel#small{font-size:13px;color:#90a2b5}
QLabel#mark{color:#0d2825;background:#63e6c3;font: bold 20px Consolas;border-radius:7px}
QLabel#brand{font:bold 21px 'Segoe UI';color:#f0f5fb}
QLabel#title{font:bold 22px 'Microsoft YaHei UI';color:#f4f9ff}
QLabel#mono{font:bold 13px Consolas;color:#65e1c2}
QPushButton,QToolButton{border:1px solid #34404e;border-radius:6px;background:#202832;padding:6px 12px;font-weight:500;color:#e4ecf5}
QPushButton:hover,QToolButton:hover{background:#2a3845;border-color:#688399}
QPushButton:pressed{background:#385063}
QPushButton#accent{background:#65e1c2;color:#0b2422;border-color:#65e1c2;font-weight:bold}
QPushButton#accent:hover{background:#94f5df}
QPushButton#soft{background:#183531;color:#76eed1;border-color:#285b50}
QPushButton#stop{color:#ff94a0}
QPushButton#tab{background:transparent;border:0;border-radius:0;color:#94a6b9;padding:8px 12px;border-bottom:2px solid transparent}
QPushButton#tab:checked{color:#72e6c7;border-bottom:2px solid #72e6c7}
QPushButton:disabled,QPushButton#accent:disabled,QPushButton#stop:disabled,QPushButton#soft:disabled{background:#1a2027;border-color:#2a333e;color:#667787}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit{background:#0d1217;color:#e3edf7;border:1px solid #334150;padding:5px 7px;border-radius:5px;selection-background-color:#21564c;selection-color:white}
QPlainTextEdit{font:15px Consolas;color:#b3e7da}
QAbstractItemView{background:#161d25;border:1px solid #303b48;color:#dce7f2;outline:0;selection-background-color:#21433e;selection-color:#92f6dd}
QListWidget{background:transparent;border:0}
QListWidget::item{border-radius:6px;padding:2px;margin-bottom:3px}
QListWidget::item:hover{background:#202932}
QListWidget::item:selected{background:#21403b}
QTableWidget{background:#12181f;alternate-background-color:#151c24;gridline-color:#23313c;border:1px solid #27313d;border-radius:6px}
QTableWidget::item{padding:0 10px;border:0}
QHeaderView,QHeaderView::section{background:#1c242e;border:0;color:#97adbf}
QHeaderView::section{padding:9px 10px;font-size:13px}
QScrollBar:vertical{width:9px;background:#13191e;margin:0}
QScrollBar::handle:vertical{background:#3c4c5c;border-radius:4px;min-height:30px}
QScrollBar::sub-line:vertical,QScrollBar::add-line:vertical{height:0}
QScrollBar::sub-page:vertical,QScrollBar::add-page:vertical{background:transparent}
QToolTip{background:#213043;color:white;padding:4px}
QCheckBox{spacing:7px}
"""
def line(box,gap=8):
    l=W.QHBoxLayout()
    l.setSpacing(gap)
    box.addLayout(l)
    return l
def label(layout,s,style='',flex=0):
    t=W.QLabel(s)
    t.setObjectName(style)
    t.setTextFormat(Qt.PlainText)
    if flex:t.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
    layout.addWidget(t,flex)
    return t
def use(layout,w,width=0,height=34,style=''):
    w.setStyleSheet('')
    if style:w.setObjectName(style)
    w.setMinimumSize(width,height)
    w.setMaximumSize(16777215,height)
    w.setSizePolicy(W.QSizePolicy.Preferred,W.QSizePolicy.Fixed)
    layout.addWidget(w)
    w.show()
    return w
def btn(l,text,fn,style='',width=0):
    b=W.QPushButton(text)
    b.clicked.connect(lambda checked=False:fn())
    return use(l,b,width,34,style)
def panel(layout,name,vertical,pad,gap):
    f=W.QFrame()
    f.setObjectName(name)
    layout.addWidget(f)
    l=(W.QVBoxLayout if vertical else W.QHBoxLayout)(f)
    l.setContentsMargins(*pad)
    l.setSpacing(gap)
    return f,l
class Studio(QObject):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        k=self.k=w.script_keys
        self.dirty=self.pending=self.internal=False
        self.name=None
        self.rows=self.doc=None
        self.mode=0
        self.signature=None
        self.oldstate=w.state
        self.old=w.takeCentralWidget()
        self.old.hide()
        self.old.setParent(w)
        w.menuBar().hide()
        w.statusBar().hide()
        w.setStyleSheet(W.QApplication.instance().styleSheet())
        root=W.QWidget()
        root.setObjectName('base')
        w.setCentralWidget(root)
        layout=W.QVBoxLayout(root)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        _,top=panel(layout,"top",False,(22,14,22,14),10)
        ico=QIcon()
        for i in range(struct.unpack_from('<H',ICON_BYTES,4)[0]):
            length,pos=struct.unpack_from('<II',ICON_BYTES,14+16*i)
            pm=QPixmap()
            if pm.loadFromData(ICON_BYTES[pos:pos+length],"PNG"):ico.addPixmap(pm)
        W.QApplication.instance().setWindowIcon(ico)
        w.setWindowIcon(ico)
        logo=label(top,'')
        logo.setPixmap(ico.pixmap(35,35))
        logo.setFixedSize(35,35)
        logo.setAlignment(Qt.AlignCenter)
        label(top,'TapDeck','brand')
        top.addSpacing(3)
        label(top,'/  STUDIO   6.0','mono')
        top.addStretch()
        use(top,k.remote.btn)
        k.button.setText("脚本热键")
        use(top,k.button)
        self.settings_btn=btn(top,'设置',self.settings)
        center=line(layout,0)
        layout.setStretch(1,1)
        rail,side=panel(center,"rail",True,(14,20,14,16),13)
        rail.setFixedWidth(226)
        bar=line(side)
        label(bar,'脚本库','',1)
        self.count=label(bar,'','mono')
        self.files=W.QListWidget()
        side.addWidget(self.files,1)
        self.files.currentRowChanged.connect(self.pick)
        use(side,k.new_button,0,37,'soft')
        self.task_btn=btn(side,"＋ 外部任务",lambda:manage(w,True))
        use(side,w.bt_open_script_files)
        w.bt_open_script_files.setText('脚本管理')
        _,content=panel(center,"main",True,(23,18,23,15),11)
        center.setStretch(1,1)
        heading=line(content)
        titles=W.QVBoxLayout()
        titles.setSpacing(5)
        heading.addLayout(titles,1)
        self.title=label(titles,'','title')
        self.title.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        self.summary=label(titles,'','small')
        self.summary.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        self.reload_btn=btn(heading,'重新加载',self.reload)
        self.save_btn=btn(heading,'保存修改',self.save,'soft')
        self.save_btn.setShortcut('Ctrl+S')
        self.save_btn.setToolTip("保存脚本 (Ctrl+S)")
        tools=line(content,5)
        self.tabs=[]
        for i,t in enumerate(['动作','源码','日志']):
            b=btn(tools,t,lambda i=i:self.tab(i),'tab')
            b.setCheckable(True)
            self.tabs.append(b)
        tools.addStretch()
        self.tools=[btn(tools,t,fn) for t,fn in [('＋ 添加',lambda:self.edit(True)),('编辑',self.edit),('↑',lambda:self.move(-1)),('↓',lambda:self.move(1)),('删除',self.delete)]]
        self.pages=W.QStackedWidget()
        content.addWidget(self.pages,1)
        self.table=t=W.QTableWidget(0,4)
        self.pages.addWidget(t)
        t.setHorizontalHeaderLabels(['序号','等待  /  ms','动作','参数'])
        t.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        t.setSelectionMode(W.QAbstractItemView.SingleSelection)
        t.setAlternatingRowColors(True)
        t.setShowGrid(False)
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(36)
        h=t.horizontalHeader()
        h.setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        h.setStretchLastSection(True)
        for i,width in enumerate([74,126,155]):t.setColumnWidth(i,width)
        t.cellDoubleClicked.connect(lambda *_:self.edit())
        t.itemSelectionChanged.connect(self.enable_tools)
        self.source=W.QPlainTextEdit()
        self.pages.addWidget(self.source)
        self.source.textChanged.connect(self.typed)
        w.textlog.setStyleSheet('')
        w.textlog.setMinimumSize(0,0)
        w.textlog.setMaximumSize(16777215,16777215)
        self.pages.addWidget(w.textlog)
        self.message=label(content,'','small')
        self.message.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        _,bot=panel(layout,"bottom",False,(20,14,20,14),10)
        use(bot,w.btrecord,96,38)
        use(bot,w.btpauserecord,86,38)
        bot.addSpacing(4)
        w.tnumrd.setStyleSheet('')
        w.tnumrd.setMinimumSize(0,0)
        w.tnumrd.setMaximumSize(16777215,40)
        w.tnumrd.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        bot.addWidget(w.tnumrd,1)
        if w.tnumrd.text().lower().startswith("ready"):w.tnumrd.setText("就绪")
        use(bot,k.instant)
        label(bot,"循环","small")
        use(bot,w.stimes,64)
        self.stop=btn(bot,'停止',k.stop,'stop',76)
        use(bot,w.btrun,116,38,'accent')
        self.prefs=None
        self.sync()
        QTimer.singleShot(0,self.size)
    def size(self):
        w=self.w
        a=w.screen().availableGeometry()
        w.setMaximumSize(16777215,16777215)
        w.setMinimumSize(875,494)
        w.resize(min(1050,a.width()-36),min(706,a.height()-66))
        w.move(a.center()-w.rect().center())
    def settings(self):
        if not self.prefs:
            w=self.w
            self.prefs=p=W.QDialog(w)
            p.setWindowTitle('录制与运行设置')
            p.setMinimumWidth(398)
            form=W.QFormLayout(p)
            form.setContentsMargins(24,20,24,22)
            form.setSpacing(12)
            banner=W.QLabel("TAPDECK   /   SETTINGS")
            banner.setObjectName('mono')
            form.addRow(banner)
            head=W.QLabel("录制与运行")
            head.setObjectName('title')
            form.addRow(head)
            p.cursor=W.QLabel()
            p.cursor.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
            p.cursor.setObjectName('mono')
            def update_pointer():
                if not p.isVisible():return
                x,y=win32api.GetCursorPos()
                p.cursor.setText("X %d     Y %d"%(x,y))
            p.clock=QTimer(p)
            p.clock.timeout.connect(update_pointer)
            p.clock.start(150)
            p.cursor.setText("X —     Y —")
            for title,ctrl in [('运行 / 暂停',w.hotkey_start),('停止',w.hotkey_stop),('录制',w.hotkey_record),('鼠标采样间隔 (ms)',w.mouse_move_interval_ms),('提示音量',w.volumeSlider),('鼠标位置',p.cursor)]:
                ctrl.setMinimumSize(150,32)
                ctrl.setMaximumSize(370,44)
                ctrl.setStyleSheet('')
                form.addRow(title,ctrl)
                ctrl.show()
            done=W.QPushButton("完成")
            done.setObjectName("accent")
            done.clicked.connect(p.hide)
            form.addRow('',done)
        self.prefs.show()
        self.prefs.raise_()
    def queue_sync(self):
        if not self.pending:
            self.pending=True
            QTimer.singleShot(0,self.sync)
    def sync(self):
        self.pending=False
        w=self.w
        names=[w.choice_script.itemText(i) for i in range(w.choice_script.count())]
        sig=[(n,self.k.mapping.get(n,'')) for n in names]
        self.files.blockSignals(True)
        if sig!=self.signature:
            self.files.clear()
            self.signature=sig
            self.count.setText('%02d'%len(names))
            for name,key in sig:
                it=W.QListWidgetItem()
                it.setSizeHint(QSize(0,42))
                it.setToolTip(name)
                self.files.addItem(it)
                row=W.QWidget()
                row.setAttribute(Qt.WA_TransparentForMouseEvents)
                l=W.QHBoxLayout(row)
                l.setContentsMargins(11,0,11,0)
                label(l,name,'',1)
                label(l,key or '—','mono')
                self.files.setItemWidget(it,row)
        self.files.setCurrentRow(w.choice_script.currentIndex())
        self.files.blockSignals(False)
        name=w.choice_script.currentText()
        if self.name!=name and not self.dirty:self.load(name)
        else:self.sync_state()
    def pick(self,i):
        if i<0:return
        if self.confirm():
            self.w.choice_script.setCurrentIndex(i)
        self.sync()
    def confirm(self):
        if not self.dirty:return True
        q=W.QMessageBox
        res=q.question(self.w,"尚未保存","保存对 "+self.name+" 的修改？",q.Save|q.Discard|q.Cancel,q.Save)
        if res==q.Save:return self.save()
        if res==q.Discard:
            self.dirty=False
            return True
        return False
    def unsaved(self,name):return self.name==name and self.dirty
    def reload_saved(self,name):
        if self.name==name and not self.dirty:self.load(name)
    def reload(self):
        if not self.confirm():return
        self.k.reload_list()
        self.load(self.w.choice_script.currentText())
        self.sync()
    def load(self,name):
        self.name=name
        self.dirty=False
        self.doc=self.rows=None
        self.source_changed=False
        self.tabs[0].setToolTip("")
        self.title.setText(name or "新建第一个脚本")
        self.title.setToolTip(name)
        self.message.setText('双击动作进行编辑，等待时间以毫秒为单位。' if name else '点击左侧「新建脚本」开始录制。')
        if name:
            try:
                self.doc=read_script(name)
                self.rows=self.doc['steps']
                if self.rows is None:self.message.setText('高级脚本可在源码中修改。')
            except Exception as e:self.message.setText(str(e))
        self.text(self.doc['text'] if self.doc else '')
        self.render()
        self.tab(1 if self.doc and self.rows is None else 0)
    def text(self,s):
        self.internal=True
        self.source.setPlainText(s)
        self.internal=False
    def typed(self):
        if not self.internal:
            self.source_changed=self.dirty=True
            self.message.setText("源码有改动，请先保存 (Ctrl+S) 或重新加载，再编辑动作。")
            self.sync_state()
    def tab(self,i):
        if i==0 and (self.source_changed or self.rows is None and self.doc):i=1
        self.mode=i
        for j,b in enumerate(self.tabs):b.setChecked(i==j)
        self.pages.setCurrentIndex(i)
        for b in self.tools:b.setVisible(i==0)
        self.sync_state()
    def render(self,sel=0):
        t=self.table
        t.setUpdatesEnabled(False)
        t.blockSignals(True)
        t.setRowCount(0)
        t.setRowCount(len(self.rows or []))
        for i,x in enumerate(self.rows or []):
            for j,v in enumerate(['%02d'%(i+1),str(x['delay']),OPS[x['action_type']],param_label(x)]):
                item=W.QTableWidgetItem(v)
                if j!=2:item.setFont(QFont("Consolas",11))
                item.setForeground(QColor(['#7a90a4','#a8c6e5','#68dec4' if x['event_type']=='EK' else '#b1bbff','#e6edf4'][j]))
                t.setItem(i,j,item)
        t.blockSignals(False)
        t.setUpdatesEnabled(True)
        if self.rows:t.selectRow(min(sel,len(self.rows)-1))
        self.sync_state()
    def enable_tools(self):
        i=self.table.currentRow()
        ok=not self.k.book.active and self.rows is not None and self.w.state==State.IDLE and not self.source_changed
        for b,cond in zip(self.tools,[True,i>=0,i>0,0<=i<len(self.rows or [])-1,i>=0]):b.setEnabled(ok and cond)
    def sync_state(self):
        w=self.w
        idle=w.state==State.IDLE and not self.k.book.active
        running=w.state in (State.RUNNING,State.PAUSE_RUNNING)
        recording=w.state in (State.RECORDING,State.PAUSE_RECORDING)
        ready=idle and not self.dirty
        for b in (self.k.button,self.k.new_button,self.task_btn,w.bt_open_script_files,self.settings_btn):b.setEnabled(ready)
        self.files.setEnabled(idle)
        self.k.instant.setEnabled(idle)
        self.source.setReadOnly(not idle or self.doc is None)
        w.btrun.setEnabled(ready and bool(self.name) and self.rows!=[])
        w.btrecord.setEnabled(ready or recording)
        w.btpauserecord.setEnabled(recording)
        self.stop.setEnabled(running or bool(self.k.book.active))
        self.stop.setText("停止  "+w.hotkey_stop.text().upper() if len(w.hotkey_stop.text())<=4 else "停止")
        self.save_btn.setEnabled(idle and self.dirty)
        self.reload_btn.setEnabled(idle)
        self.enable_tools()
        meta='源码模式' if self.doc and self.rows is None else '%d 个动作     /     等待 %.2f s'%(len(self.rows or []),sum(x['delay'] for x in (self.rows or []))/1000)
        self.tabs[0].setEnabled(not self.source_changed and (self.rows is not None or not self.doc))
        self.summary.setText(('●  未保存     /     ' if self.dirty else '')+meta)
        if idle and self.oldstate in (State.RECORDING,State.PAUSE_RECORDING):
            QTimer.singleShot(90,self.after_record)
        self.oldstate=w.state
    def after_record(self):
        if not self.dirty:
            self.sync()
            self.reload_saved(self.w.choice_script.currentText())
    def changed(self,i):
        self.dirty=True
        self.text(encode_steps(self.rows).decode('utf8'))
        self.message.setText('保存后生效。动作编辑会重写脚本格式，上一版自动保留为 .bak。')
        self.render(i)
    def edit(self,add=False):
        i=self.table.currentRow()
        if self.k.book.active or self.w.state!=State.IDLE or self.rows is None or self.source_changed or (not add and i<0):return
        x=dict(type='event',event_type='EK',action_type='key down',action=[65,'A',0],delay=0) if add else self.rows[i]
        d=StepDialog(self.w,x)
        if d.exec() and d.value:
            if add:
                if len(self.rows)>=10000:return
                i+=1
                self.rows.insert(i,d.value)
            else:self.rows[i]=d.value
            self.changed(i)
        d.deleteLater()
    def move(self,n):
        i=self.table.currentRow()
        self.rows.insert(i+n,self.rows.pop(i))
        self.changed(i+n)
    def delete(self):
        i=self.table.currentRow()
        self.rows.pop(i)
        self.changed(i)
    def save(self):
        if not self.dirty:return True
        try:
            if self.source_changed:
                txt=self.source.toPlainText()
                d=parse_source(txt)
                if isinstance(d,dict) and isinstance(d.get('scripts'),list):
                    if self.doc['steps'] is not None:validate_steps(d['scripts'])
                elif isinstance(d,list):
                    decode_legacy(d)
                else:raise ValueError('需要 scripts 动作数组')
                replace_script(self.name,self.doc['revision'],txt.encode('utf8'))
            else:write_steps(self.name,self.doc['revision'],self.rows)
            page=self.mode
            sel=self.table.currentRow()
            self.load(self.name)
            self.tab(page)
            if sel>=0:self.table.selectRow(sel)
            self.message.setText('已保存到电脑   ·   '+self.name)
            return True
        except Exception as e:
            self.message.setText("未保存   ·   "+str(e)[:140])
            self.message.setToolTip(str(e))
            return False

