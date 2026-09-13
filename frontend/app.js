export const $ = id => document.getElementById(id);
export const text=(tag,value,className)=>{const el=document.createElement(tag);el.textContent=value;if(className)el.className=className;return el;};
export async function api(path){const response=await fetch(path,{signal:AbortSignal.timeout(12000)});const body=await response.json();if(!response.ok)throw new Error(body.error||'요청에 실패했습니다.');return body;}
export const errorMessage=e=>e.name==='TimeoutError'?'응답이 지연되고 있습니다. 다시 시도해 주세요.':e.message==='Failed to fetch'?'서버에 연결하지 못했습니다. 연결 상태를 확인해 주세요.':e.message;
export function plain(value){const doc=new DOMParser().parseFromString(value||'','text/html');return doc.body.textContent||'';}
export function context(params){const result=new URLSearchParams();for(const key of ['region','date','theme'])if(params.has(key))result.set(key,params.get(key));return result;}
export function link(label,path,params,className='button-link'){const el=text('a',label,className);el.href=path+(params?.size?'?'+params:'');return el;}
