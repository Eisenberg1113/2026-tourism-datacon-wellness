import test from 'node:test';
import assert from 'node:assert/strict';
import { createApp } from '../server.mjs';

test('every homepage slide is served as an image, including the replacement PNG',async()=>{
  await withApp(async base=>{
    const html=await (await fetch(base+'/')).text();
    const sources=[...html.matchAll(/<img\b[^>]*src="([^"]+)"/g)].map(match=>match[1]);
    assert.equal(sources.length,6);
    assert.equal(sources[0],'/assets/yeongnangho-spring-official.png');
    for(const source of sources){
      const response=await fetch(base+source);
      assert.equal(response.status,200,source);
      assert.match(response.headers.get('content-type'),/^image\//);
      const bytes=new Uint8Array(await response.arrayBuffer());
      assert.ok(bytes.length>1000);
      if(source.endsWith('.png'))assert.deepEqual([...bytes.slice(0,8)],[137,80,78,71,13,10,26,10]);
    }
  });
});

test('eight regions are selectable and expansion regions report preparing without invented courses',async()=>{
  await withApp(async base=>{
    const options=await (await fetch(base+'/api/options')).json();
    assert.equal(options.regions.length,8);
    assert.deepEqual(options.pendingRegions,['강릉시','속초시','양양군','동해시']);
    for(const region of options.pendingRegions){
      const response=await fetch(base+'/api/recommendations?'+new URLSearchParams({region,date:'2027-03-15',theme:'all'}));
      assert.equal(response.status,200);
      const result=await response.json();
      assert.equal(result.availability,'preparing');assert.equal(result.month,null);
      assert.deepEqual(result.courses,[]);assert.ok(result.notice.includes(region));
    }
  });
});

async function withApp(fn, options = {}) {
  const server = await createApp({liveM7:false,...options});
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  try { await fn(base); } finally { await new Promise(resolve => server.close(resolve)); }
}

test('real data: region and month filter preserves existing course count and order', async () => {
  await withApp(async base => {
    const meta = await (await fetch(base + '/api/options')).json();
    assert.deepEqual(meta.months, ['2026-03', '2026-04']);
    for (const month of meta.months) for (const [region, count] of [['고성군', 3], ['인제군', 3], ['영월군', 3], ['평창군', 3]]) {
      const date = month + '-15';
      const response = await fetch(base + '/api/recommendations?' + new URLSearchParams({region, date, theme:'all'}));
      assert.equal(response.status, 200);
      const result = await response.json();
      assert.equal(result.courses.length, count);
      assert.equal(result.basis, 'historical-analysis');
      for (const course of result.courses) {
        assert.equal(course.region, region);
        assert.equal(course.month, month);
        assert.deepEqual(course.stops.map(s => s.visitOrder), [1,2,3]);
        assert.ok(course.reason);
        assert.equal(typeof course.hasClosureWarning, 'boolean');
        for(const stop of course.stops){
          assert.ok(Number.isFinite(stop.latitude));assert.ok(Number.isFinite(stop.longitude));
          assert.equal(typeof stop.closedOnDate, 'boolean');
          assert.ok(Array.isArray(stop.closedWeekdays));
          assert.doesNotMatch(stop.name,/캠핑|캠프|글램핑|리조트|펜션|콘도/);
        }
        const detail=await (await fetch(base+'/api/courses/'+encodeURIComponent(course.id)+'?date='+encodeURIComponent(date))).json();
        assert.deepEqual(detail,course);
      }
    }
  });
});

test('invalid dates and region/theme are rejected, not silently remapped', async () => {
  await withApp(async base => {
    for (const patch of [{date:'2026-09-13'}, {date:'2026-04-31'}, {date:''}, {region:'서울'}, {theme:'bad'}]) {
      const q = new URLSearchParams({region:'평창군',date:'2026-03-15',theme:'all',...patch});
      assert.equal((await fetch(base+'/api/recommendations?'+q)).status,400);
    }
  });
});

test('detail uses final review and unknown ID returns 404', async () => {
  await withApp(async base => {
    const result = await (await fetch(base+'/api/recommendations?'+new URLSearchParams({region:'평창군',date:'2026-04-15',theme:'all'}))).json();
    const id = result.courses[0].stops[0].id;
    const detail = await (await fetch(base+'/api/attractions/'+id+'?month=2026-04')).json();
    assert.equal(detail.id,id);
    assert.ok(['실내','실외','혼합'].includes(detail.indoorOutdoor));
    assert.ok(detail.reason);
    assert.equal('final_review_note' in detail,false);
    assert.equal((await fetch(base+'/api/attractions/unknown')).status,404);
    assert.equal((await fetch(base+'/api/attractions/'+id+'/live')).status,503);
  }, {apiKey:''});
});

test('theme filters existing courses; no invented courses', async () => {
  await withApp(async base => {
    const get = async theme => (await fetch(base+'/api/recommendations?'+new URLSearchParams({region:'평창군',date:'2026-03-15',theme}))).json();
    const all = await get('all');
    const filtered = await get('forest');
    assert.ok(filtered.courses.every(c => c.themes.includes('forest') && all.courses.some(a => a.id===c.id)));
  });
});

test('static frontend served; internal files blocked; write methods rejected', async () => {
  await withApp(async base => {
    const home=await (await fetch(base+'/')).text();
    assert.ok(!home.includes('id="search-form"'));
    assert.match(await (await fetch(base+'/recommend')).text(),/search-form/);
    assert.equal((await fetch(base+'/app.js')).status,200);
    for(const path of ['/.env','/data/processed/review_queue.csv','/backend/data.mjs'])assert.equal((await fetch(base+path)).status,404);
    assert.equal((await fetch(base+'/api/options',{method:'POST'})).status,405);
  });
});

test('separate pages support direct loading and course deep links', async () => {
  await withApp(async base => {
    for(const route of ['/','/recommend','/course?id=test','/attraction?id=628661','/criteria']) {
      const response=await fetch(base+route);
      assert.equal(response.status,200);
      assert.match(response.headers.get('content-type'),/text\/html/);
    }
    const date='2026-03-15';
    const list=await (await fetch(base+'/api/recommendations?'+new URLSearchParams({region:'인제군',date,theme:'all'}))).json();
    const id=list.courses[0].id;
    const response=await fetch(base+'/api/courses/'+encodeURIComponent(id)+'?date='+encodeURIComponent(date));
    assert.equal(response.status,200);
    assert.deepEqual(await response.json(),list.courses[0]);
    assert.equal((await fetch(base+'/api/courses/missing')).status,404);
    const noDate=await (await fetch(base+'/api/courses/'+encodeURIComponent(id))).json();
    assert.equal('closedOnDate' in noDate.stops[0],false);
  });
});

test('TourAPI success is normalized and key never returned; upstream failure is sanitized', async () => {
  const key='private-test-key';
  await withApp(async base => {
    const response=await fetch(base+'/api/attractions/628661/live');
    assert.equal(response.status,200);
    const text=await response.text();
    assert.ok(text.includes('최신 식당명'));
    assert.ok(!text.includes(key));
  }, {apiKey:key, fetchImpl:async url => {
    assert.equal(new URL(url).searchParams.get('serviceKey'),key);
    return new Response(JSON.stringify({response:{header:{resultCode:'0000'},body:{items:{item:[{title:'최신 식당명',overview:'설명',addr1:'주소'}]}}}}));
  }});
  await withApp(async base => {
    const response=await fetch(base+'/api/attractions/628661/live');
    assert.equal(response.status,502);
    assert.ok(!(await response.text()).includes(key));
  },{apiKey:key,fetchImpl:async()=>{throw new Error(key);}});
});

test('M7 live weather and road route are attached when enabled', async () => {
  const fetchImpl=async url => {
    const parsed=new URL(url);
    if(parsed.hostname==='api.open-meteo.com') {
      assert.equal(parsed.searchParams.get('start_date'),'2026-03-15');
      return new Response(JSON.stringify({daily:{
        weather_code:[3],
        temperature_2m_min:[4.2],
        temperature_2m_max:[14.8],
        precipitation_sum:[0.4],
        precipitation_probability_max:[35],
        wind_speed_10m_max:[12.1],
      }}));
    }
    if(parsed.hostname==='router.project-osrm.org') {
      return new Response(JSON.stringify({code:'Ok',routes:[{
        distance:12345,
        duration:2345,
        legs:[{distance:4567,duration:900},{distance:7778,duration:1445}],
        geometry:{coordinates:[[128.3697,38.0764],[128.3193,38.0347],[128.3409,38.119]]},
      }]}));
    }
    throw new Error('unexpected external request: '+url);
  };
  await withApp(async base => {
    const q=new URLSearchParams({region:'인제군',date:'2026-03-15',theme:'all'});
    const result=await (await fetch(base+'/api/recommendations?'+q)).json();
    const course=result.courses[0];
    assert.equal(course.weather.status,'live');
    assert.equal(course.weather.temperatureMaxC,14.8);
    assert.match(course.weather.message,/야외|비/);
    assert.equal(course.route.status,'live');
    assert.equal(course.route.distanceKm,12.35);
    assert.equal(course.route.durationMin,39);
    assert.equal(course.route.legs.length,2);
    assert.deepEqual(course.route.geometry[0],[38.0764,128.3697]);
    const detail=await (await fetch(base+'/api/courses/'+encodeURIComponent(course.id)+'?date=2026-03-15')).json();
    assert.equal(detail.weather.status,'live');
    assert.equal(detail.route.status,'live');
  }, {liveM7:true,todayKst:'2026-03-15',fetchImpl});
});

test('2027 dates reuse 2026 analysis but closures follow actual travel weekday', async()=>{
  await withApp(async base=>{
    const get=async date=>(await fetch(base+'/api/recommendations?'+new URLSearchParams({region:'인제군',date,theme:'all'}))).json();
    const old=await get('2026-03-15');
    const next=await get('2027-03-15');
    assert.equal(next.date,'2027-03-15');assert.equal(next.month,'2026-03');
    assert.deepEqual(next.courses.map(c=>[c.id,c.score]),old.courses.map(c=>[c.id,c.score]));
    for(const c of next.courses){
      for(const s of c.stops)assert.equal(s.closedOnDate,s.closedWeekdays.includes('월'));
      const detail=await (await fetch(base+'/api/courses/'+encodeURIComponent(c.id)+'?date=2027-03-15')).json();
      assert.deepEqual(detail,c);
    }
    assert.equal((await get('2027-04-30')).month,'2026-04');
    for(const date of ['2027-02-28','2027-05-01','2027-04-31','2028-03-15'])
      assert.equal((await fetch(base+'/api/recommendations?'+new URLSearchParams({region:'인제군',date}))).status,400);
  });
});
