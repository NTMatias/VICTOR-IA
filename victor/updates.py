"""Signed release discovery, bounded downloads and safe portable installation."""
import ast
import base64
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
from urllib.parse import urlparse, urljoin
import zipfile

import requests

from .deployment import deployment
from .version import VERSION


REPO = '/NTMatias/VICTOR-IA'
HOSTS = {'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}
MANIFEST_FIELDS = {'version', 'asset_url', 'size', 'sha256', 'minimum_version', 'notes', 'published_at'}


def version(value):
    match = re.fullmatch(r'v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})', value)
    if not match:
        raise ValueError('Versión de actualización inválida.')
    return tuple(map(int, match.groups()))


def verify_manifest(envelope, public_key):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if len(public_key) != 64:
        raise ValueError('Falta la clave pública de actualizaciones.')
    payload = base64.b64decode(envelope['payload'], validate=True)
    signature = base64.b64decode(envelope['signature'], validate=True)
    if len(payload) > 32768:
        raise ValueError('Aviso demasiado grande.')
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key)).verify(signature, payload)
    record = json.loads(payload)
    if not isinstance(record, dict) or set(record) - MANIFEST_FIELDS:
        raise ValueError('Aviso de actualización inválido.')
    version(record['version'])
    url = urlparse(record['asset_url'])
    expected = REPO + '/releases/download/v' + record['version'].lstrip('v') + '/'
    filename = url.path[len(expected):] if url.path.startswith(expected) else ''
    if (url.scheme != 'https' or url.hostname != 'github.com' or not filename
            or not re.fullmatch(r'[A-Za-z0-9_.-]+\.zip', filename) or url.username or url.password
            or url.query or url.fragment):
        raise ValueError('Descarga fuera del repositorio o versión autorizados.')
    if not re.fullmatch('[0-9a-f]{64}', record['sha256']) or type(record['size']) is not int or not 0 < record['size'] <= 4 * 1024**3:
        raise ValueError('Tamaño o huella inválidos.')
    if 'minimum_version' in record:
        if type(record['minimum_version']) is not str or version(record['minimum_version']) > version(record['version']):
            raise ValueError('Versión mínima inválida.')
    if 'notes' in record and (type(record['notes']) is not str or len(record['notes']) > 4000):
        raise ValueError('Novedades inválidas.')
    if 'published_at' in record:
        if type(record['published_at']) is not str:
            raise ValueError('Fecha inválida.')
        try:
            datetime.fromisoformat(record['published_at'].replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('Fecha inválida.') from None
    return record


def is_mandatory(record):
    minimum = record.get('minimum_version')
    return bool(minimum and version(VERSION) < version(minimum))


def package_version(archive):
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise ValueError('El paquete de actualización está dañado.')
        candidates = [entry for entry in bundle.infolist()
                      if entry.filename in ('victor/version.py', 'VICTOR.IA/victor/version.py')]
        if len(candidates) != 1 or candidates[0].file_size > 4096:
            raise ValueError('El paquete debe incluir un único victor/version.py.')
        tree = ast.parse(bundle.read(candidates[0]).decode('utf-8'))
        installed = next((ast.literal_eval(node.value) for node in tree.body
                          if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'VERSION'
                                                                  for target in node.targets)), None)
    if installed is None:
        raise ValueError('El paquete no declara su versión.')
    return installed


class Updates:
    def __init__(self, root, emit):
        self.root = Path(root)
        self.emit = emit
        self.settings = deployment(self.root).get('updates', {})
        self.stop_event = threading.Event()
        self.thread = None
        self.download_lock = threading.Lock()
        self.state_file = self.root / 'data/updates/last_manifest.json'

    def _open(self, url):
        for _ in range(6):
            parsed = urlparse(url)
            if parsed.scheme != 'https' or parsed.hostname not in HOSTS or parsed.username or parsed.password:
                raise ValueError('Destino de actualización no autorizado.')
            response = requests.get(url, stream=True, timeout=(5, 20), allow_redirects=False)
            if response.status_code in (301, 302, 303, 307, 308):
                redirect = response.headers.get('Location', '')
                response.close()
                url = urljoin(url, redirect)
                continue
            response.raise_for_status()
            return response
        raise ValueError('Demasiadas redirecciones.')

    def _remember(self, envelope):
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.state_file.with_suffix('.tmp')
        temporary.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(self.state_file)

    def check(self):
        if not self.settings.get('enabled'):
            return None
        url = self.settings.get('manifest_url', '')
        if not url.startswith('https://github.com' + REPO + '/releases/'):
            raise ValueError('Configura el feed oficial del proyecto.')
        with self._open(url) as response:
            data = b''
            for block in response.iter_content(4096):
                if self.stop_event.is_set():
                    return None
                data += block
                if len(data) > 65536:
                    raise ValueError('Aviso demasiado grande.')
        envelope = json.loads(data)
        record = verify_manifest(envelope, self.settings.get('public_key_hex', ''))
        self._remember(envelope)
        return record if version(record['version']) > version(VERSION) else None

    def known_block(self):
        if not self.settings.get('enabled') or not self.state_file.is_file():
            return None
        try:
            envelope = json.loads(self.state_file.read_text(encoding='utf-8'))
            record = verify_manifest(envelope, self.settings.get('public_key_hex', ''))
        except Exception:
            return None
        return record if is_mandatory(record) else None

    def start(self):
        if not self.settings.get('enabled') or self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()

        def run():
            while not self.stop_event.is_set():
                try:
                    record = self.check()
                    if record:
                        self.emit('update_available', record)
                except Exception:
                    self.emit('update_status', 'No se pudo comprobar la actualización. La app sigue disponible.')
                if self.stop_event.wait(300):
                    break

        self.thread = threading.Thread(target=run, name='victor-update-check', daemon=True)
        self.thread.start()

    def download(self, record, progress=None):
        if not self.download_lock.acquire(False):
            raise ValueError('Ya hay una descarga en curso.')
        temporary = None
        try:
            fresh = self.check()
            if fresh != record:
                raise ValueError('La versión publicada cambió. Comprueba las actualizaciones de nuevo.')
            directory = self.root / 'data/updates'
            directory.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(directory).free < record['size'] + 100 * 1024**2:
                raise ValueError('Falta espacio para descargar la versión.')
            target = directory / ('VICTOR-' + record['version'] + '.zip')
            temporary = target.with_suffix('.part')
            checksum = hashlib.sha256()
            received = 0
            stamp = 0.0
            with self._open(record['asset_url']) as response, temporary.open('wb') as stream:
                for block in response.iter_content(65536):
                    if self.stop_event.is_set():
                        raise ValueError('Descarga cancelada.')
                    received += len(block)
                    if received > record['size']:
                        raise ValueError('La descarga supera el tamaño firmado.')
                    stream.write(block)
                    checksum.update(block)
                    if time.monotonic() - stamp > .3:
                        self.emit('update_progress', int(received / record['size'] * 100))
                        if progress:progress(int(received / record['size'] * 100))
                        stamp = time.monotonic()
            if received != record['size'] or checksum.hexdigest() != record['sha256']:
                raise ValueError('La descarga no coincide con la publicación firmada.')
            temporary.replace(target)
            self.emit('update_progress', 100)
            if progress:progress(100)
            return target
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
            self.download_lock.release()

    def verify_package(self, record, archive):
        archive = Path(archive)
        if not archive.is_file() or archive.stat().st_size != record['size']:
            raise ValueError('El paquete descargado no coincide con la publicación.')
        digest = hashlib.sha256()
        with archive.open('rb') as stream:
            for block in iter(lambda: stream.read(1024**2), b''):
                digest.update(block)
        if digest.hexdigest() != record['sha256']:
            raise ValueError('El paquete descargado está corrupto.')
        installed = package_version(archive)
        if version(installed) != version(record['version']):
            raise ValueError('La versión del paquete no coincide con la publicación.')
        return installed

    def prepare_installation(self, record, archive):
        self.verify_package(record, archive)
        plan_path = self.root / ('data/updates/install-' + record['version'] + '.json')
        plan_path.parent.mkdir(parents=True, exist_ok=True)
        plan = {'version': record['version'], 'sha256': record['sha256'], 'package': str(Path(archive).resolve()),
                'root': str(self.root.resolve()), 'protected': ['data/ except data/models/ and data/agent_cli/', '.env', 'workspace/']}
        temporary = plan_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(plan_path)
        return plan_path

    def install(self, record, archive, parent_pid):
        plan = self.prepare_installation(record, archive)
        script = self.root / 'tools/apply_update.ps1'
        if not script.is_file():
            raise ValueError('Falta el instalador seguro de VICTOR.')
        command = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script),
                   '-Root', str(self.root), '-Package', str(Path(archive).resolve()), '-Sha256', record['sha256'],
                   '-Version', record['version'], '-Plan', str(plan), '-WaitPid', str(int(parent_pid)), '-Restart']
        flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        return subprocess.Popen(command, cwd=self.root, creationflags=flags, shell=False, close_fds=True)

    def stop(self):
        self.stop_event.set()
