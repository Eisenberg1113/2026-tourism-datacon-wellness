import { text, link } from './app.js';

export function renderCourseMap(box,course,back,list){
  const section=document.createElement('section');
  const heading=text('h2','지도에서 보는 방문 순서');
  const note=text('p',course.route?.status==='live'?'번호는 방문 순서이며 선은 실제 도로 경로입니다.':'번호는 방문 순서이며 점선은 직선 연결입니다. 도로 경로를 불러오지 못한 경우입니다.','muted');
  const status=text('p','','muted');status.setAttribute('role','status');
  const container=document.createElement('div');container.className='course-map';container.setAttribute('aria-label','코스 방문지 지도');
  section.append(heading,note,status,container);box.insertBefore(section,list.previousElementSibling);
  const stops=course.stops.filter(s=>Number.isFinite(s.latitude)&&Number.isFinite(s.longitude)&&Math.abs(s.latitude)<=90&&Math.abs(s.longitude)<=180);
  if(!stops.length||!window.L){container.hidden=true;status.textContent='지도를 표시할 수 없습니다. 아래 방문지 목록을 이용해 주세요.';return;}
  if(stops.length!==course.stops.length)status.textContent='좌표가 없는 방문지는 지도에서 제외했습니다. 전체 순서는 아래 목록에서 확인하세요.';
  const L=window.L;
  const map=L.map(container,{scrollWheelZoom:false});
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
    maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).on('tileerror',()=>{status.textContent='배경 지도를 불러오지 못했습니다. 방문지 목록과 관광지 상세의 지도 링크를 이용해 주세요.';}).addTo(map);
  const points=stops.map(s=>[s.latitude,s.longitude]);
  const routePoints=course.route?.status==='live'&&course.route.geometry?.length?course.route.geometry:null;
  if(routePoints)L.polyline(routePoints,{color:'#234f40',weight:4,opacity:.9}).addTo(map);
  else if(stops.length===course.stops.length)L.polyline(points,{color:'#234f40',weight:3,dashArray:'7 8'}).addTo(map);
  stops.forEach(stop=>{
    const popup=document.createElement('div');
    const params=new URLSearchParams(back);params.set('id',stop.id);params.set('month',course.month);params.set('course',course.id);
    popup.append(text('strong',`${stop.visitOrder}. ${stop.name}`),text('p',stop.address),link('관광지 상세 보기','/attraction',params));
    L.marker([stop.latitude,stop.longitude],{title:`${stop.visitOrder}. ${stop.name}`,alt:`${stop.visitOrder}. ${stop.name}`,icon:L.divIcon({className:'course-marker',html:String(stop.visitOrder),iconSize:[34,34],iconAnchor:[17,17]})}).addTo(map).bindPopup(popup,{maxWidth:Math.max(140,Math.min(280,container.clientWidth-70))});
  });
  const fit=()=>map.fitBounds(L.latLngBounds(routePoints||points),{padding:[35,35],maxZoom:14});
  fit();
  const reset=text('button','전체 코스 보기','secondary');reset.type='button';reset.addEventListener('click',fit);section.append(reset);
}
