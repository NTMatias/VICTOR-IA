"""Presentation bridge tests: fictional in-memory state; no accounts/network."""
import io
import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QObject,Signal
from PySide6.QtWidgets import QApplication
from victor.gui.desktop_bridge import DesktopBridge,validate_command,MAX_COMMAND


class Model(QObject):
    changed=Signal()
    rows=[]


class Home(QObject):
    stateChanged=Signal()
    def __init__(self):
        super().__init__();self.messages=Model();self.state={'metrics':{'cpu':1,'ram':5},'music':{}}
        self.submit=Mock();self.stop=Mock();self.quickAction=Mock();self.microphone=Mock();self.playerAction=Mock();self.seek=Mock();self.openLink=Mock();self.refresh=Mock()


class DesktopBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def setUp(self):
        self.parent=QObject();self.home=Home();self.output=io.StringIO();self.allowed=True
        self.history=SimpleNamespace(list=lambda:[{'id':7,'title':'Prueba ficticia','private':'not exported'}])
        self.app=SimpleNamespace(quick_home=SimpleNamespace(bridge=self.home,images=SimpleNamespace()),
            core=SimpleNamespace(access_check=lambda:self.allowed,history=self.history,busy=SimpleNamespace(is_set=lambda:False)),
            account_name='Usuario de prueba',closing=False,closed_cleanly=False,switch_account_requested=False,
            new_conversation=Mock(),load_conversation=Mock(),navigate=Mock(),showNormal=Mock(),raise_=Mock(),activateWindow=Mock(),close=Mock(),logout_account=Mock())
        self.bridge=DesktopBridge(self.app,self.output,self.parent)
    def tearDown(self):
        self.bridge.heartbeat.stop();self.bridge.flush.stop();self.parent.deleteLater();self.qt.processEvents()
    def events(self):return [json.loads(line) for line in self.output.getvalue().splitlines()]
    def test_send_uses_existing_controller(self):
        self.bridge.dispatch({'action':'send','value':'Hola, prueba'})
        self.home.submit.assert_called_once_with('Hola, prueba')
    def test_blocked_session_rejects_actions_and_redacts_snapshot(self):
        self.allowed=False;self.bridge.dispatch({'action':'send','value':'Hola'})
        self.home.submit.assert_not_called()
        self.assertEqual(self.bridge.snapshot(),{'authenticated':False,'messages':[],'history':[]})
    def test_arbitrary_execution_and_approval_are_rejected(self):
        for action in ('execute','run_tool','shell','approve','read_file'):
            self.bridge.dispatch({'action':action,'value':'fictional'})
        self.assertTrue(all(e['type']=='error' for e in self.events()))
    def test_invalid_text_and_values(self):
        for item in ({'action':'send','value':'x'*12001},{'action':'seek','value':True},{'action':'conversation','value':-1},{'action':'native_section','value':'../../private'},{'action':'send','value':'ok','extra':1}):
            with self.assertRaises(ValueError):validate_command(item)
    def test_unsafe_links(self):
        for link in ('file:///C:/secret','javascript:alert(1)','https://user:password@example.org','data:text/html,x','https:///'):
            with self.assertRaises(ValueError):validate_command({'action':'open_link','value':link})
        self.assertEqual(validate_command({'action':'open_link','value':'https://example.org'})[0],'open_link')
    def test_only_current_profile_conversations(self):
        self.bridge.dispatch({'action':'conversation','value':8});self.app.load_conversation.assert_not_called()
        self.bridge.dispatch({'action':'conversation','value':7});self.app.load_conversation.assert_called_once_with(7)
    def test_snapshot_exports_only_public_history_fields(self):
        state=self.bridge.snapshot();self.assertEqual(state['history'],[{'id':7,'title':'Prueba ficticia'}]);self.assertNotIn('private',json.dumps(state))
    def test_snapshot_deduplicated(self):
        self.bridge.publish();self.bridge.publish();self.assertEqual(len(self.events()),1)
    def test_native_section_retains_functionality(self):
        self.bridge.dispatch({'action':'native_section','value':'spotify'})
        self.app.navigate.assert_called_once_with('spotify');self.app.showNormal.assert_not_called()
    def test_disconnect_closes_engine_once(self):
        self.bridge.shutdown();self.bridge.shutdown();self.app.close.assert_called_once()
    def test_logout_redacts_view_before_closing(self):
        self.bridge.dispatch({'action':'logout'});self.app.logout_account.assert_called_once()
        self.assertFalse(self.events()[0]['data']['authenticated'])
    def test_reader_accepts_bounded_json_and_eof(self):
        self.bridge.start_reader(io.StringIO('{"action":"stop"}\n'));self.bridge.reader.join(1);self.qt.processEvents()
        self.home.stop.assert_called_once();self.assertTrue(self.bridge.shutdown_requested)
    def test_reader_rejects_oversized_line(self):
        self.bridge.start_reader(io.StringIO('x'*(MAX_COMMAND+2)+'\n'));self.bridge.reader.join(1);self.qt.processEvents()
        self.home.submit.assert_not_called();self.app.close.assert_called_once()


class DesktopBridgeIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([]);cls.qt.setQuitOnLastWindowClosed(False)
    def test_real_chat_stream_and_native_window_handoff(self):
        from tests.test_quick_ui import QuickUI
        QuickUI.setUpClass()
        fixture=QuickUI();fixture.setUp();app=fixture.app
        output=io.StringIO();app.desktop_bridge=DesktopBridge(app,output);app.desktop_bridge.enable_sections()
        try:
            app.core.submit=Mock(return_value=True)
            app.desktop_bridge.dispatch({'action':'send','value':'Prueba ficticia React'})
            app.core.submit.assert_called_once()
            app.current_bubble.set_text('Respuesta de prueba.\n\n```python\nprint(42)\n```')
            state=app.desktop_bridge.snapshot();last=state['messages'][-1]
            self.assertEqual(last['parts'][1]['text'],'print(42)')
            self.assertEqual(last['speaker'],'assistant')
            app.hide();app.desktop_bridge.dispatch({'action':'native_section','value':'memory'})
            self.assertFalse(app.isVisible());self.assertEqual(app.current_page,'memory')
            app.close();self.assertFalse(app.isVisible());self.assertFalse(app.closing)
            app.core.busy.clear()
        finally:
            app.desktop_bridge.shutdown_requested=True
            fixture.tearDown()

    def test_all_react_sections_use_existing_controllers_without_old_window(self):
        from tests.test_quick_ui import QuickUI
        QuickUI.setUpClass();fixture=QuickUI();fixture.setUp();app=fixture.app
        app.hide();app.desktop_bridge=DesktopBridge(app,io.StringIO());app.desktop_bridge.enable_sections()
        try:
            for page in ('memory','ia','security','general','voice_settings','personality','ollama','vision_settings','connections','google','telegram','remote','codex','windows','files','vision','internet','mail','diagnostics','voice'):
                app.desktop_bridge.select_page(page)
                state=app.desktop_bridge.snapshot()
                self.assertEqual(state['view'],page)
                self.assertIn('sections',state);self.assertFalse(app.isVisible())
            app.desktop_bridge.select_page('ia')
            app.settings.api_key_fields['OpenAI'].setText('fictional-secret-never-export')
            self.assertNotIn('fictional-secret-never-export',json.dumps(app.desktop_bridge.snapshot()))
            app.settings.api_key_fields['OpenAI'].clear()
            with unittest.mock.patch.object(app.settings,'save') as save:
                app.desktop_bridge.sections.handle({'operation':'save_settings','group':'general','values':{'auto_search':False}})
                save.assert_called_once_with(app.settings.GROUPS['general'])
                with self.assertRaises(ValueError):app.desktop_bridge.sections.handle({'operation':'save_settings','group':'general','values':{'api_key':'fake'}})
            app.agent_pages['codex'].backend.write=Mock()
            app.desktop_bridge.sections.handle({'operation':'agent','agent':'codex','action':'input','text':'fictional'})
            app.agent_pages['codex'].backend.write.assert_called_once_with('fictional')
        finally:
            app.desktop_bridge.shutdown_requested=True;fixture.tearDown()

    def test_react_login_uses_local_auth_worker_without_showing_overlay(self):
        import tempfile,time
        from pathlib import Path
        from victor.auth import AuthManager
        from victor.gui.login import LoginOverlay
        from victor.gui.desktop_session import apply_auth,auth_state
        with tempfile.TemporaryDirectory() as folder:
            auth=AuthManager(Path(folder));auth.setup('fictional-password-123')
            auth.lock_session();login=LoginOverlay(auth,restore_session=False);accepted=Mock();login.authenticated.connect(accepted)
            apply_auth(login,{'value':{'operation':'login','password':'fictional-password-123'}})
            end=time.monotonic()+2
            while login.busy and time.monotonic()<end:self.qt.processEvents();time.sleep(.01)
            self.assertTrue(auth.authenticated);accepted.assert_called_once();self.assertFalse(login.isVisible())
            self.assertNotIn('fictional-password',json.dumps(auth_state(auth,login)))
            login.deleteLater();self.qt.processEvents()
