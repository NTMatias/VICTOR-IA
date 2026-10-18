// @vitest-environment jsdom
import {afterEach,beforeEach,describe,it,expect,vi} from 'vitest';
import {act,cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import App from './App';
const transport=vi.hoisted(()=>({event:undefined as undefined|((event:any)=>void)}));
vi.mock('@tauri-apps/api/core',()=>({invoke:vi.fn(async()=>null)}));
vi.mock('@tauri-apps/api/event',()=>({listen:vi.fn(async(_name:string,callback:(event:any)=>void)=>{transport.event=callback;return ()=>{};})}));
vi.mock('@tauri-apps/api/window',()=>({getCurrentWindow:vi.fn()}));
describe('account switch presentation',()=>{
 beforeEach(()=>{
  Object.defineProperty(window,'__TAURI_INTERNALS__',{value:{},configurable:true});
  Object.defineProperty(window,'matchMedia',{value:()=>({matches:true,addEventListener(){},removeEventListener(){}}),configurable:true});
 });
 afterEach(()=>{cleanup();delete (window as any).__TAURI_INTERNALS__;transport.event=undefined;});
 it('clears unsent text and search when the account is locked or changed',async()=>{
  render(<App/>);await waitFor(()=>expect(transport.event).toBeDefined());
  await act(async()=>transport.event?.({payload:{type:'snapshot',data:{authenticated:true,account:'Ficticio A',messages:[],view:'home'}}}));
  fireEvent.change(screen.getByLabelText('Mensaje para VICTOR'),{target:{value:'Texto privado ficticio de A'}});
  expect((screen.getByLabelText('Mensaje para VICTOR') as HTMLTextAreaElement).value).toBe('Texto privado ficticio de A');
  await act(async()=>transport.event?.({payload:{type:'snapshot',data:{authenticated:false,messages:[]}}}));
  await act(async()=>transport.event?.({payload:{type:'snapshot',data:{authenticated:true,account:'Ficticio B',messages:[],view:'home'}}}));
  expect((screen.getByLabelText('Mensaje para VICTOR') as HTMLTextAreaElement).value).toBe('');
  expect(screen.queryByText('Texto privado ficticio de A')).toBeNull();
 });
});
