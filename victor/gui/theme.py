"""Public theme API retained for existing integrations and dialogs."""
from pathlib import Path
from .premium_theme import (COLORS, LABEL_STYLES, STYLE, ThemeManager, tokens,
                            bubble_style, state_style, is_light, theme_style)

def load_fonts():
    from PySide6.QtGui import QFontDatabase
    for name in ('Inter.ttf','IBMPlexMono.ttf'):
        QFontDatabase.addApplicationFont(str(Path(__file__).parent/'assets'/name))

def title_font():
    from .typography import ui_font
    return ui_font(26,True)
