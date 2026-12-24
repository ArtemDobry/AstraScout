from unittest import TestCase
from expected import SERIES, upcoming, matches

class ExpectedTest(TestCase):
    def test_curated(self):
        self.assertEqual(len(SERIES),len({s['id'] for s in SERIES}))
        for s in SERIES:
            self.assertTrue(s['url'].startswith('https://') and s['history'].startswith('https://'))
            e=dict(title=s['title']+' 2027',deadline='2027-02-01',type='Хакатон' if s['kind']=='hack' else 'Кейс-чемпионат')
            self.assertTrue(matches(s,e),s['title'])
            self.assertFalse(matches(s,dict(e,deadline='2026-02-01')))
            self.assertFalse(matches(s,dict(e,deadline=None)))

    def test_handoff(self):
        e=dict(title='Changellenge >> Cup IT 2027',deadline='2027-03-10',type='Кейс-чемпионат',listed=True,id='test')
        def state(day):
            return {s['id']:s['active'] for s in upcoming([e],day)}
        self.assertEqual(state('2027-03-01')['cup-it'],'test')
        self.assertNotIn('cup-it',state('2027-03-11'))
        self.assertFalse(state('2028-01-01'))

    def test_unrelated(self):
        for title in ['Кейс-чемпионат Альфа-Будущее','Cup Moscow для колледжей','CASE-IN · Осенний кубок','Cup Italy']:
            e=dict(title=title,type='Кейс-чемпионат',deadline='2027-02-01')
            self.assertFalse(any(matches(s,e) for s in SERIES))
