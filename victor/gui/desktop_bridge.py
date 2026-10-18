"""Bounded stdio presentation adapter for the local Tauri window.

Qt owns every operation. The web interface cannot execute arbitrary tools,
read files, approve actions, or obtain API keys. Existing native dialogs own
authentication, updates, permissions, and sections not migrated yet.
"""
import base64
import json
import threading
from collections import OrderedDict
from urllib.parse import urlsplit

from PySide6.QtCore import QObject, Signal, QTimer, QBuffer, QIODevice
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

MAX_COMMAND = 65536
NATIVE_SECTIONS = frozenset(('memory','connections','codex','security','ia','general','voice','spotify','google','whatsapp','telegram','remote','windows'))


def validate_command(command):
    if not isinstance(command,dict) or set(command)-{'action','value'}:
        raise ValueError('Acción inválida.')
    action,value=command.get('action'),command.get('value')
    if action=='send':
        if not isinstance(value,str) or not value.strip() or len(value)>12000:raise ValueError('Mensaje inválido.')
    elif action=='native_section':
        if not isinstance(value,str) or value not in NATIVE_SECTIONS:raise ValueError('Sección no permitida.')
    elif action=='quick_action':
        if value not in ('screen','application','image'):raise ValueError('Acción no permitida.')
    elif action=='microphone':
        if value not in ('clicked','pressed','released'):raise ValueError('Control inválido.')
    elif action=='player':
        if value not in ('toggle','spotify_previous','spotify_next'):raise ValueError('Control inválido.')
    elif action in ('seek','conversation'):
        if type(value) is not int or value<0 or value>2**53-1:raise ValueError('Valor inválido.')
    elif action=='open_link':
        if not isinstance(value,str) or len(value)>4096:raise ValueError('Enlace inválido.')
        url=urlsplit(value)
        if url.scheme not in ('https','http') or not url.hostname or url.username or url.password:raise ValueError('Enlace no permitido.')
    elif action=='section':
        if not isinstance(value,dict) or not isinstance(value.get('operation'),str):raise ValueError('Acción inválida.')
    elif action not in ('stop','new_conversation','logout','snapshot','close','login'):
        raise ValueError('Acción no permitida.')
    return action,value


class DesktopBridge(QObject):
    incoming=Signal(object)
    disconnected=Signal()

    def __init__(self,app,output,parent=None):
        super().__init__(parent or app)
        self.app=app;self.output=output;self.shutdown_requested=False
        self.previous=None;self.covers=OrderedDict();self.history=[];self.last_busy=False
        self.flush=QTimer(self);self.flush.setSingleShot(True);self.flush.timeout.connect(self.publish)
        self.heartbeat=QTimer(self);self.heartbeat.setInterval(1000);self.heartbeat.timeout.connect(self.tick)
        self.incoming.connect(self.dispatch);self.disconnected.connect(self.shutdown)
        app.quick_home.bridge.messages.changed.connect(self.schedule)
        app.quick_home.bridge.stateChanged.connect(self.schedule)
        self.refresh_history();self.heartbeat.start();QTimer.singleShot(0,self.publish)

    def enable_sections(self):
        from .desktop_sections import DesktopSections
        self.sections=DesktopSections(self)

    def select_page(self,key):
        if hasattr(self,'sections'):self.sections.select(key)

    def write(self,kind,data):
        try:
            self.output.write(json.dumps({'type':kind,'data':data},ensure_ascii=False,separators=(',',':'))+'\n');self.output.flush()
        except (OSError,ValueError):self.shutdown()

    def start_reader(self,source):
        def read():
            try:
                while True:
                    line=source.readline(MAX_COMMAND+1)
                    if not line:break
                    if len(line)>MAX_COMMAND:break
                    try:self.incoming.emit(json.loads(line))
                    except (ValueError,UnicodeError):self.incoming.emit(None)
            except (OSError,ValueError):pass
            finally:self.disconnected.emit()
        self.reader=threading.Thread(target=read,name='victor-desktop-input',daemon=True);self.reader.start()

    def schedule(self):
        if not self.flush.isActive():self.flush.start(40)

    def refresh_history(self):
        self.history=[{'id':row['id'],'title':row['title']} for row in self.app.core.history.list()]

    def tick(self):
        if self.app.closed_cleanly:
            self.heartbeat.stop();QApplication.instance().quit();return
        if self.app.closing:return
        busy=self.app.core.busy.is_set()
        if self.last_busy and not busy:self.refresh_history()
        self.last_busy=busy;self.app.quick_home.bridge.refresh();self.schedule()

    def image_data(self,url):
        """Only resolve images already owned by the presentation model."""
        if not url:return ''
        if url in self.covers:self.covers.move_to_end(url);return self.covers[url]
        images=self.app.quick_home.images;image=QImage()
        if url.startswith('image://victorHome/track/'):
            image=images.track_covers.get(url.rsplit('/',1)[-1],QImage())
        elif url.startswith('image://victorHome/cover/'):
            image=images.cover
        # Never interpret renderer-supplied URLs or arbitrary file paths here.
        if image.isNull():return ''
        data=self.encode_image(image,192);self.covers[url]=data
        while len(self.covers)>20:self.covers.popitem(last=False)
        return data

    @staticmethod
    def encode_image(image,side):
        from PySide6.QtCore import Qt
        if image.isNull():return ''
        image=image.scaled(side,side,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        buffer=QBuffer();buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'JPEG',85)
        return 'data:image/jpeg;base64,'+base64.b64encode(bytes(buffer.data())).decode('ascii')

    def snapshot(self):
        app=self.app
        if not app.core.access_check():return {'authenticated':False,'messages':[],'history':[]}
        state=app.quick_home.bridge.state
        result={key:state.get(key) for key in ('greeting','model','status','notice','busy','voice','uptime','event','metrics')}
        result.update(authenticated=True,account=app.account_name,history=self.history)
        result['voiceMode']=app.config.get('voice_mode') if hasattr(app,'config') else 'manual'
        result['provider']=app.config.get('provider') if hasattr(app,'config') else 'OpenAI'
        result['theme']=app.config.get('theme') if hasattr(app,'config') else 'Dark'
        music=dict(state.get('music') or {});music['cover']=self.image_data(music.get('cover',''));result['music']=music
        messages=[]
        for record in app.quick_home.bridge.messages.rows[-200:]:
            row={'id':record['rowId'],'speaker':record['speaker'],'text':'','parts':record['parts'], 'time':record['clockLabel']}
            if record['music']:
                row['music']=dict(record['music']);row['music']['cover']=self.image_data(record['music'].get('cover',''))
            # Generated-image records are application-owned; use an existing
            # thumbnail from the bubble instead of exposing filesystem URLs.
            bubble=record['bubble']()
            generated=getattr(bubble,'generated_image',None) if bubble else None
            if generated:
                key='generated:'+str(record['rowId'])
                if key not in self.covers:
                    path=generated.record.get('path')
                    if path:self.covers[key]=self.encode_image(QImage(str(path)),640)
                row['image']=self.covers.get(key,'')
            messages.append(row)
        result['messages']=messages
        if hasattr(self,'sections'):
            result['view']=self.sections.page;result['sections']=self.sections.state()
        while len(self.covers)>20:self.covers.popitem(last=False)
        return result

    def publish(self):
        if self.app.closing and not self.app.switch_account_requested:return
        state=self.snapshot()
        # Bound the live viewport, never the history stored on disk.
        while len(json.dumps(state,ensure_ascii=False).encode('utf-8'))>3_000_000 and len(state.get('messages',[]))>1:
            state['messages'].pop(0)
        if state!=self.previous:
            self.previous=state;self.write('snapshot',state)

    def dispatch(self,command):
        try:
            action,value=validate_command(command)
            if action=='close':self.shutdown();return
            if action=='snapshot':self.publish();return
            app=self.app
            if action=='login':
                self.publish();return
            if not app.core.access_check() or app.closing:raise ValueError('Inicia sesión para continuar.')
            bridge=app.quick_home.bridge
            if action=='section':
                if not hasattr(self,'sections'):raise ValueError('Interfaz no inicializada.')
                self.sections.handle(value)
            elif action=='send':bridge.submit(value)
            elif action=='stop':bridge.stop()
            elif action=='new_conversation':
                app.new_conversation();self.refresh_history();self.select_page('home')
            elif action=='conversation':
                if not any(row['id']==value for row in self.history):raise ValueError('Conversación no disponible.')
                app.load_conversation(value)
                self.select_page('home')
            elif action=='native_section':
                if hasattr(self,'sections'):self.select_page(value)
                else:app.navigate(value)
            elif action=='quick_action':
                bridge.quickAction(value)
            elif action=='microphone':bridge.microphone(value)
            elif action=='player':bridge.playerAction(value)
            elif action=='seek':bridge.seek(value)
            elif action=='open_link':bridge.openLink(value)
            elif action=='logout':
                self.write('snapshot',{'authenticated':False,'messages':[],'history':[]});app.logout_account()
            self.schedule()
        except (ValueError,TypeError):self.write('error','Acción no válida o sesión bloqueada.')
        except Exception:
            import logging
            logging.getLogger('victor.desktop').exception('Desktop action failed')
            self.write('error','No se pudo completar la acción. Consulta el diagnóstico de VICTOR.')

    def shutdown(self):
        if self.shutdown_requested:return
        self.shutdown_requested=True;self.app.close()
