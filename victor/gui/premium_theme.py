"""Native, inexpensive Premium 2.0 surfaces; values are semantic brand aliases.

Metrics/states follow Fluent 2; the owner's visual reference supplies brand colors.
No blur, background image, per-card shadow or animated background is used.
"""
from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette

DARK = dict(background='#090B16', sidebar='#0D101D', header='#0F1221', surface='#131729',
            inset='#0D1120', hover='#22203A', selected='#30204F', border='#2B2B45',
            text='#F5F5FB', muted='#A4A6BE', accent='#BA91FF', brand='#8238F5',
            brand_end='#A13CE6', success='#43DFB0', danger='#FF9DB0', danger_bg='#34202D',
            disabled='#74788E', on_brand='#FFFFFF', focus='#C5A9FF',glow='rgba(112,34,205,58)')
LIGHT = dict(background='#F4F3FA', sidebar='#ECEAF5', header='#FAF9FE', surface='#FFFFFF',
             inset='#F6F5FC', hover='#E9E3F8', selected='#E8DCFC', border='#D2CBE2',
             text='#20242F', muted='#626779', accent='#6533AC', brand='#7130D4',
             brand_end='#8733C5', success='#117858', danger='#A12848', danger_bg='#FAE7ED',
             disabled='#787586', on_brand='#FFFFFF', focus='#6C32BB',glow='rgba(133,69,225,22)')

def is_light(theme):
    return theme == 'Light' or (theme == 'System' and QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Light)

def tokens(theme='Dark'):
    import os
    high=os.environ.get('VICTOR_HIGH_CONTRAST')=='1'
    hints=QGuiApplication.styleHints() if QGuiApplication.instance() else None
    accessibility=getattr(hints,'accessibility',None)
    if theme=='System' and callable(accessibility):
        preference=getattr(accessibility(),'contrastPreference',None)
        high=high or (callable(preference) and 'high' in str(preference()).lower())
    if high:
        return dict(DARK,background='#000000',sidebar='#000000',header='#000000',surface='#000000',
                    inset='#000000',hover='#202020',selected='#143C70',border='#FFFFFF',text='#FFFFFF',
                    muted='#FFFFFF',accent='#FFFF00',brand='#143C70',brand_end='#143C70',
                    disabled='#B0B0B0',focus='#FFFF00')
    return dict(LIGHT if is_light(theme) else DARK)

COLORS = {**DARK, 'assistant':DARK['surface']}
LABEL_STYLES = {'muted':'color:'+DARK['muted']+';', 'heading':'font-size:26px;font-weight:650;',
                'caption':'font-size:11px;color:'+DARK['muted']+';', 'metric':'font-size:21px;font-weight:600;',
                'error':'color:'+DARK['danger']+';font-size:12px;'}

def state_style(state):
    # A readable caption accompanies every status; hue alone never carries it.
    return 'font-size:12px; font-weight:600;'

def bubble_style(role, light=False):
    c=LIGHT if light else DARK
    bg=c['selected'] if role=='user' else 'transparent'
    border=c['border'] if role=='user' else 'transparent'
    return ('QFrame#messageBubble {background:'+bg+';border:1px solid '+border+';border-radius:13px;}'
            'QFrame#messageBubble QLabel {color:'+c['text']+';background:transparent;border:0;}')

def theme_style(theme):
    c=tokens(theme)
    c['nav_end']=c['brand_end'] if is_light(theme) else c['selected']
    # Upper-case aliases are resolved once. No CSS variables or browser renderer.
    qss=r'''
QWidget {color:@text; font-family:'Segoe UI Variable','Segoe UI','Inter',sans-serif; font-size:14px;}
QMainWindow, QWidget#outer {background:@background;}
QWidget#outer {border:1px solid @border;border-radius:14px;}
QWidget#outer[windowActive="false"] {border-color:@disabled;}
QWidget#shell, QWidget#root, QWidget#pageBody, QWidget#mainApp {background:transparent;}
QFrame#sidebar {background:qlineargradient(x1:0,y1:0,x2:0.5,y2:1,stop:0 @sidebar,stop:1 @background);border-right:1px solid @border;}
QFrame#header {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @header,stop:0.75 @background,stop:1 @selected);border-bottom:1px solid @border;}
QLabel {background:transparent;border:0;}
QLabel#secondary, QLabel#caption, QLabel#proactive {color:@muted;}
QLabel#caption {font-size:11px;}
QLabel#sectionTitle, QLabel#heroGreeting {font-size:26px;font-weight:650;}
QLabel#heroGreeting {font-size:32px;}
QFrame#heroGreetingPanel {background:transparent;border:0;}
QLabel#heroSubtitle {font-size:16px;color:@muted;}
QLabel#cardTitle {font-size:14px;font-weight:600;}
QLabel#trackTitle {font-size:21px;font-weight:650;}
QFrame#activityRow {background:@inset;border:1px solid @border;border-radius:9px;}
QPushButton#spotifyMainPlay {background:qradialgradient(cx:0.4,cy:0.3,radius:0.8,fx:0.4,fy:0.3,stop:0 @brand_end,stop:1 @brand);border:2px solid @accent;border-radius:30px;padding:0;min-height:56px;min-width:56px;}
QPushButton#spotifyMainPlay:hover, QPushButton#spotifyMainPlay:focus {border-color:@focus;background:@brand_end;}
QPushButton#spotifyMainPlay:pressed {background:@selected;}
QPushButton#spotifyMainPlay:disabled {background:@inset;border-color:@disabled;}
QLabel#brandText {font-size:21px;font-weight:700;}
QLabel#brandCaption {font-size:8px;color:@muted;letter-spacing:1.5px;}
QFrame#card, QFrame#spotifyHero {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @surface,stop:1 @inset);border:1px solid @border;border-radius:14px;}
QFrame#chatFrame {background:transparent;border:0;}
QFrame#messageBubble {background:transparent;border:1px solid transparent;border-radius:13px;}
QFrame#messageBubble[messageRole="user"] {background:@selected;border-color:@border;}
QFrame#composer {background:@surface;border:1px solid @border;border-radius:12px;}
QFrame#composer QPlainTextEdit {background:transparent;border:0;padding:3px 5px;}
QFrame#approval {background:@surface;border:1px solid @danger;border-radius:14px;}
QLabel#badge {background:@selected;color:@accent;border:1px solid @border;padding:5px 10px;border-radius:9px;font-size:11px;}
QLabel#badge[stateName="Escuchando"] {color:@success;}
QLabel#assistantAvatar {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @brand,stop:1 @brand_end);color:@on_brand;border-radius:9px;font-weight:700;}
QLabel#speaker {font-size:10px;font-weight:600;color:@muted;}
QPushButton, QToolButton {background:@surface;border:1px solid @border;border-radius:9px;padding:7px 11px;min-height:18px;}
QPushButton:hover, QToolButton:hover {background:@hover;border-color:@accent;}
QPushButton:pressed, QToolButton:pressed, QPushButton:checked {background:@selected;border-color:@accent;}
QPushButton:focus, QToolButton:focus {border:1px solid @focus;}
QPushButton:disabled, QToolButton:disabled {color:@disabled;background:@inset;border-color:@border;}
QPushButton#primary, QPushButton#primaryAction, QPushButton#musicPlay {color:@on_brand;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @brand,stop:1 @brand_end);border-color:@brand;}
QPushButton#primary:hover, QPushButton#musicPlay:hover {background:@brand_end;border-color:@focus;}
QPushButton#primary:pressed, QPushButton#musicPlay:pressed {background:@selected;border-color:@focus;}
QPushButton#primary:disabled {color:@disabled;background:@inset;border-color:@border;}
QPushButton#danger {color:@danger;background:@danger_bg;border-color:@danger;}
QPushButton#danger:hover {background:@hover;border-color:@focus;}
QPushButton#nav {text-align:left;background:transparent;color:@text;border:1px solid transparent;padding:8px 12px;border-radius:11px;}
QPushButton#nav[navMultiline="true"] {min-height:34px;}
QPushButton#nav:hover {background:@hover;color:@text;}
QPushButton#nav:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @brand,stop:1 @nav_end);color:@on_brand;border-color:@brand;}
QPushButton#nav:focus {border-color:@focus;}
QPushButton#compact {padding:4px 8px;font-size:12px;}
QPushButton#serviceTab {padding:0 12px;min-height:38px;font-size:13px;border-radius:11px;background:@surface;border:1px solid @border;color:@text;}
QPushButton#serviceTab:hover {background:@hover;}
QPushButton#serviceTab:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @brand,stop:1 @brand_end);color:@on_brand;border-color:@brand_end;}
QPushButton#serviceTab:pressed {background:@selected;}
QPushButton#serviceTab:focus {border:2px solid @focus;}
QPushButton#serviceTab:disabled {color:@disabled;background:@inset;border-color:@border;}
QPushButton#breadcrumb {background:transparent;border:1px solid transparent;text-align:left;padding:2px;color:@muted;}
QPushButton#breadcrumb:focus {border-color:@focus;}
QPushButton#orbBtn, QPushButton#lockBtn {padding:5px 8px;}
QPushButton#orbBtn:checked {background:@selected;color:@accent;border-color:@brand;}
QPushButton#profileButton {text-align:left;background:@inset;border-color:@border;padding:10px;color:@text;}
QPushButton#quickAction {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @surface,stop:1 @inset);text-align:left;padding:0;border-color:@border;border-radius:13px;min-height:68px;}
QPushButton#quickAction:hover {background:@hover;border-color:@brand;}
QPushButton#quickAction:focus, QPushButton#heroPrompt:focus {border-color:@focus;}
QLabel#shortcutTitle {font-size:12px;font-weight:600;}
QPushButton#heroPrompt {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @surface,stop:1 @selected);color:@muted;text-align:left;border:1px solid @border;border-radius:14px;padding:8px 18px;min-height:42px;}
QPushButton#heroPrompt:hover {border-color:@brand;color:@text;}
QPushButton#sidebarSearch {text-align:left;color:@muted;font-size:12px;background:@inset;}
QLabel#sectionIcon {background:@selected;border-radius:10px;}
QLabel#promptArrow {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @brand,stop:1 @brand_end);border-radius:10px;}
QPushButton#providerTile {background:@inset;border:1px solid @border;border-radius:12px;padding:0;min-height:112px;}
QPushButton#providerTile:hover {background:@hover;border-color:@accent;}
QPushButton#providerTile:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @selected,stop:1 @inset);border:2px solid @brand;}
QPushButton#providerTile:focus {border-color:@focus;}
QPushButton#providerTile:disabled {background:@inset;border-color:@border;color:@disabled;}
QLabel#providerName {font-size:12px;font-weight:600;}
QLabel#parameterLabel {font-size:13px;}
QDoubleSpinBox#parameterValue {background:@inset;border:1px solid @border;border-radius:8px;padding:5px;font-size:13px;}
QDoubleSpinBox#parameterValue:focus {border-color:@focus;}
QSlider#parameterSlider::groove:horizontal {height:6px;border-radius:3px;}
QSlider#parameterSlider::sub-page:horizontal {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @brand,stop:1 @accent);border-radius:3px;}
QSlider#parameterSlider::handle:horizontal {width:12px;height:12px;margin:-4px 0;border-radius:7px;}
QWidget#segmented {background:@inset;border:1px solid @border;border-radius:10px;}
QPushButton#segment {background:transparent;border:1px solid transparent;padding:4px 8px;color:@muted;}
QPushButton#segment:checked {background:@selected;border-color:@brand;color:@text;}
QPushButton#segment:hover, QPushButton#segment:focus {border-color:@focus;color:@text;}
QListWidget#fallbackOrder {background:transparent;border:0;padding:0;}
QListWidget#fallbackOrder::item {background:@inset;border:1px solid @border;padding:6px 10px;margin:3px;border-radius:8px;}
QListWidget#fallbackOrder::item:selected {background:@selected;border-color:@brand;}
QPushButton#musicTransport {background:transparent;border:1px solid transparent;padding:0;min-height:0;}
QPushButton#musicTransport:hover, QPushButton#musicTransport:focus {background:@hover;border-color:@focus;}
QPushButton#musicPlay {border-radius:17px;padding:0;min-height:0;}
QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QListWidget, QTreeView, QTableView, QSpinBox, QDoubleSpinBox, QComboBox {background:@inset;border:1px solid @border;border-radius:9px;padding:8px;color:@text;selection-background-color:@selected;selection-color:@text;}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus, QListWidget:focus, QSpinBox:focus {border-color:@focus;}
QLineEdit:read-only, QPlainTextEdit:read-only {color:@muted;}
QLineEdit[fluentInvalid="true"] {border-color:@danger;}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {color:@disabled;background:@surface;}
QComboBox {padding-right:24px;min-height:18px;}
QComboBox::drop-down {border:0;width:23px;}
QComboBox QAbstractItemView {background:@surface;color:@text;selection-background-color:@selected;selection-color:@text;outline:0;}
QListWidget::item {padding:12px;border:1px solid transparent;border-radius:9px;}
QListWidget::item:hover {background:@hover;}
QListWidget::item:selected {background:@selected;border-color:@brand;}
QListWidget::item:focus {border-color:@focus;}
QCheckBox {spacing:9px;padding:4px 0;}
QCheckBox::indicator {width:34px;height:20px;border-radius:10px;background:@disabled;border:1px solid @border;image:url(@switch_off);}
QCheckBox::indicator:checked {background:@brand;border-color:@brand;image:url(@switch_on);}
QCheckBox::indicator:hover, QCheckBox::indicator:focus {border-color:@focus;}
QCheckBox::indicator:disabled {background:@inset;border-color:@border;}
QSlider::groove:horizontal {height:4px;background:@border;border-radius:2px;}
QSlider::sub-page:horizontal {background:@brand;border-radius:2px;}
QSlider::handle:horizontal {width:10px;height:10px;margin:-4px 0;background:@text;border:1px solid @accent;border-radius:6px;}
QSlider::handle:horizontal:focus {border:2px solid @focus;}
QSlider::handle:horizontal:disabled {background:@disabled;}
QProgressBar {background:@inset;border:1px solid @border;border-radius:5px;text-align:center;}
QProgressBar::chunk {background:@brand;border-radius:4px;}
QScrollArea, QScrollArea > QWidget > QWidget {background:transparent;border:0;}
QScrollBar:vertical {width:6px;background:transparent;}
QScrollBar::handle:vertical {background:@border;min-height:28px;border-radius:3px;}
QScrollBar::handle:vertical:hover {background:@muted;}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0;}
QScrollBar:horizontal {height:6px;background:transparent;}
QScrollBar::handle:horizontal {background:@border;min-width:24px;border-radius:3px;}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {width:0;}
QTabWidget::pane {border:0;}
QTabBar::tab {background:@surface;color:@muted;padding:8px 14px;margin-right:4px;border:1px solid @border;border-radius:8px;}
QTabBar::tab:selected {background:@selected;color:@text;border-color:@brand;}
QTabBar::tab:focus {border-color:@focus;}
QDialog, QMessageBox, QMenu {background:@surface;color:@text;}
QMenu {border:1px solid @border;padding:5px;}
QMenu::item {padding:7px 18px;border-radius:5px;}
QMenu::item:selected {background:@selected;}
QToolTip {background:@surface;color:@text;border:1px solid @border;padding:6px;}
QFrame#player {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @surface,stop:1 @selected);border:1px solid @border;border-radius:16px;}
QFrame#player QLabel#songTitle {font-size:13px;font-weight:600;}
QFrame#player QLabel#nowBadge {font-size:10px;color:@success;}
QFrame#player QLabel#cover {background:@selected;border-radius:8px;color:@accent;}
QFrame#playbackDock {background:transparent;border:0;}
QFrame#codeBlock {background:@inset;border:1px solid @border;border-radius:10px;}
QFrame#codeBlock QPlainTextEdit {font-family:'Cascadia Code','Consolas',monospace;font-size:13px;background:@inset;border:0;color:@text;}
QLabel#codeLanguage {color:@muted;font-size:11px;}
QToolButton#disclosure {text-align:left;background:transparent;border:1px solid @border;padding:8px;}
QLabel#notice {background:@selected;color:@text;border:1px solid @border;border-radius:8px;padding:10px;}
QPushButton#waRecentRow {background:transparent;border:1px solid transparent;padding:0;min-height:52px;text-align:left;}
QPushButton#waRecentRow:hover, QPushButton#waRecentRow:focus {background:@hover;border-color:@focus;}
QLabel#waInitials {background:@selected;color:@accent;border-radius:16px;font-weight:600;}
QLabel#waMessageTime {color:@muted;font-size:10px;}
QLabel#waCount {background:@brand;color:@on_brand;border-radius:9px;font-size:10px;font-weight:600;}
QFrame#waSeparator {background:@border;border:0;}
QWidget#loginOverlay {background:@background;}
QFrame#loginCard {background:@surface;border:1px solid @border;border-radius:20px;}
QLabel#loginError {color:@danger;}
QPushButton#ghostButton {background:transparent;border-color:transparent;color:@accent;}
QPushButton#ghostButton:focus {border-color:@focus;}
QPushButton#audioOrb {background:transparent;border:0;padding:0;}
QPushButton#audioOrb:focus {border:1px solid @focus;border-radius:15px;}
'''
    from pathlib import Path
    assets=Path(__file__).parent/'assets'
    c.update(switch_off=(assets/'switch-off.svg').as_posix(),switch_on=(assets/'switch-on.svg').as_posix())
    for key in sorted(c,key=len,reverse=True):qss=qss.replace('@'+key,c[key])
    return qss

class ThemeManager(QObject):
    changed=Signal()
    def __init__(self,window):
        super().__init__(window);self.window=window;self.mode='Dark'
        QGuiApplication.styleHints().colorSchemeChanged.connect(self.system_changed)
    def system_changed(self,*_):
        if self.mode=='System':
            if hasattr(self.window,'refresh_config'):self.window.refresh_config()
            else:self.apply(self.mode)
    def apply(self,mode):
        self.mode=mode;c=tokens(mode);palette=QPalette()
        for role,key in [(QPalette.Window,'background'),(QPalette.WindowText,'text'),(QPalette.Base,'inset'),
            (QPalette.AlternateBase,'surface'),(QPalette.Text,'text'),(QPalette.Button,'surface'),(QPalette.ButtonText,'text'),
            (QPalette.Highlight,'brand'),(QPalette.HighlightedText,'on_brand'),(QPalette.Link,'accent'),
            (QPalette.PlaceholderText,'muted'),(QPalette.ToolTipBase,'surface'),(QPalette.ToolTipText,'text')]:
            palette.setColor(role,QColor(c[key]))
        for role in (QPalette.Text,QPalette.WindowText,QPalette.ButtonText):palette.setColor(QPalette.Disabled,role,QColor(c['disabled']))
        self.window.setPalette(palette);self.window.setStyleSheet(theme_style(mode));self.changed.emit()
        COLORS.update(c)
        if hasattr(self.window,'brand_text'):
            self.window.brand_text.setText('VICTOR.<span style="color:'+c['accent']+'">IA</span>')
        from PySide6.QtWidgets import QPushButton
        from .widgets import icon
        for button in self.window.findChildren(QPushButton):
            glyph=button.property('glyphName')
            if glyph:button.setIcon(icon(glyph,c['on_brand'] if button.objectName() in ('primary','spotifyMainPlay') or (button.objectName()=='nav' and button.isChecked()) else c['danger'] if button.objectName()=='danger' else c['accent']))
        from PySide6.QtWidgets import QLabel
        for mark in self.window.findChildren(QLabel):
            glyph=mark.property('decorativeGlyph')
            if glyph:mark.setPixmap(icon(glyph,c['accent'],size=24).pixmap(24,24))

STYLE=theme_style('Dark')
