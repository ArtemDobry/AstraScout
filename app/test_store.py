import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import store
from feeds import event
class ImportTest(unittest.TestCase):
    def test_repeat_and_failure(self):
        with tempfile.TemporaryDirectory() as d,patch.object(store,'DB',Path(d)/'test.sqlite'),patch.object(store,'fetch',return_value=None) as request:
            store.init()
            item=event('https://example.com/competition','Тест','Тест',deadline='2099-01-15')
            with patch.dict(store.FEEDS,{'Test':('https://example.com',lambda *_:[item,item])}):
                for _ in range(2):store.refresh_one('Test')
                before=store.catalog()['events']
                self.assertEqual(len(before),1)
                item['deadline']='2099-01-18'
                store.refresh_one('Test')
                item2,=store.catalog()['events']
                self.assertEqual(item2['deadline'],'2099-01-18')
                self.assertEqual(item2['added'],before[0]['added'])
                request.side_effect=TimeoutError('timeout')
                store.refresh_one('Test')
                saved,=store.catalog()['events']
                self.assertTrue(saved['stale'] and saved['listed'])
                self.assertEqual(saved['deadline'],item2['deadline'])
if __name__=='__main__':unittest.main()
