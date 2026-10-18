import {describe,it,expect,vi} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import BrandLogo from './BrandLogo';
import Sections from './Sections';
describe('local brand assets',()=>{
 it('renders real local SVG assets for apps and AI companies',()=>{
  for(const name of ['Spotify','Google','WhatsApp','Telegram','OpenAI','Anthropic','Gemini','Ollama','gmail','drive']){
   const html=renderToStaticMarkup(<BrandLogo name={name}/>);
   expect(html).toContain('<img');expect(html).toMatch(/\.svg|data:image\/svg\+xml/);expect(html).toContain('alt="'+name+'"');expect(html).not.toContain('https://');
  }
 });
 it('includes logos in connections and provider tiles',()=>{
  const connections=renderToStaticMarkup(<Sections page="connections" state={{authenticated:true,sections:{}}} send={vi.fn()}/>);
  for(const name of ['spotify','google','whatsapp','telegram'])expect(connections).toContain('alt="'+name+'"');
  const settings=renderToStaticMarkup(<Sections page="ia" state={{authenticated:true,sections:{}}} send={vi.fn()}/>);
  for(const name of ['OpenAI','Anthropic','Gemini','Ollama'])expect(settings).toContain('alt="'+name+'"');
 });
});
