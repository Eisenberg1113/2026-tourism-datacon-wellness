import { $, text, api, errorMessage, context, link } from './app.js';
let sequence=0;
let pendingRegions=[];
function regionNotice(){
  const preparing=pendingRegions.includes($('region').value);
  $('region-help').textContent=preparing?`${$('region').value}은 추천 코스를 준비 중입니다. 현재는 기존 4개 지역의 코스를 이용할 수 있어요.`:'선택한 지역의 추천 코스를 찾아보세요.';
}

function closureBadge(label='방문일 휴무 주의'){
  const badge=text('span',label,'warning-badge');
  badge.title='선택한 날짜에 정기휴무로 판정된 방문지가 포함되어 있습니다.';
  return badge;
}
function routeLabel(course){
  return course.route?.status==='live' ? `실도로 ${course.route.distanceKm}km · 약 ${course.route.durationMin}분` : `직선거리 ${course.distanceKm}km`;
}
function weatherLabel(weather){
  if(weather?.status==='live')return `예보 ${weather.temperatureMinC}~${weather.temperatureMaxC}℃ · 강수확률 ${weather.precipitationProbabilityMax}%`;
  return '실시간 예보 미반영';
}

async function search(query,{push=false,focus=false}={}){
  const version=++sequence;
  $('search').disabled=true;$('status').textContent='추천 코스를 찾고 있습니다…';$('results').hidden=true;
  if(push)history.pushState(null,'','/recommend?'+query);
  try {
    const result=await api('/api/recommendations?'+query);
    if(version!==sequence)return;
    $('results').hidden=false;$('result-count').textContent=`${result.courses.length}개 코스`;$('result-note').textContent=result.notice;
    $('course-list').replaceChildren();
    if(!result.courses.length){
      const empty=text('div','','empty');
      empty.append(text('h3',result.availability==='preparing'?'새로운 쉼을 준비하고 있어요':'조건에 맞는 코스가 없어요'));
      empty.append(text('p',result.availability==='preparing'?result.notice:'다른 테마나 지역을 선택해 주세요.'));
      if(result.availability==='preparing')empty.append(link('추천 가능한 지역 둘러보기 →','/',new URLSearchParams()));
      $('course-list').append(empty);
    }
    result.courses.forEach((course,index)=>{
      const card=text('article','','card');
      card.append(text('span',`COURSE ${String(index+1).padStart(2,'0')} · ${course.region}`,'eyebrow'),text('h3',`${course.stops[0].name}에서 시작하는 하루`),text('p',course.stops.map(s=>s.name).join(' → ')),text('p',`평균 ${course.score.toFixed(2)}점 · ${course.stops.length}곳 · ${routeLabel(course)}`,'score'),text('p',weatherLabel(course.weather),'score'));
      if(course.hasClosureWarning)card.append(closureBadge(`정기휴무 ${course.stops.filter(s=>s.closedOnDate).length}곳`));
      const next=context(query);next.set('id',course.id);card.append(link('코스 자세히 보기 →','/course',next));$('course-list').append(card);
    });
    $('status').textContent=result.availability==='preparing'?'선택한 지역은 코스 준비 중입니다.':result.courses.length?`${result.courses.length}개 코스를 찾았습니다. 지역과 테마에 따라 3개 미만일 수 있습니다.`:'조건에 맞는 코스가 없습니다.';
    if(focus)$('results-title').focus();
  }catch(e){if(version===sequence)$('status').textContent=errorMessage(e);}finally{if(version===sequence)$('search').disabled=false;}
}
function restore(){
  const query=context(new URLSearchParams(location.search));
  $('region').value=query.get('region')||'인제군';$('date').value=query.has('date')?query.get('date'):'2026-03-15';$('theme').value=query.get('theme')||'all';
  regionNotice();
  if(query.has('date'))return search(query);
  sequence++;$('search').disabled=false;$('results').hidden=true;$('status').textContent='조건을 선택하고 코스를 찾아보세요.';
}
async function init(){
  $('retry-options').hidden=true;
  try {
    const options=await api('/api/options');
    pendingRegions=options.pendingRegions||[];
    $('region').replaceChildren(...options.regions.map(region=>new Option(region+(pendingRegions.includes(region)?' · 코스 준비 중':''),region)));
    $('theme').replaceChildren(...options.themes.map(theme=>new Option(theme.name,theme.id)));
    $('region').disabled=$('theme').disabled=$('search').disabled=false;
    $('config-status').textContent=options.liveConfigured?'관광지 상세에서 TourAPI 최신 정보를 조회할 수 있습니다.':'분석 데이터 조회 가능 · 최신 정보 조회는 서버의 TourAPI 키 설정이 필요합니다.';
    await restore();
  }catch(e){$('status').textContent=errorMessage(e);$('retry-options').hidden=false;}
}
$('retry-options').addEventListener('click',init);
$('region').addEventListener('change',()=>{
  sequence++;$('results').hidden=true;$('search').disabled=false;
  $('status').textContent='지역을 변경했습니다. 선택한 조건으로 다시 조회해 주세요.';regionNotice();
});
$('date').addEventListener('input',()=>{
  const value=$('date').value;
  $('date').setCustomValidity(value&&!/^202[67]-(03|04)-/.test(value)?'2026년 또는 2027년의 3~4월을 선택해 주세요.':'');
});
$('search-form').addEventListener('submit',event=>{
  event.preventDefault();search(new URLSearchParams(new FormData(event.currentTarget)),{push:true,focus:true});
});
window.addEventListener('popstate',restore);
init();
