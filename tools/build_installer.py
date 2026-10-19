"""Build the preview installer from a clean public portable distribution."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--payload',type=Path,required=True)
    parser.add_argument('--iscc',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=ROOT/'releases')
    args=parser.parse_args();payload=args.payload.resolve();output=args.output.resolve()
    # Never turn a personal installation into a public installer.
    assert set(path.name for path in (payload/'data').iterdir()) <= {'config.json','agent_cli','models'}
    assert (payload/'.env').read_bytes()==(ROOT/'.env.example').read_bytes()
    settings=json.loads((payload/'deployment.json').read_text(encoding='utf-8'))
    if settings['updates'].get('enabled') or settings['updates'].get('require_check'):
        raise ValueError('Preview installers must not activate mandatory updates.')
    for name in ('VICTOR.IA.exe','desktop_backend.py','python/python.exe','runtime/webview2/msedgewebview2.exe'):
        if not (payload/name).is_file():raise ValueError('Missing public distribution component: '+name)
    build=ROOT/'build';build.mkdir(exist_ok=True);output.mkdir(parents=True,exist_ok=True)
    launcher=build/'VICTOR.IA.Launcher.exe'
    compiler=Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')
    subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+',
        '/reference:System.Windows.Forms.dll','/win32manifest:'+str(ROOT/'tools/installer/launcher.manifest'),
        '/win32icon:'+str(ROOT/'desktop/src-tauri/icons/icon.ico'),'/out:'+str(launcher),
        str(ROOT/'tools/installer/Launcher.cs')],check=True)
    subprocess.run([str(args.iscc.resolve()),'/Qp','/DPayload='+str(payload),'/DLauncher='+str(launcher),
        '/DOutput='+str(output),'/DIcon='+str(ROOT/'desktop/src-tauri/icons/icon.ico'),
        '/DReadme='+str(ROOT/'README.md'),str(ROOT/'tools/installer/victor.iss')],check=True)
    setup=output/'VICTOR.IA-Setup-8.0.0-React-Preview-x64.exe'
    with setup.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    (output/'SHA256SUMS-Installer.txt').write_text(digest+'  '+setup.name+'\n',encoding='ascii')
    print(json.dumps({'setup':str(setup),'bytes':setup.stat().st_size,'sha256':digest},indent=2))

if __name__=='__main__':main()
