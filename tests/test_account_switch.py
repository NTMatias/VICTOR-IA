"""Account switching and data isolation with disposable profiles, no services."""
import copy
import json
import logging
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from contextlib import nullcontext
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

from main import account_config,restart_signed_out
from victor.cloud_auth import CloudAuth
from victor.database import Database
from victor.history import ConversationManager
from victor.memory import MemoryManager
from victor.security import SecurityManager
from victor.errors import VictorError

A='11111111-2222-4333-8444-555555555555'
B='aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee'
def payload(uid=A):return {'access_token':'fictional-access','refresh_token':'fictional-refresh',
    'expires_in':3600,'user':{'id':uid,'email':uid[:8]+'@example.invalid'}}

class AccountData(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.root=Path(self.directory.name)
        self.dotenv=patch('victor.config.load_dotenv');self.dotenv.start();self.addCleanup(self.dotenv.stop)
    def config(self,uid):
        return account_config(self.root,SimpleNamespace(cloud=True,authenticated=True,session=payload(uid)))
    def test_a_b_a_preserves_chats_memories_preferences_and_private_keys(self):
        a=self.config(A);a.save({'theme':'Light','voice_rate':210,'personality':'Preferencia ficticia A'})
        a.credentials.update({'OpenAI':'fictional-personal-api-key'})
        history=ConversationManager(Database(a.data_dir/'victor.db'))
        conversation=history.create();history.add(conversation,'user','Mensaje exclusivo A')
        MemoryManager(history.db).remember('Prueba A','Recuerdo exclusivo A')
        (a.data_dir/'generated_images').mkdir();(a.data_dir/'generated_images/fixture.txt').write_text('attachment A')
        b=self.config(B);other=ConversationManager(Database(b.data_dir/'victor.db'))
        self.assertEqual(other.list(),[]);self.assertEqual(MemoryManager(other.db).recall(''),[])
        self.assertEqual(b.api_key('OpenAI'),'');self.assertEqual(b.get('theme'),'Dark')
        self.assertFalse((b.data_dir/'generated_images/fixture.txt').exists())
        b.save({'voice_rate':150});b_history=other.create();other.add(b_history,'user','Mensaje exclusivo B')
        restored=self.config(A);again=ConversationManager(Database(restored.data_dir/'victor.db'))
        self.assertEqual(restored.get('theme'),'Light');self.assertEqual(restored.get('voice_rate'),210)
        self.assertEqual(restored.api_key('OpenAI'),'fictional-personal-api-key')
        self.assertEqual([x['content'] for x in again.messages(conversation)],['Mensaje exclusivo A'])
        self.assertEqual(MemoryManager(again.db).recall('')[0]['value'],'Recuerdo exclusivo A')
        self.assertEqual(self.config(B).get('voice_rate'),150)
    def test_uuid_not_email_controls_profile_and_bad_session_is_denied(self):
        auth=SimpleNamespace(cloud=True,authenticated=True,session=payload(A))
        first=account_config(self.root,auth);auth.session['user']['email']='changed@example.invalid'
        self.assertEqual(account_config(self.root,auth).data_dir,first.data_dir)
        auth.authenticated=False
        with self.assertRaises(ValueError):account_config(self.root,auth)
        auth.authenticated=True;auth.session['user']['id']='../../other'
        with self.assertRaises(ValueError):account_config(self.root,auth)
    def test_workspace_functions_and_other_private_profiles_remain_blocked(self):
        from victor.system.files import FileManager
        a=self.config(A);b=self.config(B);security=SecurityManager(a,Mock());files=FileManager(security)
        files.create_file('own.txt','fictional')
        self.assertEqual(files.list_files(str(a.data_dir/'workspace'))[0]['nombre'],'own.txt')
        a.save({'allowed_folders':[str(self.root)]})
        for path in (a.data_dir/'ai_keys.dpapi',b.data_dir/'workspace/other.txt',self.root/'data/cloud_session.dpapi'):
            with self.subTest(path=path),self.assertRaises(VictorError):security.path(str(path))
    def test_explicit_relaunch_disables_remembered_login(self):
        with patch('subprocess.Popen') as popen:restart_signed_out(self.root)
        command=popen.call_args.args[0]
        self.assertEqual(command[-1],'--signed-out');self.assertIn(str(self.root/'main.py'),command)
        self.assertFalse(popen.call_args.kwargs['shell'])
    def test_google_spotify_and_chatgpt_stores_are_per_account(self):
        from victor.integrations.google import GoogleManager
        from victor.integrations.spotify import SpotifyManager
        from victor.ai.account_storage import AccountStorage
        a=self.config(A);b=self.config(B)
        for manager in (GoogleManager,SpotifyManager):
            self.assertNotEqual(manager(a).cache.path,manager(b).cache.path)
            self.assertTrue(manager(a).cache.path.is_relative_to(a.data_dir))
        self.assertNotEqual(AccountStorage(a.data_dir/'accounts').path,AccountStorage(b.data_dir/'accounts').path)
    def test_diagnostic_receives_the_current_profile(self):
        from victor.gui.maintenance import MaintenancePanel
        from PySide6.QtCore import QProcess
        config=self.config(B)
        panel=SimpleNamespace(probe=Mock(),app=SimpleNamespace(config=config),readiness=Mock(),probe_deadline=Mock())
        panel.probe.state.return_value=QProcess.ProcessState.NotRunning
        MaintenancePanel.check_connections(panel)
        command=panel.probe.start.call_args.args[1]
        self.assertEqual(command[-2:],['--data-dir',str(config.data_dir)])
    def test_logging_moves_to_the_new_profile_without_writing_to_the_old_one(self):
        from victor.logger import setup_logging
        logger=logging.getLogger('victor');saved=list(logger.handlers);level=logger.level
        for handler in saved:logger.removeHandler(handler)
        try:
            a=self.config(A);b=self.config(B)
            setup_logging(a.data_dir).info('fictional-A-event')
            setup_logging(b.data_dir).info('fictional-B-event')
            for handler in logger.handlers:handler.flush()
            self.assertNotIn('fictional-B-event',(a.data_dir/'victor.log').read_text(encoding='utf-8'))
            self.assertNotIn('fictional-A-event',(b.data_dir/'victor.log').read_text(encoding='utf-8'))
        finally:
            for handler in list(logger.handlers):logger.removeHandler(handler);handler.close()
            for handler in saved:logger.addHandler(handler)
            logger.setLevel(level)

class CloudSession(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.auth=CloudAuth(Path(self.directory.name),{'url':'https://example.supabase.co','publishable_key':'sb_publishable_fixture'})
        self.auth._accept(payload(),record_login=False)
    def test_logout_clears_local_state_before_remote_request_and_rejects_late_login(self):
        auth=self.auth;auth.save_session();generation=auth.generation
        entered=threading.Event();release=threading.Event()
        def post(*args,**kwargs):
            entered.set();release.wait(2)
            return nullcontext(SimpleNamespace(status_code=200))
        with patch.object(auth.http,'post',side_effect=post) as request:
            thread=auth.logout()
            try:
                self.assertFalse(auth.authenticated);self.assertIsNone(auth.session);self.assertFalse(auth.session_file.exists())
                self.assertTrue(entered.wait(1))
                with self.assertRaises(ValueError):auth._accept(payload(),expected_generation=generation)
                self.assertIs(auth.logout(),thread)
            finally:release.set();thread.join(2)
            self.assertIn('/auth/v1/logout?scope=local',request.call_args.args[0])
        self.assertFalse(auth.logout_error)
    def test_offline_logout_still_signs_out(self):
        import requests
        with patch.object(self.auth.http,'post',side_effect=requests.ConnectionError):
            self.auth.logout().join(2)
        self.assertFalse(self.auth.authenticated);self.assertIsNone(self.auth.session)
        self.assertTrue(self.auth.logout_error)
    def test_lock_invalidates_inflight_refresh(self):
        auth=self.auth;auth.session['expires_at']=0;entered=threading.Event();release=threading.Event();errors=[]
        def request(*args,**kwargs):
            entered.set();release.wait(2);return payload()
        def refresh():
            try:auth._refresh()
            except ValueError:errors.append('stale-rejected')
        with patch.object(auth,'_request',side_effect=request):
            thread=threading.Thread(target=refresh);thread.start()
            try:self.assertTrue(entered.wait(1));auth.lock_session()
            finally:release.set();thread.join(2)
        self.assertFalse(auth.authenticated);self.assertIsNone(auth.session);self.assertEqual(errors,['stale-rejected'])
    def test_concurrent_refresh_is_only_sent_once(self):
        self.auth.session['expires_at']=0
        with patch.object(self.auth,'_request',return_value=payload()) as request:
            threads=[threading.Thread(target=self.auth._refresh) for _ in range(2)]
            for thread in threads:thread.start()
            for thread in threads:thread.join(2)
        self.assertEqual(request.call_count,1)

class SwitchingUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.qt=QApplication.instance() or QApplication([]);cls.qt.setQuitOnLastWindowClosed(False)
    def test_signed_out_overlay_does_not_restore_previous_session(self):
        from victor.gui.login import LoginOverlay
        with tempfile.TemporaryDirectory() as folder:
            auth=CloudAuth(Path(folder),{});auth.session_file.write_bytes(b'fictional')
            with patch.object(auth,'check_saved_session') as restore:
                overlay=LoginOverlay(auth,restore_session=False);self.qt.processEvents();restore.assert_not_called();overlay.close()
    def test_logout_button_blocks_actions_stops_backends_and_closes_cleanly(self):
        from tests.test_quick_ui import QuickUI
        fixture=QuickUI('test_three_qml_surfaces_are_ready_and_legacy_services_remain')
        fixture.qt=self.qt;fixture.setUp()
        try:
            app=fixture.app
            for page in app.agent_pages.values():page.backend.stop=Mock(wraps=page.backend.stop)
            self.assertIsNotNone(app.settings.logout_button)
            self.assertIn('Cerrar sesión',app.settings.logout_button.text())
            # No real relaunch happens inside the widget: main owns it after Qt exits.
            with patch('subprocess.Popen') as spawn:
                app.settings.logout_button.click();fixture.pump()
                self.assertTrue(app.switch_account_requested);self.assertFalse(app.auth.authenticated)
                self.assertFalse(app.core.access_check());self.assertFalse(app.core.registry.access_check())
                for page in app.agent_pages.values():self.assertGreaterEqual(page.backend.stop.call_count,1)
                spawn.assert_not_called()
        finally:fixture.tearDown()

if __name__=='__main__':unittest.main()
