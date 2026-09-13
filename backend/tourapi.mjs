import { HttpError } from './data.mjs';

export async function fetchLiveDetail(id,{apiKey,fetchImpl=fetch}) {
  if(!apiKey||apiKey.includes('여기에_'))throw new HttpError(503,'TourAPI 키가 설정되지 않았습니다. 서버의 .env 설정이 필요합니다.');
  const url=new URL('https://apis.data.go.kr/B551011/KorService2/detailCommon2');
  url.search=new URLSearchParams({serviceKey:apiKey,MobileOS:'ETC',MobileApp:'GangwonWellness',_type:'json',contentId:id});
  try {
    const response=await fetchImpl(url,{signal:AbortSignal.timeout(8000)});
    if(!response.ok)throw new Error('upstream');
    const body=await response.json();
    if(!['0000','0'].includes(String(body.response?.header?.resultCode)))throw new Error('result');
    const items=body.response?.body?.items?.item;
    const item=Array.isArray(items)?items[0]:items;
    if(!item)throw new HttpError(404,'TourAPI에서 최신 관광지 정보를 찾지 못했습니다.');
    return {id,name:item.title||null,address:[item.addr1,item.addr2].filter(Boolean).join(' '),description:item.overview||null,
      source:'ⓒ한국관광공사',basis:'live-tourapi',fetchedAt:new Date().toISOString()};
  } catch(error) {
    if(error instanceof HttpError)throw error;
    throw new HttpError(502,'최신 정보 조회에 실패했습니다. 잠시 후 다시 시도해 주세요.');
  }
}
