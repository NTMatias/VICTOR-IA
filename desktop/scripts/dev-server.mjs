// Reuse only a verified VICTOR Vite server from this installation.
// Never terminate an arbitrary process just because it owns the dev port.
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {createServer} from 'vite';
const project=createHash('sha256').update(resolve(process.cwd()).toLowerCase()).digest('hex');
let existing=false;
try{
 const response=await fetch('http://127.0.0.1:1420/__victor_ui_health',{signal:AbortSignal.timeout(1500),redirect:'error'});
 if(response.ok){const data=await response.json();existing=data.app==='victor-desktop'&&data.project===project;}
}catch{/* An unused or unrelated port is handled by Vite strictPort below. */}
if(existing){
 console.log('Reutilizando la vista previa de VICTOR.IA en el puerto 1420.');
}else{
 try{
  const server=await createServer();
  await server.listen();server.printUrls();
  let stopping=false;
  const close=async()=>{if(stopping)return;stopping=true;await server.close();process.exit(0);};
  process.once('SIGINT',close);process.once('SIGTERM',close);
 }catch{
  console.error('No se pudo abrir el puerto 1420. Si otra aplicación lo ocupa, ciérrala o cambia el puerto de desarrollo.');
  process.exitCode=1;
 }
}
