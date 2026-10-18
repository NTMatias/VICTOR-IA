import {describe,it,expect,vi} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {Bubble} from './App';
import {Message} from './protocol';
const base:Message={id:1,speaker:'assistant',text:'',parts:[],time:'12:00'};
describe('conversation rendering',()=>{
 it('does not render raw HTML or remote markdown images',()=>{
  const markup=renderToStaticMarkup(<Bubble send={vi.fn()} message={{...base,parts:[{kind:'text',language:'',text:'<script>alert(1)</script>\n\n<img src="https://example.org/private">\n\n![tracking](https://example.org/track)'}]}}/>);
  expect(markup).not.toContain('<script');expect(markup).not.toContain('<img');expect(markup).not.toContain('src="https://');
 });
 it('escapes source code rather than interpreting it',()=>{
  const markup=renderToStaticMarkup(<Bubble send={vi.fn()} message={{...base,parts:[{kind:'code',language:'html',text:'<script>fictional()</script>'}]}}/>);
  expect(markup).toContain('&lt;script&gt;');expect(markup).not.toContain('<script>');expect(markup).toContain('Copiar');
 });
 it('uses the song attached to that message',()=>{
  const markup=renderToStaticMarkup(<Bubble send={vi.fn()} message={{...base,music:{name:'Canción solicitada',artists:'Artista ficticio',cover:''}}}/>);
  expect(markup).toContain('Canción solicitada');expect(markup).toContain('Artista ficticio');
 });
});
