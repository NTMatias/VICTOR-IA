"""Isolated backend for the debug shell's explicit smoke-test mode only."""
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
protocol=sys.stdout;sys.stdout=sys.stderr
from PySide6.QtWidgets import QApplication
from victor.config import ConfigManager
from tests.gui_support import authenticated_gui
from victor.gui.desktop_bridge import DesktopBridge

qt=QApplication([]);qt.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory(prefix='victor-react-test-') as folder:
    config=ConfigManager(Path(folder));config.save({'voice_background_listening':False,'desktop_orb_enabled':False})
    with patch('requests.Session.request',side_effect=RuntimeError('Network disabled in fixture')):
        app=authenticated_gui(config);app.react_only=True
        app.desktop_bridge=DesktopBridge(app,protocol);app.desktop_bridge.enable_sections()
        app.core.submit=Mock(return_value=False)
        app.desktop_bridge.start_reader(sys.stdin)
        qt.exec()
