import test from 'node:test';
import assert from 'node:assert/strict';
import {fetchCourseWeather,fetchCourseRoute} from '../m7-live.mjs';
import {loadData} from '../data.mjs';
const course={distanceKm:10,stops:[{latitude:38,longitude:128,visitOrder:1},{latitude:38.1,longitude:128.1,visitOrder:2}]};
const options={enabled:true,timeoutMs:100,todayKst:'2026-03-15'};
test('course detail rejects invalid, unsupported and mismatched dates',async()=>{
 const data=await loadData();const c=data.recommend({region:'인제군',date:'2026-03-15'}).courses[0];
 for(const date of ['bad','2026-03-32','2028-03-15','2027-04-15'])assert.throws(()=>data.course(c.id,date),e=>e.status===400,date);
});
test('missing forecast values cannot become zero-degree sunny forecasts',async()=>{
 const weather=await fetchCourseWeather(course,'2026-03-15',{...options,fetchImpl:async()=>Response.json({daily:{temperature_2m_min:[null],temperature_2m_max:[null]}})});
 assert.equal(weather.status,'unavailable');
});
test('incomplete OSRM response falls back instead of reporting a live route',async()=>{
 const route=await fetchCourseRoute(course,{...options,fetchImpl:async()=>Response.json({code:'Ok',routes:[{}]})});
 assert.equal(route.status,'fallback');assert.equal(route.distanceKm,10);assert.equal(route.durationMin,null);
});
test('external failures preserve fallback and out-of-range weather skips fetch',async()=>{
 const fail={...options,fetchImpl:async()=>{throw new Error('offline');}};
 assert.equal((await fetchCourseWeather(course,'2026-03-15',fail)).reason,'request-failed');
 assert.equal((await fetchCourseRoute(course,fail)).status,'fallback');
 let calls=0;const skip={...options,fetchImpl:async()=>{calls++;throw new Error('must not fetch');}};
 assert.equal((await fetchCourseWeather(course,'2026-03-14',skip)).reason,'past-date');
 assert.equal((await fetchCourseWeather(course,'2026-03-31',skip)).reason,'out-of-range');assert.equal(calls,0);
});
