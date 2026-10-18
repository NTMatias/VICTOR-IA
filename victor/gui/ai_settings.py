"""Compact AI settings composition. Persistence and service actions stay in SettingsManager."""
import json
import webbrowser
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QPushButton,QLabel,QVBoxLayout,QGridLayout,QButtonGroup,
    QStackedWidget,QLineEdit,QComboBox,QListWidget,QListView,QDoubleSpinBox,QSizePolicy)
from .widgets import brand_icon,icon,ResponsiveButtons
from .premium import Disclosure


class ProviderTile(QPushButton):
    def __init__(self,provider,callback):
        super().__init__();self.setObjectName('providerTile');self.setCheckable(True)
        self.setAccessibleName(provider);self.setToolTip('Seleccionar '+provider)
        self.setMinimumHeight(112);self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        box=QVBoxLayout(self);box.setContentsMargins(8,10,8,10);box.setSpacing(5)
        self.mark=QLabel();self.mark.setPixmap(brand_icon(provider,size=32).pixmap(32,32))
        self.name=QLabel(provider+' Local' if provider=='Ollama' else provider+' API');self.name.setObjectName('providerName')
        self.meta=QLabel('En tu equipo' if provider=='Ollama' else {'OpenAI':'De OpenAI','Anthropic':'De Anthropic','Gemini':'De Google'}[provider]);self.meta.setObjectName('caption')
        for item in (self.mark,self.name,self.meta):
            item.setAlignment(Qt.AlignmentFlag.AlignCenter);item.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);box.addWidget(item)
        self.clicked.connect(callback)
    def set_connection_method(self,method):
        self.name.setText(self.accessibleName()+(' · Cuenta' if method=='account' else ' Local' if self.accessibleName()=='Ollama' else ' API'))


def section(title,subtitle,glyph):
    from .panels import card,label
    frame,box=card('');box.setContentsMargins(18,16,18,16);box.setSpacing(12)
    frame.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Maximum)
    heading=QGridLayout();heading.setHorizontalSpacing(12);heading.setVerticalSpacing(3)
    mark=QLabel();mark.setObjectName('sectionIcon');mark.setProperty('decorativeGlyph',glyph);mark.setFixedSize(38,38);mark.setAlignment(Qt.AlignmentFlag.AlignCenter);mark.setPixmap(icon(glyph,size=24).pixmap(24,24))
    heading.addWidget(mark,0,0,2,1);heading.addWidget(label(title,'cardTitle'),0,1)
    if subtitle:heading.addWidget(label(subtitle,'caption'),1,1)
    heading.setColumnStretch(1,1);box.addLayout(heading);return frame,box


def parameter_row(owner,key,value,title,ends):
    from .panels import label
    widget=QWidget();grid=QGridLayout(widget);grid.setContentsMargins(0,3,0,3);grid.setHorizontalSpacing(12);grid.setVerticalSpacing(4)
    slider=owner.field(key,value);slider.setAccessibleName(title);slider.setObjectName('parameterSlider')
    reading=QDoubleSpinBox();reading.setObjectName('parameterValue');factor=slider.property('factor')
    reading.setDecimals(2 if factor==100 else 0);reading.setRange(slider.minimum()/factor,slider.maximum()/factor)
    reading.setSingleStep(.05 if factor==100 else 256);reading.setValue(value);reading.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
    reading.setFixedWidth(78);reading.setAccessibleName(title+' · valor')
    slider.valueChanged.connect(lambda v:reading.setValue(v/factor));reading.valueChanged.connect(lambda v:slider.setValue(round(v*factor)))
    name=label(title,'parameterLabel');name.setMaximumWidth(150)
    grid.addWidget(name,0,0);grid.addWidget(slider,0,1);grid.addWidget(reading,0,2)
    bounds=QGridLayout();bounds.addWidget(label(ends[0],'caption'),0,0);last=label(ends[1],'caption');last.setAlignment(Qt.AlignmentFlag.AlignRight);bounds.addWidget(last,0,1)
    grid.addLayout(bounds,1,1);grid.setColumnStretch(0,2);grid.setColumnStretch(1,3)
    # Disabling a model parameter must disable its numeric editor as well.
    from PySide6.QtCore import QObject,QEvent
    class EnabledMirror(QObject):
        def eventFilter(self,watched,event):
            if event.type()==QEvent.Type.EnabledChange:reading.setEnabled(slider.isEnabled())
            return False
    mirror=EnabledMirror(widget);slider.installEventFilter(mirror);widget.enabled_mirror=mirror
    return widget


def build_ai_page(owner,keys):
    from .panels import Page,label,button,Columns
    from .ai_accounts import AccountPanel
    from victor.config import PROVIDERS,KEYS
    cfg=owner.app.config.snapshot()
    page=Page('Modelos e inteligencia artificial','Elige cómo piensa VICTOR y conecta tus servicios.','Ajustes / IA',
              (button('Guardar cambios',lambda:owner.save(keys),'check',True),))
    left,right=QWidget(),QWidget();ll,rl=QVBoxLayout(left),QVBoxLayout(right)
    for layout in (ll,rl):layout.setContentsMargins(0,0,0,0);layout.setSpacing(14);layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    provider,box=section('Proveedor y modelo','Selecciona el servicio principal.','memory');ll.addWidget(provider)
    owner.provider_buttons={};owner.provider_group=QButtonGroup(owner);owner.provider_group.setExclusive(True)
    hidden=owner.field('provider',cfg['provider']);hidden.setParent(page.body);hidden.hide()
    owner.model_stack=QStackedWidget();owner.model_stack.setFixedHeight(38)
    for p in PROVIDERS:
        tile=ProviderTile(p,lambda checked=False,p=p:owner.select_provider(p));owner.provider_buttons[p]=tile;owner.provider_group.addButton(tile)
        model=QLineEdit(cfg['models'][p]);model.setAccessibleName('Modelo '+p);model.setPlaceholderText('Identificador del modelo')
        owner.fields['model:'+p]=model;owner.model_stack.addWidget(model)
    box.addWidget(ResponsiveButtons(owner.provider_buttons.values(),columns=4,cell_width=92))
    active=QGridLayout();active.addWidget(label('Modelo activo','cardTitle'),0,0);active.addWidget(owner.model_stack,1,0)
    owner.model_method_hint=label('','caption');active.addWidget(owner.model_method_hint,2,0);box.addLayout(active)
    hidden.currentTextChanged.connect(owner.select_provider)

    parameters,box=section('Parámetros','Ajusta la precisión y la extensión.','settings');box.setSpacing(8);rl.addWidget(parameters)
    for key,title,ends in [('temperature','Temperatura',('Más preciso','Más creativo')),
            ('max_tokens','Límite de tokens',('128','16 384')),('context_chars','Contexto conversacional',('8 000 caracteres','80 000'))]:
        box.addWidget(parameter_row(owner,key,cfg[key],title,ends))
    reasoning=owner.field('ai_reasoning_effort',cfg['ai_reasoning_effort']);reasoning.setParent(page.body);reasoning.hide()
    box.addWidget(label('Nivel de razonamiento','parameterLabel'))
    owner.reasoning_group=QButtonGroup(owner);owner.reasoning_group.setExclusive(True);owner.reasoning_buttons={}
    row=QWidget();row.setObjectName('segmented');segments=QGridLayout(row);segments.setContentsMargins(3,3,3,3);segments.setSpacing(3)
    for index,(raw,title) in enumerate([('low','Bajo'),('medium','Medio'),('high','Alto')]):
        action=button(title,lambda checked=False,v=raw:reasoning.setCurrentText(v));action.setObjectName('segment');action.setCheckable(True)
        owner.reasoning_group.addButton(action);owner.reasoning_buttons[raw]=action;segments.addWidget(action,0,index)
    def sync_reasoning(*_):
        for raw,action in owner.reasoning_buttons.items():action.setChecked(reasoning.currentText()==raw)
    reasoning.currentTextChanged.connect(sync_reasoning);sync_reasoning();box.addWidget(row)

    api,box=section('Conexión y claves API','Una clave personal para cada servicio.','lock');rl.addWidget(api)
    owner.api_provider=QComboBox();owner.api_provider.setAccessibleName('Proveedor de la clave API')
    owner.api_provider.addItems(list(KEYS));box.addWidget(owner.api_provider)
    owner.api_stack=QStackedWidget();box.addWidget(owner.api_stack)
    for p in KEYS:
        content=QWidget();editor=QVBoxLayout(content);editor.setContentsMargins(0,0,0,0);editor.setSpacing(9)
        entry=QLineEdit();entry.setEchoMode(QLineEdit.EchoMode.Password);entry.setMaxLength(4096)
        entry.setPlaceholderText('Pega una nueva clave…');entry.setAccessibleName('Clave API personal de '+p);owner.api_key_fields[p]=entry
        editor.addWidget(entry);state=label('','caption');owner.api_key_status[p]=state;editor.addWidget(state)
        show=button('Mostrar',lambda checked=False:None);show.setCheckable(True);show.toggled.connect(lambda value,w=entry:w.setEchoMode(QLineEdit.EchoMode.Normal if value else QLineEdit.EchoMode.Password))
        actions=[show,button('Guardar',lambda checked=False,p=p:owner.save_api_keys(p),'check',True),
                 button('Probar',lambda checked=False,p=p:owner.test_api(p)),button('Quitar',lambda checked=False,p=p:owner.remove_api_key(p),danger=True)]
        editor.addWidget(ResponsiveButtons(actions,columns=4,cell_width=66))
        link=button('Obtener clave oficial',lambda checked=False,p=p:webbrowser.open({'OpenAI':'https://platform.openai.com/api-keys','Anthropic':'https://console.anthropic.com/settings/keys','Gemini':'https://aistudio.google.com/apikey'}[p]),'link');link.setObjectName('ghostButton');editor.addWidget(link)
        if p=='Gemini':owner.gemini_key_link=link
        owner.api_stack.addWidget(content)
    owner.api_provider.currentIndexChanged.connect(owner.api_stack.setCurrentIndex)

    fallback,box=section('Orden de respaldo','Se usará el siguiente servicio disponible.','refresh');ll.addWidget(fallback)
    owner.fallback_list=QListWidget();owner.fallback_list.setObjectName('fallbackOrder');owner.fallback_list.setFixedHeight(50 if cfg['fallback'] else 0)
    owner.fallback_list.setFlow(QListView.Flow.LeftToRight);owner.fallback_list.setWrapping(True);owner.fallback_list.setResizeMode(QListView.ResizeMode.Adjust)
    owner.fallback_list.setDragDropMode(QListWidget.DragDropMode.InternalMove);owner.fallback_list.addItems(cfg['fallback']);box.addWidget(owner.fallback_list)
    empty=label('Sin respaldo · se usa únicamente el proveedor principal.','caption');box.addWidget(empty);empty.setVisible(not cfg['fallback'])
    def sync_order_height(*_):
        count=owner.fallback_list.count();owner.fallback_list.setFixedHeight(50 if count else 0);empty.setVisible(not count)
    owner.fallback_list.model().rowsInserted.connect(sync_order_height);owner.fallback_list.model().rowsRemoved.connect(sync_order_height)
    field=owner.field('fallback',cfg['fallback']);field.setParent(page.body);field.hide();owner.fallback_list.model().rowsMoved.connect(owner.sync_fallback)
    edit=QWidget();edit_box=QGridLayout(edit);edit_box.setContentsMargins(0,0,0,0)
    owner.fallback_provider=QComboBox();owner.fallback_provider.addItems(PROVIDERS);edit_box.addWidget(owner.fallback_provider,0,0)
    edit_box.addWidget(button('Añadir',owner.add_fallback,'plus'),0,1);edit_box.addWidget(button('Quitar',owner.remove_fallback),0,2)
    box.addWidget(Disclosure('Editar orden de respaldo',edit))

    advanced=QWidget();advanced_box=QVBoxLayout(advanced);advanced_box.setContentsMargins(0,0,0,0)
    owner.account_panels={};owner.account_cards={}
    account=AccountPanel(owner.app,'OpenAI');owner.account_panels['OpenAI']=account;owner.account_cards['OpenAI']=account;advanced_box.addWidget(account)
    advanced_box.addWidget(label('Las claves se cifran para tu usuario de Windows. Guardar una clave no verifica conexión, saldo ni permisos. Ollama funciona sin clave.','caption'))
    ll.addWidget(Disclosure('Avanzado · cuenta ChatGPT y conexión',advanced))
    page.content.addWidget(Columns(left,right,breakpoint=850))
    message=label('');owner.messages['ia']=message;page.content.addWidget(message);page.finish()
    owner.select_provider(cfg['provider']);owner.refresh_api_keys();return page
