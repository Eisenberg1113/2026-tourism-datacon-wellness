import { fetchLiveDetail } from './tourapi.mjs';

// Never print the request URL or authentication key.
try {
  const result=await fetchLiveDetail('628661',{apiKey:process.env.TOURAPI_SERVICE_KEY});
  console.log(JSON.stringify({status:'ok',id:result.id,name:result.name,
    hasAddress:Boolean(result.address),hasDescription:Boolean(result.description),
    fetchedAt:result.fetchedAt},null,2));
} catch(error) {
  console.error(error.status?`${error.status}: ${error.message}`:'TourAPI 확인에 실패했습니다.');
  process.exitCode=1;
}
