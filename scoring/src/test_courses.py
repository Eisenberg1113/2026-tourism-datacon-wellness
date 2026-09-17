import importlib.util
import unittest

spec = importlib.util.spec_from_file_location('builder', __file__.replace('test_courses.py', '03_build_courses.py'))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class CourseTests(unittest.TestCase):
    def candidates(self, wellness=1):
        return [dict(content_id=str(i), total_score=100-i, category_name='관광지',
                     final_wellness_flag='Y' if i<wellness else 'N') for i in range(8)]

    def distances(self, candidates, distance=5):
        return {(a['content_id'],b['content_id']):distance for a in candidates for b in candidates if a!=b}

    def test_single_anchor_alternatives(self):
        rows=self.candidates()
        result=builder.select_courses(rows,self.distances(rows))
        self.assertEqual(len(result),3)
        sets=[set(c['content_id'] for c in course) for course,_ in result]
        for i,a in enumerate(sets):
            self.assertEqual(len(a),3)
            for b in sets[i+1:]: self.assertLessEqual(len(a&b),1)

    def test_spread_anchors_and_exclude_non_places(self):
        rows=self.candidates(3)
        rows.append(dict(content_id='excluded',total_score=999,category_name='旅行',final_wellness_flag='Y'))
        rows[-1]['category_name']='여행코스'
        rows.append(dict(content_id='camping',name='테스트 오토캠핑장',total_score=998,
                         category_name='레포츠',final_wellness_flag='Y'))
        rows.append(dict(content_id='camp',name='캠프 에이프릴',total_score=997,
                         category_name='레포츠',final_wellness_flag='Y'))
        rows.append(dict(content_id='resort',name='테스트 리조트',total_score=996,
                         category_name='관광지',final_wellness_flag='Y'))
        rows.append(dict(content_id='solbeach',name='쏠비치 양양 오션플레이',total_score=995,
                         category_name='관광지',final_wellness_flag='Y'))
        for row in rows:
            row.setdefault('name',f"장소 {row['content_id']}")
        result=builder.select_courses(rows,self.distances(rows))
        self.assertEqual([c[0]['content_id'] for c,_ in result],['0','1','2'])
        excluded={'excluded','camping','camp','resort','solbeach'}
        self.assertTrue(all(x['content_id'] not in excluded for c,_ in result for x in c))

    def test_distance_and_missing_edges(self):
        rows=self.candidates()
        self.assertEqual(builder.select_courses(rows,{}),[])
        self.assertEqual(builder.select_courses(rows,self.distances(rows,21)),[])


if __name__=='__main__': unittest.main()
