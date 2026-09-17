"""Import the September 2026 four-region Data Lab delivery (no API calls).

Run with --source-root <Downloads> initially; omit it to rebuild from archived CSVs.
Only the four expansion regions are replaced; reviewed attraction data is untouched.
"""
import argparse
import csv
import hashlib
import io
import json
import shutil
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/tour-data-lab/expansion_20260916'
OUT = ROOT / 'data/processed'
FOLDERS = {
    '강릉시': ('20260916140253', '20260916140333'),
    '속초시': ('20260916190437', '20260916190511'),
    '양양군': ('20260916191204', '20260916190812'),
    '동해시': ('20260916185922', '20260916190016'),
}
# Source header order is explicitly checked before mapping to the existing schema.
MAP = {
    '방문자 수(연인원) 추이': ('monthly_visitors', ['기준년월', '방문자수', '전년동월방문자수', '방문자수증감률']),
    '내비게이션 목적지 유형별 검색량': ('navigation_monthly', ['기준연월', '목적지 유형', '목적지 검색량']),
    '방문자 거주지 분포': ('residence_distribution', ['거주지명', '광역지자체 비율(%)']),
    '거리별 방문자 분포': ('distance_distribution', ['거리구분명', '방문자수', '방문자비율']),
    '방문자 성연령별 분포': ('age_gender_distribution', ['방문자 연령', '방문자 비율(남성)', '방문자 비율(여성)']),
    '내비게이션 검색 유형 분포': ('navigation_category', ['유형 중분류명', '유형 소분류명', '중분류 검색건 수(비율)', '소분류 검색건 수(비율)']),
    '내비게이션 검색 현지인_외지인 관심지점 비교': ('local_nonlocal_interest', ['업종중분류명', '현지인 검색비율', '외지인 검색비율']),
    '외국인 방문 현황': ('foreign_visitors', ['국가명', '비율(%)']),
}


def read(path):
    for enc in ('utf-8-sig', 'cp949'):
        try:
            return list(csv.reader(io.StringIO(path.read_text(encoding=enc))))
        except UnicodeError:
            continue
    raise ValueError(f'Unsupported encoding: {path.name}')


def month(value):
    assert len(value) == 6 and value.isdigit(), value
    result = value[:4] + '-' + value[4:]
    assert '2025-07' <= result <= '2026-06', value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path)
    args = parser.parse_args()
    outputs = {}
    for name, _ in MAP.values():
        header, *existing = read(OUT / f'{name}.csv')
        outputs[name] = [header] + [r for r in existing if r[0] not in FOLDERS]
    ranks = [['region', 'period_start', 'period_end', 'list_type', 'rank', 'datalab_id', 'name', 'category', 'source_file']]
    interests = [['region', 'period_start', 'period_end', 'list_type', 'name', 'category', 'source_file']]
    admissions = [['region', 'audience', 'rank', 'name', 'base_month', 'admissions', 'source_period_total', 'source_file']]
    candidates = {}
    sources = []
    copies = []
    for region, stamps in FOLDERS.items():
        for index, stamp in enumerate(stamps):
            folder = f'{stamp}_{region}_202507-202606_데이터랩_다운로드'
            origin = (args.source_root if args.source_root else RAW) / folder
            files = sorted(origin.glob('*.csv'))
            assert len(files) == (8 if index == 0 else 15), folder
            for path in files:
                header, *rows = read(path)
                assert all(len(r) == len(header) and all(v.strip() for v in r) for r in rows), path.name
                label = path.stem.split('_', 1)[1].strip()
                source = f'data/raw/tour-data-lab/expansion_20260916/{folder}/{path.name}'
                sources.append({'file': source, 'rows': len(rows), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
                copies.append((path, ROOT / source))
                if index == 0:
                    name, expected = MAP[label]
                    assert header == expected, (path.name, header)
                    for row in rows:
                        row = row.copy()
                        if name in ('monthly_visitors', 'navigation_monthly'):
                            row[0] = month(row[0])
                        integer_indices = {'monthly_visitors': (1, 2), 'navigation_monthly': (2,), 'distance_distribution': (1,)}.get(name, ())
                        for i in integer_indices:
                            number = Decimal(row[i])
                            assert number >= 0 and number == int(number), row
                            row[i] = str(int(number))
                        outputs[name].append([region, *row, path.name])
                elif '관광지ID' in header:
                    assert header in (['순위', '관광지ID', '관광지명', '분류'], ['순위', '관광지ID', '업소명', '분류']), header
                    assert len({r[1] for r in rows}) == len(rows), path.name
                    for rank, uid, title, category in rows:
                        ranks.append([region, '2025-07', '2026-06', label, rank, uid, title, category, source])
                        item = candidates.setdefault((region, uid), {'names': set(), 'categories': set(), 'lists': set()})
                        item['names'].add(title)
                        item['categories'].add(category)
                        item['lists'].add(label)
                elif '입장객수' in header:
                    for row in rows:
                        d = dict(zip(header, row))
                        assert d['기초지자체명'] == region
                        admissions.append([region, label.split('_')[-1].strip(), d['순위'], d['관광지명'], month(d['기준연월']), d['입장객수'], row[-1], source])
                else:
                    assert '관광지명' in header and '구분' in header, path.name
                    for row in rows:
                        d = dict(zip(header, row))
                        interests.append([region, '2025-07', '2026-06', label, d['관광지명'], d['구분'], source])
    for region in FOLDERS:
        visit = [r for r in outputs['monthly_visitors'][1:] if r[0] == region]
        nav = [r for r in outputs['navigation_monthly'][1:] if r[0] == region]
        assert len(visit) == 12 and len({r[1] for r in visit}) == 12
        assert len(nav) == 120 and len({(r[1], r[2]) for r in nav}) == 120
    outputs['datalab_place_rankings'] = ranks
    outputs['datalab_place_interests'] = interests
    outputs['datalab_paid_admissions'] = admissions
    outputs['datalab_place_candidates'] = [['region', 'datalab_id', 'names', 'categories', 'source_lists', 'review_status']] + [
        [region, uid, json.dumps(sorted(v['names']), ensure_ascii=False), json.dumps(sorted(v['categories']), ensure_ascii=False), json.dumps(sorted(v['lists']), ensure_ascii=False), 'pending_tourapi_and_wellness_review']
        for (region, uid), v in sorted(candidates.items())
    ]
    # All input/schema checks precede writes. Repeated runs replace rather than append.
    for origin, target in copies:
        target.parent.mkdir(parents=True, exist_ok=True)
        if origin.resolve() != target.resolve():
            shutil.copy2(origin, target)
    stats = []
    for name, rows in outputs.items():
        target = OUT / f'{name}.csv'
        with target.open('w', encoding='utf-8-sig', newline='') as f:
            csv.writer(f).writerows(rows)
        stats.append({'file': target.relative_to(ROOT).as_posix(), 'rows': len(rows)-1, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    manifest = {'delivery_date': '2026-09-16', 'period': ['2025-07', '2026-06'], 'regions': list(FOLDERS), 'status': 'csv_imported_not_course_ready', 'sources': sources, 'outputs': stats, 'candidates_by_region': dict(Counter(region for region, _ in candidates))}
    (OUT / 'expansion_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'files': len(sources), 'outputs': stats, 'candidates': manifest['candidates_by_region']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
