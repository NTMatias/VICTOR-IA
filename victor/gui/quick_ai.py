"""QML settings presenter over the existing SettingsManager controls and vault actions."""
from pathlib import Path
from PySide6.QtCore import QObject,Signal,Slot,Property,QUrl,Qt
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QDialog,QVBoxLayout,QScrollArea
from victor.config import PROVIDERS,KEYS


class AiBridge(QObject):
    changed=Signal();keyDraftChanged=Signal()
    def __init__(self,app,parent=None):
        super().__init__(parent);self.app=app;self.owner=app.settings;self._state={};self.dialog=None
        for key in ('provider','ai_reasoning_effort'):
            self.owner.fields[key].currentTextChanged.connect(self.refresh)
        for key in ('temperature','max_tokens','context_chars'):self.owner.fields[key].valueChanged.connect(self.refresh)
        for p in PROVIDERS:self.owner.fields['model:'+p].textChanged.connect(self.refresh)
        for field in self.owner.api_key_fields.values():field.textChanged.connect(self.keyDraftChanged)
        self.owner.api_provider.currentTextChanged.connect(self.keyDraftChanged)
        self.owner.api_provider.currentTextChanged.connect(self.refresh)
        self.owner.fallback_list.model().rowsInserted.connect(self.refresh);self.owner.fallback_list.model().rowsRemoved.connect(self.refresh)
        self.refresh()
    @Property('QVariantMap',notify=changed)
    def state(self):return self._state
    @Property(str,notify=keyDraftChanged)
    def keyDraft(self):return self.owner.api_key_fields[self.owner.api_provider.currentText()].text()
    def allowed(self):return self.app.auth.authenticated and not self.app.closing
    def refresh(self,*_):
        o=self.owner;p=o.fields['provider'].currentText();account=self.app.config.get('auth_methods').get(p)=='account'
        model=self.app.config.get('account_models').get(p,'') if account else o.fields['model:'+p].text()
        snapshot={'provider':p,'providers':list(PROVIDERS),'model':model or 'Selecciona un modelo','account':account,
                  'temperature':o.fields['temperature'].value()/100,'maxTokens':o.fields['max_tokens'].value(),'contextChars':o.fields['context_chars'].value(),
                  'reasoning':o.fields['ai_reasoning_effort'].currentText(),'fallback':[o.fallback_list.item(i).text() for i in range(o.fallback_list.count())],
                  'keyProviders':list(KEYS),'keyProvider':o.api_provider.currentText(),'keyStatus':o.api_key_status[o.api_provider.currentText()].text(),
                  'message':o.messages['ia'].text(),'connection':'Cuenta ChatGPT' if account else 'Modelo local' if p=='Ollama' else 'API · '+o.api_key_status[p].text()}
        if snapshot!=self._state:self._state=snapshot;self.changed.emit()
    @Slot(str)
    def selectProvider(self,provider):
        if self.allowed() and provider in PROVIDERS:self.owner.select_provider(provider);self.refresh();self.keyDraftChanged.emit()
    @Slot(str)
    def setModel(self,value):
        if self.allowed() and not self.state['account']:self.owner.fields['model:'+self.state['provider']].setText(value[:512]);self.refresh()
    @Slot(str,float)
    def parameter(self,key,value):
        if not self.allowed() or key not in ('temperature','max_tokens','context_chars'):return
        field=self.owner.fields[key]
        if field.isEnabled():field.setValue(round(value*field.property('factor')));self.refresh()
    @Slot(str)
    def reasoning(self,value):
        if self.allowed() and value in ('low','medium','high'):self.owner.fields['ai_reasoning_effort'].setCurrentText(value);self.refresh()
    @Slot(str)
    def keyProvider(self,provider):
        if self.allowed() and provider in KEYS:self.owner.api_provider.setCurrentText(provider);self.refresh();self.keyDraftChanged.emit()
    @Slot(str)
    def setKey(self,value):
        if self.allowed():self.owner.api_key_fields[self.state['keyProvider']].setText(value[:4096])
    @Slot(str)
    def keyAction(self,action):
        if not self.allowed():return
        provider=self.state['keyProvider']
        if action=='save':self.owner.save_api_keys(provider)
        elif action=='remove':self.owner.remove_api_key(provider)
        elif action=='test':self.owner.test_api(provider)
        elif action=='official':
            import webbrowser
            webbrowser.open({'OpenAI':'https://platform.openai.com/api-keys','Anthropic':'https://console.anthropic.com/settings/keys','Gemini':'https://aistudio.google.com/apikey'}[provider])
        self.refresh();self.keyDraftChanged.emit()
    @Slot()
    def save(self):
        if self.allowed():self.owner.save(self.owner.GROUPS['ia']);self.refresh();self.keyDraftChanged.emit()
    @Slot(str,int)
    def fallbackAction(self,provider,step):
        if not self.allowed() or provider not in PROVIDERS:return
        view=self.owner.fallback_list;names=[view.item(i).text() for i in range(view.count())]
        if step==0:
            if provider not in names:view.addItem(provider)
        elif provider in names:
            row=names.index(provider)
            if step==2:view.takeItem(row)
            else:
                target=max(0,min(view.count()-1,row+step));item=view.takeItem(row);view.insertItem(target,item)
        self.owner.sync_fallback();self.refresh()
    @Slot()
    def advanced(self):
        if not self.allowed():return
        if self.dialog:self.dialog.raise_();return
        panel=self.owner.account_panels['OpenAI'];original=panel.parentWidget();original_layout=original.layout()
        dialog=QDialog(self.app);dialog.setWindowTitle('Cuenta ChatGPT · conexión avanzada');dialog.resize(640,640)
        layout=QVBoxLayout(dialog);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(panel);layout.addWidget(scroll);panel.show()
        self.dialog=dialog
        def restore(*_):
            from shiboken6 import isValid
            if isValid(original) and isValid(original_layout):
                scroll.takeWidget();panel.setParent(original);original_layout.addWidget(panel);panel.setVisible(self.owner.fields['provider'].currentText()=='OpenAI')
            self.dialog=None
            if not self.app.closing:self.refresh()
        dialog.finished.connect(restore);dialog.setModal(True);dialog.show()


class QuickAi(QQuickWidget):
    def __init__(self,app):
        super().__init__(app.quick_home.engine(),None);self.setObjectName('quickAi');self.bridge=AiBridge(app,self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        from .quick_home import configure_graphics_recovery
        configure_graphics_recovery(self,app)
        self.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.setInitialProperties({'home':app.quick_home.bridge,'ai':self.bridge})
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).parent/'qml'/'AiSettings.qml')))
        if self.status()==QQuickWidget.Status.Error:raise RuntimeError('; '.join(e.toString() for e in self.errors()))


def install_quick_ai(app):
    old=app.page_widgets['ia'];view=QuickAi(app);app.quick_ai=view
    app.pages.removeWidget(old);old.setParent(app.main_app_widget);old.hide();app.page_widgets['ia']=view;app.pages.addWidget(view)
