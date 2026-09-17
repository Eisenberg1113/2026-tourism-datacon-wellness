import { renderCourseMap } from './course-map.js';
import { $, text, api, errorMessage, context, link, plain } from './app.js';
const query=new URLSearchParams(location.search);
const back=context(query);
$('back-results').href='/recommend'+(back.size?'?'+back:'');

function closureBadge(label='방문일 휴무 주의'){
  const badge=text('span',label,'warning-badge');
  badge.title='선택한 날짜에 정기휴무로 판정된 방문지입니다.';
  return badge;
}
function routeLabel(course){
  return course.route?.status==='live' ? `실도로 ${course.route.distanceKm}km · 약 ${course.route.durationMin}분` : `직선거리 ${course.distanceKm}km`;
}
function liveSummary(course){
  const wrap=text('div','','live-summary');
  const weather=course.weather;
  const route=course.route;
  const weatherText=weather?.status==='live'
    ? `실시간 예보: ${weather.temperatureMinC}~${weather.temperatureMaxC}℃ · 강수확률 ${weather.precipitationProbabilityMax}% · ${weather.message}`
    : `실시간 예보: ${weather?.message || '조회 결과가 없습니다.'}`;
  const routeText=route?.status==='live'
    ? `실제 이동시간: 도로 ${route.distanceKm}km · 약 ${route.durationMin}분`
    : `실제 이동시간: ${route?.message || '조회 결과가 없습니다.'}`;
  wrap.append(text('p',weatherText),text('p',routeText));
  return wrap;
}

async function init(){
  try {
    const id=query.get('id');if(!id)throw new Error('코스가 선택되지 않았습니다. 추천 페이지에서 코스를 선택해 주세요.');
    const courseQuery=new URLSearchParams();if(query.has('date'))courseQuery.set('date',query.get('date'));
    const course=await api('/api/courses/'+encodeURIComponent(id)+(courseQuery.size?'?'+courseQuery:''));
    if(!back.has('region'))back.set('region',course.region);
    if(!back.has('date'))back.set('date',course.month+'-15');
    if(!back.has('theme'))back.set('theme','all');
    $('back-results').href='/recommend?'+back;
    $('course-title').textContent=`${course.region} · ${course.stops[0].name}에서 시작하는 하루`;
    document.title=`${course.region} 코스 상세 · 강원 쉼여행`;
    $('page-status').textContent=`여행일 ${back.get('date')} · ${course.month} 분석 기준 · ${course.stops.length}곳 · 평균 ${course.score.toFixed(2)}점 · ${routeLabel(course)}`;
    const box=$('course-detail');box.hidden=false;box.replaceChildren(text('h2','이 코스를 추천하는 이유'),text('p',course.reason),text('p','아래 정보는 분석 시점과 외부 API 조회 결과를 함께 보여줍니다. 실제 운영 여부는 방문 전에 확인해 주세요.','muted'),text('h2','방문 순서'));
    box.insertBefore(liveSummary(course),box.children[2]);
    if(course.hasClosureWarning)box.insertBefore(text('p','선택한 날짜에 정기휴무로 표시된 방문지가 있습니다. 임시 휴무와 계절 한정 휴무는 방문 전 별도 확인이 필요합니다.','warning-note'),box.children[2]);
    const list=text('ol','','stops');
    course.stops.forEach(stop=>{
      const item=document.createElement('li');
      const head=text('div','','stop-heading');head.append(text('strong',stop.name));if(stop.closedOnDate)head.append(closureBadge());
      item.append(head,text('p',`${stop.category} · ${stop.indoorOutdoor}${stop.wellness?' · 웰니스 검수 인정':''}`,'muted'),text('p',stop.address));
      if(stop.closedOnDate)item.append(text('p',`수집 당시 휴무: ${plain(stop.closedDays)||stop.closedWeekdays.map(d=>d+'요일').join(', ')}`,'closure-note'));
      const next=new URLSearchParams(back);next.set('id',stop.id);next.set('month',course.month);next.set('course',course.id);
      item.append(link('관광지 상세 보기','/attraction',next,'button-link secondary'));list.append(item);
    });box.append(list);
    renderCourseMap(box,course,back,list);
  }catch(e){$('page-status').textContent=errorMessage(e);}
}
init();
