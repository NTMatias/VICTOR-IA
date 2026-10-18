import {Monitor} from 'lucide-react';
const assets=import.meta.glob('./assets/brands/*.svg',{eager:true,query:'?url',import:'default'}) as Record<string,string>;
const aliases:Record<string,string>={gmail:'google-gmail',drive:'google-drive',calendar:'googlecalendar',contacts:'googlecontacts',keep:'googlekeep',tasks:'googletasks',codex:'openai',claude:'anthropic'};
export default function BrandLogo({name,className='',decorative=false}:{name:string;className?:string;decorative?:boolean}){
 const key=aliases[name.toLowerCase()]||name.toLowerCase();const source=assets['./assets/brands/'+key+'.svg'];
 return source?<img className={'brand-logo '+className} src={source} alt={decorative?'':name} aria-hidden={decorative||undefined} draggable={false}/>:<Monitor className={'brand-logo '+className} aria-label={decorative?undefined:name} aria-hidden={decorative||undefined}/>;
}
