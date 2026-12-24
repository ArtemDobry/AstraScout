import unittest
from datetime import datetime
from community import REGISTRY, COMMUNITY, merge_posts
from partners import post_event, MSK
from feeds import event

class CommunityTest(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(REGISTRY),len(COMMUNITY))
        for handle,(_,_,days,months) in REGISTRY.items():
            self.assertRegex(handle,r'^[a-z0-9_]+$')
            self.assertGreaterEqual(days,months)
            self.assertGreaterEqual(months,2)

    def test_submission_not_registration(self):
        e=post_event('Клуб','https://t.me/club/1','AI Hackathon',
                     'AI Hackathon • Описание: AI • Локация: Онлайн • Призы: $10 000 • Регистрация: На Devpost, сабмиты до 15 января 2099',
                     datetime(2098,12,10,tzinfo=MSK))
        self.assertEqual(e['country'],'world')
        self.assertEqual(e['prize'],(10000,'USD'))
        self.assertIsNone(e['deadline'])
        self.assertEqual(e['submit'],'2099-01-15')

    def test_crosspost(self):
        name=next(iter(COMMUNITY))
        a=event('https://example.com/1','Хакатон «Ледовый маркетинг»','Вуз',
                owner='Вуз',added='2026-01-01',listed=True,deadline='2099-02-04')
        b=dict(a,owner=name,title='Ледовый маркетинг',id='tg1')
        c=dict(b,deadline='2099-02-05',id='tg2')
        merge_posts([b,c,a])
        self.assertTrue(a['listed'] and c['listed'])
        self.assertFalse(b['listed'])
