"""NodeDesk — compact Windows desktop management console (PySide6)."""
import json
import ntpath
import os
from pathlib import Path
import queue
import time

from PySide6.QtCore import Qt, QTimer, QItemSelectionModel
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
    QFrame, QLineEdit, QPlainTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QComboBox, QMessageBox, QFileDialog, QSpinBox, QStackedWidget,
    QSplitter, QInputDialog, QListWidget, QListWidgetItem, QGridLayout, QMenu,
    QScrollArea, QSizePolicy,
)
from manager_backend import ManagerBackend
from shortcuts_store import DEFAULT_SHORTCUTS, local_shortcut_path, shortcuts_from_json
from common import resource_path
from modern_components import MachineCard
from manager_settings import existing_config, import_config
from update_client import current_version
from update_ui import UpdateController

APP_TITLE = 'NodeDesk'
STYLE = """
/* NODEDESK DARK — NodeDesk SSH 0.10.x ile uyumlu tasarım dili */
QMainWindow, QWidget { background: #17191e; color: #edeef1; font-family: "Segoe UI"; font-size: 10pt; }
QWidget#contentRoot { background: #17191e; }
QFrame#sidebar { background: #1d1f25; border: none; border-right: 1px solid #34363c; }
QFrame#devicePanel { background: #1f2128; border: 1px solid #35383f; border-radius: 10px; }
QFrame#card, QFrame#contentCard, QFrame#quickPanel, QFrame#statCard {
    background: #23262e; border: 1px solid #383b45; border-radius: 11px;
}
QFrame#machineCard { background: #22252c; border: 1px solid #383c46; border-radius: 12px; }
QFrame#machineCard:hover { background: #272b34; border: 1px solid #807060; }
QFrame#machineCard[selected="true"] { background: #2a2a2c; border: 1px solid #E6B17F; }
QLabel { background: transparent; }
QLabel#brand { color: #f5f6f8; font-size: 17pt; font-weight: 700; }
QLabel#brandMark { color: #0f2729; background: #62c5bb; padding: 4px 7px; border-radius: 6px;
                   font-size: 13pt; font-weight: 700; }
QLabel#pageTitle { font-size: 18pt; font-weight: 700; color: #f1f1f3; }
QLabel#smallTitle { font-size: 10pt; font-weight: 700; color: #dee1e9; }
QLabel#muted, QLabel#sideFoot { color: #9299a8; }
QLabel#metricValue { font-size: 23pt; font-weight: 700; color: #f1f1f4; }
QLabel#machineTitle { font-size: 12pt; font-weight: 700; color: #f2f3f6; }
QLabel#machineSubtitle { font-size: 9pt; color: #a5acb9; }
QLabel#machineStatus { font-size: 9pt; font-weight: 600; }
QLabel#sectionHead { font-size: 12pt; font-weight: 700; color: #f1f1f4; }
QPushButton { background: #2d3039; border: 1px solid #414550; color: #e2e6ed;
              border-radius: 8px; padding: 8px 12px; font-weight: 600; }
QPushButton:hover { background: #3b404c; border-color: #656b7b; }
QPushButton:pressed { background: #292c34; }
QPushButton:disabled { color: #777e8c; background: #252830; border-color: #343740; }
QPushButton[primary="true"] { color: #201c1a; border: 1px solid #dfa878; background: #E6B17F; }
QPushButton[primary="true"]:hover { background: #f1bf91; }
QPushButton[danger="true"] { color: #ff9b9f; background: #3b292c; border-color: #654448; }
QPushButton[danger="true"]:hover { background: #503137; }
QPushButton[nav="true"] { text-align: left; color: #b1b6c1; border: none; background: transparent;
                           padding: 12px 15px; border-radius: 8px; font-size: 10pt; }
QPushButton[nav="true"]:hover { color: #f3f3f4; background: #2d303a; }
QPushButton[active="true"] { text-align: left; color: #f6dac3; border: 1px solid #4b4140;
                             background: #393236; padding: 12px 15px; border-radius: 8px; font-size: 10pt; }
QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QListWidget {
    background: #202229; border: 1px solid #3b3e47; color: #eeeff2; border-radius: 8px;
    padding: 8px 10px; selection-background-color: #69604f; selection-color: #ffffff;
}
QLineEdit:hover, QPlainTextEdit:hover, QComboBox:hover { border-color: #575d69; }
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus { border: 1px solid #d5a579; }
QPlainTextEdit { background: #181a20; }
QTableWidget { background: #1d2027; alternate-background-color: #24272f; border: 1px solid #353943;
               border-radius: 9px; gridline-color: transparent; selection-background-color: #49413e;
               selection-color: #fce9d7; outline: none; }
QTableWidget::item { padding: 7px; }
QTableWidget::item:selected { background: #49413e; color: #fce9d7; }
QHeaderView::section { color: #a6aeba; background: #252830; border: none;
                       border-bottom: 1px solid #3a3e47; padding: 10px 8px; font-weight: 700; }
QListWidget::item { padding: 10px; border-bottom: 1px solid #31353f; }
QListWidget::item:selected { background: #443b39; color: #f7c79f; border-radius: 7px; }
QSplitter::handle { background: #17191e; width: 11px; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: #1c1e24; width: 10px; }
QScrollBar::handle:vertical { background: #515765; border-radius: 5px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #737b8b; }
QScrollBar:horizontal { background: #1c1e24; height: 10px; }
QScrollBar::handle:horizontal { background: #515765; border-radius: 5px; }
QMenu { background: #292c35; border: 1px solid #414650; color: #eceef1; }
QMenu::item:selected { background: #48413e; }
QToolTip { color: #f1f1f1; background: #30343e; border: 1px solid #555a63; padding: 6px; }
QMessageBox { background: #24262d; }
"""


def btn(text, callback=None, primary=False, danger=False):
    b=QPushButton(text)
    b.setProperty('primary',primary)
    b.setProperty('danger',danger)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if callback is not None:
        b.clicked.connect(callback)
    return b


def lbl(text='', muted=False, title=False, small_title=False):
    x=QLabel(str(text))
    x.setObjectName('pageTitle' if title else 'smallTitle' if small_title else 'muted' if muted else '')
    return x


def card(layout, name='card'):
    w=QFrame()
    w.setObjectName(name)
    w.setLayout(layout)
    return w


def table(headers, sortable=False):
    t=QTableWidget(0,len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide()
    t.setAlternatingRowColors(True)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setSortingEnabled(sortable)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    t.horizontalHeader().setStretchLastSection(True)
    t.setShowGrid(False)
    return t


def cell(value, data=None):
    item=QTableWidgetItem(str(value))
    if data is not None:
        item.setData(Qt.ItemDataRole.UserRole,data)
    return item



class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.backend=ManagerBackend()
        self.devices={}
        self.load_known_devices()
        self.file_path_by_agent={}
        self.file_rows=[]
        self.process_rows=[]
        self.service_rows=[]
        self.active_page=0
        self.last_single=None
        self.shortcuts=DEFAULT_SHORTCUTS.copy()
        self.setWindowTitle(APP_TITLE+'  |  Yönetim Konsolu  |  v'+current_version())
        self.setWindowIcon(QIcon(str(resource_path('nodedesk.ico'))))
        self.resize(1480,890)
        self.setMinimumSize(1080,700)
        self.setStyleSheet(STYLE)
        self.make_ui()
        self.refresh_devices()
        self.load_local_shortcuts()
        self.backend.start()
        self.poll=QTimer(self)
        self.poll.timeout.connect(self.process_events)
        self.poll.start(120)
        self.registry_timer=QTimer(self)
        self.registry_timer.timeout.connect(self.save_known_devices)
        self.registry_timer.start(30000)
        QShortcut(QKeySequence('Ctrl+Return'),self,activated=lambda:self.send_command(False))
        self.log('Sunucu baslatiliyor')
        self.updates=UpdateController(self,self.update_status,self.update_button)

    def known_device_file(self):
        return local_shortcut_path().parent / 'devices.json'

    def load_known_devices(self):
        """Remember previously discovered computers without changing any agent."""
        try:
            path=self.known_device_file()
            if not path.exists():
                return
            raw=json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(raw,dict):
                return
            for agent_id,row in list(raw.items())[:500]:
                if not isinstance(row,dict) or not isinstance(agent_id,str):
                    continue
                self.devices[agent_id]={
                    'online':False,
                    'name':str(row.get('name') or agent_id)[:160],
                    'ip':str(row.get('ip') or '')[:100],
                    'info':row.get('info') if isinstance(row.get('info'),dict) else {},
                    'metrics':{},
                    'last_seen':row.get('last_seen') or 0,
                }
        except (OSError,ValueError,TypeError):
            pass

    def save_known_devices(self):
        try:
            path=self.known_device_file()
            data={key:{'name':v.get('name',''), 'ip':v.get('ip',''),
                       'info':v.get('info',{}), 'last_seen':v.get('last_seen',0)}
                  for key,v in self.devices.items()}
            temp=path.with_suffix('.json.tmp')
            temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
            os.replace(temp,path)
        except OSError as exc:
            self.log('Cihaz listesi kaydedilemedi: '+str(exc))

    def make_ui(self):
        root=QWidget()
        self.setCentralWidget(root)
        outer=QHBoxLayout(root)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(0)
        sidebar=QFrame(objectName='sidebar')
        sidebar.setFixedWidth(215)
        s=QVBoxLayout(sidebar)
        s.setContentsMargins(18,27,18,24)
        s.setSpacing(7)
        brand_row=QHBoxLayout()
        brand_row.setSpacing(9)
        mark=lbl('N')
        mark.setObjectName('brandMark')
        mark.setFixedWidth(35)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand=lbl('NodeDesk')
        brand.setObjectName('brand')
        brand_row.addWidget(mark)
        brand_row.addWidget(brand)
        brand_row.addStretch()
        s.addLayout(brand_row)
        s.addSpacing(27)
        self.nav=[]
        for name,index in [
            ('▦   Genel Bakış',0),('⌘   Terminal',1),('▤   Dosyalar',2),('▣   İşlemler',3),
            ('⚙   Servisler',4),('◈   Sistem',5),('◷   Geçmiş',6),
        ]:
            b=btn(name,lambda checked=False,i=index:self.show_page(i))
            b.setProperty('nav',True)
            s.addWidget(b)
            self.nav.append(b)
        s.addStretch()
        s.addWidget(lbl('Manager v'+current_version(),muted=True))
        self.update_status=lbl('Güncelleme bekleniyor',muted=True)
        self.update_status.setWordWrap(True)
        s.addWidget(self.update_status)
        self.update_button=btn('Güncellemeleri kontrol et')
        s.addWidget(self.update_button)
        self.side_status=lbl('Bağlantı bekleniyor')
        self.side_status.setObjectName('sideFoot')
        s.addWidget(self.side_status)
        outer.addWidget(sidebar)

        content=QWidget()
        content.setObjectName('contentRoot')
        c=QVBoxLayout(content)
        c.setContentsMargins(24,22,24,21)
        c.setSpacing(18)
        head=QHBoxLayout()
        self.page_title=lbl('Genel Bakış',title=True)
        head.addWidget(self.page_title)
        head.addStretch()
        self.server_status=lbl('Sunucu başlatılıyor',muted=True)
        self.total_status=lbl('0 cihaz',muted=True)
        head.addWidget(self.server_status)
        head.addSpacing(20)
        head.addWidget(self.total_status)
        c.addLayout(head)

        split=QSplitter(Qt.Orientation.Horizontal)
        left=QFrame(objectName='devicePanel')
        left.setMinimumWidth(245)
        left.setMaximumWidth(335)
        l=QVBoxLayout(left)
        l.setContentsMargins(15,17,15,15)
        l.setSpacing(11)
        row=QHBoxLayout()
        row.addWidget(lbl('Bilgisayarlar',small_title=True))
        row.addStretch()
        self.count_label=lbl('0 / 0',muted=True)
        row.addWidget(self.count_label)
        l.addLayout(row)
        self.device_search=QLineEdit()
        self.device_search.setPlaceholderText('Bilgisayar veya IP ara')
        self.device_search.textChanged.connect(self.refresh_devices)
        l.addWidget(self.device_search)
        self.device_table=table(['DURUM','CİHAZ','IP'])
        self.device_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.device_table.itemSelectionChanged.connect(self.on_selection)
        self.device_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.device_table.setColumnWidth(0,64)
        l.addWidget(self.device_table,1)
        l.addWidget(btn('Tüm çevrimiçi cihazları seç',self.select_all_online))
        self.selected_label=lbl('0 cihaz seçili',muted=True)
        l.addWidget(self.selected_label)
        split.addWidget(left)

        self.stack=QStackedWidget()
        self.stack.addWidget(self.make_dashboard())
        self.stack.addWidget(self.make_terminal())
        self.stack.addWidget(self.make_files())
        self.stack.addWidget(self.make_processes())
        self.stack.addWidget(self.make_services())
        self.stack.addWidget(self.make_system())
        self.stack.addWidget(self.make_activity())
        split.addWidget(self.stack)
        split.setStretchFactor(0,0)
        split.setStretchFactor(1,1)
        split.setSizes([285,980])
        c.addWidget(split,1)
        outer.addWidget(content,1)
        self.show_page(0)

    def make_dashboard(self):
        w=QWidget()
        v=QVBoxLayout(w)
        v.setContentsMargins(2,0,1,0)
        v.setSpacing(17)
        metrics=QHBoxLayout()
        metrics.setSpacing(12)
        self.metric_labels=[]
        for title in ('Çevrimiçi','Toplam cihaz','Seçili','Ortalama CPU'):
            x=QVBoxLayout()
            x.setContentsMargins(17,15,17,15)
            x.setSpacing(7)
            x.addWidget(lbl(title,muted=True))
            value=lbl('—')
            value.setObjectName('metricValue')
            x.addWidget(value)
            metrics.addWidget(card(x,'statCard'),1)
            self.metric_labels.append(value)
        v.addLayout(metrics)

        h=QHBoxLayout()
        heading=lbl('Bilgisayarlar')
        heading.setObjectName('sectionHead')
        h.addWidget(heading)
        h.addStretch()
        h.addWidget(lbl('Bir cihaza tıklayarak seçebilirsin',muted=True))
        v.addLayout(h)

        self.overview_scroll=QScrollArea()
        self.overview_scroll.setWidgetResizable(True)
        self.overview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.overview_widget=QWidget()
        self.overview_grid=QGridLayout(self.overview_widget)
        self.overview_grid.setContentsMargins(1,1,5,4)
        self.overview_grid.setSpacing(12)
        self.overview_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.overview_scroll.setWidget(self.overview_widget)
        self.overview_cards={}
        self.overview_columns=0
        self.empty_overview=lbl('Henüz bilgisayar bağlanmadı.',muted=True)
        self.empty_overview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.overview_scroll,1)

        info=QVBoxLayout()
        info.setContentsMargins(17,15,17,14)
        info.setSpacing(12)
        info.addWidget(lbl('Seçili bilgisayar',small_title=True))
        self.detail_values={}
        details=QGridLayout()
        details.setHorizontalSpacing(14)
        details.setVerticalSpacing(8)
        for index,(key,title) in enumerate([
            ('name','Bilgisayar'),('ip','IP'),('user','Kullanıcı'),('os','Sistem'),
            ('cpu','CPU'),('ram','RAM'),('uptime','Çalışma süresi'),('disk','Diskler'),
        ]):
            row=index//4
            col=index%4
            box=QVBoxLayout()
            box.setSpacing(3)
            box.addWidget(lbl(title,muted=True))
            value=lbl('—')
            value.setWordWrap(True)
            value.setStyleSheet('color:#ebeef4; font-weight:600;')
            box.addWidget(value)
            self.detail_values[key]=value
            details.addLayout(box,row,col)
        info.addLayout(details)
        v.addWidget(card(info,'contentCard'),0)
        return w

    def refresh_overview(self):
        # Reuse widgets so their charts update without flicker.
        keys=set(self.devices)
        for key in list(self.overview_cards):
            if key not in keys:
                tile=self.overview_cards.pop(key)
                self.overview_grid.removeWidget(tile)
                tile.deleteLater()
        for key,device in self.devices.items():
            if key not in self.overview_cards:
                tile=MachineCard(key,device)
                tile.clicked.connect(self.select_device_from_overview)
                self.overview_cards[key]=tile
            else:
                self.overview_cards[key].update_device(device)
        self.reflow_overview()
        chosen=set(self.selected_ids())
        for key,tile in self.overview_cards.items():
            tile.set_selected(key in chosen)

    def reflow_overview(self):
        width=self.overview_scroll.viewport().width()
        columns=2 if width>=1010 else 1
        cards=sorted(self.overview_cards.items(),
                     key=lambda x:(not self.devices[x[0]].get('online'),
                                   self.devices[x[0]].get('name','').casefold()))
        signature=(columns,tuple(key for key,_ in cards))
        if getattr(self,'_overview_signature',None)==signature:
            return
        self._overview_signature=signature
        while self.overview_grid.count():
            item=self.overview_grid.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
        if not cards:
            self.overview_grid.addWidget(self.empty_overview,0,0)
        else:
            for i,(key,tile) in enumerate(cards):
                self.overview_grid.addWidget(tile,i//columns,i%columns)
        for col in range(2):
            self.overview_grid.setColumnStretch(col, 1 if col<columns else 0)

    def select_device_from_overview(self,agent_id):
        for row in range(self.device_table.rowCount()):
            item=self.device_table.item(row,0)
            if item and item.data(Qt.ItemDataRole.UserRole)==agent_id:
                self.device_table.clearSelection()
                self.device_table.selectRow(row)
                self.device_table.scrollToItem(item)
                self.on_selection()
                break

    def update_summary(self):
        if not hasattr(self,'metric_labels'):
            return
        online=[v for v in self.devices.values() if v.get('online')]
        cpu=[float(v['metrics']['cpu']) for v in online if v.get('metrics') and
             isinstance(v['metrics'].get('cpu'),(int,float))]
        numbers=(str(len(online)),str(len(self.devices)),str(len(self.selected_ids())),
                 f'{sum(cpu)/len(cpu):.0f}%' if cpu else '—')
        for label,value in zip(self.metric_labels,numbers):
            label.setText(value)

    def make_terminal(self):
        w=QWidget()
        outer=QHBoxLayout(w)
        outer.setContentsMargins(2,0,0,0)
        outer.setSpacing(14)
        main=QVBoxLayout()
        main.setSpacing(11)
        bar=QHBoxLayout()
        bar.addWidget(lbl('Komut',small_title=True))
        bar.addStretch()
        self.shell=QComboBox()
        self.shell.addItems(['PowerShell','CMD'])
        self.timeout=QSpinBox()
        self.timeout.setRange(3,600)
        self.timeout.setValue(60)
        self.timeout.setSuffix(' sn')
        bar.addWidget(self.shell)
        bar.addWidget(self.timeout)
        main.addLayout(bar)
        self.terminal_input=QPlainTextEdit()
        self.terminal_input.setPlaceholderText('Komut veya kısayol yaz... Örneğin: benkim')
        self.terminal_input.setMaximumHeight(140)
        self.terminal_input.setFont(QFont('Consolas',11))
        main.addWidget(self.terminal_input)
        actions=QHBoxLayout()
        actions.addWidget(btn('Seçilenlerde çalıştır',lambda:self.send_command(False),primary=True))
        actions.addWidget(btn('Tüm çevrimiçi cihazlarda',lambda:self.send_command(True)))
        actions.addStretch()
        main.addLayout(actions)
        res=QHBoxLayout()
        res.addWidget(lbl('Çıktı',small_title=True))
        res.addStretch()
        res.addWidget(btn('Temizle',lambda:self.terminal_output.clear()))
        main.addLayout(res)
        self.terminal_output=QPlainTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setFont(QFont('Consolas',10))
        self.terminal_output.setMaximumBlockCount(4000)
        main.addWidget(self.terminal_output,1)
        main.addWidget(lbl('Ctrl + Enter ile gönder  ·  Kısayollar yalnızca seçtiğinde veya gönderdiğinde çalışır.',muted=True))
        outer.addLayout(main,1)

        quick=QVBoxLayout()
        quick.setContentsMargins(12,16,12,13)
        quick.setSpacing(10)
        quick.addWidget(lbl('Hızlı komutlar',small_title=True))
        self.quick_search=QLineEdit()
        self.quick_search.setPlaceholderText('Kısayol ara')
        self.quick_search.textChanged.connect(self.refresh_shortcuts)
        quick.addWidget(self.quick_search)
        self.quick_list=QListWidget()
        self.quick_list.itemDoubleClicked.connect(self.use_shortcut)
        quick.addWidget(self.quick_list,1)
        self.quick_description=lbl('Çift tıkla veya kısayol adını yaz.',muted=True)
        self.quick_description.setWordWrap(True)
        self.quick_list.currentItemChanged.connect(self.describe_shortcut)
        quick.addWidget(self.quick_description)
        quick.addWidget(btn('Komuta ekle',self.use_selected_shortcut,primary=True))
        io=QHBoxLayout()
        io.addWidget(btn('İçe aktar',self.import_shortcuts))
        io.addWidget(btn('Dışa aktar',self.export_shortcuts))
        quick.addLayout(io)
        quick.addWidget(btn('Örnek JSON oluştur',self.export_shortcut_example))
        qp=card(quick,'quickPanel')
        qp.setFixedWidth(257)
        outer.addWidget(qp)
        return w

    def make_files(self):
        w=QWidget()
        v=QVBoxLayout(w)
        v.setContentsMargins(2,0,0,0)
        v.setSpacing(11)
        top=QHBoxLayout()
        self.remote_path=QLineEdit('C:\\')
        self.remote_path.setPlaceholderText('Klasör yolu')
        self.remote_path.returnPressed.connect(self.refresh_files)
        top.addWidget(self.remote_path,1)
        top.addWidget(btn('Üst klasör',self.parent_directory))
        top.addWidget(btn('Yenile',self.refresh_files,primary=True))
        v.addLayout(top)
        search=QHBoxLayout()
        search.addWidget(lbl('Dosyalar',small_title=True))
        search.addStretch()
        self.file_search=QLineEdit()
        self.file_search.setMaximumWidth(270)
        self.file_search.setPlaceholderText('Dosya veya klasör ara')
        self.file_search.textChanged.connect(self.filter_files)
        search.addWidget(self.file_search)
        v.addLayout(search)
        self.file_table=table(['TÜR','AD','BOYUT','DEĞİŞTİRİLME'])
        self.file_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.file_table.itemDoubleClicked.connect(self.file_double_click)
        self.file_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_table.customContextMenuRequested.connect(self.file_context_menu)
        v.addWidget(self.file_table,1)
        bar=QHBoxLayout()
        for text,fn,primary,danger in [
            ('İndir',self.download_file,True,False),('Yükle',self.upload_files,False,False),
            ('Yeniden adlandır',self.rename_remote,False,False),('Sil',self.delete_remote,False,True),
        ]:
            bar.addWidget(btn(text,fn,primary=primary,danger=danger))
        bar.addStretch()
        v.addLayout(bar)
        more=QHBoxLayout()
        more.addWidget(btn('Yeni klasör',self.create_remote_folder))
        more.addWidget(btn('Yeni boş dosya',self.create_remote_file))
        more.addStretch()
        v.addLayout(more)
        self.transfer_status=lbl('Hazır',muted=True)
        self.transfer_status.setWordWrap(True)
        v.addWidget(self.transfer_status)
        return w

    def make_processes(self):
        w=QWidget()
        v=QVBoxLayout(w)
        v.setContentsMargins(2,0,0,0)
        v.setSpacing(12)
        top=QHBoxLayout()
        top.addWidget(lbl('İşlemler',small_title=True))
        top.addStretch()
        self.process_search=QLineEdit()
        self.process_search.setMaximumWidth(260)
        self.process_search.setPlaceholderText('İşlem veya PID ara')
        self.process_search.textChanged.connect(self.filter_processes)
        top.addWidget(self.process_search)
        top.addWidget(btn('Yenile',self.refresh_processes,primary=True))
        top.addWidget(btn('Sonlandır',self.kill_process,danger=True))
        v.addLayout(top)
        self.process_table=table(['PID','İŞLEM','KULLANICI','RAM (MB)','DURUM'])
        self.process_table.setSortingEnabled(True)
        self.process_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        v.addWidget(self.process_table,1)
        return w

    def make_services(self):
        w=QWidget()
        v=QVBoxLayout(w)
        v.setContentsMargins(2,0,0,0)
        v.setSpacing(12)
        top=QHBoxLayout()
        top.addWidget(lbl('Windows servisleri',small_title=True))
        top.addStretch()
        self.service_search=QLineEdit()
        self.service_search.setMaximumWidth(290)
        self.service_search.setPlaceholderText('Servis adı veya görünen adı ara')
        self.service_search.textChanged.connect(self.filter_services)
        top.addWidget(self.service_search)
        top.addWidget(btn('Yenile',self.refresh_services,primary=True))
        v.addLayout(top)
        self.service_table=table(['SERVİS ADI','GÖRÜNEN AD','DURUM','BAŞLANGIÇ'])
        self.service_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.service_table.setSortingEnabled(True)
        v.addWidget(self.service_table,1)
        bottom=QHBoxLayout()
        bottom.addWidget(btn('Servisi başlat',lambda:self.change_service('start')))
        bottom.addWidget(btn('Servisi durdur',lambda:self.change_service('stop'),danger=True))
        bottom.addStretch()
        bottom.addWidget(lbl('Servis değişiklikleri için hedef bilgisayarda yönetici yetkisi gerekir.',muted=True))
        v.addLayout(bottom)
        return w

    def make_system(self):
        w=QWidget()
        v=QVBoxLayout(w)
        v.setContentsMargins(2,0,0,0)
        v.setSpacing(13)
        h=QHBoxLayout()
        h.addWidget(btn('Sistem bilgisi',lambda:self.run_action('system_info'),primary=True))
        h.addWidget(btn('Diskler',lambda:self.run_action('drives')))
        h.addStretch()
        h.addWidget(btn('Yeniden başlat',lambda:self.power_action('reboot')))
        h.addWidget(btn('Kapat',lambda:self.power_action('shutdown'),danger=True))
        v.addLayout(h)
        self.tools_output=QPlainTextEdit()
        self.tools_output.setReadOnly(True)
        self.tools_output.setFont(QFont('Consolas',10))
        v.addWidget(self.tools_output,1)
        return w

    def make_activity(self):
        w=QWidget()
        v=QVBoxLayout(w)
        v.setContentsMargins(2,0,0,0)
        v.addWidget(lbl('Etkinlik geçmişi',small_title=True))
        self.activity=QPlainTextEdit()
        self.activity.setReadOnly(True)
        self.activity.setMaximumBlockCount(6000)
        self.activity.setFont(QFont('Consolas',10))
        v.addWidget(self.activity,1)
        return w

    def show_page(self,index):
        self.active_page=index
        self.stack.setCurrentIndex(index)
        self.page_title.setText(['Genel Bakış','Terminal','Dosyalar','İşlemler','Servisler','Sistem','Geçmiş'][index])
        for i,b in enumerate(self.nav):
            b.setProperty('active',i==index)
            b.setProperty('nav',i!=index)
            b.style().unpolish(b)
            b.style().polish(b)
        if index==2:
            self.refresh_files()
        elif index==3:
            self.refresh_processes()
        elif index==4:
            self.refresh_services()

    def selected_ids(self):
        values=set()
        for item in self.device_table.selectedItems():
            a=self.device_table.item(item.row(),0)
            if a:
                values.add(a.data(Qt.ItemDataRole.UserRole))
        return [id_ for id_ in values if self.devices.get(id_,{}).get('online')]

    def single_id(self):
        ids=self.selected_ids()
        if len(ids)!=1:
            QMessageBox.information(self,'Cihaz seçimi','Bu işlem için yalnızca bir çevrimiçi bilgisayar seç.')
            return None
        return ids[0]

    def select_all_online(self):
        self.device_table.clearSelection()
        model=self.device_table.selectionModel()
        flags=QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
        for row in range(self.device_table.rowCount()):
            id_=self.device_table.item(row,0).data(Qt.ItemDataRole.UserRole)
            if self.devices.get(id_,{}).get('online'):
                model.select(self.device_table.model().index(row,0),flags)
        self.on_selection()

    def refresh_devices(self):
        chosen=set(self.selected_ids())
        find=self.device_search.text().casefold().strip()
        self.device_table.blockSignals(True)
        self.device_table.setRowCount(0)
        for id_,d in sorted(self.devices.items(),key=lambda x:(not x[1].get('online'),x[1].get('name',''))):
            if find not in (d.get('name','')+' '+d.get('ip','')).casefold():
                continue
            row=self.device_table.rowCount()
            self.device_table.insertRow(row)
            online=d.get('online')
            status=cell('●' if online else '○',id_)
            status.setForeground(QColor('#6FD7AD' if online else '#89909D'))
            self.device_table.setItem(row,0,status)
            self.device_table.setItem(row,1,cell(d.get('name','')))
            self.device_table.setItem(row,2,cell(d.get('ip','')))
            if id_ in chosen:
                self.device_table.selectionModel().select(
                    self.device_table.model().index(row,0),
                    QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
        if not chosen and not find:
            for row in range(self.device_table.rowCount()):
                if self.devices.get(self.device_table.item(row,0).data(Qt.ItemDataRole.UserRole),{}).get('online'):
                    self.device_table.selectionModel().select(
                        self.device_table.model().index(row,0),
                        QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
                    break
        self.device_table.blockSignals(False)
        active=sum(1 for d in self.devices.values() if d.get('online'))
        self.count_label.setText(f'{active} / {len(self.devices)}')
        self.total_status.setText(f'{active} çevrimiçi  ·  {len(self.devices)} toplam')
        self.on_selection()
        self.refresh_overview()

    def on_selection(self):
        ids=self.selected_ids()
        previous=self.last_single
        online=sum(1 for d in self.devices.values() if d.get('online'))
        self.selected_label.setText(f'{len(ids)} cihaz seçili')
        self.update_summary()
        for key,tile in self.overview_cards.items():
            tile.set_selected(key in ids)
        if len(ids)==1:
            d=self.devices[ids[0]]
            m=d.get('metrics',{})
            info=d.get('info',{})
            hours=round(m.get('uptime_seconds',0)/3600,1) if m else None
            disk=m.get('disks') or []
            values={
                'name':d.get('name','—'),'ip':d.get('ip','—'),
                'user':info.get('user','—'),'os':info.get('os','—'),
                'cpu':f"{m.get('cpu','—')}%",'ram':f"{m.get('memory','—')}%",
                'uptime':f'{hours} saat' if hours is not None else '—',
                'disk':', '.join(f"{x.get('drive','')} %{x.get('percent','')}" for x in disk[:3]) or '—',
            }
            for key,value in values.items():
                self.detail_values[key].setText(str(value))
            if self.last_single!=ids[0]:
                self.remote_path.setText(self.file_path_by_agent.get(ids[0],'C:\\'))
                self.last_single=ids[0]
        else:
            for v in self.detail_values.values():
                v.setText('—')
            self.last_single=None
        if previous!=self.last_single:
            self.file_table.setRowCount(0)
            self.file_rows=[]
            self.process_table.setRowCount(0)
            self.process_rows=[]
            self.service_table.setRowCount(0)
            self.service_rows=[]
            if len(ids)==1:
                if self.active_page==2:
                    self.refresh_files()
                elif self.active_page==3:
                    self.refresh_processes()
                elif self.active_page==4:
                    self.refresh_services()

    def log(self,text):
        if hasattr(self,'activity'):
            self.activity.appendPlainText(time.strftime('%H:%M:%S')+'   '+str(text))

    # -------- Shortcuts (explicitly local JSON; never executed on import) --------
    def load_local_shortcuts(self):
        path=local_shortcut_path()
        if path.exists():
            try:
                self.shortcuts=shortcuts_from_json(json.loads(path.read_text(encoding='utf-8')))
            except (ValueError,OSError,TypeError) as exc:
                self.log(f'Kısayollar okunamadı: {exc}')
        self.refresh_shortcuts()

    def save_shortcuts(self):
        local_shortcut_path().write_text(json.dumps({'shortcuts':self.shortcuts},ensure_ascii=False,indent=2),encoding='utf-8')

    def refresh_shortcuts(self):
        search=self.quick_search.text().strip().casefold()
        self.quick_list.clear()
        for entry in self.shortcuts:
            if search not in (entry['alias']+' '+entry['description']+' '+entry['command']).casefold():
                continue
            item=QListWidgetItem(f"{entry['alias']}    ·    {entry['shell'].upper()}")
            item.setData(Qt.ItemDataRole.UserRole,entry)
            item.setToolTip(entry['command'])
            self.quick_list.addItem(item)

    def describe_shortcut(self,item,previous=None):
        if item:
            entry=item.data(Qt.ItemDataRole.UserRole)
            self.quick_description.setText(entry['description'] or entry['command'][:100])
        else:
            self.quick_description.setText('Kısayol seç.')

    def use_selected_shortcut(self):
        item=self.quick_list.currentItem()
        if item:
            self.use_shortcut(item)

    def use_shortcut(self,item):
        entry=item.data(Qt.ItemDataRole.UserRole)
        self.terminal_input.setPlainText(entry['alias'])
        self.shell.setCurrentText('CMD' if entry['shell']=='cmd' else 'PowerShell')
        self.terminal_input.setFocus()

    def import_shortcuts(self):
        path,_=QFileDialog.getOpenFileName(self,'Kısayol dosyasını seç','','JSON (*.json)')
        if not path:
            return
        try:
            entries=shortcuts_from_json(json.loads(Path(path).read_text(encoding='utf-8-sig')))
            self.shortcuts=entries
            self.save_shortcuts()
            self.refresh_shortcuts()
            self.log(f'{len(entries)} kisayol iceri aktarildi')
        except (ValueError,OSError,TypeError) as exc:
            QMessageBox.warning(self,'İçe aktarım başarısız',str(exc))

    def export_shortcuts(self):
        self._export_shortcuts(self.shortcuts,'komut_kisayollari.json')

    def export_shortcut_example(self):
        self._export_shortcuts(DEFAULT_SHORTCUTS,'ornek_komut_kisayollari.json')

    def _export_shortcuts(self,entries,filename):
        path,_=QFileDialog.getSaveFileName(self,'JSON kaydet',str(Path.home()/filename),'JSON (*.json)')
        if path:
            try:
                Path(path).write_text(json.dumps({'shortcuts':entries},ensure_ascii=False,indent=2),encoding='utf-8')
                self.log('Kısayol dosyası kaydedildi: '+path)
            except OSError as exc:
                QMessageBox.warning(self,'Kaydedilemedi',str(exc))

    def send_command(self,all_online):
        line=self.terminal_input.toPlainText().strip()
        if not line:
            QMessageBox.information(self,'Komut gerekli','Bir komut veya kısayol gir.')
            return
        ids=([id_ for id_,d in self.devices.items() if d.get('online')]
             if all_online else self.selected_ids())
        if not ids:
            QMessageBox.information(self,'Cihaz seçimi','Önce çevrimiçi bilgisayar seç.')
            return
        shortcut=next((x for x in self.shortcuts if x['alias'].casefold()==line.casefold()),None)
        shell=shortcut['shell'] if shortcut else ('powershell' if self.shell.currentText()=='PowerShell' else 'cmd')
        command=shortcut['command'] if shortcut else line
        self.terminal_output.appendPlainText(f"\n> [{shell.upper()}] {line}"+(f"  →  {command}" if shortcut else '')+
                                             f"\n  Hedef: {len(ids)} bilgisayar\n")
        self.backend.submit(ids,'exec',{'shell':shell,'command':command,'timeout':self.timeout.value()})
        self.log(f'{len(ids)} cihaza komut: {line[:150]}')

    # -------- Files --------
    def refresh_files(self):
        ids=self.selected_ids()
        if len(ids)==1:
            path=self.remote_path.text().strip() or 'C:\\'
            self.file_path_by_agent[ids[0]]=path
            self.backend.submit(ids,'list_dir',{'path':path})

    def parent_directory(self):
        path=self.remote_path.text().rstrip('\\/')
        self.remote_path.setText(ntpath.dirname(path) or path or 'C:\\')
        self.refresh_files()

    def update_file_table(self,result):
        self.remote_path.setText(result['path'])
        self.file_path_by_agent.update({id_:result['path'] for id_ in self.selected_ids()})
        self.file_rows=result.get('items',[])
        self.file_table.setRowCount(0)
        for item in self.file_rows:
            row=self.file_table.rowCount()
            self.file_table.insertRow(row)
            self.file_table.setItem(row,0,cell('Klasör' if item['is_dir'] else 'Dosya'))
            self.file_table.setItem(row,1,cell(item['name'],item))
            self.file_table.setItem(row,2,cell('—' if item['is_dir'] else f"{item['size']/1024:,.1f} KB"))
            self.file_table.setItem(row,3,cell(time.strftime('%d.%m.%Y %H:%M',time.localtime(item['modified']))))
        self.filter_files()
        self.transfer_status.setText(f"{len(self.file_rows)} öğe"+(' (ilk 500)' if result.get('truncated') else ''))

    def filter_files(self):
        term=self.file_search.text().strip().casefold()
        for row in range(self.file_table.rowCount()):
            item=self.file_table.item(row,1)
            self.file_table.setRowHidden(row,bool(item and term not in item.text().casefold()))

    def selected_file(self):
        row=self.file_table.currentRow()
        item=self.file_table.item(row,1) if row>=0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def file_path(self,file):
        return ntpath.join(self.remote_path.text().strip(),file['name'])

    def file_double_click(self,item):
        file=self.file_table.item(item.row(),1).data(Qt.ItemDataRole.UserRole)
        if file and file['is_dir']:
            self.remote_path.setText(self.file_path(file))
            self.refresh_files()

    def file_context_menu(self,pos):
        if not self.selected_file():
            return
        menu=QMenu(self)
        menu.addAction('İndir',self.download_file)
        menu.addAction('Yeniden adlandır',self.rename_remote)
        menu.addAction('Sil',self.delete_remote)
        menu.exec(self.file_table.viewport().mapToGlobal(pos))

    def download_file(self):
        id_=self.single_id()
        if not id_:
            return
        item=self.selected_file()
        if not item or item['is_dir']:
            QMessageBox.information(self,'Dosya seç','İndirilecek dosyayı seç.')
            return
        directory=QFileDialog.getExistingDirectory(self,'Hedef klasör',str(Path.home()/'Downloads'))
        if directory:
            self.backend.submit([id_],'download',{'path':self.file_path(item)},download_dir=directory)
            self.log('İndirme: '+item['name'])

    def upload_files(self):
        id_=self.single_id()
        if not id_:
            return
        files,_=QFileDialog.getOpenFileNames(self,'Dosya seç')
        if not files:
            return
        if len(files)==1:
            name,ok=QInputDialog.getText(self,'Hedef dosya adı','Hedefte kullanılacak ad:',text=Path(files[0]).name)
            if not ok or not name.strip():
                return
            overwrite=False
            if any(x['name'].casefold()==name.strip().casefold() for x in self.file_rows):
                overwrite=(QMessageBox.warning(self,'Dosya mevcut',f'{name.strip()} zaten var. Üzerine yazılsın mı?',
                          QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                          QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes)
                if not overwrite:
                    return
            self.backend.upload(id_,files[0],self.remote_path.text(),name.strip(),overwrite=overwrite)
        else:
            for filename in files:
                name=Path(filename).name
                overwrite=False
                if any(x['name'].casefold()==name.casefold() for x in self.file_rows):
                    overwrite=(QMessageBox.warning(self,'Dosya mevcut',f'{name} zaten var. Üzerine yazılsın mı?',
                              QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                              QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes)
                    if not overwrite:
                        continue
                self.backend.upload(id_,filename,self.remote_path.text(),overwrite=overwrite)
        self.log(f'{len(files)} dosya yükleniyor')

    def rename_remote(self):
        id_=self.single_id()
        item=self.selected_file()
        if not id_ or not item:
            return
        new,ok=QInputDialog.getText(self,'Yeniden adlandır','Yeni ad:',text=item['name'])
        if ok and new.strip() and new.strip()!=item['name']:
            self.backend.submit([id_],'rename_entry',{'path':self.file_path(item),'new_name':new.strip()})

    def delete_remote(self):
        id_=self.single_id()
        item=self.selected_file()
        if not id_ or not item:
            return
        message=f'“{item["name"]}” kalıcı olarak silinsin mi?\n\nBu işlem geri alınamaz.'
        if item['is_dir']:
            message+='\nKlasörün tüm alt dosyaları da silinir.'
        if QMessageBox.warning(self,'Silme onayı',message,
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.backend.submit([id_],'delete_entry',
                                {'path':self.file_path(item),'recursive':bool(item['is_dir'])})

    def create_remote_folder(self):
        id_=self.single_id()
        if not id_:
            return
        name,ok=QInputDialog.getText(self,'Yeni klasör','Klasör adı:')
        if ok and name.strip():
            if '\\' in name or '/' in name or name.strip() in ('.','..'):
                QMessageBox.warning(self,'Geçersiz ad','Klasör adı yol ayırıcı içeremez.')
                return
            self.backend.submit([id_],'mkdir',{'path':ntpath.join(self.remote_path.text(),name.strip())})

    def create_remote_file(self):
        id_=self.single_id()
        if not id_:
            return
        name,ok=QInputDialog.getText(self,'Yeni dosya','Dosya adı:')
        if ok and name.strip():
            if '\\' in name or '/' in name or name.strip() in ('.','..'):
                QMessageBox.warning(self,'Geçersiz ad','Dosya adı yol ayırıcı içeremez.')
                return
            self.backend.submit([id_],'touch_file',{'path':ntpath.join(self.remote_path.text(),name.strip())})

    # -------- Processes & Services --------
    def refresh_processes(self):
        ids=self.selected_ids()
        if len(ids)==1:
            self.backend.submit(ids,'processes')

    def update_processes(self,records):
        self.process_rows=records
        self.process_table.setSortingEnabled(False)
        self.process_table.setRowCount(0)
        for p in records:
            row=self.process_table.rowCount()
            self.process_table.insertRow(row)
            self.process_table.setItem(row,0,cell(p['pid'],p['pid']))
            self.process_table.setItem(row,1,cell(p.get('name','')))
            self.process_table.setItem(row,2,cell(p.get('user','')))
            self.process_table.setItem(row,3,cell(f"{p.get('rss',0)/1048576:.1f}"))
            self.process_table.setItem(row,4,cell(p.get('status','')))
        self.process_table.setSortingEnabled(True)
        self.filter_processes()

    def filter_processes(self):
        term=self.process_search.text().strip().casefold()
        for row in range(self.process_table.rowCount()):
            self.process_table.setRowHidden(row,term not in (
                self.process_table.item(row,0).text()+' '+self.process_table.item(row,1).text()).casefold())

    def kill_process(self):
        id_=self.single_id()
        row=self.process_table.currentRow()
        if not id_ or row<0:
            return
        pid=self.process_table.item(row,0).data(Qt.ItemDataRole.UserRole)
        name=self.process_table.item(row,1).text()
        if QMessageBox.question(self,'İşlemi sonlandır',f'{name} (PID {pid}) sonlandırılsın mı?',
              QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
              QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.backend.submit([id_],'kill_process',{'pid':pid})

    def refresh_services(self):
        ids=self.selected_ids()
        if len(ids)==1:
            self.backend.submit(ids,'services')

    def update_services(self,records):
        self.service_rows=records
        self.service_table.setSortingEnabled(False)
        self.service_table.setRowCount(0)
        for rec in records:
            row=self.service_table.rowCount()
            self.service_table.insertRow(row)
            self.service_table.setItem(row,0,cell(rec['name'],rec['name']))
            self.service_table.setItem(row,1,cell(rec.get('display_name','')))
            state=cell(rec.get('status',''))
            if rec.get('status')=='running':
                state.setForeground(QColor('#6FD7AD'))
            self.service_table.setItem(row,2,state)
            self.service_table.setItem(row,3,cell(rec.get('start_type','')))
        self.service_table.setSortingEnabled(True)
        self.filter_services()

    def filter_services(self):
        term=self.service_search.text().strip().casefold()
        for row in range(self.service_table.rowCount()):
            self.service_table.setRowHidden(row,term not in (
                self.service_table.item(row,0).text()+' '+self.service_table.item(row,1).text()).casefold())

    def change_service(self,operation):
        id_=self.single_id()
        row=self.service_table.currentRow()
        if not id_ or row<0:
            return
        name=self.service_table.item(row,0).data(Qt.ItemDataRole.UserRole)
        title=self.service_table.item(row,1).text() or name
        verb='durdurulsun' if operation=='stop' else 'başlatılsın'
        if QMessageBox.warning(self,'Servis işlemi',f'{title} ({name}) servisi {verb} mu?',
             QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
             QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.backend.submit([id_],'service_action',{'name':name,'operation':operation})

    # -------- System, networking --------
    def run_action(self,action):
        ids=self.selected_ids()
        if not ids:
            QMessageBox.information(self,'Cihaz seçimi','Önce bir bilgisayar seç.')
            return
        self.backend.submit(ids,action)

    def power_action(self,operation):
        ids=self.selected_ids()
        if not ids:
            return
        verb='yeniden başlatılacak' if operation=='reboot' else 'kapatılacak'
        if QMessageBox.warning(self,'Onay',f'{len(ids)} bilgisayar {verb}. Devam edilsin mi?',
             QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
             QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.backend.submit(ids,'power',{'mode':operation})

    def process_events(self):
        refresh=False
        for _ in range(150):
            try:
                e=self.backend.events.get_nowait()
            except queue.Empty:
                break
            kind=e.get('kind')
            id_=e.get('id')
            if kind=='server_ready':
                self.server_status.setText(f"●  Bağlı  ·  TCP {e['port']}")
                self.server_status.setStyleSheet('color:#6FD7AD; font-weight:600;')
                self.side_status.setText('Sunucu aktif')
                self.log('Sunucu aktif')
            elif kind=='server_error':
                self.server_status.setText('Sunucu hatası')
                self.server_status.setStyleSheet('color:#ff9299;')
                self.log('Sunucu hatası: '+e['error'])
                QMessageBox.critical(self,'Sunucu başlatılamadı',e['error'])
            elif kind=='connected':
                info=e.get('info') or {}
                self.devices[id_]={'online':True,'ip':e['ip'],'name':info.get('name',id_),
                                   'info':info,'metrics':{},'last_seen':time.time()}
                self.save_known_devices()
                self.log(f"Bağlandı: {info.get('name')} ({e['ip']})")
                refresh=True
            elif kind=='disconnected':
                if id_ in self.devices:
                    self.devices[id_]['online']=False
                    self.devices[id_]['last_seen']=time.time()
                    self.save_known_devices()
                    self.log('Bağlantı kesildi: '+self.devices[id_]['name'])
                    refresh=True
            elif kind=='heartbeat':
                if id_ in self.devices:
                    self.devices[id_]['metrics']=e.get('metrics') or {}
                    self.devices[id_]['last_seen']=time.time()
                    tile=self.overview_cards.get(id_)
                    if tile:
                        tile.update_device(self.devices[id_])
                    self.update_summary()
                    if id_ in self.selected_ids():
                        self.on_selection()
            elif kind=='response':
                self.handle_response(e)
            elif kind=='transfer_progress':
                total=e.get('total') or 1
                pct=round((e.get('current') or 0)*100/total)
                self.transfer_status.setText(f"{e['name']}  ·  %{min(100,pct)}")
            elif kind=='transfer_start':
                self.log('İndirme başladı: '+e['path'])
            elif kind=='transfer_done':
                self.transfer_status.setText('İndirildi: '+e['path'])
                self.log('İndirme tamamlandı: '+e['path'])
            elif kind=='transfer_error':
                self.transfer_status.setText('Aktarım hatası: '+e.get('error',''))
                self.log('Aktarım hatası: '+e.get('error',''))
            elif kind=='notice':
                self.log(e.get('message',''))
        if refresh:
            self.refresh_devices()
        if self.active_page == 0:
            self.reflow_overview()

    def handle_response(self,e):
        agent=self.devices.get(e.get('id'),{}).get('name',e.get('id'))
        action=e.get('action')
        if not e.get('ok'):
            error=e.get('error') or 'Bilinmeyen hata'
            self.log(f'{agent} · {action} · Hata: {error}')
            if action=='exec':
                self.terminal_output.appendPlainText(f'[{agent}] HATA: {error}')
            elif action in ('rename_entry','delete_entry','mkdir','touch_file','service_action','services','upload'):
                QMessageBox.warning(self,'İşlem başarısız',str(error)[:800])
            else:
                self.transfer_status.setText(str(error)[:200])
            return
        data=e.get('result')
        if action=='exec':
            stdout=data.get('stdout','')
            stderr=data.get('stderr','')
            status=f"[{agent}] çıkış kodu: {data.get('returncode')}  ·  {data.get('seconds')} sn"
            if data.get('timed_out'):
                status+='  ·  zaman aşımı'
            if data.get('truncated'):
                status+='  ·  çıktı sınırına ulaşıldı'
            self.terminal_output.appendPlainText(status+'\n'+stdout+'\n'+stderr+'\n')
            self.log(f'{agent} · komut tamamlandı: {data.get("returncode")}')
        elif action=='list_dir':
            if e['id'] in self.selected_ids() and len(self.selected_ids())==1:
                self.update_file_table(data)
        elif action=='processes':
            if e['id'] in self.selected_ids():
                self.update_processes(data)
        elif action=='services':
            if e['id'] in self.selected_ids():
                self.update_services(data)
        elif action in ('system_info','drives'):
            self.tools_output.appendPlainText(f'\n{agent}  ·  {action}\n'+json.dumps(data,ensure_ascii=False,indent=2))
        elif action in ('rename_entry','delete_entry','mkdir','touch_file','upload'):
            self.log(f'{agent} · {action}: {data}')
            if e['id'] in self.selected_ids() and len(self.selected_ids())==1:
                self.refresh_files()
        elif action=='service_action':
            self.log(f'{agent} · servis işlemi: {data}')
            if e['id'] in self.selected_ids():
                self.refresh_services()
        elif action=='kill_process':
            self.log(f'{agent} · işlem sonlandırıldı: {data}')
            if e['id'] in self.selected_ids():
                self.refresh_processes()
        else:
            self.log(f'{agent} · {action}: {str(data)[:300]}')

    def closeEvent(self,event):
        self.save_known_devices()
        self.backend.stop()
        event.accept()


if __name__=='__main__':
    app=QApplication([])
    app.setApplicationName(APP_TITLE)
    app.setFont(QFont('Segoe UI',10))
    try:
        if existing_config() is None:
            QMessageBox.information(None, 'NodeDesk ilk kurulum',
                'Mevcut Agent bağlantılarını korumak için eski manager_config.json dosyanızı seçin. Yeni anahtar oluşturulmayacak.')
            path, _ = QFileDialog.getOpenFileName(None, 'Eski Manager yapılandırması', '', 'JSON (*.json)')
            if not path:
                raise SystemExit(0)
            import_config(path)
        window=App()
    except Exception as exc:
        QMessageBox.critical(None, 'NodeDesk başlatılamadı', str(exc))
        raise SystemExit(1)
    window.show()
    app.exec()
