import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup
import direct

def html(s):
    return BeautifulSoup(s, 'html.parser')

class DirectTest(unittest.TestCase):
    def test_announcements(self):
        page = html("""
        <a href="/press/releases/1/">Студенческий хакатон</a>
        <a href="/press/releases/1/?ref=a">Студенческий хакатон</a>
        <a href="/press/releases/2/">Кейс-чемпионат</a>
        <a href="/press/releases/3/">Итоги хакатона</a>
        <a href="https://other.ru/press/releases/4/">Хакатон</a>
        <a href="/press/releases/5/">Хакатон 5</a>""")
        url, parse = direct.LISTS['VK']
        details = ['Регистрация до 15 января 2027', 'Финал до 5 февраля 2027', 'Регистрация закрыта']
        with patch.object(direct,'fetch',side_effect=map(html,details)) as fetch:
            item, review, closed = parse(page,url)
            self.assertEqual(fetch.call_count,3)
            self.assertEqual(item['deadline'],'2027-01-15')
            self.assertTrue(item['student'] and item['publisherOnly'])
            self.assertTrue(review['review'])
            self.assertTrue(closed['closed'])

    def test_archive(self):
        url, parse = direct.LISTS['Академия ИИ']
        page = html('<div class="b-events-item">Октябрь 2020<div class="b-events-item__name"><a href="/events/old/">Хакатон</a></div><a class="b-events-item__buttons-reg">Участвовать</a></div>')
        with patch.object(direct,'fetch') as fetch:
            self.assertFalse(list(parse(page,url)))
            fetch.assert_not_called()

    def test_empty_vs_broken(self):
        url, parse = direct.LISTS['Яндекс']
        self.assertEqual(list(parse(html('<a href="/company/news/1">Лекция</a>'),url)),[])
        with self.assertRaises(ValueError):
            list(parse(html('Ошибка'),url))

if __name__ == '__main__':
    unittest.main()
