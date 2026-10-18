import base64
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from PySide6.QtWidgets import QApplication, QDialog

from victor.updates import Updates, is_mandatory, package_version, verify_manifest
from victor.gui import updates as update_ui


PROJECT = Path(__file__).resolve().parents[1]
INSTALLER = PROJECT / 'tools' / 'apply_update.ps1'


def make_manager(folder, public_key, enabled=True):
    deployment_path = Path(folder) / 'deployment.json'
    deployment_path.write_text(json.dumps({
        'cloud': {},
        'updates': {
            'enabled': enabled,
            'manifest_url': 'https://github.com/NTMatias/VICTOR-IA/releases/latest/download/update.json',
            'public_key_hex': public_key,
        },
    }), encoding='utf-8')
    events = []
    return Updates(folder, lambda kind, payload: events.append((kind, payload))), events


class Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_content(self, size):
        yield self.data


class BrokenResponse(Response):
    def iter_content(self, size):
        yield b'partial-download'
        raise ConnectionError('fixture interruption')


class UpdateSystemTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        self.manager, self.events = make_manager(tempfile.mkdtemp(), self.public)

    def asset(self, version='8.1.0', extra=None):
        path = Path(self.manager.root) / ('VICTOR-' + version + '.zip')
        entries = {
            'VICTOR.IA/victor/version.py': f"VERSION='{version}'\n",
            'VICTOR.IA/main.py': 'print("updated")\n',
            'VICTOR.IA/data/config.json': '{"provider":"OpenAI"}',
            'VICTOR.IA/data/profiles/user/new.txt': 'package profile',
            'VICTOR.IA/.env': 'PACKAGE_ONLY=1',
            'VICTOR.IA/workspace/new.txt': 'package workspace',
            'VICTOR.IA/new_runtime.txt': 'runtime',
        }
        entries.update(extra or {})
        with zipfile.ZipFile(path, 'x') as archive:
            for name, content in entries.items():
                archive.writestr(name, content)
        return path

    def record(self, path, version='8.1.0', minimum=None, notes=None):
        value = {
            'version': version,
            'asset_url': f'https://github.com/NTMatias/VICTOR-IA/releases/download/v{version}/VICTOR.zip',
            'size': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'published_at': '2026-10-16T12:00:00+00:00',
        }
        if minimum:
            value['minimum_version'] = minimum
        if notes:
            value['notes'] = notes
        return value

    def envelope(self, record):
        payload = json.dumps(record, separators=(',', ':'), sort_keys=True).encode()
        return {
            'payload': base64.b64encode(payload).decode(),
            'signature': base64.b64encode(self.key.sign(payload)).decode(),
        }

    def test_optional_update_is_not_mandatory(self):
        path = self.asset()
        record = self.record(path, minimum='7.0.0')
        self.assertFalse(is_mandatory(record))

    def test_minimum_version_marks_update_mandatory(self):
        path = self.asset()
        record = self.record(path, minimum='8.1.0')
        self.assertTrue(is_mandatory(record))

    def test_minimum_version_cannot_exceed_published_version(self):
        path = self.asset()
        record = self.record(path, minimum='8.2.0')
        with self.assertRaises(Exception):
            verify_manifest(self.envelope(record), self.public)

    def test_unknown_manifest_field_is_rejected(self):
        path = self.asset()
        record = self.record(path)
        record['unexpected'] = 'field'
        with self.assertRaises(ValueError):
            verify_manifest(self.envelope(record), self.public)

    def test_bad_signature_is_rejected(self):
        path = self.asset()
        envelope = self.envelope(self.record(path))
        envelope['signature'] = base64.b64encode(b'0' * 64).decode()
        with self.assertRaises(Exception):
            verify_manifest(envelope, self.public)

    def test_unauthorized_download_version_is_rejected(self):
        path = self.asset()
        record = self.record(path)
        record['asset_url'] = 'https://github.com/NTMatias/VICTOR-IA/releases/download/v9.0.0/VICTOR.zip'
        with self.assertRaises(ValueError):
            verify_manifest(self.envelope(record), self.public)

    def test_invalid_release_date_is_rejected(self):
        path = self.asset()
        record = self.record(path)
        record['published_at'] = 'not-a-date'
        with self.assertRaises(ValueError):
            verify_manifest(self.envelope(record), self.public)

    def test_check_persists_last_signed_manifest(self):
        path = self.asset()
        record = self.record(path, minimum='8.1.0', notes='Security and performance fixes.')
        envelope = self.envelope(record)
        with patch.object(self.manager, '_open', return_value=Response(json.dumps(envelope).encode())):
            self.assertEqual(self.manager.check(), record)
        self.assertEqual(self.manager.known_block(), record)

    def test_offline_block_survives_after_verified_manifest(self):
        path = self.asset()
        record = self.record(path, minimum='8.1.0')
        self.manager._remember(self.envelope(record))
        self.assertEqual(self.manager.known_block(), record)

    def test_optional_manifest_does_not_block_offline_use(self):
        path = self.asset()
        record = self.record(path, minimum='7.0.0')
        self.manager._remember(self.envelope(record))
        self.assertIsNone(self.manager.known_block())

    def test_invalid_saved_manifest_is_ignored_offline(self):
        self.manager.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.manager.state_file.write_text(json.dumps({'payload': 'e30=', 'signature': 'bad'}), encoding='utf-8')
        self.assertIsNone(self.manager.known_block())

    def test_installed_version_is_considered_current(self):
        path = self.asset(version='8.0.0')
        record = self.record(path, version='8.0.0')
        envelope = self.envelope(record)
        with patch.object(self.manager, '_open', return_value=Response(json.dumps(envelope).encode())):
            self.assertIsNone(self.manager.check())
        self.assertIsNone(self.manager.known_block())

    def test_interrupted_download_cleans_partial_file(self):
        path = self.asset()
        record = self.record(path)
        with patch.object(self.manager, 'check', return_value=record), patch.object(self.manager, '_open', return_value=BrokenResponse(path.read_bytes())):
            with self.assertRaises(ConnectionError):
                self.manager.download(record)
        self.assertFalse(list((self.manager.root / 'data/updates').glob('*.part')))

    def test_corrupt_package_is_rejected_before_installation(self):
        path = self.asset()
        record = self.record(path)
        path.write_bytes(b'corrupt-package')
        with self.assertRaises(ValueError):
            self.manager.verify_package(record, path)

    def test_package_version_must_match_manifest(self):
        path = self.asset(version='8.2.0')
        record = self.record(path, version='8.1.0')
        with self.assertRaises(ValueError):
            self.manager.verify_package(record, path)

    def test_valid_package_and_installation_plan_are_verified(self):
        path = self.asset()
        record = self.record(path)
        self.assertEqual(package_version(path), '8.1.0')
        plan = self.manager.prepare_installation(record, path)
        data = json.loads(plan.read_text(encoding='utf-8'))
        self.assertEqual(data['version'], '8.1.0')
        self.assertIn('data/ except data/models/ and data/agent_cli/', data['protected'])

    def test_installer_command_waits_for_parent_and_uses_external_process(self):
        path = self.asset()
        record = self.record(path)
        tools = self.manager.root / 'tools'
        tools.mkdir()
        (tools / 'apply_update.ps1').write_text(INSTALLER.read_text(encoding='utf-8'), encoding='utf-8')
        with patch('subprocess.Popen', return_value=Mock()) as popen:
            self.manager.install(record, path, 12345)
        command = popen.call_args.args[0]
        self.assertEqual(command[0], 'powershell.exe')
        self.assertIn('-WaitPid', command)
        self.assertIn('12345', command)

    def test_update_worker_is_daemon_and_non_blocking(self):
        self.manager.start()
        self.assertTrue(self.manager.thread.daemon)
        self.manager.stop()

    def test_disabled_updates_do_not_create_startup_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            manager, _ = make_manager(folder, self.public, enabled=False)
            config = Mock(root=Path(folder))
            self.assertTrue(update_ui.run_startup_update_gate(config))


class UpdateInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        self.manager, _ = make_manager(tempfile.mkdtemp(), self.public)
        self.record = {'version': '8.1.0', 'asset_url': 'https://github.com/NTMatias/VICTOR-IA/releases/download/v8.1.0/VICTOR.zip',
                       'size': 1024, 'sha256': 'a' * 64, 'minimum_version': '8.1.0',
                       'notes': 'Correcciones de seguridad.', 'published_at': '2026-10-16T12:00:00+00:00'}

    def test_mandatory_dialog_has_no_continue_option(self):
        dialog = update_ui.UpdateDialog(self.manager, self.record, mandatory=True, on_install=lambda: None)
        self.assertFalse(hasattr(dialog, 'continue_button'))
        self.assertTrue(dialog.close_button.isEnabled())

    def test_optional_dialog_can_continue_installed_version(self):
        optional = dict(self.record, minimum_version='7.0.0')
        dialog = update_ui.UpdateDialog(self.manager, optional, mandatory=False, on_install=lambda: None)
        dialog.continue_using()
        self.assertTrue(dialog.continued)

    def test_closing_optional_dialog_continues_installed_version(self):
        optional = dict(self.record, minimum_version='7.0.0')
        dialog = update_ui.UpdateDialog(self.manager, optional, mandatory=False, on_install=lambda: None)
        dialog.reject()
        self.assertTrue(dialog.continued)

    def test_download_failure_shows_retry(self):
        dialog = update_ui.UpdateDialog(self.manager, self.record, mandatory=True, on_install=lambda: None)
        dialog.done_download({'ok': False, 'archive': '', 'error': 'La descarga se interrumpió.'})
        self.assertFalse(dialog.retry.isHidden())
        self.assertTrue(dialog.action.isEnabled())

    def test_offline_without_known_block_allows_controlled_startup(self):
        gate = update_ui.StartupUpdateGate(self.manager)
        gate.handle_checked(None, 'network')
        self.assertFalse(gate.allow_startup)
        self.assertFalse(gate.continue_button.isHidden())
        gate.allow_offline()
        self.assertTrue(gate.allow_startup)

    def test_mandatory_gate_rejects_attempt_to_continue(self):
        class BlockedDialog:
            def __init__(self, manager, record, parent, mandatory, on_install):
                self.mandatory = mandatory
                self.continued = False

            def exec(self):
                return QDialog.DialogCode.Rejected

        gate = update_ui.StartupUpdateGate(self.manager)
        with patch.object(update_ui, 'UpdateDialog', BlockedDialog):
            gate.handle_checked(self.record, '')
        self.assertFalse(gate.allow_startup)
        self.assertEqual(gate.result(), QDialog.DialogCode.Rejected)


class PortableInstallerTests(unittest.TestCase):
    def run_installer(self, root, package, record, sha=None):
        command = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(INSTALLER),
                   '-Root', str(root), '-Package', str(package), '-Sha256', sha or record['sha256'],
                   '-Version', record['version'], '-Plan', str(root / 'data/updates/install.json')]
        return subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=30,
                              creationflags=subprocess.CREATE_NO_WINDOW)

    def package(self, path, entries):
        with zipfile.ZipFile(path, 'x') as archive:
            for name, content in entries.items():
                archive.writestr('VICTOR.IA/' + name, content)
        return {'version': '8.1.0', 'size': path.stat().st_size,
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

    def test_installer_updates_code_and_preserves_user_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'victor').mkdir()
            (root / 'data').mkdir()
            (root / 'victor/version.py').write_text("VERSION='8.0.0'\n", encoding='utf-8')
            (root / 'data/config.json').write_text('{"user_preference":"keep"}', encoding='utf-8')
            (root / 'data/profiles/user').mkdir(parents=True)
            (root / 'data/profiles/user/personal.txt').write_text('personal', encoding='utf-8')
            (root / 'data/victor.db').write_bytes(b'user database')
            (root / 'data/ai_keys.dpapi').write_bytes(b'protected credentials')
            (root / '.env').write_text('USER_SECRET=keep', encoding='utf-8')
            (root / 'workspace').mkdir()
            (root / 'workspace/work.txt').write_text('work', encoding='utf-8')
            (root / 'obsolete.py').write_text('old but harmless', encoding='utf-8')
            package_path = root / 'update.zip'
            record = self.package(package_path, {
                'victor/version.py': "VERSION='8.1.0'\n",
                'data/config.json': '{"provider":"OpenAI"}',
                'data/profiles/user/package.txt': 'must not copy',
                'data/victor.db': 'package database',
                'data/ai_keys.dpapi': 'package credentials',
                '.env': 'PACKAGE_SECRET=1',
                'workspace/work.txt': 'package workspace',
                'new_runtime.txt': 'new runtime',
            })
            result = self.run_installer(root, package_path, record)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / 'victor/version.py').read_text(encoding='utf-8'), "VERSION='8.1.0'\n")
            self.assertEqual(json.loads((root / 'data/config.json').read_text(encoding='utf-8'))['user_preference'], 'keep')
            self.assertEqual((root / 'data/profiles/user/personal.txt').read_text(encoding='utf-8'), 'personal')
            self.assertFalse((root / 'data/profiles/user/package.txt').exists())
            self.assertEqual((root / 'data/victor.db').read_bytes(), b'user database')
            self.assertEqual((root / 'data/ai_keys.dpapi').read_bytes(), b'protected credentials')
            self.assertEqual((root / '.env').read_text(encoding='utf-8'), 'USER_SECRET=keep')
            self.assertEqual((root / 'workspace/work.txt').read_text(encoding='utf-8'), 'work')
            self.assertEqual((root / 'obsolete.py').read_text(encoding='utf-8'), 'old but harmless')
            self.assertEqual((root / 'new_runtime.txt').read_text(encoding='utf-8'), 'new runtime')
            state = json.loads((root / 'data/updates/update-8.1.0.json').read_text(encoding='utf-8-sig'))
            self.assertEqual(state['status'], 'success')
            self.assertTrue(list((root / 'data/updates').glob('backup-8.1.0-*')))

    def test_installer_rejects_changed_hash_without_touching_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'victor').mkdir()
            original = (root / 'victor/version.py')
            original.write_text("VERSION='8.0.0'\n", encoding='utf-8')
            package_path = root / 'update.zip'
            record = self.package(package_path, {'victor/version.py': "VERSION='8.1.0'\n"})
            result = self.run_installer(root, package_path, record, sha='0' * 64)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(original.read_text(encoding='utf-8'), "VERSION='8.0.0'\n")
            state = json.loads((root / 'data/updates/update-8.1.0.json').read_text(encoding='utf-8-sig'))
            self.assertEqual(state['status'], 'failed')

    def test_installer_rolls_back_after_partial_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'a.txt').write_text('old', encoding='utf-8')
            (root / 'z').write_text('file blocking directory creation', encoding='utf-8')
            package_path = root / 'update.zip'
            record = self.package(package_path, {'a.txt': 'new', 'z/new.txt': 'unreachable'})
            result = self.run_installer(root, package_path, record)
            self.assertEqual(result.returncode, 1)
            self.assertEqual((root / 'a.txt').read_text(encoding='utf-8'), 'old')
            self.assertFalse((root / 'z/new.txt').exists())
            state = json.loads((root / 'data/updates/update-8.1.0.json').read_text(encoding='utf-8-sig'))
            self.assertEqual(state['status'], 'failed')

    def test_installer_has_hidden_restart_and_data_preservation_rules(self):
        source = INSTALLER.read_text(encoding='utf-8')
        self.assertIn('Start-Process', source)
        self.assertIn('-WindowStyle Hidden', source)
        self.assertIn('data/models/', source)
        self.assertIn('data/agent_cli/', source)
        self.assertIn('Copy-Item -LiteralPath $backup', source)


if __name__ == '__main__':
    unittest.main()
