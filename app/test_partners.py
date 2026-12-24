import unittest
from unittest.mock import patch
from datetime import datetime
from bs4 import BeautifulSoup
from partners import channel, WATCH, CAMPUS, cutoff, MSK

def page(s):
    return BeautifulSoup(s, 'html.parser')

class PartnerTest(unittest.TestCase):
    def setUp(self):
        self.date=datetime(2026,12,24,tzinfo=MSK)
        self.url,self.parse=channel('Авито','avitotech')

    def posts(self,body):
        html = page(f'<div class="tgme_widget_message" data-post="avitotech/42"><time datetime="{self.date.isoformat()}"></time><div class="tgme_widget_message_text">{body}</div></div>')
        with patch('partners.now',return_value=self.date):
            return list(self.parse(html,self.url))

    def test_deadline(self):
        item,=self.posts('Кейс-чемпионат для студентов. Регистрация до 12 января')
        self.assertEqual(item['deadline'],'2027-01-12')
        self.assertEqual(item['type'],'Кейс-чемпионат')
        self.assertEqual(item['url'],'https://t.me/avitotech/42')
        self.assertIsNone(cutoff('Регистрация до 12 января'))
        self.assertIsNone(cutoff('Регистрация до 31 февраля 2027'))

    def test_missing_and_closed(self):
        item,=self.posts('Хакатон. Регистрация открыта. Финал 14 января 2027')
        self.assertTrue(item['review'])
        self.assertFalse(self.posts('Подвели итоги хакатона'))
        self.assertFalse(self.posts('Лекция. Регистрация до 4 января'))
        self.assertTrue(self.posts('Хакатон. Регистрация закрыта')[0]['closed'])
        with self.assertRaises(ValueError):
            list(self.parse(page('Нет доступа'), self.url))

    def test_old_event(self):
        url,parse=CAMPUS['СПбГУ']
        with patch('direct.fetch') as fetch:
            self.assertFalse(list(parse(page('<div><p><a href="/past">Хакатон</a></p>2 декабря 2020</div>'),url)))
            fetch.assert_not_called()

    def test_next_season(self):
        url,parse=WATCH['Ozon · Робозон']
        self.assertEqual(list(parse(page('Робозон. Хакатон завершен. Регистрация до 10 июля'),url)),[])
        item,=parse(page('Робозон. Регистрация до 15 января 2099'),url)
        self.assertEqual(item['deadline'],'2099-01-15')
        self.assertFalse(item['publisherOnly'])
