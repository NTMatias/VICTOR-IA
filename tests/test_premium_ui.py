"""Behavioral checks for the visual migration, entirely within a temporary profile."""
import os,tempfile,time,unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch,Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

class PremiumUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.qt=QApplication.instance() or QApplication([]);cls.qt.setQuitOnLastWindowClosed(False)
    def setUp(self):
        from victor.config import ConfigManager
        from tests.gui_support import authenticated_gui
        self.stack=ExitStack();temporary=self.stack.enter_context(tempfile.TemporaryDirectory())
        for name in ('victor.gui.spotify_embed.SpotifyEmbed.start','victor.gui.whatsapp_embed.WhatsAppEmbed.start',
                     'victor.gui.agents.AgentPage.ensure_surface','victor.gui.metrics.MetricsWorker.start'):
            self.stack.enter_context(patch(name))
        config=ConfigManager(Path(temporary));config.save({'desktop_orb_enabled':False,'voice_background_listening':False})
        self.window=authenticated_gui(config);self.window.show();self.pump()
    def pump(self):
        end=time.monotonic()+.1
        while time.monotonic()<end:self.qt.processEvents();time.sleep(.005)
    def tearDown(self):
        self.window.close();end=time.monotonic()+8
        while not self.window.closed_cleanly and time.monotonic()<end:self.qt.processEvents();time.sleep(.01)
        self.stack.close()
    def test_navigation_preserves_tools_and_routes_integrations(self):
        app=self.window
        self.assertEqual(set(app.nav_buttons),{'home','voice','history','memory','connections','codex','security','ia'})
        self.assertTrue({'windows','files','vision','internet'}.issubset(app.page_widgets))
        self.assertIn('open_application',app.core.registry.tools)
        app.navigate('whatsapp');self.assertTrue(app.nav_buttons['connections'].isChecked())
        selector=app.section_selectors['whatsapp'];selector.setCurrentIndex(selector.findData('google'))
        self.assertEqual(app.current_page,'google')
        app.navigate('claude');self.assertTrue(app.nav_buttons['codex'].isChecked())
    def test_spanish_settings_keep_internal_values(self):
        app=self.window;settings=app.settings
        field=settings.fields['voice_mode'];field.setCurrentText('push-to-talk')
        self.assertEqual(field.currentText(),'push-to-talk');self.assertEqual(field.itemText(field.currentIndex()),'Pulsar para hablar')
        settings.fields['theme'].setCurrentText('Light');settings.save(('voice_mode','theme'))
        self.assertEqual(app.config.get('voice_mode'),'push-to-talk');self.assertEqual(app.config.get('theme'),'Light')
    def test_ai_provider_reasoning_and_parameters_persist(self):
        app=self.window;settings=app.settings;app.navigate('ia')
        settings.provider_buttons['Anthropic'].click()
        self.assertEqual(settings.fields['provider'].currentText(),'Anthropic')
        self.assertTrue(settings.provider_buttons['Anthropic'].isChecked())
        self.assertEqual(settings.api_provider.currentText(),'Anthropic')
        settings.fields['model:Anthropic'].setText('claude-ui-test')
        settings.reasoning_buttons['high'].click();settings.fields['temperature'].setValue(75)
        settings.fields['max_tokens'].setValue(4096);settings.fields['context_chars'].setValue(32000)
        settings.fallback_provider.setCurrentText('Gemini');settings.add_fallback()
        settings.save(settings.GROUPS['ia'])
        self.assertEqual(app.config.get('provider'),'Anthropic')
        self.assertEqual(app.config.get('models')['Anthropic'],'claude-ui-test')
        self.assertEqual(app.config.get('ai_reasoning_effort'),'high')
        self.assertEqual(app.config.get('temperature'),.75)
        self.assertEqual(app.config.get('max_tokens'),4096)
        self.assertEqual(app.config.get('context_chars'),32000)
        self.assertIn('Gemini',app.config.get('fallback'))
    def test_api_editor_switching_preserves_unsaved_input(self):
        app=self.window;settings=app.settings;app.navigate('ia');self.pump()
        settings.api_provider.setCurrentText('OpenAI');settings.api_key_fields['OpenAI'].setText('fictional-unsaved-test')
        settings.api_provider.setCurrentText('Gemini');self.pump()
        if hasattr(app,'quick_ai'):
            self.assertTrue(app.quick_ai.isVisible());self.assertEqual(app.quick_ai.bridge.state['keyProvider'],'Gemini')
        else:
            self.assertTrue(settings.api_key_fields['Gemini'].isVisible())
            self.assertFalse(settings.api_key_fields['OpenAI'].isVisible())
        settings.api_provider.setCurrentText('OpenAI')
        self.assertEqual(settings.api_key_fields['OpenAI'].text(),'fictional-unsaved-test')
        from PySide6.QtWidgets import QLineEdit
        self.assertEqual(settings.api_key_fields['OpenAI'].echoMode(),QLineEdit.EchoMode.Password)
    def test_account_parameters_disable_both_slider_and_value(self):
        from PySide6.QtWidgets import QDoubleSpinBox
        app=self.window;methods=app.config.get('auth_methods');methods['OpenAI']='account';app.config.save({'auth_methods':methods})
        app.refresh_config();self.pump()
        for key in ('temperature','max_tokens'):
            slider=app.settings.fields[key]
            self.assertFalse(slider.isEnabled())
            self.assertFalse(slider.parentWidget().findChild(QDoubleSpinBox).isEnabled())
        self.assertTrue(app.settings.model_stack.isHidden())
    def test_native_reference_tiles_have_usable_content_height(self):
        app=self.window;app.resize(1600,900);app.navigate('home');self.pump()
        if hasattr(app,'quick_home'):self.assertTrue(app.quick_home.rootObject().property('sideVisible'))
        else:self.assertTrue(app.home_side_scroll.isVisible())
        for tile in app.quick_buttons:self.assertGreaterEqual(tile.height(),68)
        agents=app.nav_buttons['codex'];self.assertGreaterEqual(agents.height(),agents.fontMetrics().lineSpacing()*2+16)
        app.navigate('ia');self.pump()
        for tile in app.settings.provider_buttons.values():self.assertGreaterEqual(tile.height(),112)
        app.resize(1093,614);app.navigate('home');self.pump()
        self.assertFalse(app.home_side_scroll.isVisible())
    def test_empty_list_hint_ignores_model_signals_during_destruction(self):
        from PySide6.QtWidgets import QListWidget
        from PySide6.QtCore import QCoreApplication,QEvent
        from victor.gui.premium import ListPlaceholder
        view=QListWidget();placeholder=ListPlaceholder(view,'Sin datos','Prueba ficticia','list')
        view.deleteLater();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        placeholder.refresh()  # A model reset can occur after the view has gone.
    def test_provider_and_reasoning_work_with_keyboard(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        app=self.window;app.navigate('ia');self.pump()
        provider=app.settings.provider_buttons['Gemini'];provider.setFocus();QTest.keyClick(provider,Qt.Key.Key_Space)
        self.assertEqual(app.settings.fields['provider'].currentText(),'Gemini')
        reasoning=app.settings.reasoning_buttons['medium'];reasoning.setFocus();QTest.keyClick(reasoning,Qt.Key.Key_Space)
        self.assertEqual(app.settings.fields['ai_reasoning_effort'].currentText(),'medium')
    def test_code_is_read_only_and_copy_is_exact(self):
        from victor.gui.code_blocks import CodeBlock
        from PySide6.QtWidgets import QApplication
        bubble=self.window.append_message('assistant','Antes\n\n```python\nprint(\"prueba\")\n```\n\nDespués')
        blocks=bubble.code_blocks.findChildren(CodeBlock);self.assertEqual(len(blocks),1)
        self.assertTrue(blocks[0].editor.isReadOnly())
        clipboard=Mock()
        with patch.object(QApplication,'clipboard',return_value=clipboard):blocks[0].copy.click()
        clipboard.setText.assert_called_once_with('print("prueba")')
        identity=blocks[0]
        bubble.set_text('Antes\n\n```python\nprint(\"prueba\")\n```\n\nDespués y más texto')
        self.assertIs(bubble.code_blocks.findChildren(CodeBlock)[0],identity)
    def test_player_commands_use_existing_queue_without_ai(self):
        app=self.window;app.spotify_command=Mock(return_value=True)
        self.assertIs(app.player.parentWidget(),app.home_side)
        app.navigate('voice')
        state=dict(id='fictional',name='Prueba ficticia',artists='Prueba',playing=True,position=2000,duration=60000,volume=25,art=b'')
        app.player.update_state(state);self.pump()
        self.assertIs(app.player.parentWidget(),app.playback_dock)
        self.assertLess(app.player.height(),120)
        app.player.play.click();app.spotify_command.assert_called_once_with('spotify_pause',{})
        app.player.reconcile('spotify_pause',{'ok':False})
        self.assertIsNone(app.player.pending)
        self.assertTrue(app.player.state['playing'])
        app.player.dismiss();self.assertTrue(app.player.isHidden());self.assertFalse(app.spotify_empty.isHidden())

    def test_small_logical_windows_have_no_horizontal_scroll(self):
        app=self.window
        pages=('home','voice','history','memory','spotify','google','whatsapp','telegram','remote','codex','claude','security','diagnostics','ia')
        for width,height in ((911,512),(1093,614),(1366,768)):
            app.resize(width,height);self.pump()
            for key in pages:
                app.navigate(key);self.pump();page=app.page_widgets[key]
                with self.subTest(size=(width,height),page=key):
                    if hasattr(page,'horizontalScrollBar'):self.assertEqual(page.horizontalScrollBar().maximum(),0)

if __name__=='__main__':unittest.main()
