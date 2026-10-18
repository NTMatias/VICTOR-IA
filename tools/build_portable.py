"""Reproducible clean Windows x64 directory with a vendored Python runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

SOURCE=Path(__file__).resolve().parents[1]
def IGNORED(directory,names):
    ignored=shutil.ignore_patterns('__pycache__','*.pyc','*.pyo','.cache','.hub')(directory,names)
    if Path(directory).name=='lib' and Path(directory).parent.name=='torch':ignored.update(name for name in names if name.endswith('.lib'))
    return ignored

def copy(source,target):
    if source.is_dir():shutil.copytree(source,target,ignore=IGNORED)
    else:target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)

def build(destination,webview,dependencies=None,public=False):
    dependencies=(dependencies or SOURCE).resolve()
    desktop=SOURCE/'desktop/src-tauri/target/release/victor-desktop.exe'
    if not desktop.is_file():desktop=SOURCE/'VICTOR.IA.exe'
    if not desktop.is_file():raise RuntimeError('Compila primero la nueva interfaz: npm run tauri build -- --no-bundle desde desktop.')
    root=destination.resolve()/'VICTOR.IA'
    if public and not (SOURCE/'deployment.json').is_file():raise ValueError('Falta deployment.json para distribuir cuentas y actualizaciones.')
    if root.exists():raise RuntimeError('La carpeta de salida ya existe. Usa una carpeta nueva para conservar la anterior.')
    root.mkdir(parents=True)
    print('Copiando aplicación y dependencias...',flush=True)
    copy(SOURCE/'victor',root/'victor')
    copy(desktop,root/'VICTOR.IA.exe')
    copy(SOURCE/'desktop/THIRD_PARTY_LICENSES.txt',root/'desktop-licenses.txt')
    for name in ('main.py','desktop_backend.py','portable_start.py','iniciar_moderno.bat','requirements.txt','README.md','PORTABLE_CUENTAS.md','.env.example'):
        copy(SOURCE/name,root/name)
    root_tools=root/'tools';root_tools.mkdir()
    copy(SOURCE/'tools'/'apply_update.ps1',root_tools/'apply_update.ps1')
    copy(SOURCE/'.env.example',root/'.env')
    if (SOURCE/'deployment.json').is_file():
        from victor.deployment import deployment
        deployment(SOURCE)  # Reject secret keys before copying any public deployment settings.
        settings=deployment(SOURCE)
        if public:
            if not settings.get('cloud',{}).get('enabled'):raise ValueError('La distribución pública requiere cuentas en la nube configuradas.')
            if len(settings.get('updates',{}).get('public_key_hex',''))!=64:raise ValueError('Falta la clave pública de actualizaciones.')
            settings['updates'].update(enabled=True,require_check=True)
        (root/'deployment.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
    if public:
        # Do not distribute private audit notes, screenshots, recordings or host benchmarks.
        for name in ('NUBE_Y_ACTUALIZACIONES.md','ESCRITORIO_Y_ACCESO.md','RELEASE_8_PREPARACION.md','UPDATE_PUBLISHING.md'):
            if (SOURCE/'docs'/name).is_file():copy(SOURCE/'docs'/name,root/'docs'/name)
    elif (SOURCE/'docs').exists():copy(SOURCE/'docs',root/'docs')
    for extra in ('RELEASE.md','CHANGELOG.md','THIRD_PARTY_NOTICES.md','VERIFICACION.md','UPDATE_PUBLISHING.md'):
        if (SOURCE/extra).exists():copy(SOURCE/extra,root/extra)
    runtime=root/'python';runtime.mkdir()
    base=Path(sys.base_prefix)
    for name in ('python.exe','pythonw.exe','python3.dll','python312.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt','DLLs','tcl'):
        copy(base/name,runtime/name)
    shutil.copytree(base/'Lib',runtime/'Lib',ignore=lambda folder,names:[name for name in names if name=='__pycache__' or name.endswith(('.pyc','.pyo')) or (Path(folder)==base/'Lib' and name in ('site-packages','test'))])
    copy(dependencies/'.venv'/'Lib'/'site-packages',runtime/'Lib'/'site-packages')
    (runtime/'python312._pth').write_text('Lib\nLib/site-packages\nDLLs\n..\nimport site\n',encoding='utf-8')
    print('Incluyendo navegador, voz local y agentes de programación...',flush=True)
    copy(webview,root/'runtime'/'webview2')
    node=shutil.which('node')
    if not node:raise RuntimeError('No se encontró Node.js para la versión portátil.')
    copy(Path(node),root/'runtime'/'node'/'node.exe')
    license_path=Path(node).with_name('LICENSE')
    if license_path.exists():copy(license_path,root/'runtime'/'node'/'LICENSE')
    else:
        import subprocess,requests
        version=subprocess.check_output([node,'--version'],text=True).strip()
        license_response=requests.get('https://raw.githubusercontent.com/nodejs/node/'+version+'/LICENSE',timeout=25)
        license_response.raise_for_status();(root/'runtime'/'node'/'LICENSE').write_bytes(license_response.content)
    copy(dependencies/'data'/'agent_cli',root/'data'/'agent_cli')
    if public:
        # Do not ship personal vocabulary, corrections, voice selection or theme preferences.
        sys.path.insert(0,str(SOURCE))
        from victor.config import DEFAULTS
        saved=dict(DEFAULTS)
    else:
        saved=json.loads((dependencies/'data'/'config.json').read_text(encoding='utf-8'))
    cfg={key:saved[key] for key in ('theme','language','whisper_model','edge_voice','voice_rate','tts_backend','voice_vocabulary','voice_corrections','desktop_orb_enabled','desktop_orb_corner') if key in saved}
    cfg.update(provider='OpenAI',auth_methods={'OpenAI':'account','Gemini':'api'},account_models={'OpenAI':'','Gemini':'auto'},
               voice_mode='manual',voice_background_listening=False,voice_enabled=False,voice_backend='whisper',
               fallback=[],gemini_account_enabled=False,microphone='')
    (root/'data'/'config.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
    model=hashlib.sha256(cfg.get('whisper_model','base').encode()).hexdigest()[:16]
    copy(dependencies/'data'/'models'/model,root/'data'/'models'/model)
    if (SOURCE/'TTS_LOCAL.md').exists():copy(SOURCE/'TTS_LOCAL.md',root/'TTS_LOCAL.md')
    (root/'workspace').mkdir()
    for name,verify in (('ABRIR VICTOR.bat',False),('COMPROBAR VICTOR.bat',True)):
        content='@echo off\ncd /d "%~dp0"\n"%~dp0python\\python.exe" -X utf8 "%~dp0portable_start.py"'+(' --verify\npause\n' if verify else '\n')
        (root/name).write_text(content,encoding='ascii',newline='\r\n')
    (root/'LEEME_USB.txt').write_text(
        'VICTOR.IA PORTATIL - Windows 10/11 de 64 bits\n\n'
        '1. Extrae TODO el ZIP en el Escritorio.\n2. Abre VICTOR.IA/ABRIR VICTOR.bat.\n'
        '3. Ajustes > Inteligencia artificial: conecta una cuenta ChatGPT elegible o guarda una API key.\n'
        'Gemini SOLO usa API key: Obtener API key de Gemini abre https://aistudio.google.com/apikey.\n'
        'No hay inicio de sesion Google para Gemini ni conector Gemini CLI.\n\n'
        'Pide generar una imagen para elegir ChatGPT/OpenAI o Gemini; requiere clave API propia.\n'
        'Agentes de programacion contiene Codex y Claude Code oficiales. Claude Code necesita Git Bash.\n'
        'No necesitas Python, VS Code ni Node.js instalados. Los servicios en la nube requieren Internet.\n'
        'No se incluyen claves, sesiones ni mensajes personales. Whisper y ordenes locales no requieren cuenta IA.\n'
        'Spotify/Gmail: configura OAuth en .env. WhatsApp: vincula el QR.\n'
        'No ejecutes dentro del ZIP ni en USB FAT32; extrae a una carpeta local NTFS.\n'
        'Lee PORTABLE_CUENTAS.md para instrucciones completas.\n',encoding='utf-8-sig')
    files={}
    for path in root.rglob('*'):
        if path.is_file():
            if path.stat().st_size>=4_000_000_000:raise RuntimeError('Archivo incompatible con FAT32: '+str(path))
            files[path.relative_to(root).as_posix()]=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
    manifest={'files':files,'bytes':sum((root/name).stat().st_size for name in files),'python':sys.version.split()[0]}
    (root/'MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({'root':str(root),'files':len(files),'bytes':manifest['bytes']}),flush=True)
    return root

def archive(root,target):
    manifest=json.loads((root/'MANIFEST.json').read_text())
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for index,(name,digest) in enumerate(manifest['files'].items(),1):
            path=root/name
            with path.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise RuntimeError('Cambió un archivo desde la compilación: '+name)
            z.write(path,'VICTOR.IA/'+name)
            if index%3000==0:print(f'Empaquetados {index}/{len(manifest["files"])} archivos',flush=True)
        z.write(root/'MANIFEST.json','VICTOR.IA/MANIFEST.json')
    print(json.dumps({'zip':str(target),'bytes':target.stat().st_size}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--destination',type=Path);parser.add_argument('--webview',type=Path)
    parser.add_argument('--archive',type=Path);parser.add_argument('--root',type=Path)
    parser.add_argument('--dependencies',type=Path,help='Installation containing .venv and clean distributable CLI/model files')
    parser.add_argument('--public',action='store_true',help='Use defaults instead of personal preferences')
    args=parser.parse_args()
    if args.archive:archive(args.root,args.archive)
    else:build(args.destination,args.webview,args.dependencies,args.public)
