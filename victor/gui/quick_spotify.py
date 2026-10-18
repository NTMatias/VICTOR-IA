"""QML playback card beside the original single native WebView2 library."""
from pathlib import Path
from PySide6.QtCore import QUrl,Qt
from PySide6.QtQuickWidgets import QQuickWidget


def install_quick_spotify(app):
    owner=app.sections;left=owner.spotify_columns.box.itemAt(0).widget()
    view=QQuickWidget(app.quick_home.engine(),None);view.setObjectName('quickSpotify')
    view.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    from .quick_home import configure_graphics_recovery
    configure_graphics_recovery(view,app)
    view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
    view.setMinimumHeight(560);view.setInitialProperties({'home':app.quick_home.bridge})
    view.setSource(QUrl.fromLocalFile(str(Path(__file__).parent/'qml'/'SpotifyNow.qml')))
    if view.status()==QQuickWidget.Status.Error:raise RuntimeError('; '.join(error.toString() for error in view.errors()))
    owner.spotify_now_card.hide();left.layout().insertWidget(0,view,1);app.quick_spotify=view
