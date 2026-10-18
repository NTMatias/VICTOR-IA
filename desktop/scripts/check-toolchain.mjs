import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
let problem='';
if(spawnSync('cargo',['--version'],{encoding:'utf8',windowsHide:true}).status!==0){
 problem='Falta Rust/Cargo en esta terminal. Abre iniciar_moderno.bat desde la carpeta de VICTOR.IA.';
}else if(process.platform==='win32'){
 const vswhere=join(process.env['ProgramFiles(x86)']||'C:\\Program Files (x86)','Microsoft Visual Studio','Installer','vswhere.exe');
 const result=existsSync(vswhere)?spawnSync(vswhere,['-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],{encoding:'utf8',windowsHide:true}):null;
 if(!result?.stdout?.trim())problem='Falta Microsoft C++ Build Tools con MSVC y Windows SDK, o su instalación aún no terminó. Consulta docs/TAURI_REACT.md.';
}
if(problem){console.error('\n'+problem+'\nNo se inició el servidor de desarrollo.\n');process.exitCode=1;}
