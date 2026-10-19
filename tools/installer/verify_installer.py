"""Install/reinstall/uninstall only a fresh disposable test tree; no real accounts."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import winreg

ROOT=Path(__file__).resolve().parents[2]
KEY=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{D9CF624F-BC7C-45A0-BE39-938BE2887F68}_is1'

def run(command):
    result=subprocess.run([str(item) for item in command],timeout=600,capture_output=True)
    if result.returncode:raise RuntimeError('Installer check failed, code '+str(result.returncode))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('setup',type=Path);args=parser.parse_args()
    setup=args.setup.resolve();build=(ROOT/'build').resolve()
    directory=(build/'installer-verification'/'VICTOR.IA').resolve()
    assert build in directory.parents and ROOT in setup.parents
    if directory.exists():raise RuntimeError('Use a fresh verification directory; previous results were preserved.')
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY):
            raise RuntimeError('VICTOR is already installed for this Windows user; do not overwrite its registration.')
    except FileNotFoundError:pass
    directory.parent.mkdir(parents=True,exist_ok=True)
    command=[setup,'/SP-','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/NOICONS','/TASKS=',
        '/DIR='+str(directory),'/GROUP=VICTOR.IA Installer Verification','/LOG='+str(build/'installer-verification.log')]
    run(command)
    assert (directory/'VICTOR.IA.exe').exists() and (directory/'victor-desktop.exe').exists()
    assert not (directory/'ABRIR VICTOR.bat').exists()
    run([directory/'VICTOR.IA.exe','--verify-install'])
    run([directory/'python/python.exe','-B','-X','utf8',directory/'portable_start.py','--verify'])
    config=directory/'data/config.json';settings=json.loads(config.read_text())
    settings['installer_test_fictional']='preserve';config.write_text(json.dumps(settings))
    environment=directory/'.env';environment.write_text('# fictional installer test, no credentials\n')
    profile=directory/'data/profiles/00000000-0000-4000-8000-000000000001/history.txt'
    profile.parent.mkdir(parents=True);profile.write_text('Fictional chat')
    workspace=directory/'workspace/fictional.txt';workspace.parent.mkdir(exist_ok=True);workspace.write_text('Fictional document')
    expected={path:hashlib.sha256(path.read_bytes()).digest() for path in (config,environment,profile,workspace)}
    run(command)
    assert all(hashlib.sha256(path.read_bytes()).digest()==digest for path,digest in expected.items())
    uninstaller=(directory/'unins000.exe').resolve()
    assert uninstaller.parent==directory and build in directory.parents
    run([uninstaller,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/LOG='+str(build/'uninstall-verification.log')])
    assert not (directory/'VICTOR.IA.exe').exists()
    assert all(path.exists() and hashlib.sha256(path.read_bytes()).digest()==digest for path,digest in expected.items())
    result={'install':'passed','bundled_runtime':'passed','launcher':'passed',
        'reinstall_preserves_fictional_data':'passed','uninstall_preserves_fictional_data':'passed'}
    (build/'installer-verification.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
