"""Small native composites for the reference home screen, without service state."""
from PySide6.QtCore import Qt,QRectF,QSize
from PySide6.QtGui import QPainter,QColor,QPen,QRadialGradient
from PySide6.QtWidgets import QFrame,QPushButton,QLabel,QGridLayout,QSizePolicy
from .widgets import icon
from .premium_theme import tokens


class HeroSurface(QFrame):
    """Static vector arcs: QSS cannot draw overlapping outlined ellipses.

    No pixmap, blur, animation, timer or extra rendering process is needed.
    """
    def __init__(self,parent=None):
        super().__init__(parent);self.setObjectName('heroGreetingPanel')
    def paintEvent(self,event):
        super().paintEvent(event)
        palette=tokens(getattr(self.window(),'config',None).get('theme') if getattr(self.window(),'config',None) else 'Dark')
        if palette['background']=='#000000':return
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for x,y,radius,opacity in ((self.width()*.83,self.height()*1.45,135,65),(self.width()*1.1,self.height()*.2,110,35)):
            center=QRectF(x-radius,y-radius,radius*2,radius*2)
            gradient=QRadialGradient(x,y,radius);color=QColor(palette['brand']);color.setAlpha(opacity)
            gradient.setColorAt(0,Qt.GlobalColor.transparent);gradient.setColorAt(.85,Qt.GlobalColor.transparent);gradient.setColorAt(1,color)
            painter.setBrush(gradient);edge=QColor(palette['brand']);edge.setAlpha(110);painter.setPen(QPen(edge,1));painter.drawEllipse(center)


class ShortcutTile(QPushButton):
    def __init__(self,title,detail,glyph,callback):
        super().__init__();self.setObjectName('quickAction');self.setAccessibleName(title);self.setToolTip(title+' · '+detail)
        self.setMinimumHeight(68);self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        grid=QGridLayout(self);grid.setContentsMargins(12,10,12,10);grid.setSpacing(5)
        mark=QLabel();mark.setObjectName('sectionIcon');mark.setProperty('decorativeGlyph',glyph);mark.setFixedSize(38,38);mark.setAlignment(Qt.AlignmentFlag.AlignCenter);mark.setPixmap(icon(glyph,size=24).pixmap(24,24));grid.addWidget(mark,0,0,2,1)
        name=QLabel(title);name.setObjectName('shortcutTitle');meta=QLabel(detail);meta.setObjectName('caption')
        for text in (name,meta):text.setWordWrap(True);text.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        grid.addWidget(name,0,1);grid.addWidget(meta,1,1);grid.setColumnStretch(1,1)
        for widget in (mark,name,meta):widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.clicked.connect(callback)


def prompt_button(callback):
    from .service_cards import ElidedLabel
    button=QPushButton();button.setObjectName('heroPrompt');button.setMinimumHeight(58)
    grid=QGridLayout(button);grid.setContentsMargins(16,8,12,8);grid.setHorizontalSpacing(12)
    mark=QLabel();mark.setPixmap(icon('message',size=26).pixmap(26,26));grid.addWidget(mark,0,0)
    text=ElidedLabel('Hazme una pregunta o pídeme que realice una tarea…');text.setObjectName('secondary');grid.addWidget(text,0,1);grid.setColumnStretch(1,1)
    arrow=QLabel();arrow.setObjectName('promptArrow');arrow.setAlignment(Qt.AlignmentFlag.AlignCenter);arrow.setFixedSize(38,38);arrow.setPixmap(icon('send','#FFFFFF',size=23).pixmap(23,23));grid.addWidget(arrow,0,2)
    for widget in (mark,text,arrow):widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    button.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
    button.setAccessibleName('Escribir una solicitud');button.clicked.connect(callback);return button


class ActivityFeed(QFrame):
    """Same text interface as the old label; structured rows for real activity."""
    def __init__(self,text):
        from PySide6.QtWidgets import QVBoxLayout
        super().__init__();self.rows=QVBoxLayout(self);self.rows.setContentsMargins(0,0,0,0);self.rows.setSpacing(8);self.setText(text)
    def text(self):return self.value
    def setText(self,text):
        self.value=text
        while self.rows.count():
            item=self.rows.takeAt(0)
            if item.widget():item.widget().deleteLater()
        for entry in text.split('\n\n')[:4]:
            row=QFrame();row.setObjectName('activityRow');grid=QGridLayout(row);grid.setContentsMargins(8,7,8,7);grid.setHorizontalSpacing(9)
            mark=QLabel();mark.setPixmap(icon('clock' if 'aparecerán' in entry else 'check',size=20).pixmap(20,20));grid.addWidget(mark,0,0)
            content=QLabel(entry);content.setTextFormat(Qt.TextFormat.PlainText);content.setWordWrap(True);content.setObjectName('caption');content.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);grid.addWidget(content,0,1);grid.setColumnStretch(1,1);self.rows.addWidget(row)
