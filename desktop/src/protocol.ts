export type Part={kind:string;text:string;language:string};
export type Message={id:number;speaker:string;text:string;parts:Part[];time:string;music?:{name:string;artists:string;cover:string};image?:string};
export type Snapshot={authenticated:boolean;auth?:{cloud:boolean;configured:boolean;busy:boolean;message:string;username:string};view?:string;theme?:string;provider?:string;voiceMode?:string;sections?:Record<string,any>;greeting?:string;account?:string;model?:string;status?:string;notice?:string;busy?:boolean;voice?:string;uptime?:string;event?:string;metrics?:Record<string,number>;music?:{hasTrack:boolean;title:string;artist:string;playing:boolean;cover:string;elapsed:string;total:string;position:number;duration:number;volume:number};messages?:Message[];history?:{id:number;title:string}[]};
export type Command={action:string;value?:unknown};
export const isDesktop=()=> '__TAURI_INTERNALS__' in window;
export function safeSnapshot(value:unknown):Snapshot|null{
  if(!value || typeof value!=='object' || typeof (value as Snapshot).authenticated!=='boolean')return null;
  return value as Snapshot;
}
