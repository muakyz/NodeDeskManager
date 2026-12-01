"""Non-blocking update checks. Installation always requires local consent."""
import queue
import subprocess
import threading
import sys
from PySide6.QtCore import QObject, QTimer, Qt
from PySide6.QtWidgets import QMessageBox
from update_client import current_version, repository, check_update, download_update


class UpdateController(QObject):
    def __init__(self, window, status, button):
        super().__init__(window)
        self.window = window
        self.status = status
        self.button = button
        self.events = queue.Queue()
        self.busy = False
        self.available = None
        self.version = current_version()
        self.repo = repository()
        self.frozen = getattr(sys, 'frozen', False)
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.consume)
        self.poll.start(250)
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.check(False))
        self.timer.start(30 * 60 * 1000)
        self.button.clicked.connect(self.clicked)
        if not self.repo:
            self.status.setText('Güncelleme deposu tanımsız')
        else:
            QTimer.singleShot(3000, lambda: self.check(False))

    def start_job(self, kind, function, manual=False):
        self.busy = True
        self.button.setEnabled(False)
        def run():
            try:
                self.events.put((kind, function(), None, manual))
            except Exception as exc:
                self.events.put((kind, None, str(exc), manual))
        threading.Thread(target=run, daemon=True).start()

    def check(self, manual):
        if self.busy:
            return
        if not self.repo:
            if manual:
                QMessageBox.information(self.window, 'Güncelleme', 'Bu derlemede GitHub deposu tanımlı değil.')
            return
        self.status.setText('Güncelleme kontrol ediliyor…')
        self.start_job('check', lambda: check_update(self.repo, self.version), manual)

    def clicked(self):
        if self.busy:
            return
        if self.available:
            self.offer()
        else:
            self.check(True)

    def offer(self):
        data = self.available
        if not self.frozen:
            QMessageBox.information(self.window, 'Güncelleme', 'Yeni sürüm var. Kurulum özelliği paketlenmiş Windows sürümünde kullanılabilir.')
            return
        dialog = QMessageBox(self.window)
        dialog.setWindowTitle('NodeDesk Manager güncellemesi')
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(f"{self.version} → {data['version']}\n\n{data['notes']}\n\nKurulum sırasında Manager kapanacak ve agent bağlantıları geçici olarak kesilecek. Aktif aktarımlarınızı tamamlayın.")
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return
        self.status.setText('Paket indiriliyor…')
        self.start_job('download', lambda: download_update(data, self.repo), True)

    def consume(self):
        try:
            kind, result, error, manual = self.events.get_nowait()
        except queue.Empty:
            return
        self.busy = False
        self.button.setEnabled(True)
        if error:
            self.status.setText('Güncelleme kontrolü başarısız' if kind == 'check' else 'İndirme başarısız')
            if manual:
                QMessageBox.warning(self.window, 'Güncelleme', error)
            return
        if kind == 'check':
            previous = self.available['version'] if self.available else None
            self.available = result
            if result:
                self.status.setText(f"Yeni sürüm: {result['version']}")
                self.button.setText('İndir ve güncelle')
                if manual or previous != result['version']:
                    self.offer()
            else:
                self.status.setText('En güncel sürüm yüklü')
                self.button.setText('Güncellemeleri kontrol et')
                if manual:
                    QMessageBox.information(self.window, 'Güncelleme', 'En güncel sürümü kullanıyorsunuz.')
            return
        try:
            # Only the verified local installer is executed, after explicit confirmation.
            if self.window.backend.pending:
                answer = QMessageBox.question(self.window, 'Aktif işlemler',
                    'Bekleyen uzak işlemler var. Yine de güncelleme kurulsun mu?',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    result.unlink(missing_ok=True)
                    result.parent.rmdir()
                    self.status.setText('Kurulum ertelendi')
                    return
            subprocess.Popen([str(result), '/SILENT', '/NORESTART', '/CLOSEAPPLICATIONS', '/NORESTARTAPPLICATIONS'],
                             cwd=str(result.parent), close_fds=True)
        except OSError as exc:
            self.status.setText('Kurulum başlatılamadı')
            QMessageBox.warning(self.window, 'Güncelleme', str(exc))
            return
        self.window.close()
