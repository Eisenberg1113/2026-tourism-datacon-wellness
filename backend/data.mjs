import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { parse } from 'csv-parse/sync';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
export const THEMES = [
  {id:'all',name:'모든 테마'}, {id:'forest',name:'숲과 자연'},
  {id:'relax',name:'온천과 휴식'}, {id:'walk',name:'걷기와 산책'},
];
const WORDS = {forest:/숲|산림|휴양림|자연|수목원/,relax:/온천|찜질|명상|힐링|휴식|스파/,walk:/산책|둘레길|트레킹|탐방|걷기/};
const KOR_WEEKDAY = ['일', '월', '화', '수', '목', '금', '토'];

// 날짜 문자열(YYYY-MM-DD)의 한국 시간 기준 요일을 반환. 서버 타임존에 관계없이
// 항상 KST(+09:00) 기준으로 계산되도록 명시적으로 오프셋을 붙임.
function weekdayOf(dateStr) {
  return KOR_WEEKDAY[new Date(`${dateStr}T00:00:00+09:00`).getDay()];
}

export class HttpError extends Error {
  constructor(status,message) {super(message);this.status=status;}
}
async function csv(path) {
  return parse(await readFile(resolve(ROOT,path),'utf8'),{columns:true,bom:true,skip_empty_lines:true});
}
function unique(rows,key,label) {
  const map=new Map();
  for(const row of rows) {const id=key(row);if(!id||map.has(id))throw new Error(`${label}: missing or duplicate key`);map.set(id,row);}
  return map;
}
const number = v => v===''||v==null ? null : Number.isFinite(Number(v)) ? Number(v) : null;

export async function loadData() {
  const [attractions,scores,stops,summaries,closures]=await Promise.all([
    csv('data/processed/attractions.csv'),csv('scoring/output/attraction_scores_with_reasons.csv'),
    csv('scoring/output/recommended_courses.csv'),csv('scoring/output/recommended_courses_with_reasons.csv'),
    csv('scoring/output/closure_structured.csv'),
  ]);
  const byId=unique(attractions,a=>a.content_id,'Attractions');
  const byScore=unique(scores,s=>`${s.content_id}|${s.month}`,'Scores');
  const byClosure = new Map(closures.map(c => [c.content_id, c]));
  function closedWeekdaysOf(contentId) {
    const c = byClosure.get(contentId);
    if (!c || !c.closedWeekdays) return [];
    return c.closedWeekdays.split(',').filter(Boolean);
  }
  for(const a of attractions) {
    if(!['실내','실외','혼합'].includes(a.final_indoor_outdoor)||!['Y','N'].includes(a.final_wellness_flag))throw new Error('Final review fields missing or invalid');
  }
  for(const s of scores) {
    const a=byId.get(s.content_id);
    if(!a||a.final_indoor_outdoor!==s.final_indoor_outdoor||a.final_wellness_flag!==s.final_wellness_flag)throw new Error('Scores do not match final review');
  }
  unique(stops,s=>`${s.course_id}|${s.visit_order}`,'Course order');
  unique(summaries,s=>s.course_id,'Courses');
  const detail=(id,month)=>{
    const a=byId.get(id);if(!a)throw new HttpError(404,'관광지를 찾을 수 없습니다.');
    const s=byScore.get(`${id}|${month}`);
    return {id:a.content_id,name:a.name,region:a.region,category:a.category_name,
      address:a.address,latitude:number(a.latitude),longitude:number(a.longitude),
      description:a.description,indoorOutdoor:a.final_indoor_outdoor,wellness:a.final_wellness_flag==='Y',
      officialTheme:a.wellness_theme_name||null,openingHours:a.opening_hours||null,closedDays:a.closed_days||null,
      closedWeekdays: closedWeekdaysOf(a.content_id),
      source:a.data_source,collectedDate:a.collected_date,reason:s?.recommend_reason||null,
      score:s?number(s.total_score):null,basis:'historical-analysis',
    };
  };
  const courses=summaries.map(s=>{
    const list=stops.filter(p=>p.course_id===s.course_id).sort((a,b)=>Number(a.visit_order)-Number(b.visit_order));
    if(list.length!==Number(s.stops)||list.some((p,i)=>Number(p.visit_order)!==i+1||!byId.has(p.content_id)||!byScore.has(`${p.content_id}|${s.month}`)))throw new Error('Invalid course references');
    const themes=Object.entries(WORDS).filter(([,regex])=>list.some(p=>{
      const a=byId.get(p.content_id);
      return a.final_wellness_flag==='Y'&&regex.test([a.name,a.description,a.wellness_theme_name].join(' '));
    })).map(([key])=>key);
    return {id:s.course_id,region:s.region,month:s.month,score:number(s.avg_score),distanceKm:number(s.total_distance_km),
      reason:s.course_reason,themes,stops:list.map(p=>({...detail(p.content_id,s.month),visitOrder:Number(p.visit_order)}))};
  });
  const months=[...new Set(scores.map(s=>s.month))].sort();
  const regions=['인제군','고성군','영월군','평창군'];
  return {detail,course(id,date){
    const result=courses.find(c=>c.id===id);
    if(!result)throw new HttpError(404,'코스를 찾을 수 없습니다.');
    if(!date)return result;
    const targetWeekday=weekdayOf(date);
    const stopsWithWarning=result.stops.map(s=>({...s,closedOnDate:s.closedWeekdays.includes(targetWeekday)}));
    return {...result,stops:stopsWithWarning,hasClosureWarning:stopsWithWarning.some(s=>s.closedOnDate)};
  },has:id=>byId.has(id),options:{regions,months,themes:THEMES},recommend(query){
    const {region,date,theme='all'}=query;
    if(!regions.includes(region))throw new HttpError(400,'여행 지역을 선택해 주세요.');
    if(!/^\d{4}-\d{2}-\d{2}$/.test(date||'')||Number.isNaN(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date)throw new HttpError(400,'올바른 여행 날짜를 입력해 주세요.');
    const month=date.slice(0,7);
    if(!months.includes(month))throw new HttpError(400,'현재 분석 결과는 2026년 3월과 4월만 지원합니다.');
    if(!THEMES.some(t=>t.id===theme))throw new HttpError(400,'올바른 테마를 선택해 주세요.');
    const filtered=courses.filter(c=>c.region===region&&c.month===month&&(theme==='all'||c.themes.includes(theme)));
    const targetWeekday=weekdayOf(date);
    const withClosureInfo=filtered.map(c=>{
      const stopsWithWarning=c.stops.map(s=>({...s,closedOnDate:s.closedWeekdays.includes(targetWeekday)}));
      return {...c,stops:stopsWithWarning,hasClosureWarning:stopsWithWarning.some(s=>s.closedOnDate)};
    });
    return {basis:'historical-analysis',date,month,courses:withClosureInfo,
      notice:'월별 과거 분석에 기반한 코스입니다. 당일 예보·실제 주행시간을 반영한 결과는 아닙니다. 방문일 기준 정기휴무는 반영했으나, 계절 한정·임시 휴무는 별도 확인이 필요합니다.'};
  }};
}
