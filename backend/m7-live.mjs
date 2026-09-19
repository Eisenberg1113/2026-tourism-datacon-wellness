import { HttpError } from './data.mjs';

const OPEN_METEO_URL = 'https://api.open-meteo.com/v1/forecast';
const OSRM_URL = 'https://router.project-osrm.org/route/v1/driving/';
const SEOUL_TZ = 'Asia/Seoul';

function kstToday(now = new Date()) {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: SEOUL_TZ,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(now);
}

function addDays(dateStr, days) {
  const date = new Date(`${dateStr}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

function centroid(stops) {
  const points = stops.filter(s => Number.isFinite(s.latitude) && Number.isFinite(s.longitude));
  if (!points.length) return null;
  return {
    latitude: points.reduce((sum, s) => sum + s.latitude, 0) / points.length,
    longitude: points.reduce((sum, s) => sum + s.longitude, 0) / points.length,
  };
}

function unavailableWeather(date, reason, message) {
  return {status: 'unavailable', date, source: 'Open-Meteo forecast', reason, message};
}

function routeFallback(course, reason, message) {
  return {
    status: 'fallback',
    source: 'M5 haversine',
    reason,
    message,
    distanceKm: course.distanceKm,
    durationMin: null,
    legs: [],
    geometry: [],
  };
}

async function fetchJson(url, fetchImpl, timeoutMs) {
  const response = await fetchImpl(url, {signal: AbortSignal.timeout(timeoutMs)});
  if (!response.ok) throw new HttpError(response.status, 'external request failed');
  return response.json();
}

function weatherMessage(daily) {
  const rain = daily.precipitationSumMm ?? 0;
  const prob = daily.precipitationProbabilityMax ?? 0;
  if (rain >= 10 || prob >= 70) return '비 가능성이 높아 실내 방문지나 이동 여유가 필요합니다.';
  if (rain > 0 || prob >= 40) return '약한 비 가능성이 있어 야외 방문지는 우산과 대체 동선을 준비하세요.';
  return '강수 가능성이 낮아 야외 방문지까지 무리 없이 계획할 수 있습니다.';
}

export async function fetchCourseWeather(course, date, {enabled, fetchImpl, timeoutMs, todayKst} = {}) {
  if (!enabled) return unavailableWeather(date, 'disabled', '실시간 예보 연동이 꺼져 있어 월별 과거 날씨만 사용합니다.');
  if (!date) return unavailableWeather(date, 'missing-date', '여행 날짜가 없어 실시간 예보를 조회하지 않았습니다.');

  const today = todayKst || kstToday();
  if (date < today) return unavailableWeather(date, 'past-date', '선택한 날짜가 예보 제공 범위를 지난 과거 날짜입니다.');
  if (date > addDays(today, 15)) return unavailableWeather(date, 'out-of-range', 'Open-Meteo 예보 제공 범위인 16일을 벗어난 날짜입니다.');

  const point = centroid(course.stops);
  if (!point) return unavailableWeather(date, 'missing-coordinates', '코스 좌표가 없어 실시간 예보를 조회할 수 없습니다.');

  try {
    const url = new URL(OPEN_METEO_URL);
    url.searchParams.set('latitude', point.latitude.toFixed(5));
    url.searchParams.set('longitude', point.longitude.toFixed(5));
    url.searchParams.set('timezone', SEOUL_TZ);
    url.searchParams.set('forecast_days', '16');
    url.searchParams.set('start_date', date);
    url.searchParams.set('end_date', date);
    url.searchParams.set('daily', [
      'weather_code',
      'temperature_2m_max',
      'temperature_2m_min',
      'precipitation_sum',
      'precipitation_probability_max',
      'wind_speed_10m_max',
    ].join(','));
    const body = await fetchJson(url, fetchImpl, timeoutMs);
    const daily = body.daily || {};
    const fields=['temperature_2m_min','temperature_2m_max','precipitation_sum','precipitation_probability_max','wind_speed_10m_max','weather_code'];
    if(fields.some(key=>!Number.isFinite(daily[key]?.[0])))throw new Error('incomplete forecast');
    const result = {
      status: 'live',
      date,
      source: 'Open-Meteo forecast',
      temperatureMinC: Number(daily.temperature_2m_min?.[0]),
      temperatureMaxC: Number(daily.temperature_2m_max?.[0]),
      precipitationSumMm: Number(daily.precipitation_sum?.[0] || 0),
      precipitationProbabilityMax: Number(daily.precipitation_probability_max?.[0] || 0),
      windSpeedMaxKmh: Number(daily.wind_speed_10m_max?.[0] || 0),
      weatherCode: Number(daily.weather_code?.[0]),
    };
    if (!Number.isFinite(result.temperatureMinC) || !Number.isFinite(result.temperatureMaxC)) throw new Error('empty forecast');
    return {...result, message: weatherMessage(result)};
  } catch {
    return unavailableWeather(date, 'request-failed', '실시간 예보를 불러오지 못해 월별 과거 날씨 기준을 유지합니다.');
  }
}

export async function fetchCourseRoute(course, {enabled, fetchImpl, timeoutMs} = {}) {
  if (!enabled) return routeFallback(course, 'disabled', '실제 도로 경로 연동이 꺼져 있어 직선거리 기준을 사용합니다.');
  const stops = course.stops.filter(s => Number.isFinite(s.latitude) && Number.isFinite(s.longitude));
  if (stops.length < 2) return routeFallback(course, 'missing-coordinates', '도로 경로를 계산할 좌표가 부족합니다.');

  try {
    const coords = stops.map(s => `${s.longitude.toFixed(6)},${s.latitude.toFixed(6)}`).join(';');
    const url = new URL(OSRM_URL + coords);
    url.searchParams.set('overview', 'full');
    url.searchParams.set('geometries', 'geojson');
    url.searchParams.set('steps', 'false');
    const body = await fetchJson(url, fetchImpl, timeoutMs);
    if (body.code !== 'Ok' || !body.routes?.[0]) throw new Error('no route');
    const route = body.routes[0];
    const validMetric=value=>Number.isFinite(value)&&value>=0;
    if(!validMetric(route.distance)||!validMetric(route.duration)||!Array.isArray(route.legs)||route.legs.length!==stops.length-1||route.legs.some(leg=>!validMetric(leg.distance)||!validMetric(leg.duration))||!Array.isArray(route.geometry?.coordinates)||route.geometry.coordinates.length<2||route.geometry.coordinates.some(point=>!Array.isArray(point)||point.length<2||!Number.isFinite(point[0])||!Number.isFinite(point[1])||Math.abs(point[0])>180||Math.abs(point[1])>90))throw new Error('incomplete route');
    return {
      status: 'live',
      source: 'OSRM driving',
      distanceKm: Math.round(route.distance / 10) / 100,
      durationMin: Math.round(route.duration / 60),
      message: '실제 도로망 기반 주행거리와 예상 이동시간입니다.',
      legs: (route.legs || []).map((leg, index) => ({
        fromVisitOrder: stops[index]?.visitOrder,
        toVisitOrder: stops[index + 1]?.visitOrder,
        distanceKm: Math.round(leg.distance / 10) / 100,
        durationMin: Math.round(leg.duration / 60),
      })),
      geometry: (route.geometry?.coordinates || []).map(([lon, lat]) => [lat, lon]),
    };
  } catch {
    return routeFallback(course, 'request-failed', '도로 경로를 불러오지 못해 직선거리 기준을 사용합니다.');
  }
}

export async function enrichCourse(course, date, options) {
  const [weather, route] = await Promise.all([
    fetchCourseWeather(course, date, options),
    fetchCourseRoute(course, options),
  ]);
  return {...course, weather, route};
}

export async function enrichRecommendation(result, options) {
  if (!result.courses.length) return result;
  const courses = await Promise.all(result.courses.map(course => enrichCourse(course, result.date, options)));
  const liveWeather = courses.some(c => c.weather?.status === 'live');
  const liveRoute = courses.some(c => c.route?.status === 'live');
  const noticeParts = [result.notice];
  if (liveWeather) noticeParts.push('실시간 예보를 함께 표시합니다.');
  if (liveRoute) noticeParts.push('실제 도로 경로 기반 이동시간을 함께 표시합니다.');
  if (!liveWeather || !liveRoute) noticeParts.push('실시간 값을 불러오지 못한 항목은 기존 과거 분석·직선거리 기준을 유지합니다.');
  return {...result, courses, notice: noticeParts.join(' ')};
}
