// @vitest-environment jsdom
import {afterEach,describe,it,expect,vi} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
import {GoogleWorkspace,SpotifyWorkspace} from './ServiceWorkspaces';
afterEach(cleanup);
describe('connected workspaces',()=>{
 it('reads mail, calendar and files internally without anchor navigation',()=>{
  const send=vi.fn();
  const {container}=render(<GoogleWorkspace send={send} data={{google:{messages:[{id:'fake',title:'Correo ficticio',sender:'Prueba'}],events:[{titulo:'Evento ficticio'}],files:[{id:'file',name:'Archivo ficticio'}]}}}/>);
  fireEvent.click(screen.getByText('Correo ficticio'));
  expect(send).toHaveBeenLastCalledWith({action:'section',value:{operation:'google',action:'open',kind:'mail',index:0}});
  fireEvent.click(screen.getByText('Archivo ficticio'));
  expect(send).toHaveBeenLastCalledWith({action:'section',value:{operation:'google',action:'open',kind:'drive',index:0}});
  fireEvent.click(screen.getByText('Calendario',{selector:'.workspace-filters button'}));
  fireEvent.click(screen.getByText('Evento ficticio'));
  expect(send).toHaveBeenLastCalledWith({action:'section',value:{operation:'google',action:'open',kind:'events',index:0}});
  expect(container.querySelector('a')).toBeNull();
 });
 it('renders untrusted message content as text, never active HTML',()=>{
  const {container}=render(<GoogleWorkspace send={vi.fn()} data={{google:{detail:{kind:'mail',title:'Prueba',body:'<script>bad()</script><img src="https://invalid.test/pixel">'}}}}/>);
  expect(container.querySelector('script')).toBeNull();
  expect(container.querySelector('img[src^="https:"]')).toBeNull();
  expect(screen.getByText(/<script>bad/)).toBeTruthy();
 });
 it('shows current Spotify artwork and forwards playback and volume',()=>{
  const send=vi.fn();
  render(<SpotifyWorkspace send={send} state={{authenticated:true,music:{hasTrack:true,title:'Canción ficticia',artist:'Artista',playing:true,cover:'data:image/png;base64,fake',position:12,duration:60,elapsed:'0:12',total:'1:00',volume:40}}}><div>Biblioteca</div></SpotifyWorkspace>);
  expect(screen.getByAltText('Carátula de la canción')).toBeTruthy();
  fireEvent.click(screen.getByLabelText('Pausar Spotify'));
  expect(send).toHaveBeenLastCalledWith({action:'player',value:'toggle'});
  fireEvent.change(screen.getByLabelText('Volumen de Spotify'),{target:{value:'35'}});
  expect(send).toHaveBeenLastCalledWith({action:'section',value:{operation:'music',action:'volume',level:35}});
 });
});
