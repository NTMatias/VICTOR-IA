"""Qt Quick presentation bridge. All privileged actions stay on GUIManager.

No AI, audio, credential or service clients are instantiated by this module.
"""
import hashlib
import re
import weakref
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import (QObject,Signal,Slot,Property,QAbstractListModel,QModelIndex,
                           Qt,QUrl,QTimer)
from PySide6.QtGui import QImage,QPainter,QColor
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QApplication
from .theme import tokens
from .widgets import display_text,ICON_PATHS


def message_parts(text):
    """Keep fenced source separate from Markdown, including an unfinished stream."""
    parts=[];start=0
    for match in re.finditer(r'^```([^\n`]*)\n(.*?)(?:^```[ \t]*(?:\n|$)|\Z)',text,re.M|re.S):
        if text[start:match.start()].strip():parts.append({'kind':'text','text':text[start:match.start()].strip(),'language':''})
        parts.append({'kind':'code','text':match[2].rstrip('\n'),'language':match[1].strip()[:40] or 'Código'});start=match.end()
    if text[start:].strip():parts.append({'kind':'text','text':text[start:].strip(),'language':''})
    return parts or [{'kind':'text','text':text,'language':''}]


class PartsModel(QAbstractListModel):
    """Update streamed prose without recreating unchanged code editors."""
    names=('partKind','partText','partLanguage')
    keys=('kind','text','language')
    def __init__(self,rows,parent):super().__init__(parent);self.rows=rows
    def roleNames(self):return {Qt.ItemDataRole.UserRole+i:name.encode() for i,name in enumerate(self.names)}
    def rowCount(self,parent=QModelIndex()):return 0 if parent.isValid() else len(self.rows)
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        offset=role-Qt.ItemDataRole.UserRole
        if index.isValid() and 0<=index.row()<len(self.rows) and 0<=offset<len(self.keys):return self.rows[index.row()][self.keys[offset]]
        return None
    def update(self,rows):
        if [r['kind'] for r in rows]!=[r['kind'] for r in self.rows]:
            self.beginResetModel();self.rows=rows;self.endResetModel();return
        previous=self.rows;self.rows=rows
        for row,(old,new) in enumerate(zip(previous,rows)):
            roles=[Qt.ItemDataRole.UserRole+i for i,key in enumerate(self.keys) if old[key]!=new[key]]
            if roles:self.dataChanged.emit(self.index(row),self.index(row),roles)


class ConversationModel(QAbstractListModel):
    changed=Signal()
    names=('speaker','parts','attachment','music','clockLabel','rowId','plainText')
    def __init__(self,parent=None):super().__init__(parent);self.rows=[];self.next_id=0
    def roleNames(self):return {Qt.ItemDataRole.UserRole+i:name.encode() for i,name in enumerate(self.names)}
    def rowCount(self,parent=QModelIndex()):return 0 if parent.isValid() else len(self.rows)
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0<=index.row()<len(self.rows):return None
        offset=role-Qt.ItemDataRole.UserRole
        if not 0<=offset<len(self.names):return None
        return self.rows[index.row()].get('partsModel' if self.names[offset]=='parts' else self.names[offset])
    def add(self,bubble,text):
        row=len(self.rows);identifier=self.next_id;self.next_id+=1
        record={'speaker':bubble.role,'parts':message_parts(display_text(text) if bubble.role!='user' else text),
                'plainText':text,'attachment':{},'music':{},'clockLabel':datetime.now().strftime('%H:%M'),'rowId':identifier,'bubble':weakref.ref(bubble)}
        record['partsModel']=PartsModel(record['parts'],self)
        self.beginInsertRows(QModelIndex(),row,row);self.rows.append(record);self.endInsertRows()
        bubble.presentationChanged.connect(lambda kind,value,i=identifier:self.update(i,kind,value))
        self.changed.emit()
    def update(self,identifier,kind,value):
        for row,record in enumerate(self.rows):
            if record['rowId']!=identifier:continue
            if kind=='text':record['parts']=message_parts(display_text(value) if record['speaker']!='user' else value);record['plainText']=value;record['music']={};record['partsModel'].update(record['parts'])
            elif kind=='music':
                previous=record['music'];images=self.parent().images
                cover=images.track_art(value.get('art') or b'')
                if not cover and previous.get('name')==value.get('name') and previous.get('artists')==value.get('artists'):cover=previous.get('cover','')
                record['music']={k:v for k,v in value.items() if k in ('name','artists','status','playing')}
                record['music']['cover']=cover;record['parts']=[];record['partsModel'].update([])
            elif kind=='image':
                record['attachment']={'url':QUrl.fromLocalFile(str(Path(value['path']).resolve())).toString(),'provider':value.get('provider','')}
            self.dataChanged.emit(self.index(row),self.index(row));self.changed.emit();return
    def reset(self):
        old=self.rows;self.beginResetModel();self.rows=[];self.endResetModel();self.changed.emit()
        for row in old:row['partsModel'].deleteLater()
    def find(self,identifier):return next((row for row in self.rows if row['rowId']==identifier),None)


class HomeImages(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image);self.cover=QImage();self.colors=tokens('Dark')
        from collections import OrderedDict
        self.track_covers=OrderedDict()
        assets=Path(__file__).parent/'assets'
        self.brands={name:(assets/(name+'.svg')).read_text(encoding='utf-8') for name in ('openai','anthropic','gemini','ollama')}
    @staticmethod
    def rounded(image,side):
        from PySide6.QtGui import QPainterPath
        from PySide6.QtCore import QRectF
        if image.isNull():return image
        source=image.scaled(side,side,Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
        result=QImage(side,side,QImage.Format.Format_ARGB32_Premultiplied);result.fill(Qt.GlobalColor.transparent)
        painter=QPainter(result);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path=QPainterPath();path.addRoundedRect(QRectF(0,0,side,side),side*.14,side*.14);painter.setClipPath(path)
        painter.drawImage((side-source.width())//2,(side-source.height())//2,source);painter.end();return result
    def track_art(self,art):
        if not art:return ''
        digest=hashlib.sha256(art).hexdigest()
        if digest not in self.track_covers:
            image=self.rounded(QImage.fromData(art),160)
            if image.isNull():return ''
            self.track_covers[digest]=image
        self.track_covers.move_to_end(digest)
        while len(self.track_covers)>16:self.track_covers.popitem(last=False)
        return 'image://victorHome/track/'+digest
    def requestImage(self,identifier,size,requestedSize):
        if identifier.startswith('cover/'):
            image=self.cover.copy()
            if image.isNull():image=QImage(1,1,QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.transparent)
        elif identifier.startswith('track/'):
            image=self.track_covers.get(identifier.split('/')[1],QImage())
            if image.isNull():image=QImage(1,1,QImage.Format.Format_ARGB32_Premultiplied);image.fill(Qt.GlobalColor.transparent)
        else:
            from PySide6.QtSvg import QSvgRenderer
            pieces=identifier.split('/');name=pieces[1] if len(pieces)>1 else 'grid';color=self.colors.get(pieces[2] if len(pieces)>2 else 'accent',self.colors['accent'])
            svg=self.brands[name].replace('#E9EAF1',self.colors['text']) if pieces[0]=='brand' and name in self.brands else '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="'+color+'" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+ICON_PATHS.get(name,ICON_PATHS['grid'])+'</g></svg>'
            image=QImage(96,96,QImage.Format.Format_ARGB32_Premultiplied);image.fill(Qt.GlobalColor.transparent)
            painter=QPainter(image);QSvgRenderer(svg.encode()).render(painter);painter.end()
        size.setWidth(image.width());size.setHeight(image.height());return image


class HomeBridge(QObject):
    stateChanged=Signal();draftChanged=Signal();focusComposer=Signal()
    def __init__(self,app,images,parent=None):
        super().__init__(parent);self.app=app;self.images=images;self.messages=ConversationModel(self)
        self._state={};self.cover_digest='';self.theme_version=0;self.last_theme=None;self.highlighters={}
        app.entry.textChanged.connect(self.draftChanged)
        app.player.presentationChanged.connect(self.refresh)
        app.whatsapp_recent.snapshotChanged.connect(self.refresh)
        self.refresh()
    @Property('QVariantMap',notify=stateChanged)
    def state(self):return self._state
    @Property(str,notify=draftChanged)
    def draft(self):return self.app.entry.toPlainText()
    @Property(QObject,constant=True)
    def conversation(self):return self.messages
    def allowed(self):return self.app.auth.authenticated and not self.app.closing
    def refresh(self):
        app=self.app
        if app.closing:return
        theme=app.config.get('theme');colors=tokens(theme)
        if colors!=self.last_theme:
            self.theme_version+=1;self.last_theme=colors;self.images.colors=colors
            from .theme import is_light
            for highlighter in self.highlighters.values():highlighter.light=is_light(theme);highlighter.rehighlight()
        state=dict(app.player.state or {})
        art=state.get('art') or b'';digest=hashlib.sha256(art).hexdigest() if art else ''
        if digest!=self.cover_digest:
            self.cover_digest=digest;self.images.cover=self.images.rounded(QImage.fromData(art),512) if art else QImage()
        from .spotify_player import playback_time
        intent=app.player.volume_intent
        music={'hasTrack':bool(state),'available':bool(state) and not app.player.dismissed,'title':state.get('name','Spotify'),'artist':state.get('artists',''),
               'playing':bool(state.get('playing')),'position':int(state.get('position') or 0),'duration':int(state.get('duration') or 0),
               'elapsed':playback_time(state.get('position')),'total':playback_time(state.get('duration')),
               'volume':intent['level'] if intent else int(state.get('volume') or 0),'pending':bool(app.player.pending),
               'cover':'image://victorHome/cover/'+digest if digest else ''}
        metrics={key:app.dials[key].value for key in ('cpu','ram','network')}
        snapshot={'colors':colors,'themeVersion':self.theme_version,'greeting':app.greeting.text(),'model':app.model_badge.text(),
                  'status':app.metric_values['state'].text(),'notice':app.error_label.text(),'voice':app.system_details['voice'].text(),
                  'uptime':app.system_details['uptime'].text(),'busy':not app.send_button.isEnabled() or app.images.busy,
                  'event':app.proactive.text(),'metrics':metrics,'music':music,'activity':[{'title':title,'time':stamp} for title,_,stamp in app.recent_activity],
                  'whatsapp':[dict(row) for row in app.whatsapp_recent.rows],
                  'showSide':getattr(app,'home_details',True) and not app.presentation}
        if snapshot!=self._state:self._state=snapshot;self.stateChanged.emit()
    def observe(self,kind,payload):
        if kind not in ('token','mic_level','tts_level','tts_meter','voice_reply_received'):self.refresh()
    @Slot(str)
    def setDraft(self,text):
        if self.allowed() and text!=self.draft:self.app.entry.setPlainText(text)
    @Slot(str,str,result=str)
    def markdown(self,text,_theme_dependency):
        # Reuse the existing no-HTML/no-resource renderer. QML must not load
        # image URLs or file links supplied by an AI response.
        from .chat_text import markdown_html
        from .theme import is_light
        return markdown_html(text,is_light(self.app.config.get('theme')))
    @Slot(str)
    def submit(self,text):
        if self.allowed():self.app.send(text);self.refresh()
    @Slot()
    def stop(self):
        if self.allowed():self.app.stop();self.refresh()
    @Slot(str)
    def navigate(self,key):
        if self.allowed() and key in self.app.page_widgets:self.app.navigate(key)
    @Slot(str)
    def quickAction(self,key):
        if not self.allowed():return
        if key=='screen':self.app.send('¿Qué hay en mi pantalla?')
        elif key=='application':self.app.navigate('windows')
        elif key=='image':self.app.images.request('')
        self.refresh()
    @Slot(str)
    def microphone(self,phase):
        if not self.allowed():return
        actions={'pressed':self.app.mic_press,'released':self.app.mic_release,'clicked':self.app.toggle_mic}
        if phase in actions:actions[phase]();self.refresh()
    @Slot(str)
    def playerAction(self,name):
        if not self.allowed():return
        if name in ('toggle','spotify_previous','spotify_next'):self.app.player.action(name)
        elif name=='dismiss':self.app.player.dismiss()
        elif name=='open':self.app.navigate('spotify')
        self.refresh()
    @Slot()
    def toggleMini(self):
        if self.allowed():self.app.sections.toggle_player();self.refresh()
    @Slot(int)
    def seek(self,position):
        if self.allowed() and self.app.player.state and not self.app.player.pending:
            duration=int(self.app.player.state.get('duration') or 0)
            self.app.spotify_command('spotify_seek',{'position':max(0,min(duration,position))})
    @Slot(int,bool)
    def volume(self,level,flush):
        if self.allowed() and self.app.player.state:
            self.app.player.volume.setValue(max(0,min(100,level)))
            if flush:self.app.player.flush_volume()
            self.refresh()
    @Slot(int,int)
    def copyCode(self,identifier,part):
        row=self.messages.find(identifier)
        if self.allowed() and row and 0<=part<len(row['parts']) and row['parts'][part]['kind']=='code':QApplication.clipboard().setText(row['parts'][part]['text'])
    @Slot(QObject)
    def highlight(self,document):
        from PySide6.QtQuick import QQuickTextDocument
        if not isinstance(document,QQuickTextDocument):return
        doc=document.textDocument();key=id(doc)
        if key in self.highlighters:
            self.highlighters[key].rehighlight()
            return
        from .code_blocks import Syntax
        from .theme import is_light
        highlighter=Syntax(doc);highlighter.light=is_light(self.app.config.get('theme'));highlighter.rehighlight()
        self.highlighters[key]=highlighter;doc.destroyed.connect(lambda *_:self.highlighters.pop(key,None))
    @Slot(int,str)
    def imageAction(self,identifier,action):
        row=self.messages.find(identifier);bubble=row['bubble']() if row else None
        if self.allowed() and bubble and hasattr(bubble,'generated_image'):
            if action=='view':bubble.generated_image.view()
            elif action=='save':bubble.generated_image.save()
    @Slot(str)
    def openLink(self,url):
        if self.allowed() and QUrl(url).scheme() in ('http','https'):self.app.run_tool('open_url',{'url':url})
    @Slot(str)
    def openWhatsApp(self,identifier):
        if self.allowed() and any(row['id']==identifier for row in self.app.whatsapp_recent.rows):self.app.whatsapp_recent.open(identifier)


class QuickHome(QQuickWidget):
    def __init__(self,app):
        super().__init__();self.setObjectName('quickHome');self.app=app
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        configure_graphics_recovery(self,app)
        self.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.setClearColor(QColor(tokens(app.config.get('theme'))['background']))
        self.images=HomeImages();self.engine().addImageProvider('victorHome',self.images)
        self.bridge=HomeBridge(app,self.images,self)
        self.setInitialProperties({'home':self.bridge})
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).parent/'qml'/'Home.qml')))
        if self.status()==QQuickWidget.Status.Error:
            raise RuntimeError('No se pudo cargar Inicio QML: '+'; '.join(error.toString() for error in self.errors()))
    def shutdown(self):
        # Destroy bindings before their Python controller; hidden pages retain no animation.
        for name in ('quick_ai','quick_spotify','quick_google','quick_connections','quick_voice'):
            view=getattr(self.app,name,None)
            if view:view.setSource(QUrl())
        self.setSource(QUrl())


def install_quick_home(app):
    """Keep legacy pages and controllers alive while replacing the home renderer."""
    import os
    if os.environ.get('VICTOR_WIDGETS_HOME')=='1':return
    if os.environ.get('VICTOR_QML_SOFTWARE')=='1':
        from PySide6.QtQuick import QQuickWindow
        QQuickWindow.setSceneGraphBackend('software')
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle('Basic')
    quick=QuickHome(app);app.quick_home=quick
    app.pages.removeWidget(app.root);app.root.setParent(app.main_app_widget);app.root.hide()
    app.page_widgets['home']=quick;app.pages.insertWidget(0,quick)
    for index in range(app.chat_layout.count()):
        row=app.chat_layout.itemAt(index).widget()
        if row and hasattr(row,'bubble'):
            text=getattr(row.bubble,'raw_text',row.bubble.label.text());quick.bridge.messages.add(row.bubble,text)
            if hasattr(row.bubble,'generated_image'):quick.bridge.messages.update(quick.bridge.messages.rows[-1]['rowId'],'image',row.bubble.generated_image.record)
            if hasattr(row.bubble,'music') and not row.bubble.music.isHidden():quick.bridge.messages.update(quick.bridge.messages.rows[-1]['rowId'],'music',row.bubble.music.state)
    app.pages.setCurrentWidget(app.page_widgets[app.current_page]);app.arrange_metrics()
    from .quick_ai import install_quick_ai
    install_quick_ai(app)
    from .quick_spotify import install_quick_spotify
    install_quick_spotify(app)
    from .quick_google import install_quick_google
    install_quick_google(app)
    from .quick_sections import install_quick_sections
    install_quick_sections(app)


def configure_graphics_recovery(view,app):
    def failed(*_):
        if getattr(app,'_qml_recovery_pending',False):return
        app._qml_recovery_pending=True
        QTimer.singleShot(0,lambda:recover_widgets(app))
    view.sceneGraphError.connect(failed)


def recover_widgets(app):
    """A real graphics initialization failure must not terminate the assistant."""
    if not hasattr(app,'quick_home') or app.closing:return
    home=app.quick_home;ai=getattr(app,'quick_ai',None);spotify=getattr(app,'quick_spotify',None);google=getattr(app,'quick_google',None)
    extra=[getattr(app,name,None) for name in ('quick_connections','quick_voice')]
    home.shutdown()
    for view in (home,ai,google,*extra):
        if view:app.pages.removeWidget(view);view.hide()
    app.page_widgets['home']=app.root;app.pages.insertWidget(0,app.root)
    old_ai=app.settings.pages['ia'];app.page_widgets['ia']=old_ai;app.pages.addWidget(old_ai)
    old_google=app.sections.pages['google'];app.page_widgets['google']=old_google;app.pages.addWidget(old_google)
    for key,view in zip(('connections','voice'),extra):
        if view:app.page_widgets[key]=view.legacy;app.pages.addWidget(view.legacy)
    app.sections.spotify_now_card.show()
    if spotify:spotify.hide()
    for name in ('quick_home','quick_ai','quick_spotify','quick_google','quick_connections','quick_voice','quick_sections_bridge'):
        if hasattr(app,name):delattr(app,name)
    # Roots were cleared above. Dispose shared-engine consumers before its owner.
    for view in (ai,spotify,google,*extra,home):
        if view:view.deleteLater()
    app.pages.setCurrentWidget(app.page_widgets[app.current_page]);app.arrange_metrics()
    app.error_label.setText('Se recuperó la interfaz compatible: el controlador gráfico no pudo iniciar Qt Quick.')
