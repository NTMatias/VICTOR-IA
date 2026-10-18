import {describe,it,expect} from 'vitest';
import {safeSnapshot} from './protocol';
describe('protocol snapshots',()=>{
 it('rejects malformed messages',()=>{for(const value of [null,[],{},'html',false,{authenticated:'yes'}])expect(safeSnapshot(value)).toBeNull();});
 it('accepts explicit locked snapshots',()=>expect(safeSnapshot({authenticated:false,messages:[]})).toEqual({authenticated:false,messages:[]}));
});
