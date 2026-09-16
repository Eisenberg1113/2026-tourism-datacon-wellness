import { renderCourseMap } from './course-map.js';
import { $, text, api, errorMessage, context, link } from './app.js';
const query=new URLSearchParams(location.search);
const back=context(query);
$('back-results').href='/recommend'+(back.size?'?'+back:'');
async function init(){
  try {
    const id=query.get('id');if(!id)throw new Error('코스가 선택되지 않았습니다. 추천 페이지에서 코스를 선택해 주세요.');
    const course=await api('/api/courses/'+encodeURIComponent(id)+(back.has('date')?'?'+new URLSearchParams({date:back.get('date')}):''));
    if(!back.has('region'))back.set('region',course.region);
    if(!back.has('date'))back.set('date',course.month+'-15');
    if(!back.has('theme'))back.set('theme','all');
    $('back-results').href='/recommend?'+back;
    $('course-title').textContent=`${course.region} · ${course.stops[0].name}에서 시작하는 하루`;
    document.title=`${course.region} 코스 상세 · 강원 쉼여행`;
    $('page-status').textContent=`여행일 ${back.get('date')} · ${course.month} 분석 기준 · ${course.stops.length}곳 · 평균 ${course.score.toFixed(2)}점 · 직선거리 ${course.distanceKm}km`;
    const box=$('course-detail');box.hidden=false;box.replaceChildren(text('h2','이 코스를 추천하는 이유'),text('p',course.reason),text('p','아래 정보는 분석 시점 기준입니다. 실제 주행시간·운영 여부는 방문 전에 확인해 주세요.','muted'),text('h2','방문 순서'));
    const list=text('ol','','stops');
    course.stops.forEach(stop=>{
      const item=document.createElement('li');item.append(text('strong',stop.name),text('p',`${stop.category} · ${stop.indoorOutdoor}${stop.wellness?' · 웰니스 검수 인정':''}`,'muted'),text('p',stop.address));
      const next=new URLSearchParams(back);next.set('id',stop.id);next.set('month',course.month);next.set('course',course.id);
      item.append(link('관광지 상세 보기','/attraction',next,'button-link secondary'));list.append(item);
    });box.append(list);
    renderCourseMap(box,course,back,list);
  }catch(e){$('page-status').textContent=errorMessage(e);}
}
init();
