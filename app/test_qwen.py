from datetime import datetime
import json
from unittest import TestCase
from unittest.mock import patch
from feeds import MSK
import qwen as q
from pydantic import ValidationError

TITLE='Хакатон «Данные»'
PROOF='Дедлайн регистрации — 4 января'
BODY=TITLE+'. '+PROOF+'.'
ITEM=dict(title=TITLE,proof=PROOF,deadline='2027-01-04',region='ru',kind='хакатон')
PUB='2026-12-24'

class TestExtractor(TestCase):
    def test_strict_schema(self):
        for item in [dict(ITEM,url='fake'),dict(ITEM,title=123),dict(ITEM,region='unexpected')]:
            with self.assertRaises(ValidationError):
                q.Answer.model_validate_json(json.dumps(dict(events=[item])))
        with self.assertRaises(ValidationError):
            q.Answer.model_validate_json('{"events":[]} {}')

    def test_evidence(self):
        self.assertTrue(q.grounded(q.Item(**ITEM),BODY,PUB))
        for bad in [dict(ITEM,title='Выдумка'),dict(ITEM,deadline='2027-01-03'),
                    dict(ITEM,proof='Приём заявок до 4 января')]:
            self.assertFalse(q.grounded(q.Item(**bad),BODY,PUB))
        other='Летняя школа ВТБ'
        self.assertFalse(q.grounded(q.Item(**dict(ITEM,title=other)),other+'. '+BODY,PUB))
        for proof in ['Сдача проектов до 4 января','Старт регистрации 4 января','Регистрация 4 января']:
            self.assertFalse(q.grounded(q.Item(**dict(ITEM,proof=proof)),TITLE+' '+proof,PUB))

    def test_cleanup(self):
        body=q.sanitize('Текст @private email@test.ru https://foo.test?q=test +7 900 000 00 01')
        self.assertEqual(body,'Текст [контакт] [контакт] [контакт] [контакт]')

    @patch.object(q,'now',return_value=datetime(2026,12,24,tzinfo=MSK))
    @patch.object(q,'PENDING',{})
    def test_cache_failure_and_limits(self,clock):
        source=dict(url='https://t.me/s/example',name='source',review=[],error='',count=0)
        data=dict(sources=[source],events=[])
        q.consider('https://t.me/example/1','Org',BODY,clock())
        with patch.object(q.Gateway,'complete',side_effect=TimeoutError()):
            q.enrich({},data,'dummy')
        self.assertFalse(data['events'])
        self.assertEqual(data['qwen']['errors'],1)
        with patch.object(q.Gateway,'complete',return_value=q.Answer(events=[q.Item(**ITEM)])) as call:
            q.enrich(data,data,'dummy')
            q.enrich(data,data,'dummy')
            self.assertEqual(call.call_count,1)
            self.assertEqual(len(data['events']),1)
            data['qwen']['requests']=q.DAILY_LIMIT
            q.consider('https://t.me/example/2','Org',BODY,clock())
            q.enrich(data,data,'dummy')
            self.assertEqual(call.call_count,1)
