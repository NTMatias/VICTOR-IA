"""Signed update gate, progress and safe installation interface."""
import threading

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QGridLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout

from victor.updates import Updates, is_mandatory
from victor.version import VERSION


STYLE = """
QDialog { background: #15171C; }
QLabel { color: #E7EAF0; font-size: 14px; }
QLabel[secondary="true"] { color: #98A2B3; font-size: 12px; }
QLabel[title="true"] { color: #FFFFFF; font-size: 22px; font-weight: 700; }
QProgressBar { background: #232733; border: none; border-radius: 7px; height: 14px; }
QProgressBar::chunk { background: #83AFFF; border-radius: 7px; }
QPushButton { background: #283446; color: #E7EAF0; border: none; border-radius: 8px; padding: 10px 16px; font-weight: 600; }
QPushButton:hover { background: #334159; }
QPushButton:disabled { color: #6B7280; background: #1D202A; }
QPushButton[danger="true"] { background: #7F1D1D; }
"""


def human_size(size):
    value = float(size)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if value < 1024 or unit == 'GB':
            return f'{value:.1f} {unit}' if unit != 'B' else f'{int(value)} B'
        value /= 1024


class UpdateDialog(QDialog):
    completed = Signal(object)
    progressed = Signal(int)

    def __init__(self, manager, record, parent=None, mandatory=None, on_install=None):
        super().__init__(parent)
        self.manager = manager
        self.record = record
        self.mandatory = is_mandatory(record) if mandatory is None else bool(mandatory)
        self.on_install = on_install or QApplication.quit
        self.continued = False
        self.installing = False
        self.downloading = False
        self.exiting=False;self.auto_started=False
        self.setWindowTitle('Actualización obligatoria de VICTOR' if self.mandatory else 'Nueva versión de VICTOR')
        self.setModal(True)
        self.resize(520, 340)
        self.setStyleSheet(STYLE)

        layout = QVBoxLayout(self)
        title = QLabel('Actualiza VICTOR.IA' if self.mandatory else 'Hay una nueva versión disponible')
        title.setProperty('title', True)
        layout.addWidget(title)

        details = QGridLayout()
        details.addWidget(QLabel('Versión instalada'), 0, 0)
        details.addWidget(QLabel(VERSION), 0, 1)
        details.addWidget(QLabel('Versión disponible'), 1, 0)
        details.addWidget(QLabel(record['version']), 1, 1)
        details.addWidget(QLabel('Tamaño de descarga'), 2, 0)
        details.addWidget(QLabel(human_size(record['size'])), 2, 1)
        layout.addLayout(details)

        notes = QLabel(record.get('notes') or 'El publicador no incluyó detalles de esta versión.')
        notes.setProperty('secondary', True)
        notes.setWordWrap(True)
        layout.addWidget(notes, 1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        layout.addWidget(self.progress)
        self.status = QLabel('La descarga y la instalación conservan tus datos personales.' if self.mandatory
                              else 'Puedes actualizar ahora o continuar con esta versión.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        buttons = QVBoxLayout()
        self.action = QPushButton('Actualizar ahora')
        self.action.clicked.connect(self.start_download)
        buttons.addWidget(self.action)
        self.retry = QPushButton('Reintentar descarga')
        self.retry.clicked.connect(self.start_download)
        self.retry.hide()
        buttons.addWidget(self.retry)
        if not self.mandatory:
            self.continue_button = QPushButton('Continuar sin actualizar')
            self.continue_button.clicked.connect(self.continue_using)
            buttons.addWidget(self.continue_button)
        else:
            self.close_button = QPushButton('Cerrar VICTOR')
            self.close_button.setProperty('danger', True)
            self.close_button.clicked.connect(self.exit_app)
            buttons.addWidget(self.close_button)
        support = QLabel('Soporte y versiones: https://github.com/NTMatias/VICTOR-IA/releases')
        support.setProperty('secondary', True)
        layout.addLayout(buttons)
        layout.addWidget(support)
        self.completed.connect(self.done_download)
        self.progressed.connect(self.progress.setValue)
    def showEvent(self,event):
        super().showEvent(event)
        if self.mandatory and not self.auto_started:
            self.auto_started=True;QTimer.singleShot(0,self.start_download)

    def exit_app(self):
        self.exiting=True
        self.manager.stop()
        self.on_install()

    def start_download(self):
        if self.exiting or self.downloading or self.installing:return
        self.downloading=True
        self.action.setEnabled(False)
        self.retry.hide()
        if hasattr(self, 'continue_button'):
            self.continue_button.setEnabled(False)
        self.status.setText('Descargando y verificando la firma digital…')
        self.progress.setValue(0)

        def run():
            try:
                archive = self.manager.download(self.record,progress=self.progressed.emit)
                result = {'ok': True, 'archive': str(archive), 'error': ''}
            except Exception as exc:
                result = {'ok': False, 'archive': '', 'error': str(exc) if isinstance(exc, ValueError)
                          else 'No se pudo descargar. Comprueba Internet e inténtalo de nuevo.'}
            try:self.completed.emit(result)
            except RuntimeError:pass

        threading.Thread(target=run, name='victor-update-download', daemon=True).start()

    def done_download(self, result):
        if self.exiting:return
        self.downloading=False
        if not result['ok']:
            self.progress.setValue(0)
            self.status.setText(result['error'])
            self.action.setEnabled(True)
            self.retry.show()
            if hasattr(self, 'continue_button'):
                self.continue_button.setEnabled(True)
            return
        try:
            self.manager.install(self.record, result['archive'], QApplication.applicationPid())
        except Exception as exc:
            self.progress.setValue(0)
            self.status.setText(str(exc) if isinstance(exc, ValueError) else 'No se pudo preparar la instalación. Inténtalo de nuevo.')
            self.action.setEnabled(True)
            self.retry.show()
            if hasattr(self, 'continue_button'):
                self.continue_button.setEnabled(True)
            return
        self.installing = True
        self.progress.setValue(100)
        self.status.setText('Paquete verificado. VICTOR se cerrará, instalará la actualización y volverá a abrir.')
        self.on_install()

    def continue_using(self):
        if self.mandatory:return
        self.continued = True
        self.accept()

    def reject(self):
        if self.mandatory:
            self.exit_app()
            super().reject()
            return
        if not self.mandatory and not self.installing:
            self.continue_using()
            return
        super().reject()


class StartupUpdateGate(QDialog):
    checked = Signal(object, str)

    def __init__(self, manager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.allow_startup = False
        self.setWindowTitle('Comprobando VICTOR.IA')
        self.setModal(True)
        self.resize(480, 190)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        title = QLabel('Comprobando la versión oficial')
        title.setProperty('title', True)
        layout.addWidget(title)
        self.status = QLabel('Verificando el manifiesto firmado antes de activar herramientas e integraciones…')
        self.status.setWordWrap(True)
        layout.addWidget(self.status, 1)
        self.continue_button = QPushButton('Continuar sin conexión')
        self.continue_button.clicked.connect(self.allow_offline)
        self.continue_button.hide()
        layout.addWidget(self.continue_button)
        self.retry_button=QPushButton('Reintentar comprobación');self.retry_button.clicked.connect(self.check)
        self.retry_button.hide();layout.addWidget(self.retry_button)
        self.exit_button=QPushButton('Cerrar VICTOR');self.exit_button.clicked.connect(self.reject);layout.addWidget(self.exit_button)
        self.checked.connect(self.handle_checked)
        self.checking=False;self.check()

    def check(self):
        if self.checking:return
        self.checking=True;self.retry_button.hide();self.continue_button.hide()
        self.status.setText('Comprobando la versión oficial…')
        def run():
            try:
                record = self.manager.check()
                error = ''
            except Exception:
                record = None
                error = 'network'
            try:self.checked.emit(record, error)
            except RuntimeError:pass

        threading.Thread(target=run, name='victor-startup-update-check', daemon=True).start()

    def reject(self):
        self.manager.stop()
        super().reject()

    def allow_offline(self):
        if self.manager.settings.get('require_check') or self.manager.known_block():return
        self.allow_startup = True
        self.accept()

    def handle_checked(self, record, error):
        self.checking=False
        if error:
            blocked = self.manager.known_block()
            if blocked:
                self.offer_update(blocked)
                return
            self.retry_button.show()
            if self.manager.settings.get('require_check'):
                self.status.setText('Necesitas Internet para comprobar la versión obligatoria antes de entrar. Reintenta cuando tengas conexión.')
            else:
                self.status.setText('No se pudo comprobar ahora. No hay ningún bloqueo firmado conocido, por lo que VICTOR continúa en modo controlado.')
                self.continue_button.show()
            return
        if not record:
            self.allow_startup = True
            self.accept()
            return
        self.offer_update(record)

    def offer_update(self, record):
        dialog = UpdateDialog(self.manager, record, self, mandatory=is_mandatory(record), on_install=QApplication.quit)
        dialog.exec()
        if dialog.continued:
            self.allow_startup = True
            self.accept()
        else:
            self.reject()


def run_startup_update_gate(config):
    manager = Updates(config.root, lambda kind, payload: None)
    if not manager.settings.get('enabled'):
        return True
    gate = StartupUpdateGate(manager)
    return gate.exec() == QDialog.DialogCode.Accepted and gate.allow_startup
