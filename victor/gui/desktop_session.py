"""Single-window React authentication, reusing the established login controller."""
import json
import threading
from PySide6.QtCore import QObject,Signal,QTimer
from PySide6.QtWidgets import QApplication
from .desktop_bridge import MAX_COMMAND


def auth_state(auth,login):
    return {'authenticated':False,'messages':[],'history':[], 'auth':{
        'cloud':bool(getattr(auth,'cloud',False)), 'configured':auth.is_configured(),
        'busy':login.busy,'message':login.error_label.text() or login.hint_display.text(),
        'username':auth.username() if not getattr(auth,'cloud',False) else ''}}


def apply_auth(login,command):
    if login.busy:return
    value=command.get('value')
    if not isinstance(value,dict):raise ValueError('Acceso inválido.')
    operation=value.get('operation','login')
    if operation not in ('login','signup','recover','resend','hint'):raise ValueError('Acceso inválido.')
    for key in ('email','password','confirm','name'):
        if not isinstance(value.get(key,''),str) or len(value.get(key,''))>4096:raise ValueError('Acceso inválido.')
    if operation=='hint':login.reveal_hint();return
    cloud=getattr(login.auth,'cloud',False)
    if operation=='signup' and cloud and value.get('consent') is not True:raise ValueError('Acepta el aviso de registro.')
    login.registering=operation=='signup';login.refresh_mode()
    login.user_input.setText(value.get('email','') if cloud else value.get('name','Usuario'))
    if operation in ('recover','resend'):
        login.email_action('recover' if operation=='recover' else 'resend');return
    login.pass_input.setText(value.get('password',''));login.confirm_input.setText(value.get('confirm',''))
    login.cloud_consent.setChecked(value.get('consent') is True)
    login.remember_cb.setChecked(value.get('remember') is True)
    login.submit()


class DesktopSession(QObject):
    incoming=Signal(object);disconnected=Signal()
    def __init__(self,config,auth,output):
        super().__init__();self.config=config;self.auth=auth;self.output=output;self.runtime=None;self.previous=None
        from .login import LoginOverlay
        self.login=LoginOverlay(auth,restore_session=True)
        self.login.authenticated.connect(self.open_runtime)
        self.incoming.connect(self.dispatch);self.disconnected.connect(self.close)
        self.timer=QTimer(self);self.timer.timeout.connect(self.publish);self.timer.start(200)
        self.reader=threading.Thread(target=self.read,name='victor-react-session',daemon=True)
        if not getattr(auth,'cloud',False) and auth.check_saved_session():QTimer.singleShot(0,self.open_runtime)
        else:QTimer.singleShot(0,self.publish)
        self.reader.start()
    def write(self,kind,data):
        try:self.output.write(json.dumps({'type':kind,'data':data},ensure_ascii=False)+'\n');self.output.flush()
        except (OSError,ValueError):self.close()
    def read(self):
        import sys
        try:
            while True:
                line=sys.stdin.readline(MAX_COMMAND+1)
                if not line or len(line)>MAX_COMMAND:break
                try:self.incoming.emit(json.loads(line))
                except ValueError:self.incoming.emit(None)
        finally:self.disconnected.emit()
    def open_runtime(self):
        if self.runtime or not self.auth.authenticated:return
        from main import account_config
        from victor.logger import setup_logging
        from .app import GUIManager
        from .desktop_bridge import DesktopBridge
        config=account_config(self.config.root,self.auth);setup_logging(config.data_dir)
        self.runtime=GUIManager(config,auth=self.auth)
        self.runtime.react_only=True
        self.runtime.desktop_bridge=DesktopBridge(self.runtime,self.output)
        self.runtime.desktop_bridge.enable_sections()
        self.login.pass_input.clear();self.login.confirm_input.clear();self.login.hide()
        self.runtime.desktop_bridge.publish()
    def publish(self):
        if self.runtime and self.auth.authenticated:return
        login=self.runtime.login_overlay if self.runtime else self.login
        state=auth_state(self.auth,login)
        if state!=self.previous:self.previous=state;self.write('snapshot',state)
    def dispatch(self,command):
        try:
            if not isinstance(command,dict):raise ValueError('Acción inválida.')
            if command.get('action')=='auth':
                if self.auth.authenticated:return
                apply_auth(self.runtime.login_overlay if self.runtime else self.login,command);self.publish()
            elif command.get('action')=='login':self.previous=None;self.publish()
            elif command.get('action')=='close':self.close()
            elif self.runtime:self.runtime.desktop_bridge.dispatch(command)
            else:raise ValueError('Inicia sesión para continuar.')
        except (ValueError,TypeError):self.write('error','Comprueba los datos de acceso e inténtalo de nuevo.')
    def close(self):
        self.timer.stop()
        if self.runtime:self.runtime.desktop_bridge.shutdown()
        else:
            self.auth.lock_session();QApplication.instance().quit()
