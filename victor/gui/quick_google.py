"""Google dashboard presentation over the existing authorized service actions."""
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QObject,Signal,Slot,Property,Qt,QUrl,QTimer
from PySide6.QtQuickWidgets import QQuickWidget


class GoogleBridge(QObject):
    stateChanged=Signal()
    sectionRequested=Signal(int)
    URLS={'gmail':'https://mail.google.com/', 'drive':'https://drive.google.com/drive/u/0/my-drive',
          'calendar':'https://calendar.google.com/', 'contacts':'https://contacts.google.com/',
          'keep':'https://keep.google.com/', 'tasks':'https://tasks.google.com/',
          'permissions':'https://myaccount.google.com/connections'}
    def __init__(self,app,parent):
        super().__init__(parent);self.app=app;self.owner=app.sections;self._state={}
        self.loaded=set();self.inbox=False;self.filter='all';self.query=''
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        for widget in (self.owner.events,self.owner.mail_results,self.owner.drive_results):
            for signal in (widget.model().rowsInserted,widget.model().rowsRemoved,widget.model().modelReset,widget.model().dataChanged):
                signal.connect(self.schedule)
        self.refresh()
    def allowed(self):return self.app.auth.authenticated and not self.app.closing
    @Slot(int)
    def revealSection(self,index):
        if not self.allowed() or index not in (0,1,2):return
        if index==1:self.inbox=True;self.refresh()
        QTimer.singleShot(0,lambda:self.sectionRequested.emit(index) if not self.app.closing else None)
    def schedule(self,*_):
        if not self.app.closing:self.timer.start(0)
    @Property('QVariantMap',notify=stateChanged)
    def state(self):return self._state
    def rows(self,widget):
        rows=[]
        for i in range(widget.count()):
            lines=widget.item(i).text().split('\n')
            rows.append(dict(index=i,title=lines[0],subtitle=lines[1] if len(lines)>1 else '',detail=' · '.join(lines[2:]),openable=bool(widget.item(i).data(Qt.ItemDataRole.UserRole))))
        return rows
    def refresh(self):
        if self.app.closing:return
        files=self.rows(self.owner.drive_results)
        for row in files:
            description=row['subtitle'].casefold()
            row['kind']='sheet' if 'cálculo' in description else 'slides' if 'presentaci' in description else 'document' if 'documento' in description else 'other'
        saved=self.app.core.google.cache.path.exists()
        state=dict(sessionSaved=saved,connection='Sesión guardada' if saved else 'Sin cuenta vinculada',
                   unreadCount=self.owner.mail_results.count(),unreadLoaded='google_unread' in self.loaded,
                   files=[r for r in files if self.filter=='all' or r['kind']==self.filter],
                   filesLoaded='google_drive_search' in self.loaded,events=self.rows(self.owner.events),
                   eventsLoaded='google_events' in self.loaded,mail=self.rows(self.owner.mail_results),
                   inbox=self.inbox,filter=self.filter,query=self.query,
                   status=self.owner.google_output.text(),driveStatus=self.owner.drive_output.text(),
                   date=datetime.now().strftime('%d/%m/%Y'))
        if state!=self._state:self._state=state;self.stateChanged.emit()
    def observe(self,kind,payload):
        if kind in ('tool_result','panel_result') and isinstance(payload,(list,tuple)) and len(payload)>=2:
            name,result=payload[:2]
            if name.startswith('google_') and result.get('ok'):self.loaded.add(name)
        if kind in ('tool_result','panel_result','notice','error','connection'):self.refresh()
    @Slot(str)
    def action(self,name):
        if not self.allowed():return
        if name=='connect':self.app.connect_google()
        elif name=='compose':self.app.navigate('mail')
        elif name=='unread':
            self.inbox=True;self.owner.task('google_unread',{},self.owner.google_output)
        elif name=='events':self.owner.task('google_events',{},self.owner.google_output)
        elif name=='hideInbox':self.inbox=False
        elif name in self.URLS:self.owner.task('open_url',{'url':self.URLS[name]})
        self.refresh()
    @Slot(str)
    def search(self,query):
        if not self.allowed():return
        self.query=query[:1000];self.owner.drive_query.setText(self.query)
        self.owner.task('google_drive_search',{'query':self.query},self.owner.drive_output);self.refresh()
    @Slot(str)
    def selectFilter(self,value):
        if self.allowed() and value in ('all','document','sheet','slides','other'):self.filter=value;self.refresh()
    @Slot(str,int)
    def openItem(self,kind,index):
        if not self.allowed():return
        widget={'drive':self.owner.drive_results,'mail':self.owner.mail_results,'events':self.owner.events}.get(kind)
        if widget is not None and 0<=index<widget.count():self.owner.open_service_item(widget.item(index))


class QuickGoogle(QQuickWidget):
    def __init__(self,app):
        super().__init__(app.quick_home.engine(),None);self.setObjectName('quickGoogle');self.bridge=GoogleBridge(app,self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        from .quick_home import configure_graphics_recovery
        configure_graphics_recovery(self,app)
        self.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.setInitialProperties({'home':app.quick_home.bridge,'google':self.bridge})
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).parent/'qml'/'GoogleSpace.qml')))
        if self.status()==QQuickWidget.Status.Error:raise RuntimeError('; '.join(e.toString() for e in self.errors()))


def install_quick_google(app):
    old=app.page_widgets['google'];view=QuickGoogle(app);app.quick_google=view
    app.pages.removeWidget(old);old.setParent(app.main_app_widget);old.hide()
    app.page_widgets['google']=view;app.pages.addWidget(view)
