"""Small Qt composites shared by Premium pages; no service logic lives here."""
from PySide6.QtCore import Qt, QEvent, QObject
from PySide6.QtWidgets import QWidget,QFrame,QVBoxLayout,QHBoxLayout,QToolButton,QSizePolicy

class Disclosure(QWidget):
    def __init__(self,title,content,parent=None,expanded=False):
        super().__init__(parent);self.content=content
        box=QVBoxLayout(self);box.setContentsMargins(0,0,0,0);box.setSpacing(8)
        self.toggle=QToolButton();self.toggle.setObjectName('disclosure');self.toggle.setText(title)
        self.toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle.setCheckable(True);self.toggle.setChecked(expanded);self.toggle.setAccessibleName(title)
        self.toggle.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.toggle.toggled.connect(self.expand);box.addWidget(self.toggle);box.addWidget(content);self.expand(expanded)
    def expand(self,value):
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if value else Qt.ArrowType.RightArrow)
        self.content.setVisible(value);self.toggle.setAccessibleDescription('Expandido' if value else 'Contraído')


class SettingRow(QWidget):
    """A compact form row that stacks when its column becomes narrow."""
    def __init__(self,title,control,parent=None):
        from PySide6.QtWidgets import QLabel,QGridLayout,QPlainTextEdit
        super().__init__(parent);self.control=control;self.title=QLabel(title);self.title.setWordWrap(True)
        self.title.setObjectName('parameterLabel');self.title.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.grid=QGridLayout(self);self.grid.setContentsMargins(0,4,0,4);self.grid.setHorizontalSpacing(16);self.grid.setVerticalSpacing(7)
        self.multiline=isinstance(control,QPlainTextEdit);self.stacked=None;self.arrange()
    def arrange(self):
        stacked=self.width()<420 or self.multiline
        if stacked==self.stacked:return
        self.stacked=stacked;self.grid.removeWidget(self.title);self.grid.removeWidget(self.control)
        self.grid.addWidget(self.title,0,0,1,2 if stacked else 1)
        self.grid.addWidget(self.control,1 if stacked else 0,0 if stacked else 1,1,2 if stacked else 1)
        self.grid.setColumnStretch(0,2 if not stacked else 1);self.grid.setColumnStretch(1,3 if not stacked else 1)
    def resizeEvent(self,event):super().resizeEvent(event);self.arrange()


class ListPlaceholder(QObject):
    """Helpful empty state in the existing view; no replacement model or records."""
    def __init__(self,view,title,detail,glyph):
        from PySide6.QtWidgets import QLabel
        from .widgets import icon
        super().__init__(view);self.view=view;self.hint=QWidget(view.viewport());box=QVBoxLayout(self.hint)
        mark=QLabel();mark.setPixmap(icon(glyph,size=34).pixmap(34,34));mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading=QLabel(title);heading.setObjectName('cardTitle');heading.setAlignment(Qt.AlignmentFlag.AlignCenter);heading.setWordWrap(True)
        description=QLabel(detail);description.setObjectName('caption');description.setAlignment(Qt.AlignmentFlag.AlignCenter);description.setWordWrap(True)
        box.addStretch();box.addWidget(mark);box.addWidget(heading);box.addWidget(description);box.addStretch()
        self.hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);view.viewport().installEventFilter(self)
        for signal in (view.model().rowsInserted,view.model().rowsRemoved,view.model().modelReset):signal.connect(self.refresh)
        self.refresh()
    def refresh(self,*_):
        from shiboken6 import isValid
        if not isValid(self.view) or not isValid(self.hint):return
        self.hint.setGeometry(self.view.viewport().rect());self.hint.setVisible(self.view.count()==0)
    def eventFilter(self,watched,event):
        if event.type() in (QEvent.Type.Resize,QEvent.Type.Show):self.refresh()
        return False

def collapse_cards(layout,keep=1):
    """Advanced cards keep their original controls, references, signals and values."""
    from PySide6.QtWidgets import QLabel
    for index in range(layout.count()-1,keep-1,-1):
        item=layout.itemAt(index);widget=item.widget()
        if widget is None or widget.objectName()!='card':continue
        title=widget.findChild(QLabel,'cardTitle')
        heading=title.text() if title else 'Opciones avanzadas'
        layout.takeAt(index);layout.insertWidget(index,Disclosure(heading,widget))

class ResizeHandles(QObject):
    """Delegate all eight frameless resize targets to the operating system."""
    def __init__(self,window):
        super().__init__(window);self.window=window;self.handles=[];window.installEventFilter(self)
        self.edges=[Qt.Edge.LeftEdge,Qt.Edge.TopEdge,Qt.Edge.RightEdge,Qt.Edge.BottomEdge,
            Qt.Edge.LeftEdge|Qt.Edge.TopEdge,Qt.Edge.RightEdge|Qt.Edge.TopEdge,
            Qt.Edge.LeftEdge|Qt.Edge.BottomEdge,Qt.Edge.RightEdge|Qt.Edge.BottomEdge]
        cursors=[Qt.CursorShape.SizeHorCursor,Qt.CursorShape.SizeVerCursor]*2+[Qt.CursorShape.SizeFDiagCursor,Qt.CursorShape.SizeBDiagCursor,Qt.CursorShape.SizeBDiagCursor,Qt.CursorShape.SizeFDiagCursor]
        for edge,cursor in zip(self.edges,cursors):
            handle=QWidget(window);handle.setCursor(cursor);handle.setProperty('edge',int(edge.value));handle.installEventFilter(self);self.handles.append(handle)
    def arrange(self):
        w,h=self.window.width(),self.window.height();s=5;c=10
        rects=[(0,c,s,max(1,h-2*c)),(c,0,max(1,w-2*c),s),(w-s,c,s,max(1,h-2*c)),(c,h-s,max(1,w-2*c),s),
               (0,0,c,c),(w-c,0,c,c),(0,h-c,c,c),(w-c,h-c,c,c)]
        visible=not (self.window.isMaximized() or self.window.isFullScreen())
        for handle,rect in zip(self.handles,rects):handle.setGeometry(*rect);handle.setVisible(visible);handle.raise_()
    def eventFilter(self,watched,event):
        if watched is self.window:
            if event.type() in (QEvent.Type.Resize,QEvent.Type.WindowStateChange,QEvent.Type.Show):self.arrange()
            if event.type() in (QEvent.Type.WindowActivate,QEvent.Type.WindowDeactivate):
                self.window.outer.setProperty('windowActive',event.type()==QEvent.Type.WindowActivate)
                style=self.window.outer.style();style.unpolish(self.window.outer);style.polish(self.window.outer)
        elif event.type()==QEvent.Type.MouseButtonPress and event.button()==Qt.MouseButton.LeftButton:
            handle=self.window.windowHandle()
            if handle:return handle.startSystemResize(Qt.Edge(watched.property('edge')))
        return False

def connections_page(app):
    from .panels import Page,label,card,button
    from .widgets import ResponsiveButtons,brand_icon,icon
    page=Page('Conexiones','Tus servicios favoritos, en un solo lugar.','Conexiones')
    specs=[('spotify','Spotify','Música y biblioteca','Spotify'),('google','Google','Gmail, Drive y Calendario','Gmail'),
           ('mail','Gmail','Redactar y enviar correo','Gmail'),('whatsapp','WhatsApp','Conversaciones y contactos',None),
           ('telegram','Telegram','Tu asistente desde el móvil',None),('remote','Control remoto','Dispositivos autorizados',None)]
    cards=[];page.service_status={}
    for key,title,detail,brand in specs:
        frame,box=card('');row=QHBoxLayout();mark=label('');mark.setWordWrap(False);mark.setFixedSize(36,36);mark.setPixmap((brand_icon(brand) if brand else icon({'whatsapp':'message','telegram':'send'}.get(key,'screen'))).pixmap(32,32));row.addWidget(mark)
        texts=QVBoxLayout();texts.addWidget(label(title,'cardTitle'));texts.addWidget(label(detail));row.addLayout(texts,1);box.addLayout(row)
        state=label('Sin comprobar','caption');page.service_status[key]=state;box.addWidget(state)
        box.addWidget(button('Abrir '+title,lambda checked=False,k=key:app.navigate(k),'arrow'))
        if key=='google':
            shortcuts=QHBoxLayout()
            def google_tab(index):
                app.navigate('google');app.sections.google_tabs.setCurrentIndex(index)
                if hasattr(app,'quick_google'):app.quick_google.bridge.revealSection(index)
            for text,index in [('Calendario',0),('Drive',2)]:
                action=button(text,lambda checked=False,i=index:google_tab(i));action.setObjectName('compact');shortcuts.addWidget(action)
            box.addLayout(shortcuts)
        cards.append(frame)
    page.content.addWidget(ResponsiveButtons(cards,columns=3,cell_width=235));page.finish();return page
