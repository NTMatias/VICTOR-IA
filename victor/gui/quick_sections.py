"""Presentation-only connections and voice surfaces; reuse the original controls."""
from pathlib import Path
from PySide6.QtCore import QObject,Signal,Slot,Property,QUrl,Qt,QTimer
from PySide6.QtQuickWidgets import QQuickWidget


class SectionsBridge(QObject):
    stateChanged=Signal()
    def __init__(self,app,legacy,parent):
        super().__init__(parent);self.app=app;self.legacy=legacy;self._state={}
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        self.refresh()
    @Property('QVariantMap',notify=stateChanged)
    def state(self):return self._state
    def allowed(self):return self.app.auth.authenticated and not self.app.closing
    def refresh(self):
        if self.app.closing or not hasattr(self.app,'quick_home'):return
        app=self.app;voice=app.voice_panel
        music=voice.music.state if not voice.music.isHidden() else {}
        track={'name':music.get('name',''),'artists':music.get('artists',''),'cover':app.quick_home.images.track_art(music.get('art') or b'')}
        state=dict(services={k:v.text() for k,v in self.legacy.service_status.items()},
                   mode=app.config.get('voice_mode'),voiceEnabled=app.config.get('voice_enabled'),
                   status=voice.state.text().replace('● ',''),prompt=voice.prompt.text(),
                   transcript=voice.transcript.text(),response=voice.response.text(),
                   recognizer=voice.recognizer.text(),processing=voice.audio_processing.text(),
                   inputLevel=voice.input_wave.target,outputLevel=voice.mic.target,
                   listening=voice.input_wave.active,confirmation=not voice.confirm_button.isHidden(),
                   music=not voice.music.isHidden(),track=track)
        if state!=self._state:self._state=state;self.stateChanged.emit()
    def observe(self,kind,payload):
        if self.app.current_page not in ('connections','voice'):return
        if kind in ('mic_level','tts_level','tts_meter'):
            if not self.timer.isActive():self.timer.start(33)
        else:self.refresh()
    @Slot(str)
    def voiceAction(self,name):
        if not self.allowed():return
        actions={'mute':self.app.pause_mic,'stop':self.app.stop,'test':self.app.test_microphone,
                 'confirm':self.app.listen_approval,'output':lambda:self.app.voice_panel.toggle_output(not self.app.config.get('voice_enabled'))}
        if name in actions:actions[name]()
        self.refresh()
    @Slot(str)
    def mode(self,value):
        if self.allowed() and value in ('manual','push-to-talk','continua'):
            self.app.voice_panel.set_mode(value);self.refresh()
    @Slot(str)
    def googleService(self,name):
        if not self.allowed():return
        if name in ('calendar','drive','gmail'):
            self.app.navigate('google')
            self.app.quick_google.bridge.revealSection({'calendar':0,'gmail':1,'drive':2}[name])
        elif name in ('keep','meet'):
            self.app.sections.task('open_url',{'url':{'keep':'https://keep.google.com/','meet':'https://meet.google.com/'}[name]})


def install_quick_sections(app):
    old=app.page_widgets['connections'];bridge=SectionsBridge(app,old,app.quick_home)
    app.quick_sections_bridge=bridge
    for key,source in (('connections','Connections.qml'),('voice','VoiceSpace.qml')):
        legacy=app.page_widgets[key];view=QQuickWidget(app.quick_home.engine(),None)
        view.setObjectName('quick'+key.capitalize());view.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        view.legacy=legacy
        if key=='connections':view.service_status=legacy.service_status
        from .quick_home import configure_graphics_recovery
        configure_graphics_recovery(view,app)
        view.setInitialProperties({'home':app.quick_home.bridge,'sections':bridge})
        view.setSource(QUrl.fromLocalFile(str(Path(__file__).parent/'qml'/source)))
        if view.status()==QQuickWidget.Status.Error:raise RuntimeError('; '.join(e.toString() for e in view.errors()))
        app.pages.removeWidget(legacy);legacy.setParent(app.main_app_widget);legacy.hide()
        app.page_widgets[key]=view;app.pages.addWidget(view);setattr(app,'quick_'+key,view)
