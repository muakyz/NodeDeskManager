"""Dark device overview widgets for the NodeDesk manager.

Purely presentation code. It consumes the metrics already sent by v2 agents;
no new commands or agent protocol messages are introduced.
"""
from __future__ import annotations
import time

from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame, QLabel, QHBoxLayout, QVBoxLayout, QWidget,
    QSizePolicy,
)


class UsageRing(QWidget):
    def __init__(self, label: str, color: str, parent=None):
        super().__init__(parent)
        self.label = label
        self.color = QColor(color)
        self.value = None
        self.setMinimumSize(86, 106)
        self.setMaximumWidth(104)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setToolTip(label + ': veri bekleniyor')

    def set_value(self, value, tooltip=None):
        try:
            self.value = max(0.0, min(100.0, float(value))) if value is not None else None
        except (ValueError, TypeError):
            self.value = None
        if tooltip:
            self.setToolTip(tooltip)
        else:
            self.setToolTip(self.label + (f': %{self.value:.0f}' if self.value is not None else ': veri yok'))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center_x = self.width() / 2
        ring_rect = QRectF(center_x - 30, 5, 60, 60)
        pen = QPen(QColor('#363a44'), 7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(ring_rect, 0, 360 * 16)
        if self.value is not None and self.value > 0:
            progress = QPen(self.color, 7)
            progress.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(progress)
            painter.drawArc(ring_rect, 90 * 16, -int(self.value * 3.6 * 16))
        painter.setPen(QColor('#eef0f5' if self.value is not None else '#778091'))
        font = QFont('Segoe UI', 12)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(ring_rect, Qt.AlignmentFlag.AlignCenter,
                         f'{self.value:.0f}%' if self.value is not None else '—')
        painter.setPen(QColor('#9ba3b2'))
        font = QFont('Segoe UI', 9)
        painter.setFont(font)
        painter.drawText(QRectF(0, 78, self.width(), 20), Qt.AlignmentFlag.AlignCenter, self.label)
        painter.end()


class MachineCard(QFrame):
    clicked = Signal(str)

    def __init__(self, agent_id: str, device: dict, parent=None):
        super().__init__(parent)
        self.agent_id = agent_id
        self.setObjectName('machineCard')
        self.setProperty('selected', False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(176)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(19, 19, 15, 16)
        layout.setSpacing(5)
        left = QVBoxLayout()
        left.setSpacing(5)
        self.hostname = QLabel('')
        self.hostname.setObjectName('machineTitle')
        self.status = QLabel('')
        self.status.setObjectName('machineStatus')
        self.address = QLabel('')
        self.address.setObjectName('machineSubtitle')
        self.user_name = QLabel('')
        self.user_name.setObjectName('machineSubtitle')
        self.user_name.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        left.addWidget(self.hostname)
        left.addWidget(self.status)
        left.addSpacing(10)
        left.addWidget(self.address)
        left.addWidget(self.user_name)
        left.addStretch(1)
        layout.addLayout(left, 2)

        rings = QHBoxLayout()
        rings.setSpacing(2)
        self.cpu = UsageRing('İşlemci', '#E6B17F')
        self.memory = UsageRing('Bellek', '#64C9BE')
        self.disk = UsageRing('Disk', '#A7A4F4')
        for item in (self.cpu, self.memory, self.disk):
            rings.addWidget(item)
        layout.addLayout(rings, 0)
        self.update_device(device)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.agent_id)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool):
        if self.property('selected') != bool(selected):
            self.setProperty('selected', bool(selected))
            self.style().unpolish(self)
            self.style().polish(self)

    def update_device(self, device: dict):
        self.hostname.setText(str(device.get('name') or 'Bilinmeyen bilgisayar'))
        online = bool(device.get('online'))
        if online:
            self.status.setText('●  Çevrimiçi')
        else:
            seen = device.get('last_seen')
            latest = time.strftime('%d.%m %H:%M', time.localtime(seen)) if isinstance(seen,(int,float)) and seen>0 else ''
            self.status.setText('●  Çevrimdışı' + (f'  ·  Son: {latest}' if latest else ''))
        self.status.setStyleSheet('color: #6FD7AD;' if online else 'color: #858c9a;')
        self.address.setText(str(device.get('ip') or 'IP bulunamadı'))
        user = (device.get('info') or {}).get('user')
        self.user_name.setText(str(user or 'Kullanıcı bilgisi yok'))
        metrics = device.get('metrics') or {}
        if not online:
            self.cpu.set_value(None)
            self.memory.set_value(None)
            self.disk.set_value(None)
            return
        self.cpu.set_value(metrics.get('cpu'))
        used = metrics.get('memory_used')
        total = metrics.get('memory_total')
        tooltip = 'Bellek kullanımı'
        if total:
            tooltip += f': {used / (1024 ** 3):.1f} / {total / (1024 ** 3):.1f} GB' if used is not None else ''
        self.memory.set_value(metrics.get('memory'), tooltip)
        disks = metrics.get('disks') or []
        drive = next((v for v in disks if str(v.get('drive', '')).upper().startswith('C:')),
                     disks[0] if disks else None)
        all_disks = '\n'.join(f"{v.get('drive', '')}: %{v.get('percent', 0)}" for v in disks)
        self.disk.set_value(drive.get('percent') if drive else None,
                            ('Diskler\n' + all_disks) if disks else 'Disk verisi yok')
