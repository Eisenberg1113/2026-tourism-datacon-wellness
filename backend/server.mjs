import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { loadData, HttpError } from './data.mjs';
import { fetchLiveDetail } from './tourapi.mjs';
import { enrichCourse, enrichRecommendation } from './m7-live.mjs';

const assets=new Map([
  ...['index','recommend','course','attraction','criteria'].map(page=>[page==='index'?'/':'/'+page,[page+'.html','text/html; charset=utf-8']]),
  ...['app','recommend','course','attraction','home','course-map'].map(script=>['/'+script+'.js',[script+'.js','text/javascript; charset=utf-8']]),
  ...[1,2,3,4,5,6].map(n=>['/assets/landscape-'+n+'.jpg',['assets/landscape-'+n+'.jpg','image/jpeg']]),
  ['/assets/yeongnangho-sokcho.jpg',['assets/yeongnangho-sokcho.jpg','image/jpeg']],
  ['/assets/yeongnangho-spring-official.png',['assets/yeongnangho-spring-official.png','image/png']],
  ['/vendor/leaflet.js',['../node_modules/leaflet/dist/leaflet.js','text/javascript; charset=utf-8']],
  ['/vendor/leaflet.css',['../node_modules/leaflet/dist/leaflet.css','text/css; charset=utf-8']],
  ['/style.css',['style.css','text/css; charset=utf-8']],
]);
export async function createApp({
  apiKey=process.env.TOURAPI_SERVICE_KEY||'',
  fetchImpl=fetch,
  liveM7=process.env.ENABLE_LIVE_M7 !== '0',
  liveTimeoutMs=Number(process.env.LIVE_M7_TIMEOUT_MS || 3500),
  todayKst,
}={}) {
  const data=await loadData();
  const liveOptions={enabled:liveM7,fetchImpl,timeoutMs:liveTimeoutMs,todayKst};
  return createServer(async(req,res)=>{
    res.setHeader('X-Content-Type-Options','nosniff');
    res.setHeader('Referrer-Policy','strict-origin-when-cross-origin');
    res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: https://tile.openstreetmap.org; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'");
    const json=(status,value)=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'});res.end(JSON.stringify(value));};
    try {
      if(req.method!=='GET')throw new HttpError(405,'지원하지 않는 요청 방식입니다.');
      const url=new URL(req.url,'http://localhost');
      if(url.pathname==='/api/options')return json(200,{...data.options,liveConfigured:Boolean(apiKey&&!apiKey.includes('여기에_')),liveM7Configured:liveM7});
      if(url.pathname==='/api/recommendations')return json(200,await enrichRecommendation(data.recommend(Object.fromEntries(url.searchParams)),liveOptions));
      const courseMatch=url.pathname.match(/^\/api\/courses\/([^/]+)$/);
      if(courseMatch) {
        const date=url.searchParams.get('date')||undefined;
        return json(200,await enrichCourse(data.course(decodeURIComponent(courseMatch[1]),date),date,liveOptions));
      }
      const match=url.pathname.match(/^\/api\/attractions\/([^/]+)(\/live)?$/);
      if(match) {
        const id=decodeURIComponent(match[1]);
        if(!data.has(id))throw new HttpError(404,'관광지를 찾을 수 없습니다.');
        if(match[2])return json(200,await fetchLiveDetail(id,{apiKey,fetchImpl}));
        const month=url.searchParams.get('month');
        if(month&&!data.options.months.includes(month))throw new HttpError(400,'지원하지 않는 분석 기준월입니다.');
        return json(200,data.detail(id,month));
      }
      const asset=assets.get(url.pathname);
      if(!asset)throw new HttpError(404,'페이지를 찾을 수 없습니다.');
      const content=await readFile(new URL('../frontend/'+asset[0],import.meta.url));
      res.writeHead(200,{'Content-Type':asset[1]});res.end(content);
    } catch(error) {json(error.status||500,{error:error.status?error.message:'서버에서 요청을 처리하지 못했습니다.'});}
  });
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href) {
  const server=await createApp();
  const port=Number(process.env.PORT||3000);
  server.listen(port,process.env.HOST||'127.0.0.1',()=>console.log(`강원 쉼여행: http://localhost:${port}`));
}
