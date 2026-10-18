import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
const project=createHash('sha256').update(resolve(process.cwd()).toLowerCase()).digest('hex');
export default defineConfig({ plugins: [react(),{
 name:'victor-local-health',
 configureServer(server){server.middlewares.use('/__victor_ui_health',(request,response)=>{
   response.setHeader('Content-Type','application/json');
   response.setHeader('Cache-Control','no-store');
   response.end(JSON.stringify({app:'victor-desktop',project}));
 });}
}], clearScreen: false, server: {host:'127.0.0.1',port:1420,strictPort:true}, build: {target:'es2022'} });
