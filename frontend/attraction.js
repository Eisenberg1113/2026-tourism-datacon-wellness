import { $, text, api, errorMessage, context, plain } from './app.js';
const query=new URLSearchParams(location.search);
const back=context(query);
if(query.get('course')){back.set('id',query.get('course'));$('back-course').href='/course?'+back;$('back-course').textContent='← 코스 상세로';}
else $('back-course').href='/recommend'+(back.size?'?'+back:'');
async function init(){
  try {
    const id=query.get('id');if(!id)throw new Error('관광지가 선택되지 않았습니다. 코스에서 방문지를 선택해 주세요.');
    const month=query.get('month');
    const detail=await api(`/api/attractions/${encodeURIComponent(id)}`+(month?'?'+new URLSearchParams({month}):''));
    $('attraction-title').textContent=detail.name;document.title=`${detail.name} · 강원 쉼여행`;$('page-status').textContent='분석 시점의 관광지 정보입니다.';
    const body=$('attraction-body');body.replaceChildren(text('p',`${detail.category} · ${detail.indoorOutdoor} · ${detail.wellness?'웰니스 검수 인정':'일반 관광자원'}`,'pill'),text('p',detail.address),text('p',plain(detail.description),'detail-text'),text('h2','분석 기반 추천 이유'),text('p',detail.reason||'이 기준월의 추천 근거가 없습니다.'),text('p',`수집 당시 운영시간: ${plain(detail.openingHours)||'정보 없음'}`),text('p',`수집 당시 휴무: ${plain(detail.closedDays)||'정보 없음'}`),text('p',`분석용 수집일: ${detail.collectedDate} · 출처: ${detail.source}`,'muted'));
    const actions=text('div','','detail-actions');const live=text('button','최신 관광정보 조회');live.type='button';
    live.addEventListener('click',async()=>{
      live.disabled=true;$('live-status').textContent='한국관광공사에서 최신 정보를 조회하고 있습니다…';$('live-body').replaceChildren();
      try {
        const result=await api(`/api/attractions/${encodeURIComponent(id)}/live`);
        $('live-body').replaceChildren(text('h2',result.name||detail.name),text('p',result.address),text('p',plain(result.description),'detail-text'),text('p',`출처: ${result.source} · 조회: ${new Date(result.fetchedAt).toLocaleString('ko-KR')}`,'muted'));
        $('live-status').textContent='최신 기본정보를 불러왔습니다. 운영시간·휴무와 당일 예보를 확인한 결과는 아닙니다.';
      }catch(e){$('live-status').textContent=errorMessage(e);}finally{live.disabled=false;}
    });
    actions.append(live);const map=text('a','지도에서 검색 ↗');map.href='https://map.kakao.com/link/search/'+encodeURIComponent(`${detail.region} ${detail.name}`);map.target='_blank';map.rel='noopener noreferrer';actions.append(map);body.append(actions);
  }catch(e){$('page-status').textContent=errorMessage(e);}
}
init();
