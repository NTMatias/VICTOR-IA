"""Actual QML rendering and bridge actions using isolated temporary profiles."""
import json,os,tempfile,time,unittest
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import Mock,patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')


class QuickUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.qt=QApplication.instance() or QApplication([]);cls.qt.setQuitOnLastWindowClosed(False)
    def setUp(self):
        from victor.config import ConfigManager
        from tests.gui_support import authenticated_gui
        self.stack=ExitStack();folder=self.stack.enter_context(tempfile.TemporaryDirectory())
        for name in ('victor.gui.spotify_embed.SpotifyEmbed.start','victor.gui.whatsapp_embed.WhatsAppEmbed.start',
                     'victor.gui.agents.AgentPage.ensure_surface','victor.gui.metrics.MetricsWorker.start'):
            self.stack.enter_context(patch(name))
        config=ConfigManager(Path(folder));config.save({'voice_background_listening':False,'desktop_orb_enabled':False})
        self.app=authenticated_gui(config);self.app.show();self.pump()
    def pump(self):
        end=time.monotonic()+.12
        while time.monotonic()<end:self.qt.processEvents();time.sleep(.005)
    def tearDown(self):
        self.app.close();end=time.monotonic()+8
        while not self.app.closed_cleanly and time.monotonic()<end:self.qt.processEvents();time.sleep(.01)
        self.assertTrue(self.app.closed_cleanly);self.stack.close()
    def item(self,view,name):
        from PySide6.QtQuick import QQuickItem
        pending=[view.rootObject()]
        while pending:
            item=pending.pop()
            if item.objectName()==name:return item
            pending.extend(item.childItems())
        self.fail('No existe el control visual '+name)
    def click(self,view,item):
        from PySide6.QtCore import QPoint,QPointF,Qt
        from PySide6.QtTest import QTest
        point=item.mapToScene(QPointF(item.width()/2,item.height()/2))
        QTest.mouseClick(view,Qt.MouseButton.LeftButton,pos=QPoint(round(point.x()),round(point.y())));self.pump()
    def test_three_qml_surfaces_are_ready_and_legacy_services_remain(self):
        from PySide6.QtQuickWidgets import QQuickWidget
        app=self.app
        for view in (app.quick_home,app.quick_ai,app.quick_spotify):self.assertEqual(view.status(),QQuickWidget.Status.Ready)
        self.assertIs(app.page_widgets['home'],app.quick_home);self.assertIs(app.page_widgets['ia'],app.quick_ai)
        self.assertIs(app.quick_home.engine(),app.quick_ai.engine());self.assertIs(app.quick_home.engine(),app.quick_spotify.engine())
        self.assertIn('whatsapp',app.page_widgets);self.assertIn('claude',app.page_widgets)
    def test_visible_send_button_reaches_existing_submit_and_stream_model(self):
        app=self.app;view=app.quick_home;app.core.submit=Mock(return_value=False)
        view.bridge.setDraft('Prueba ficticia del botón QML');self.pump()
        self.click(view,self.item(view,'quickSend'))
        self.assertEqual(app.core.submit.call_count,1)
        self.assertEqual(app.core.submit.call_args.args[0],'Prueba ficticia del botón QML')
        self.assertEqual(view.bridge.draft,'')
        app.current_bubble.set_text('Primera frase.\n\n```python\nprint(1)\n```')
        row=view.bridge.messages.rows[-1]
        self.assertEqual(row['parts'][1],{'kind':'code','language':'python','text':'print(1)'})
        app.handle_event('token','Nuevo texto');self.assertIn('Nuevo texto',str(view.bridge.messages.rows[-1]['parts']))
    def test_qml_provider_and_reasoning_keyboard_then_save(self):
        if self.qt.platformName()=='offscreen':self.skipTest('Activación de teclado QQuickWidget verificada con plataforma Windows.')
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        app=self.app;app.navigate('ia');view=app.quick_ai;self.pump();view.setFocus()
        self.item(view,'quickProviderGemini').forceActiveFocus();QTest.keyClick(view,Qt.Key.Key_Space);self.pump()
        self.assertEqual(view.bridge.state['provider'],'Gemini')
        self.item(view,'quickReasoninghigh').forceActiveFocus();QTest.keyClick(view,Qt.Key.Key_Space);self.pump()
        self.assertEqual(view.bridge.state['reasoning'],'high')
        view.bridge.parameter('temperature',.65);view.bridge.setModel('gemini-ui-fixture');view.bridge.save()
        self.assertEqual(app.config.get('provider'),'Gemini');self.assertEqual(app.config.get('ai_reasoning_effort'),'high')
        self.assertEqual(app.config.get('temperature'),.65);self.assertEqual(app.config.get('models')['Gemini'],'gemini-ui-fixture')
    def test_api_draft_is_masked_and_never_in_status_snapshot(self):
        from PySide6.QtWidgets import QMessageBox
        app=self.app;app.navigate('ia');bridge=app.quick_ai.bridge
        bridge.keyProvider('OpenAI');bridge.setKey('fictional-api-key-for-ui-test');self.pump()
        self.assertNotIn('fictional-api-key',json.dumps(bridge.state));self.assertNotIn('fictional-api-key',json.dumps(app.quick_home.bridge.state))
        self.assertTrue(app.quick_ai.rootObject().property('keyMasked'))
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):bridge.keyAction('save')
        self.assertEqual(app.config.api_key('OpenAI'),'fictional-api-key-for-ui-test');self.assertEqual(bridge.keyDraft,'')
    def test_player_uses_same_queue_and_rejects_unknown_bridge_commands(self):
        app=self.app;app.spotify_command=Mock(return_value=True)
        app.player.update_state(dict(id='fixture',name='Pista ficticia',artists='Pruebas',playing=True,position=2000,duration=100000,volume=35,art=b''))
        self.pump();bridge=app.quick_home.bridge;self.assertTrue(bridge.state['music']['available'])
        bridge.playerAction('toggle');app.spotify_command.assert_called_once_with('spotify_pause',{})
        app.spotify_command.reset_mock();bridge.playerAction('run_terminal');app.spotify_command.assert_not_called()
        app.player.reconcile('spotify_pause',{'ok':False});bridge.seek(999999)
        app.spotify_command.assert_called_once_with('spotify_seek',{'position':100000})
    def test_new_conversation_does_not_accept_old_bubble_updates(self):
        app=self.app;old=app.append_message('assistant','Anterior');app.new_conversation()
        before=str(app.quick_home.bridge.messages.rows);old.set_text('Mensaje anterior tardío')
        self.assertEqual(str(app.quick_home.bridge.messages.rows),before)
    def test_stream_reuses_code_editor_and_sanitizes_resources(self):
        app=self.app;view=app.quick_home
        bubble=app.append_message('assistant','Inicio\n\n```python\nprint(1)\n```\n\nFinal A')
        self.pump();editor=self.item(view,'quickCodeSource')
        bubble.set_text('Inicio\n\n```python\nprint(1)\n```\n\nFinal ABC');self.pump()
        self.assertIs(self.item(view,'quickCodeSource'),editor)
        quick_document=editor.property('textDocument');document=quick_document.textDocument()
        self.assertTrue(document.firstBlock().layout().formats())
        rendered=view.bridge.markdown('![privado](file:///C:/no-leer.png) [ejecutar](javascript:alert(1))','')
        self.assertNotIn('<img',rendered);self.assertNotIn('href="javascript:',rendered)
    def test_graphics_recovery_preserves_existing_pages_and_controls(self):
        from victor.gui.quick_home import recover_widgets
        app=self.app;fields=app.settings.fields;recover_widgets(app);self.pump()
        self.assertIs(app.page_widgets['home'],app.root);self.assertIs(app.page_widgets['ia'],app.settings.pages['ia'])
        self.assertIs(app.settings.fields,fields);self.assertFalse(hasattr(app,'quick_home'))
        app.core.submit=Mock(return_value=False);app.send('Prueba ficticia tras recuperar gráficos');self.assertEqual(app.core.submit.call_count,1)
    def test_responsive_surfaces_stay_inside_the_viewport(self):
        app=self.app
        for width,height in ((420,760),(911,512),(1366,768),(1600,900)):
            app.resize(width,height)
            for page in ('home','ia','spotify'):
                app.navigate(page);self.pump()
                view=app.quick_home if page=='home' else app.quick_ai if page=='ia' else app.quick_spotify
                self.assertLessEqual(view.width(),app.width())
                self.assertAlmostEqual(view.rootObject().width(),view.width(),delta=2)

if __name__=='__main__':unittest.main()
