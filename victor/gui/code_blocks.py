"""Read-only fenced code, with native selection and explicit copy actions."""
import re
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QSyntaxHighlighter, QTextCharFormat, QColor
from PySide6.QtWidgets import QWidget,QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPlainTextEdit,QPushButton,QApplication
from .chat_text import MarkdownLabel
from .theme import tokens

FENCES=re.compile(r'^```([^\n`]*)\n(.*?)^```[ \t]*(?:\n|$)',re.M|re.S)

class Syntax(QSyntaxHighlighter):
    def __init__(self,document):super().__init__(document);self.light=False
    def highlightBlock(self,text):
        c=tokens('Light' if self.light else 'Dark')
        for pattern,color in [(r'\b(?:def|class|return|import|from|as|if|else|elif|for|while|in|try|except|with|async|await|const|let|var|function|true|false|null|None|True|False)\b',c['accent']),
            (r'\b\d+(?:\.\d+)?\b',c['success']), (r'"(?:[^"\\]|\\.)*"|\x27(?:[^\x27\\]|\\.)*\x27',c['success']), (r'#.*$|//.*$',c['muted'])]:
            fmt=QTextCharFormat();fmt.setForeground(QColor(color))
            for match in re.finditer(pattern,text):self.setFormat(match.start(),match.end()-match.start(),fmt)

class CodeBlock(QFrame):
    def __init__(self,language,source):
        super().__init__();self.setObjectName('codeBlock');self.source=source
        box=QVBoxLayout(self);box.setContentsMargins(12,8,12,10);box.setSpacing(5)
        top=QHBoxLayout();caption=QLabel(language.strip()[:40] or 'Código');caption.setObjectName('codeLanguage');top.addWidget(caption,1)
        self.copy=QPushButton('Copiar');self.copy.setObjectName('compact');self.copy.setAccessibleName('Copiar bloque de código');self.copy.clicked.connect(lambda:QApplication.clipboard().setText(self.source));top.addWidget(self.copy);box.addLayout(top)
        self.editor=QPlainTextEdit(source);self.editor.setReadOnly(True);self.editor.setAccessibleName('Código '+language)
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        font=QFont('Cascadia Code',10);font.setStyleHint(QFont.StyleHint.Monospace);self.editor.setFont(font)
        self.editor.setFixedHeight(min(340,max(64,self.editor.fontMetrics().lineSpacing()*(source.count('\n')+1)+26)))
        self.highlighter=Syntax(self.editor.document());box.addWidget(self.editor)
    def apply_theme(self,light):self.highlighter.light=light;self.highlighter.rehighlight()

class CodeBlocks(QWidget):
    """Preserve source text and paragraph order, including streaming after a fence."""
    def __init__(self):
        super().__init__();self.box=QVBoxLayout(self);self.box.setContentsMargins(0,0,0,0);self.box.setSpacing(12)
        self.signature=None;self.light=False;self.hide()
    def update_text(self,text):
        matches=list(FENCES.finditer(text));self.setVisible(bool(matches))
        if not matches:return text
        parts=[];start=0
        for match in matches:
            if text[start:match.start()].strip():parts.append(('text',text[start:match.start()]))
            parts.append(('code',(match[1],match[2].rstrip('\n'))));start=match.end()
        if text[start:].strip():parts.append(('text',text[start:]))
        if self.signature==parts:return text
        if self.signature and len(self.signature)==len(parts) and all(old==new or (old[0]==new[0]=='text') for old,new in zip(self.signature,parts)):
            for i,((kind,old),(_,value)) in enumerate(zip(self.signature,parts)):
                if kind=='text' and old!=value:self.box.itemAt(i).widget().setText(value)
            self.signature=parts;return text
        self.signature=parts
        while self.box.count():
            child=self.box.takeAt(0).widget();child.hide();child.deleteLater()
        for kind,value in parts:
            widget=CodeBlock(*value) if kind=='code' else MarkdownLabel(value)
            widget.apply_theme(self.light);self.box.addWidget(widget)
        return text
    def apply_theme(self,light):
        self.light=light
        for i in range(self.box.count()):self.box.itemAt(i).widget().apply_theme(light)
