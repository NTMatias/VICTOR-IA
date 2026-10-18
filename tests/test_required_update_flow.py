"""Controlled accounts/update scenarios; no real email, user or package is used."""
import json,tempfile,time,unittest,zipfile
from pathlib import Path
from unittest.mock import Mock,patch
from PySide6.QtWidgets import QApplication
from victor.gui.updates import UpdateDialog,StartupUpdateGate
from victor.cloud_auth import CloudAuth
from tests.test_update_system import make_manager
from tests import test_quick_ui as support


class RequiredFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([]);cls.qt.setQuitOnLastWindowClosed(False)
    def pump(self):
        end=time.monotonic()+.1
        while time.monotonic()<end:self.qt.processEvents();time.sleep(.005)
    def manager(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        manager,_=make_manager(self.folder.name,'a'*64);return manager
    def test_mandatory_download_starts_automatically_once_and_reports_progress(self):
        manager=self.manager();exit_app=Mock()
        record={'version':'8.1.0','minimum_version':'8.1.0','size':100}
        def download(record,progress):progress(40);return 'fixture.zip'
        manager.download=Mock(side_effect=download);manager.install=Mock()
        dialog=UpdateDialog(manager,record,on_install=exit_app);dialog.show();self.pump();self.pump()
        self.assertEqual(manager.download.call_count,1);manager.install.assert_called_once();exit_app.assert_called_once()
        self.assertEqual(dialog.progress.value(),100)
        dialog.continue_using();self.assertFalse(dialog.continued)
        dialog.start_download();self.assertEqual(manager.download.call_count,1)
        dialog.close()
    def test_optional_update_never_downloads_without_click(self):
        manager=self.manager();manager.download=Mock()
        dialog=UpdateDialog(manager,{'version':'8.1.0','size':100},mandatory=False)
        dialog.show();self.pump();manager.download.assert_not_called();dialog.close()
    def test_strict_policy_has_no_offline_bypass(self):
        manager=self.manager();manager.settings['require_check']=True;manager.check=Mock(side_effect=ConnectionError())
        gate=StartupUpdateGate(manager);self.pump()
        self.assertTrue(gate.continue_button.isHidden());self.assertFalse(gate.retry_button.isHidden())
        gate.allow_offline();self.assertFalse(gate.allow_startup)
        manager.check=Mock(return_value=None);gate.check();self.pump()
        self.assertTrue(gate.allow_startup);gate.close()
    def test_email_actions_use_auth_endpoints_and_do_not_login(self):
        with tempfile.TemporaryDirectory() as directory:
            auth=CloudAuth(Path(directory),{})
            with patch.object(auth,'_request',return_value={}) as request:
                auth.resend_confirmation(' sample@example.invalid ')
                request.assert_called_with('/auth/v1/resend',{'type':'signup','email':'sample@example.invalid'})
                auth.request_password_reset('sample@example.invalid')
                request.assert_called_with('/auth/v1/recover',{'email':'sample@example.invalid'})
                with self.assertRaises(ValueError):auth.resend_confirmation('not-an-email')
            self.assertFalse(auth.authenticated);self.assertEqual(list(Path(directory).iterdir()),[])
    def test_register_requires_twelve_characters_and_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            auth=CloudAuth(Path(directory),{})
            with patch.object(auth,'_request',return_value={'user':{'id':'fixture'}}) as request:
                with self.assertRaises(ValueError):auth.signup('sample@example.invalid','short')
                request.assert_not_called()
                with self.assertRaisesRegex(ValueError,'Cuenta creada'):auth.signup('sample@example.invalid','fictional-password')
            self.assertFalse(auth.authenticated)
    def test_publisher_rejects_clients_without_required_update_policy(self):
        from tools.sign_update import validate_public_package
        with tempfile.TemporaryDirectory() as directory:
            for strict in (False,True):
                package=Path(directory)/('strict.zip' if strict else 'old.zip')
                with zipfile.ZipFile(package,'w') as archive:
                    for name in ('main.py','python/pythonw.exe','tools/apply_update.ps1'):archive.writestr('VICTOR.IA/'+name,'fixture')
                    archive.writestr('VICTOR.IA/deployment.json',json.dumps({'cloud':{'enabled':True},'updates':{'enabled':True,'require_check':strict,'public_key_hex':'a'*64}}))
                if strict:validate_public_package(package,'a'*64)
                else:
                    with self.assertRaises(ValueError):validate_public_package(package,'a'*64)
    def test_recovery_button_sends_no_password_and_never_unlocks(self):
        from victor.gui.login import LoginOverlay
        with tempfile.TemporaryDirectory() as directory:
            auth=CloudAuth(Path(directory),{})
            auth.request_password_reset=Mock(return_value='Si la cuenta existe, recibirás un enlace.')
            overlay=LoginOverlay(auth);unlocked=Mock();overlay.authenticated.connect(unlocked)
            overlay.user_input.setText('sample@example.invalid');overlay.pass_input.setText('must-not-be-sent')
            overlay.recovery_button.click();self.pump()
            auth.request_password_reset.assert_called_once_with('sample@example.invalid')
            self.assertFalse(overlay.busy);self.assertEqual(overlay.pass_input.text(),'');unlocked.assert_not_called()
            overlay.close()


class RuntimeGate(unittest.TestCase):
    setUpClass=classmethod(support.QuickUI.setUpClass.__func__)
    setUp=support.QuickUI.setUp;tearDown=support.QuickUI.tearDown;pump=support.QuickUI.pump
    def test_required_release_stops_services_and_blocks_new_work(self):
        app=self.app;app.core.submit=Mock();app.tool_worker.submit=Mock();app.spotify_controls.submit=Mock()
        app.updates.download=Mock(side_effect=ValueError('Controlled offline fixture'))
        app.handle_event('update_available',{'version':'99.0.0','minimum_version':'99.0.0','size':100})
        self.pump();self.assertTrue(app.update_required)
        self.assertFalse(app.core.access_check());self.assertFalse(app.core.registry.access_check())
        self.assertFalse(app.send('Do not execute'));app.run_tool('get_system_info',{})
        self.assertFalse(app.spotify_command('spotify_next',{}))
        app.core.submit.assert_not_called();app.tool_worker.submit.assert_not_called();app.spotify_controls.submit.assert_not_called()
        self.assertFalse(app.update_dialog.continued);app.update_dialog.hide()


if __name__=='__main__':unittest.main()
