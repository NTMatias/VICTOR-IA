import {useEffect,useRef} from 'react';
import {listen} from '@tauri-apps/api/event';
import {Terminal} from '@xterm/xterm';
import {FitAddon} from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';
import {Command,isDesktop} from './protocol';
type Data=Record<string,any>;
type Send=(command:Command)=>void;
const section=(send:Send,operation:string,values:Data={})=>send({action:'section',value:{operation,...values}});
export default function AgentTerminal({agent,state,send}:{agent:string;state:Data;send:Send}){
 const container=useRef<HTMLDivElement>(null);const term=useRef<Terminal|null>(null);
 useEffect(()=>{if(!container.current)return;const terminal=new Terminal({fontFamily:'Cascadia Code,Consolas,monospace',fontSize:13,cursorBlink:true,scrollback:3000,theme:{background:'#0b0c15',foreground:'#e1d9ef',cursor:'#b58bff'}});const fit=new FitAddon();terminal.loadAddon(fit);terminal.open(container.current);term.current=terminal;terminal.write(state.tail||'');
 const resize=()=>{try{fit.fit();section(send,'agent',{agent,action:'resize',cols:terminal.cols,rows:terminal.rows});}catch{}};const observer=new ResizeObserver(resize);observer.observe(container.current);resize();
 const input=terminal.onData(text=>section(send,'agent',{agent,action:'input',text}));let off:(()=>void)|undefined;let disposed=false;
 if(isDesktop())void listen('victor:event',event=>{const value=event.payload as Data;if(value.type==='agent'&&value.data?.agent===agent)terminal.write(value.data.text);}).then(unlisten=>{if(disposed)unlisten();else off=unlisten;});
 return()=>{disposed=true;off?.();input.dispose();observer.disconnect();terminal.dispose();term.current=null;};},[agent]);
 return <div className="terminal-surface" ref={container}/>;
}
