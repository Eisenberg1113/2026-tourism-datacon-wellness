"""Evidence-based expansion matching. Cache API responses without credentials."""
import csv
import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data/raw/tourapi/expansion_20260916'
OUT = ROOT / 'data/processed'
REGIONS = {'강릉시': '1', '속초시': '5', '양양군': '7', '동해시': '3'}

# Manually reviewed aliases: only regional prefixes, expanded names or explicit synonyms.
# Branch names, entrances and sub-facilities are not collapsed into their parent site.
ALIASES = {
    '강릉시': {'연곡해변': '125698', '아들바위공원': '129585', '소금강계곡': '127922', '월화거리': '2588752', '서부시장': '132773', '등명해변': '125695', '오죽헌': '129784', '사천해변': '125696', '농산물새벽시장': '3069503', '금진항': '2764847', '경포대': '125790', '샌드파인GC': '2704780', '동화가든본점': '623223', '테라로사커피공장본점': '1950195'},
    '동해시': {'동해도째비골스카이밸리': '2711035', '하평해변': '2716757', '동해하평해변': '2716757', '논골담길': '1223212', '해랑전망대': '2776829', '촛대바위': '129000', '묵호항활어판매센터': '2776854', '덕취원[중식]': '2809929', '카페클램': '2928940', '무릉계곡힐링캠프장': '1971306'},
    '속초시': {'왕가수라청[한식]': '2892120', '속초시립박물관': '130895', '얼라이브하트': '2369002', '권금성': '125798', '설악케이블카': '128788', '속초시 도문동 상도문돌담마을': '2659548', '신흥사': '127671', '대청마루[한식]': '2891854', '설악워터피아': '126714', '엑스포타워': '128804'},
    '양양군': {'기사문해변': '2710823', '전라도식당[한식]': '2892463', '동호해변': '125716', '양양전통시장': '131998', '하조대해변': '125701', '휴휴암': '129593', '의상대': '125795', '주전골': '125668', '양양군 서면 송천떡마을': '127037', '달파도': '2925460', '삼팔횟집': '2774463'},
}

# Reviewed against cached detailCommon2 descriptions, not official wellness certification.
WELLNESS_REVIEW = {
    '2414769': ('실외', '금강소나무 숲생태관찰로·치유의 길·솔숲광장'),
    '125417': ('실외', '소나무 숲과 가족 휴식·산림욕 공간'),
    '1870612': ('실외', '숲속 휴양림과 삼림욕 등산로; 숙박과 구분해 산림 체험 이용 확인'),
    '2774703': ('실외', '생태저류지의 산책로와 철새 관찰'),
    '2364045': ('실내외', '비숙박객도 이용 가능한 테마체험실·온열테라피·자연 체험'),
    '2776859': ('실외', '호수변 데크 산책로와 벤치 휴식 공간'),
    '3533176': ('실외', '설악 경관을 감상하는 순환 산책로·스카이워크'),
    '2715993': ('실외', '온천수 족욕 체험; 설명상 3~11월 운영, 방문 전 재확인'),
    '2513888': ('실외', '자생식물 관찰·자연탐방로·산책로'),
    '127565': ('실외', '호숫가 산책로; 전체 둘레 7.8km이므로 체류 구간 선정 필요'),
    '127805': ('실외', '계곡과 보전된 산림의 자연 체험·휴양'),
    '2570330': ('실외', '탐방로·데크로드·수목원·생태연못'),
    '2788991': ('실외', '700m 생태 관찰 데크와 전망대 산책'),
    '3042140': ('실외', '남대천 수변 산책·조깅 코스와 야생화 정원'),
    '125668': ('실외', '평탄한 덱이 포함된 3.2km 계곡 탐방로; 통제·소요시간 확인 필요'),
    '126714': ('실내외', '천연온천·스파 시설; 워터파크 놀이시설과 구분해 체험 선택'),
    '3082578': ('실내외', '스파·사우나·노천탕; 워터파크 놀이시설과 구분해 체험 선택'),
}
MIXED_FACILITIES = {
    '2414791': ('support_sightseeing', '카페가 모인 거리로 확인; 단일 식당으로 사용하지 않음'),
    '264370': ('support_sightseeing', '순두부 음식점 집적 마을로 확인; 단일 식당으로 사용하지 않음'),
    '2776854': ('support_shopping', '여러 활·선어 점포가 모인 판매센터로 확인'),
    '3468741': ('support_sightseeing', '베이킹 체험·카페·기념품샵을 갖춘 복합문화공간'),
    '3072044': ('support_sightseeing', '카페·레스토랑·풀·전시 복합공간; 단일 식당으로 사용하지 않음'),
}


def fetch(label, endpoint, params, service='KorService2'):
    path = CACHE / (label + '.json')
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))['items']
    result = []
    for page in range(1, 101):
        args = dict(serviceKey=os.environ['TOURAPI_SERVICE_KEY'], MobileOS='ETC', MobileApp='GangwonWellness', _type='json', numOfRows=100, pageNo=page, **params)
        url = 'https://apis.data.go.kr/B551011/' + service + '/' + endpoint + '?' + urllib.parse.urlencode(args)
        data = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=40) as response:
                    data = json.load(response)['response']
                if str(data['header']['resultCode']) not in ('0000', '00', '0'):
                    raise ValueError('API status ' + str(data['header']['resultCode']))
                break
            except Exception as error:
                print('Request issue:', label, type(error).__name__, getattr(error, 'code', ''), flush=True)
                data = None
                time.sleep(1 + attempt)
        if data is None:
            raise RuntimeError(f'API request failed: {label}, page {page}; credentials withheld') from None
        body = data['body']
        batch = (body.get('items') or {}).get('item', [])
        if isinstance(batch, dict):
            batch = [batch]
        result.extend(batch)
        if len(result) >= int(body.get('totalCount', len(result))):
            break
        if not batch:
            raise RuntimeError('Incomplete pagination: ' + label)
        time.sleep(.3)
    else:
        raise RuntimeError('Pagination limit: ' + label)
    path.write_text(json.dumps({'endpoint': service + '/' + endpoint, 'parameters': params, 'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'items': result}, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


def norm(value):
    return re.sub(r'[^가-힣a-z0-9]', '', value.lower())


def beach_name(value):
    base = re.sub(r'\([^)]*\)', '', value).strip()
    return norm(base).replace('해수욕장', '해변')


def write(name, rows):
    assert rows
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    codes = json.loads((ROOT / 'data/raw/tourapi/wellness_ldong_codes.json').read_text(encoding='utf-8'))['data']['gangwon_sigungu_list']
    codes = {x['name']: x['code'] for x in codes}
    pools, wellness = {}, {}
    for region, legacy in REGIONS.items():
        all_items = fetch(region + '_legacy', 'areaBasedList2', {'areaCode': '32', 'sigunguCode': legacy, 'arrange': 'A'})
        all_items += fetch(region + '_legal', 'areaBasedList2', {'lDongRegnCd': '51', 'lDongSignguCd': codes[region], 'arrange': 'A'})
        pools[region] = list({str(x['contentid']): x for x in all_items}.values())
        try:
            if (CACHE / (region + '_wellness_unavailable.json')).exists():
                raise RuntimeError('Previous failed wellness query; remove failure marker to retry')
            wellness[region] = fetch(region + '_wellness', 'areaBasedList', {'langDivCd': 'KOR', 'lDongRegnCd': '51', 'lDongSignguCd': codes[region], 'arrange': 'A'}, 'WellnessTursmService')
        except RuntimeError:
            wellness[region] = []
            (CACHE / (region + '_wellness_unavailable.json')).write_text(json.dumps({'status': 'unavailable', 'reason': 'API request failed; no conclusion about official wellness membership', 'checked_date': '2026-09-16'}), encoding='utf-8')
            print(region, 'official wellness unavailable; not evidence of absence', flush=True)
        print(region, 'TourAPI', len(pools[region]), 'wellness', len(wellness[region]), flush=True)
    rows = list(csv.DictReader((OUT / 'datalab_place_candidates.csv').open(encoding='utf-8-sig')))
    results = []
    for row in rows:
        region = row['region']
        names = [norm(x) for x in json.loads(row['names'])]
        exact = [x for x in pools[region] if norm(x['title']) in names]
        ranked = sorted([(max(SequenceMatcher(None, n, norm(x['title'])).ratio() for n in names), x) for x in pools[region]], key=lambda x: x[0], reverse=True)
        choices = exact or [x for score, x in ranked[:3] if score >= .65 or any(len(n) >= 3 and n in norm(x['title']) for n in names)]
        item = exact[0] if len(exact) == 1 else {}
        status = 'matched_exact' if item else 'ambiguous' if exact else 'review_name' if choices else 'unmatched'
        alias_ids = {ALIASES[region][n] for n in json.loads(row['names']) if n in ALIASES[region]}
        if not item and len(alias_ids) == 1:
            item = next(x for x in pools[region] if str(x['contentid']) in alias_ids)
            status = 'matched_alias'
        if not item and any(n.endswith(('해변', '해수욕장')) for n in names):
            beach = [x for x in pools[region] if str(x.get('contenttypeid')) == '12' and beach_name(x['title']) in {beach_name(n) for n in names}]
            if len(beach) == 1:
                item = beach[0]
                status = 'matched_beach_synonym'
        address = item.get('addr1', '')
        try:
            lat, lon = float(item.get('mapy', 0)), float(item.get('mapx', 0))
            coords_ok = 37 <= lat <= 39 and 127 <= lon <= 130
        except (ValueError, TypeError):
            coords_ok = False
        issues = []
        if item and region not in address:
            issues.append('address_region_mismatch_or_missing')
        if item and not coords_ok:
            issues.append('coordinate_missing_or_outside_gangwon_envelope')
        food = any('맛집' in x for x in json.loads(row['source_lists']))
        if item and food and str(item.get('contenttypeid')) != '39':
            issues.append('food_type_mismatch')
        cid = str(item.get('contentid', ''))
        themes = sorted({str(x.get('wellnessThemaCd', '')) for x in wellness[region] if str(x.get('contentId', x.get('contentid', ''))) == cid} - {''}) if cid else []
        kind = str(item.get('contenttypeid', ''))
        if not item or issues:
            role = 'pending_identity_review'
        elif kind in ('25', '32', '15'):
            role = 'excluded_course_type'
        elif themes:
            role = 'official_wellness'
        elif kind == '39':
            role = 'support_food'
        elif kind == '38':
            role = 'support_shopping'
        else:
            role = 'pending_wellness_review'
        source_text = ' '.join(json.loads(row['names']))
        source_categories = json.loads(row['categories'])
        if any(w in source_text for w in ['폐업', '공사중', '휴업']):
            role = 'hold_source_operating_warning'
            issues.append('source_reports_closure_or_construction_verify_before_use')
        elif not item and any(c in source_categories for c in ['숙박', '호텔', '모텔', '펜션/민박', '콘도미니엄', '기타숙박', '교통시설']):
            role = 'excluded_source_accommodation_or_transport'
        results.append(dict(region=region, datalab_id=row['datalab_id'], names=row['names'], match_status=status, match_basis='normalized_name_and_region' if status == 'matched_exact' else 'reviewed_name_alias_and_region' if status == 'matched_alias' else 'beach_name_synonym_unique_in_region' if status == 'matched_beach_synonym' else 'unconfirmed', content_id=cid, tourapi_name=item.get('title', ''), content_type_id=kind, address=address, latitude=item.get('mapy', ''), longitude=item.get('mapx', ''), coordinate_check='range_only' if coords_ok else 'not_verified', issues=';'.join(issues), wellness_api_status='available' if (CACHE / (region + '_wellness.json')).exists() else 'unavailable', wellness_theme_codes=';'.join(themes), course_role=role, match_candidates=json.dumps([{'content_id': x['contentid'], 'name': x['title'], 'address': x.get('addr1', ''), 'type': x.get('contenttypeid', '')} for x in choices[:5]], ensure_ascii=False)))
    targets = {r['content_id'] for r in results if r['content_id'] and ((not r['issues'] and r['course_role'] == 'pending_wellness_review') or r['issues'] == 'food_type_mismatch' or r['content_id'] == '584282')}
    details = {}
    with ThreadPoolExecutor(max_workers=3) as executor:
        jobs = {executor.submit(fetch, 'detail_' + cid, 'detailCommon2', {'contentId': cid}): cid for cid in targets}
        for future in as_completed(jobs):
            cid = jobs[future]
            try:
                details[cid] = future.result()
            except RuntimeError:
                details[cid] = []
            if len(details) % 20 == 0:
                print('Description review:', len(details), '/', len(targets), flush=True)
    nature_words = ['해변', '해수욕장', '계곡', '숲', '수목원', '자연휴양림', '생태공원', '호수', '폭포', '둘레길', '산책로', '탐방로']
    healing_words = ['온천', '명상', '산림욕', '치유', '요가', '테라피']
    for row in results:
        detail = details.get(row['content_id'], [])
        text = re.sub('<[^>]+>', ' ', detail[0].get('overview', '')) if detail else ''
        row['description'] = text
        row['wellness_review_basis'] = ''
        row['wellness_review_status'] = 'not_assessed'
        row['reviewed_indoor_outdoor'] = ''
        row['facility_review_note'] = ''
        if row['issues'] == 'food_type_mismatch' and text and row['content_id'] in MIXED_FACILITIES:
            row['course_role'], row['facility_review_note'] = MIXED_FACILITIES[row['content_id']]
            row['issues'] = ''
            row['wellness_review_status'] = 'not_selected_as_wellness_core'
        if row['course_role'] == 'pending_wellness_review' and text:
            words = [w for w in healing_words if w in text]
            nature = [w for w in nature_words if w in text]
            row['wellness_review_basis'] = ';'.join(words or nature)
            row['wellness_review_status'] = 'description_keyword_candidate' if words or nature else 'no_wellness_evidence_in_description'
            # A keyword match is a review lead, never an official designation or final Y flag.
        elif row['course_role'] == 'pending_wellness_review':
            row['wellness_review_status'] = 'description_unavailable'
        if row['course_role'] == 'pending_wellness_review' and text:
            if row['content_id'] in WELLNESS_REVIEW:
                row['reviewed_indoor_outdoor'], row['wellness_review_basis'] = WELLNESS_REVIEW[row['content_id']]
                row['course_role'] = 'project_wellness_core'
                row['wellness_review_status'] = 'description_reviewed_not_official_certification'
            elif beach_name(row['tourapi_name']).endswith('해변') and row['content_type_id'] == '12':
                row['course_role'] = 'project_nature_relaxation'
                row['reviewed_indoor_outdoor'] = '실외'
                row['wellness_review_basis'] = '해변 경관 감상·휴식 후보; 비수기 수영·서핑 운영을 가정하지 않음'
                row['wellness_review_status'] = 'nature_candidate_not_official_certification'
            else:
                row['course_role'] = 'support_sightseeing'
                row['wellness_review_status'] = 'not_selected_as_wellness_core'
                row['wellness_review_basis'] = '현재 검수에서 웰니스 핵심으로 선정하지 않음; 주변 시설 키워드만으로 핵심 분류하지 않음'
    ids, coords = defaultdict(list), defaultdict(list)
    for row in results:
        if row['content_id']:
            ids[row['content_id']].append(row)
            if row['coordinate_check'] == 'range_only':
                coords[(row['latitude'], row['longitude'])].append(row)
    for row in results:
        row['shared_content_id_count'] = len(ids[row['content_id']]) if row['content_id'] else 0
        row['shared_coordinate_count'] = len(coords[(row['latitude'], row['longitude'])]) if row['coordinate_check'] == 'range_only' else 0
        row['duplicate_review'] = 'same_content_id_merge_for_course' if row['shared_content_id_count'] > 1 else 'shared_coordinate_review_required' if row['shared_coordinate_count'] > 1 else 'no_exact_id_or_coordinate_collision'
        if row['content_id'] in ('2774699', '584282'):
            row['duplicate_review'] = 'same_address_complex_keep_separate_avoid_same_course'
        if row['content_id'] == '2396259':
            row['duplicate_review'] = 'station_departure_coordinate_supported_by_description'
        if row['content_id'] == '3545967':
            row['duplicate_review'] = 'broad_area_representative_coordinate_hold'
            row['issues'] = 'broad_area_coordinate_overlaps_railbike_choose_specific_place'
        row['route_ready'] = 'N_pending_hours_weather_and_course_validation'
    write('expansion_place_matching.csv', results)
    write('expansion_place_review_queue.csv', [r for r in results if r['issues'] or 'pending' in r['course_role'] or r['duplicate_review'] == 'shared_coordinate_review_required'])
    unique = {}
    for row in results:
        if row['content_id'] and not row['issues'] and not row['course_role'].startswith(('pending', 'excluded', 'hold')) and row['duplicate_review'] != 'shared_coordinate_review_required':
            key = row['content_id']
            if key not in unique:
                unique[key] = {k: v for k, v in row.items() if k not in ('datalab_id', 'names', 'match_candidates')}
                unique[key]['datalab_ids'] = []
            unique[key]['datalab_ids'].append(row['datalab_id'])
    for row in unique.values():
        row['datalab_ids'] = json.dumps(row['datalab_ids'])
    write('expansion_reviewed_places.csv', list(unique.values()))
    matches = {r['datalab_id']: r for r in results}
    for row in rows:
        match = matches[row['datalab_id']]
        row['review_status'] = match['match_status'] + ':' + match['course_role']
    write('datalab_place_candidates.csv', rows)
    summary = {region: {'total': sum(r['region'] == region for r in results), 'matching': dict(Counter(r['match_status'] for r in results if r['region'] == region)), 'roles': dict(Counter(r['course_role'] for r in results if r['region'] == region))} for region in REGIONS}
    (OUT / 'expansion_matching_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    artifacts = ['expansion_place_matching.csv', 'expansion_place_review_queue.csv', 'expansion_reviewed_places.csv', 'datalab_place_candidates.csv', 'expansion_matching_summary.json']
    manifest = {'review_date': '2026-09-16', 'source': '한국관광공사 KorService2 + 데이터랩 202507-202606', 'official_wellness_status': 'unavailable_HTTP_403', 'coordinate_scope': 'numeric bounds and address region, not surveyed entrance locations', 'outputs': [{'file': 'data/processed/' + name, 'sha256': hashlib.sha256((OUT / name).read_bytes()).hexdigest()} for name in artifacts], 'cache_files': [{'file': p.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(CACHE.glob('*.json'))]}
    (OUT / 'expansion_matching_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
