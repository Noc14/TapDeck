"""Per-script hotkeys for KeymouseGo 5.2.1 (Windows / PySide6)."""
import os
import sys
import json
import threading
import time
from pathlib import Path
import UIFunc as ui
import Recorder
import KeymouseGo as kmg
from Recorder import WindowsRecorder as rec
from Util.Global import State
from PySide6 import QtWidgets as W
from PySide6.QtCore import Qt, QTimer, QLockFile

ROOT = Path(sys.argv[0]).resolve().parent
SCRIPTS = ROOT / "scripts"
SETTINGS = ROOT / "KeymouseGo-Hotkeys.ini"
BINDINGS = ROOT / "script-hotkeys.json"
MODS = {"lcontrol":"Ctrl", "rcontrol":"Ctrl", "control":"Ctrl", "ctrl":"Ctrl",
        "lshift":"Shift", "rshift":"Shift", "shift":"Shift",
        "lmenu":"Alt", "rmenu":"Alt", "menu":"Alt", "alt":"Alt",
        "lwin":"Win", "rwin":"Win", "win":"Win"}
ORDER = ("Ctrl", "Alt", "Shift", "Win")
KEYS = {"prior":"PageUp", "next":"PageDown", "return":"Enter", "back":"Backspace",
        "escape":"Esc", "space":"Space", "insert":"Insert", "delete":"Delete",
        "home":"Home", "end":"End", "left":"Left", "right":"Right", "up":"Up",
        "down":"Down", "tab":"Tab", "multiply":"Num *", "divide":"Num /",
        "add":"Num Plus", "subtract":"Num -", "decimal":"Num ."}
KEYS.update({"numpad"+str(i):"Num "+str(i) for i in range(10)})
KEYS.update({"f"+str(i):"F"+str(i) for i in range(1,25)})
KEYS.update({k:k.upper() for k in "abcdefghijklmnopqrstuvwxyz0123456789"})
VALID = set(KEYS.values())

def chord(mods, key):
    labels = {MODS.get(m.lower(), m) for m in mods}
    return "+".join([m for m in ORDER if m in labels] + [KEYS.get(key.lower(),key.upper())])

def normalize(value):
    *mods, key = value.lower().split("+")
    return chord(mods, key)

def valid_key(value):
    *mods, key = value.split("+")
    return (key in VALID and key != "Esc" and "Win" not in mods and
            mods == [m for m in ORDER if m in mods] and
            value not in {"Alt+F4", "Alt+Tab", "Ctrl+Alt+Delete", "Ctrl+Shift+Esc"})

def save(mapping):
    tmp = BINDINGS.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(mapping,ensure_ascii=False,indent=2), encoding="utf-8")
    os.replace(tmp, BINDINGS)

def read():
    items = json.loads(BINDINGS.read_text(encoding="utf-8-sig"))
    if not isinstance(items,dict): raise ValueError()
    seen = set()
    for name,value in items.items():
        if (Path(name).name != name or not name.endswith((".json5",".txt")) or
            not isinstance(value,str) or not valid_key(value) or value in seen):
            raise ValueError()
        seen.add(value)
    return items

def script_path(*parts):
    if parts and parts[0]=="scripts": return str(SCRIPTS.joinpath(*parts[1:]))
    if parts==("config.ini",): return str(SETTINGS)
    return normal_path(*parts)

import re
from Util.Parser import ScriptParser
import win32api, win32con

# Fast path for the recorder's JSON5 subset. Leave quoted strings intact.
TOKENS = re.compile(r'"(?:[^"\\]|\\.)*"|([a-zA-Z_]\w*)(?=\s*:)|,(?=\s*[}\]])')
def fast_parse(path):
    try:
        data=Path(path).read_text(encoding="utf-8-sig")
        try:
            obj=json.loads(data)
        except ValueError:
            def convert(m):
                if m[1]: return '"'+m[1]+'"'
                return m[0] if m[0].startswith('"') else ''
            obj=json.loads(TOKENS.sub(convert,data))
        steps=obj["scripts"]
        if isinstance(steps,list) and steps and all(isinstance(s,dict) and s.get("type")=="event" and "label" not in s for s in steps):
            return ScriptParser.link_objects(steps,None,{}, {})
    except (ValueError,TypeError,KeyError,UnicodeError):
        pass
    return parse_original(path)

EMPTY = b'{"scripts":[]}\n'
def blank(path):
    try:
        return path.stat().st_size==len(EMPTY) and path.read_bytes()==EMPTY
    except OSError:
        return False

class CreateDialog(W.QDialog):
    def __init__(self,manager):
        super().__init__(manager.w)
        self.manager=manager
        self.capture=None
        self.hot=""
        self.result_name=None
        self.start_now=False
        self.setWindowTitle("新建脚本")
        self.setMinimumWidth(416)
        layout=W.QVBoxLayout(self)
        layout.setContentsMargins(20,18,20,18)
        layout.setSpacing(10)
        header(layout,"NEW","新建脚本")
        layout.addWidget(W.QLabel("脚本名称"))
        self.name=W.QLineEdit()
        self.name.setMaxLength(100)
        self.name.setPlaceholderText("输入名称，例如：自动填写")
        layout.addWidget(self.name)
        layout.addWidget(W.QLabel("运行热键（可选）"))
        row=W.QHBoxLayout()
        self.pick=W.QPushButton("点击设置")
        self.pick.clicked.connect(self.begin)
        row.addWidget(self.pick,1)
        clear=W.QPushButton("清除")
        clear.clicked.connect(lambda:self.finish_capture(""))
        row.addWidget(clear)
        layout.addLayout(row)
        self.note=W.QLabel()
        self.note.setTextFormat(Qt.PlainText)
        self.note.setWordWrap(True)
        self.note.setMinimumHeight(38)
        layout.addWidget(self.note)
        bar=W.QHBoxLayout()
        layout.addLayout(bar)
        cancel=W.QPushButton("取消")
        cancel.clicked.connect(self.reject)
        bar.addWidget(cancel)
        bar.addStretch()
        self.empty=W.QPushButton("创建空白脚本")
        self.empty.clicked.connect(lambda:self.commit(False))
        bar.addWidget(self.empty)
        self.now=W.QPushButton("创建并录制")
        self.now.clicked.connect(lambda:self.commit(True))
        bar.addWidget(self.now)
        for b in self.findChildren(W.QPushButton):
            b.setMinimumHeight(30)
            b.setAutoDefault(False)
        self.empty.setMinimumWidth(112)
        self.now.setMinimumWidth(112)
        self.now.setObjectName("accent")
        self.finish_capture("")
    def finish_capture(self,hot):
        self.capture=None
        self.hot=hot
        self.pick.setText(hot or "点击设置")
        self.note.setText("录制结束时按 "+normalize(self.manager.w.hotkey_stop.text())+" 保存。\n空白脚本可稍后选中，再点“开始录制”。")
        self.empty.setEnabled(True)
        self.now.setEnabled(True)
    def begin(self):
        if self.capture: return self.finish_capture(self.hot)
        self.capture=True
        self.pick.setText("请按下快捷键…")
        self.note.setText("按 Esc 取消录入。")
        self.empty.setEnabled(False)
        self.now.setEnabled(False)
        self.pick.setFocus()
    def receive(self,value):
        if value.split("+")[-1]=="Esc": return self.finish_capture(self.hot)
        if not valid_key(value) or value in self.manager.reserved():
            self.note.setText("该键不可用，请换一个键。")
            return
        for filename,k in self.manager.mapping.items():
            if k==value:
                self.note.setText(value+" 已绑定到 "+filename+"，请换一个键。")
                return
        self.finish_capture(value)
    def commit(self,start):
        if self.capture: return
        name=self.name.text().strip()
        if name.lower().endswith(".json5"): name=name[:-6].rstrip()
        if not name or name.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]',name) or Path(name+".json5").is_reserved():
            self.note.setText("请输入有效的文件名，不要包含路径或特殊符号。")
            return
        name+=".json5"
        target=SCRIPTS/name
        if any(n.casefold()==name.casefold() for n in self.manager.mapping):
            self.note.setText("这个名称已有热键绑定，请换一个名称。")
            return
        try:
            with target.open("xb") as f: f.write(EMPTY)
        except FileExistsError:
            self.note.setText("同名脚本已存在，请换一个名称。")
            return
        except OSError as e:
            self.note.setText("创建失败："+str(e))
            return
        if self.hot:
            updated=dict(self.manager.mapping)
            updated[name]=self.hot
            try:
                save(updated)
                self.manager.mapping=updated
            except OSError:
                W.QMessageBox.warning(self,"脚本已创建","热键保存失败，请在脚本热键中重新设置。")
        self.result_name=name
        self.start_now=start
        self.accept()


class KeyDialog(W.QDialog):
    def __init__(self, manager):
        super().__init__(manager.w)
        self.manager = manager
        self.mapping = manager.mapping.copy()
        self.capture = None
        self.setWindowTitle("TapDeck  ·  脚本热键")
        self.resize(680, 462)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        layout.setSpacing(10)
        label(layout,"TAPDECK   /   SHORTCUTS","mono")
        title = W.QLabel("为每个脚本设置运行键")
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addWidget(W.QLabel("点击右侧按键框，再按 F6、F7 或 Ctrl + Shift + 字母等组合键。按 Esc 取消录入。"))
        names = list(manager.w.scripts)
        names += sorted(set(self.mapping)-set(names))
        self.table = t = W.QTableWidget(len(names),3)
        layout.addWidget(t,1)
        t.setHorizontalHeaderLabels(["脚本文件", "运行热键", "操作"])
        t.verticalHeader().hide()
        t.setShowGrid(False)
        t.setSelectionMode(W.QAbstractItemView.NoSelection)
        t.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        t.setAlternatingRowColors(True)
        t.setFocusPolicy(Qt.NoFocus)
        t.horizontalHeader().setSectionResizeMode(0,W.QHeaderView.Stretch)
        t.horizontalHeader().setSectionResizeMode(1,W.QHeaderView.Fixed)
        t.horizontalHeader().setSectionResizeMode(2,W.QHeaderView.Fixed)
        t.setColumnWidth(1,182)
        t.setColumnWidth(2,76)
        t.verticalHeader().setDefaultSectionSize(46)
        self.buttons = {}
        for row,name in enumerate(names):
            missing = name not in manager.w.scripts
            item = W.QTableWidgetItem(("已丢失 · " if missing else "")+name)
            item.setToolTip(name)
            t.setItem(row,0,item)
            btn = W.QPushButton()
            btn.setEnabled(not missing)
            clear = W.QPushButton("清除")
            for col,b in enumerate((btn,clear),1):
                b.setAutoDefault(False)
                box = W.QWidget()
                row_layout = W.QHBoxLayout(box)
                row_layout.setContentsMargins(3,4,3,4)
                row_layout.addWidget(b)
                t.setCellWidget(row,col,box)
            self.buttons[name]=(btn,clear)
            btn.clicked.connect(lambda checked=False,n=name:self.begin(n))
            clear.clicked.connect(lambda checked=False,n=name:self.unbind(n))
        self.note = W.QLabel()
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.PlainText)
        self.note.setMinimumHeight(39)
        layout.addWidget(self.note)
        bar = W.QHBoxLayout()
        layout.addLayout(bar)
        folder = W.QPushButton("打开脚本文件夹")
        folder.clicked.connect(lambda:os.startfile(str(SCRIPTS)))
        bar.addWidget(folder)
        self.conflict=None
        self.move_key=W.QPushButton("改绑到此脚本")
        self.move_key.setMinimumSize(134,30)
        self.move_key.setAutoDefault(False)
        self.move_key.clicked.connect(self.transfer)
        bar.addWidget(self.move_key)
        bar.addStretch()
        cancel = W.QPushButton("取消")
        cancel.clicked.connect(self.reject)
        bar.addWidget(cancel)
        self.ok = W.QPushButton("保存")
        self.ok.setObjectName("accent")
        self.ok.clicked.connect(self.commit)
        bar.addWidget(self.ok)
        for b in (self.ok,cancel,folder):
            b.setAutoDefault(False)
            b.setMinimumSize(88,30)
        folder.setMinimumWidth(138)
        self.refresh()
        if manager.w.choice_script.currentText() in names:
            t.scrollToItem(t.item(names.index(manager.w.choice_script.currentText()),0))

    def refresh(self,msg=""):
        self.move_key.setVisible(bool(self.conflict))
        for name,(btn,clear) in self.buttons.items():
            btn.setText("请按下快捷键…" if self.capture==name else self.mapping.get(name,"点击设置"))
            clear.setEnabled(name in self.mapping)
        self.ok.setEnabled(self.capture is None)
        w = self.manager.w
        start = normalize(w.hotkey_start.text())
        stop = normalize(w.hotkey_stop.text())
        record = normalize(w.hotkey_record.text())
        if not self.buttons:
            msg = "还没有脚本。请先录制，或把 .json5 / .txt 脚本放入脚本文件夹。"
        self.note.setText(msg or (f"{stop} 停止，{record} 录制。绑定 {start} 后，该键优先运行指定脚本。\n按其他脚本热键直接切换，按同一个键暂停或继续。"))

    def begin(self,name):
        self.conflict=None
        self.capture = name if self.capture!=name else None
        self.refresh("请按下快捷键，或按 Esc 取消录入。" if self.capture else "")

    def unbind(self,name):
        self.conflict=None
        self.capture = None
        self.mapping.pop(name,None)
        self.refresh()

    def receive(self,value):
        if not self.capture: return
        self.conflict=None
        if value.split("+")[-1]=="Esc":
            self.capture = None
            self.refresh()
            return
        if not valid_key(value):
            self.refresh("此键不可用，请换一个键，或按 Esc 取消。")
            return
        if value in self.manager.reserved():
            self.refresh(value+" 是停止或录制热键，请换一个键。")
            return
        for name,other in self.mapping.items():
            if other==value and name!=self.capture:
                self.conflict=(name,value)
                self.refresh(value+" 已绑定到 "+name+"。点击“改绑到此脚本”可将它移到 "+self.capture+"，原脚本将解绑。")
                return
        self.mapping[self.capture] = value
        self.capture = None
        self.refresh()

    def transfer(self):
        if not self.conflict or not self.capture: return
        old,hot=self.conflict
        self.mapping.pop(old,None)
        self.mapping[self.capture]=hot
        self.conflict=self.capture=None
        self.refresh("已调整热键，点击“保存”生效。")

    def commit(self):
        if self.capture: return
        try:
            save(self.mapping)
        except OSError as e:
            self.refresh("保存失败："+str(e))
            return
        self.manager.mapping = self.mapping.copy()
        self.manager.refresh()
        self.accept()

from PySide6.QtCore import QObject, Slot
class ScriptKeys(QObject):
    def __init__(self,w):
        super().__init__(w)
        self.ticket=0
        self.next_script=None
        self.switching=False
        self.w = w
        self.dialog = None
        self.mapping = {}
        self.held = set()
        self.blocked = set()
        self.pending = None
        self.busy = False
        self.modifiers = set()
        self.last_controls = ()
        self.button = W.QPushButton("脚本热键…")
        self.button.setMinimumSize(112,30)

        self.button.clicked.connect(self.edit)
        self.status = W.QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        line = W.QHBoxLayout()
        line.setContentsMargins(0,5,0,3)
        self.new_button=W.QPushButton("＋ 新建脚本")
        self.new_button.setMinimumSize(102,30)
        self.new_button.clicked.connect(self.create)
        line.addWidget(self.new_button)
        line.addWidget(self.button)
        self.instant=W.QCheckBox("跳过开头等待")
        self.instant.setChecked(str(w.config.value("Hotkeys/Instant","1"))!="0")
        self.instant.setToolTip("每次启动只跳过首个动作前的等待，保留后续间隔及循环节奏")
        self.instant.toggled.connect(lambda yes:w.config.setValue("Hotkeys/Instant",int(yes)))
        self.book=TaskBook(w)
        self.remote=Link(self)
        line.addWidget(self.remote.btn)
        line.addWidget(self.instant)
        line.addSpacing(6)
        line.addWidget(self.status,1)
        w.verticalLayout.insertLayout(0,line)
        w.setWindowTitle("TapDeck")
        try:
            if BINDINGS.exists():
                self.mapping = read()
            elif len(w.scripts)==1 and normalize(w.hotkey_start.text())=="F6" and "F6" not in self.reserved():
                save({w.scripts[0]:"F6"})
                self.mapping = read()
        except (ValueError,TypeError,OSError):
            w.textlog.append("脚本热键读取失败，请检查 script-hotkeys.json 或重新设置。")
        w.choice_script.currentTextChanged.connect(self.refresh)
        self.refresh()

    def reserved(self):
        return {normalize(self.w.hotkey_stop.text()),normalize(self.w.hotkey_record.text())}

    def refresh(self,*args):
        w = self.w
        key = self.mapping.get(w.choice_script.currentText(),"未设置")
        self.status.setText(f"热键  {key}")
        self.status.setToolTip("\n".join(f"{hot}   {name}" for name,hot in self.mapping.items()))
        start = normalize(w.hotkey_start.text())
        owner = next((name for name,h in self.mapping.items() if h==start),None)
        w.hotkey_start.setToolTip(("优先运行 "+owner) if owner else "运行当前选中脚本")
        if w.choice_language.currentIndex()==0:
            w.label_start_key.setText("脚本优先 / 暂停" if owner else "开始/暂停执行")
        self.button.setEnabled(w.state==State.IDLE)
        self.last_controls = self.controls()
        if hasattr(w,'studio'):w.studio.queue_sync()

    def controls(self):
        return tuple(b.text() for b in (self.w.hotkey_start,self.w.hotkey_stop,self.w.hotkey_record))

    def reload_list(self):
        w = self.w
        old = w.choice_script.currentText()
        names = [n for n in os.listdir(SCRIPTS)[::-1] if n.endswith((".json5",".txt")) and (SCRIPTS/n).is_file()]
        if set(names)==set(w.scripts): return
        for n in w.scripts: ui.scripts_map.pop(n,None)
        w.scripts[:] = names
        ui.update_script_map()
        w.choice_script.clear()
        w.choice_script.addItems(names)
        if old in names: w.choice_script.setCurrentText(old)

    def edit(self):
        if self.w.state!=State.IDLE or self.dialog: return
        self.pending = None
        self.reload_list()
        self.dialog = KeyDialog(self)
        try:
            self.dialog.exec()
        finally:
            self.dialog.deleteLater()
            self.dialog = None
            self.w.keys_pool.clear()
            self.refresh()

    def state_changed(self):
        w = self.w
        self.button.setEnabled(w.state==State.IDLE)
        self.new_button.setEnabled(w.state==State.IDLE)
        self.instant.setEnabled(w.state==State.IDLE)
        w.choice_script.setEnabled(w.state==State.IDLE)
        w.bt_open_script_files.setEnabled(w.state==State.IDLE)
        if w.state!=State.IDLE: self.pending = None
        if hasattr(w,'studio'):w.studio.sync_state()

    def route(self,event):
        w = self.w
        name = (event.Key or "").lower()
        down = event.MessageName.endswith("down")
        if not name: return True
        if event.Injected and w.state in (State.RUNNING,State.PAUSE_RUNNING):
            return True
        if self.book.active:
            if not down:
                self.held.discard(name)
                self.modifiers.discard(name)
                if name in self.blocked:
                    self.blocked.discard(name)
                    return False
            elif chord(self.modifiers,name)==normalize(w.hotkey_stop.text()):
                self.blocked.add(name)
                self.book.stop()
                return False
            return True
        if name in MODS:
            if down: self.modifiers.add(name)
            else: self.modifiers.discard(name)
            if not self.modifiers and self.pending:
                pending,self.pending = self.pending,None
                self.defer(*pending)
            if self.dialog: return True
            if w.state==State.IDLE and (W.QApplication.activeModalWidget() or hasattr(w,"studio") and (w.studio.dirty or w.studio.source.hasFocus() or (self.remote.panel and self.remote.mobile.hasFocus()))):return True
            return original_key(event)
        if not down:
            self.held.discard(name)
            if name in self.blocked:
                self.blocked.discard(name)
                return False
            if self.dialog: return True
            if w.state==State.IDLE and (W.QApplication.activeModalWidget() or hasattr(w,"studio") and (w.studio.dirty or w.studio.source.hasFocus() or (self.remote.panel and self.remote.mobile.hasFocus()))):return True
            return original_key(event)
        if name in self.blocked: return False
        repeated = name in self.held
        self.held.add(name)
        hot = chord(self.modifiers,name)
        if self.dialog:
            if self.dialog.capture and self.dialog.isActiveWindow():
                self.blocked.add(name)
                if not repeated: self.dialog.receive(hot)
                return False
            return True
        if self.busy or W.QApplication.activeModalWidget(): return True
        if w.state==State.IDLE and hasattr(w,"studio") and (w.studio.dirty or w.studio.source.hasFocus() or (self.remote.panel and self.remote.mobile.hasFocus())):return True
        if w.state==State.SETTING_HOT_KEYS:
            btn = w.hotkey_set_btn
            if btn in (w.hotkey_stop,w.hotkey_record) and hot in self.mapping.values():
                btn.setText(self.last_controls[1 if btn==w.hotkey_stop else 2])
                w.keys_pool.clear()
                w.update_state(State.IDLE)
                w.tnumrd.setText(hot+" 已绑定脚本，请先清除绑定")
                self.blocked.add(name)
                return False
            result = original_key(event)
            self.refresh()
            return result
        if w.state in (State.RECORDING,State.PAUSE_RECORDING):
            return original_key(event)
        if hot==normalize(w.hotkey_stop.text()):
            self.stop()
            self.blocked.add(name)
            return False
        if hot in self.reserved():
            self.pending = None
            return original_key(event)
        for filename,key in self.mapping.items():
            if key==hot:
                self.blocked.add(name)
                if not repeated and not self.pending:
                    if self.modifiers:
                        self.pending = (filename,key)
                        QTimer.singleShot(3000,lambda p=self.pending:self.expire(p))
                    else:
                        self.defer(filename,key)
                return False
        return original_key(event)

    def expire(self,p):
        if self.pending is p: self.pending = None

    def create(self):
        w=self.w
        if self.dialog or w.state!=State.IDLE: return
        self.pending=None
        d=self.dialog=CreateDialog(self)
        try:
            d.exec()
        finally:
            self.dialog=None
            w.keys_pool.clear()
            d.deleteLater()
        if d.result_name:
            self.reload_list()
            w.choice_script.setCurrentText(d.result_name)
            self.refresh()
            w.tnumrd.setText("已新建 · "+d.result_name)
            if d.start_now: w.recordMethod()

    def stop(self,next_script=None):
        self.book.stop()
        self.pending=None
        self.ticket+=1
        self.next_script=next_script
        w=self.w
        thread=w.runthread
        if thread and w.state in (State.RUNNING,State.PAUSE_RUNNING):
            thread.cancel()
            w.tnumrd.setText("切换中…" if next_script else "已停止")

    def finished(self,thread):
        w=self.w
        if thread is not w.runthread: return
        next_script,self.next_script=self.next_script,None
        w.update_state(State.IDLE)
        if next_script:
            self.switching=True
            try: self.run(*next_script)
            finally: self.switching=False
        elif thread.cancelled:
            w.tnumrd.setText("已停止")

    def defer(self,filename,hot):
        self.ticket+=1
        ticket=self.ticket
        QTimer.singleShot(0,lambda:self.run(filename,hot) if self.ticket==ticket else None)

    def run(self,filename,hot):
        w=self.w
        if hasattr(w,'studio') and (w.studio.dirty or w.script_keys.book.active):return
        if (self.busy or self.dialog or W.QApplication.activeModalWidget() or
            self.mapping.get(filename)!=hot or w.state not in (State.IDLE,State.RUNNING,State.PAUSE_RUNNING)): return
        path=SCRIPTS/filename
        if not path.is_file():
            w.tnumrd.setText((hot or filename)+" 对应的脚本已丢失")
            w.textlog.append("找不到脚本："+filename)
            return
        if blank(path):
            w.tnumrd.setText(filename+" 为空，请先录制")
            return
        thread=w.runthread
        if w.state in (State.RUNNING,State.PAUSE_RUNNING):
            if thread.cancelled or not thread.isRunning() or Path(thread.script_path).name!=filename:
                self.stop((filename,hot))
                return
            if w.state==State.RUNNING:
                thread.set_pause()
                w.update_state(State.PAUSE_RUNNING)
                w.tnumrd.setText("已暂停 · "+filename)
            else:
                w.update_state(State.RUNNING)
                thread.resume()
                w.tnumrd.setText("运行中 · "+filename)
            return
        if filename not in w.scripts: self.reload_list()
        if filename not in w.scripts: return
        w.choice_script.setCurrentIndex(w.scripts.index(filename))
        if w.choice_script.currentText()==filename:
            w.OnBtrunButton()


    @Slot()
    def on_finished(self):
        self.finished(self.sender())

    @Slot(str)
    def play_sound(self,sound):
        t=self.sender()
        if t is self.w.runthread and not t.cancelled and not (t.switched and sound=="start.wav"):
            self.w.playtune(sound)

class Playback(ui.RunScriptClass):
    """Interrupt a delay without executing the following click on stop."""
    def __init__(self,window):
        self.gate = threading.Condition()
        self.skip_first=window.script_keys.instant.isChecked()
        self.switched=window.script_keys.switching
        self.cancelled=False
        self.pressed={}
        super().__init__(window)

    def cancel(self):
        with self.gate:
            self.cancelled=True
            self.state=State.IDLE
            self.eventPause=False
            self.gate.notify_all()

    def track(self,event):
        kind=event.action_type
        if kind in ("key down","key up"):
            vk,_,extended=event.action
            token=("key",vk)
            release=(vk,win32con.KEYEVENTF_KEYUP | (win32con.KEYEVENTF_EXTENDEDKEY if extended else 0))
        elif kind.startswith("mouse ") and kind.split()[1] in ("left","middle","right"):
            token=("mouse",kind.split()[1])
            release=getattr(win32con,"MOUSEEVENTF_"+token[1].upper()+"UP")
        else: return
        if kind.endswith(" down"): self.pressed[token]=release
        elif kind.endswith(" up"): self.pressed.pop(token,None)

    def run(self):
        try:
            super().run()
        finally:
            if self.cancelled:
                for (kind,_),release in reversed(list(self.pressed.items())):
                    try:
                        if kind=="key": win32api.keybd_event(release[0],0,release[1],0)
                        else: win32api.mouse_event(release,0,0,0,0)
                    except Exception:
                        ui.logger.warning("Could not release an input on switch")
            self.pressed.clear()

    def run_object(self,obj):
        if self.cancelled: return None
        if self.skip_first and obj.content.get("type")=="event":
            self.skip_first=False
            # Only the initial wait is dropped. Repeats retain their original spacing.
            original=obj.content
            obj.content=dict(original,delay=0)
            try: return super().run_object(obj)
            finally: obj.content=original
        return super().run_object(obj)


    def wait_if_pause(self):
        with self.gate:
            while self.eventPause and self.state!=State.IDLE:
                self.gate.wait()

    def set_pause(self):
        with self.gate:
            self.eventPause = True
            self.gate.notify_all()

    def resume(self):
        with self.gate:
            self.eventPause = False
            self.gate.notify_all()

    def delay_event(self,ms):
        left = max(0,int(ms))/1000
        with self.gate:
            while self.state!=State.IDLE:
                if self.eventPause:
                    self.gate.wait()
                elif left<=0:
                    return True
                else:
                    start = time.monotonic()
                    self.gate.wait(left)
                    left -= time.monotonic()-start
            return False

def install():
    global original_key,normal_path,instance_lock
    normal_path = kmg.to_abs_path
    ui.to_abs_path = kmg.to_abs_path = script_path
    original_key = rec.get_keyboard_event
    cls = ui.UIFunc
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TapDeck.Desktop.6")
    except Exception:pass
    old_init = cls.__init__
    old_state = cls.update_state
    original_new=cls.new_script_path
    original_close=cls.closeEvent
    global parse_original
    parse_original=ScriptParser.parse
    ScriptParser.parse=staticmethod(fast_parse)
    old_execute = ui.ScriptEvent.execute
    class AlreadyWaited:
        @staticmethod
        def sleep(ms): pass
    def execute(event,thread):
        if not isinstance(thread,Playback):
            return old_execute(event,thread)
        if thread.delay_event(event.delay) and not thread.cancelled:
            result=old_execute(event,AlreadyWaited)
            thread.track(event)
            return result
    ui.ScriptEvent.execute = execute
    ui.RunScriptClass = Playback
    def play(w):
        if hasattr(w,'studio') and (w.studio.dirty or w.script_keys.book.active):return
        if w.state!=State.IDLE or (w.runthread and w.runthread.isRunning()): return
        if not w.choice_script.currentText() or not Path(w.get_script_path()).is_file():
            w.tnumrd.setText("请先录制或选择已有脚本")
            return
        if blank(Path(w.get_script_path())):
            w.tnumrd.setText("空白脚本，请先点“开始录制”")
            return
        w.textlog.clear()
        if w.runthread:
            w.updateStateSignal.disconnect()
        w.update_state(State.RUNNING)
        thread=w.runthread=Playback(w)
        # Only finished can hand control to the next script, after all releases.
        thread.statusSignal.disconnect()
        thread.btnSignal.disconnect()
        thread.playtuneSignal.disconnect()
        thread.playtuneSignal.connect(w.script_keys.play_sound,Qt.QueuedConnection)
        thread.finished.connect(w.script_keys.on_finished,Qt.QueuedConnection)
        thread.start()

    def named_path(w):
        name=w.choice_script.currentText()
        if name and name in w.scripts and blank(SCRIPTS/name):
            w.scripts.remove(name)
            w.scripts.insert(0,name)
            ui.update_script_map()
            w.choice_script.clear()
            w.choice_script.addItems(w.scripts)
            w.choice_script.setCurrentIndex(0)
            return str(SCRIPTS/name)
        return original_new(w)

    def close(w,event):
        if hasattr(w,'script_keys') and w.script_keys.remote.active and not getattr(w,"exitingDirect",False):
            if W.QMessageBox.question(w,"退出将断开手机","退出后手机将无法直连。确定退出？\n选「否」将保留程序并最小化。",W.QMessageBox.Yes|W.QMessageBox.No,W.QMessageBox.No)!=W.QMessageBox.Yes:
                event.ignore()
                w.showMinimized()
                return
            w.exitingDirect=True
        if hasattr(w,'studio') and not w.studio.confirm():
            event.ignore()
            return
        if hasattr(w,"script_keys") and w.state in (State.RUNNING,State.PAUSE_RUNNING):
            w.script_keys.stop()
            if not w.runthread.wait(300):
                event.ignore()
                QTimer.singleShot(150,w.close)
                return
            w.update_state(State.IDLE)
        if hasattr(w,'script_keys') and w.script_keys.book.active:
            w.script_keys.book.stop()
            w.script_keys.book.process.waitForFinished(1000)
        original_close(w,event)

    def init(w,app):
        global instance_lock
        instance_lock = QLockFile(str(ROOT/"KeymouseGo-Hotkeys.lock"))
        if not instance_lock.tryLock(0):
            W.QMessageBox.information(None,"TapDeck","热键版已在运行，或程序目录不可写。")
            sys.exit(0)
        app.aboutToQuit.connect(instance_lock.unlock)
        if not SETTINGS.exists():
            source = SCRIPTS.parent / SETTINGS.name
            if not source.is_file(): source = SCRIPTS.parent / "config.ini"
            if source.is_file(): SETTINGS.write_bytes(source.read_bytes())
        saved=SCRIPTS.parent/BINDINGS.name
        if not BINDINGS.exists() and saved.is_file(): BINDINGS.write_bytes(saved.read_bytes())
        def dispatch(event):
            try:
                if hasattr(w,"script_keys"): return w.script_keys.route(event)
                return original_key(event)
            except Exception:
                ui.logger.exception("Hotkey processing failed")
                return True
        rec.get_keyboard_event = dispatch
        SCRIPTS.mkdir(exist_ok=True)
        old_init(w,app)
        style_app(app)
        w.script_keys = ScriptKeys(w)
        w.studio=Studio(w)
    def state(w,new_state):
        old_state(w,new_state)
        if hasattr(w,"script_keys"): w.script_keys.state_changed()
    def files(w,*_):
        manage(w)
    cls.__init__ = init
    cls.OnBtrunButton = play
    cls.new_script_path = named_path
    cls.closeEvent = close
    cls.update_state = state
    cls.OnBtOpenScriptFilesButton = files

if len(sys.argv)==1:
    install()

