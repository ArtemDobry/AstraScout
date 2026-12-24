"""Официальные ленты и страницы с проверенными условиями сезона."""
import re
from urllib.parse import urljoin, urlsplit
from feeds import event, fetch, now, ru, txt

CASE = 'Кейс-чемпионат'
HACK = re.compile(r'хакатон|hackathon|\bhack\b', re.I)
CASES = re.compile(r'кейс[\s‑–—-]*(?:чемпионат|турнир|конкурс)|case[ -](?:cup|championship|competition)', re.I)
PAST = re.compile(r'прош[её]л|состоял|победител|итоги|заверш|собрал|выиграл|вебинар|мастер-класс|регистрация закрыта', re.I)
DATE = r'\d{1,2} [а-я]+ 20\d\d'
END = re.compile(r'(?:регистраци[яию]|подать заявк[уи]|при[её]м заявок|заявки принимаются|зарегистрироваться)[^.!?]{0,60}?\b(?:до|по) ('+DATE+r')', re.I)
COVERED = {
    'https://inno.hse.ru/announcements/1223021616.html',
    'https://www.alt.ranepa.ru/pressroom/anonses/1635.html',
    'https://vbudushee.ru/about/news/otkryta-registratsiya-na-zimniy-khakaton-po-ii-s-obshchim-prizovym-fondom-1-nbsp-million-rubley/',
}
def listing(org, path, domain=None):
    def parse(page, url):
        links = {}
        skip = COVERED | {address for address, _ in SEASONS.values()}
        today = now().date().isoformat()
        if org == 'НИТУ МИСИС' and not page.select_one('article canvas[data-end-datetime]'):
            raise ValueError('Нет дат мероприятий МИСИС')
        for a in page.select('a[href]'):
            u = urlsplit(urljoin(url, a['href']))
            host = u.hostname or ''
            allowed = host.endswith('.'+domain) if domain else host == urlsplit(url).hostname
            if not allowed or u.scheme != 'https' or host != u.netloc or not re.fullmatch(path, u.path):
                continue
            link = 'https://' + host + u.path
            if org in ('СПбПУ','СПбГУ'):
                header = txt(a.find_parent(class_='events-list-item__header') if org == 'СПбПУ' else a.parent.parent)
                dates = re.findall(DATE,header,re.I)
                if dates and (ru(dates[-1]) or today) < today:
                    skip.add(link)
            if org == 'НИТУ МИСИС':
                card = a.find_parent('article')
                stamp = card and card.select_one('canvas[data-end-datetime]')
                if stamp and stamp['data-end-datetime'][:10] < today:
                    skip.add(link)
            if org == 'Академия ИИ' and not a.find_parent(class_='b-events-item__name'):
                continue
            if org == 'Академия ИИ':
                card = a.find_parent(class_='b-events-item')
                years = re.findall(r'\b20\d{2}\b', txt(card)[:55])
                if not card or not card.select_one('.b-events-item__buttons-reg') or (years and max(years) < today[:4]):
                    skip.add(link)
            if len(txt(a)) > len(links.get(link, '')):
                links[link] = txt(a)
        if not links:
            raise ValueError('Не найдены ссылки на публикации')
        for link, title in links.items():
            kind = CASE if CASES.search(title) else 'Хакатон' if HACK.search(title) else None
            if not kind or PAST.search(title) or link in skip:
                continue
            detail = fetch(link)
            body = txt(detail.select_one('article, main, .post__text') or detail)
            if re.search('регистрация закрыта|при[её]м заявок заверш[её]н|регистрация завершена', body, re.I):
                yield dict(closed=True, url=link)
                continue
            m = END.search(body)
            deadline = ru(m[1]) if m else None
            if not deadline:
                # Не подменяем срок заявки датой новости или финала.
                yield dict(review=True, url=link, title=title[:180])
                continue
            restriction = 'Проверьте допуск школьников и студентов' if re.search('для школьников|учащихся школ', title, re.I) else ''
            yield event(link, title[:180], org, kind, deadline=deadline, sourceOnly=True,
                        publisherOnly=True, access='domestic', restriction=restriction,
                        student=bool(re.search('для студент|студенческ', title, re.I)),
                        note='Источник публикации указан на карточке. Проверьте организатора и условия в анонсе.')
    return parse

def check(s, *markers):
    if not all(m in s for m in markers):
        raise ValueError('Изменились условия или структура страницы')

def inno(page, url):
    s = txt(page)
    check(s, 'Inno Case Hack 2027', 'от 2 до 4 человек', '13 февраля', 'очный формат')
    m = re.search(r'(\d+ [а-я]+) Завершение регистрации', s)
    if not m or not ru(m[1], 2027):
        raise ValueError('Нет срока регистрации')
    yield event(url, 'Inno Case Hack 2027', 'НИУ ВШЭ', CASE, student=True, access='domestic',
                deadline=ru(m[1], 2027), team=[2,4], format='offline', final='Москва', finalDate='2027-02-13',
                dirs=['Бизнес','Продукт'], desc='Команды решают технологические, управленческие и предпринимательские кейсы и защищают решения перед жюри.',
                eligibility='Для поступающих в магистратуру. Регистрация всей командой, нужен ноутбук.',
                note='При заполнении мест заявки попадают в лист ожидания. 13 февраля — очная защита в Москве.')

def rudn(page, url):
    s = txt(page)
    check(s, 'F5. Обновление', '22 по 25 марта 2027', 'очный финал в Москве', 'студентов вузов России и СНГ')
    m = END.search(s.split('О мероприятии')[-1].split('Схема проезда')[0])
    yield event(url, 'F5. Обновление', 'РУДН', CASE, student=True, access='domestic',
                format='hybrid', final='Москва', reference='2027-03-22', deadline=ru(m[1]) if m else None,
                dirs=['Бизнес'], eligibility='Студенты вузов России и СНГ.',
                desc='Заочный отбор и очная защита бизнес-кейсов в Москве. Организаторы оплачивают проживание иногородних.',
                prizeNote='Денежный приз без указанной суммы, баллы и скидки на обучение.',
                note='Чемпионат пройдёт 22–25 марта 2027 года. Места на очном этапе ограничены.')

def gas(page, url):
    s = txt(page)
    check(s, 'Газовый бизнес', 'ДЕКАБРЬ 2026 - ЯНВАРЬ 2027', 'апрель 2027', 'не более 10 человек')
    yield event(url, 'Газовый бизнес', 'Тюменский индустриальный университет', CASE,
                student=True, access='domestic', reference='2027-01-31', format='hybrid', final='Тюмень',
                dirs=['Бизнес','Энергетика'], desc='Работа с тренажёром и аналитический кейс. В апреле лучшие команды вузов защищают проект освоения месторождения.',
                eligibility='Бакалавриат, 1–4 курс. До 10 участников, минимум один первокурсник и два второкурсника, максимум три четверокурсника.',
                note='Старт сбора заявок указан на декабрь–январь. Уточните отбор в своём вузе.')

def league(page, url):
    s = txt(page)
    check(s, 'Алтайского филиала РАНХиГС 3-5 курсов', '4 февраля 2027', 'отборочного этапа')
    m = re.search(r'продлится до ('+DATE+')', s)
    if not m or not ru(m[1]):
        raise ValueError('Нет даты отбора')
    yield event(url, 'Лига решений РАНХиГС', 'Алтайский филиал РАНХиГС', CASE,
                student=True, access='domestic', restriction='Только Алтайский филиал РАНХиГС',
                format='hybrid', final='Барнаул', finalDate='2027-02-04', submit=ru(m[1]), reference=ru(m[1]),
                dirs=['Бизнес'], eligibility='Только 3–5 курсы Алтайского филиала РАНХиГС.',
                note='Индивидуальное решение нужно отправить до '+m[1]+'. Очный этап 3–4 февраля.')

def timeline(page, url):
    s = txt(page)
    check(s, 'В ленте событий', 'февраль 2027', 'до 18 лет', '1 000 000 ₽', 'Полностью онлайн')
    yield event(url, 'В ленте событий', 'Фонд «Вклад в будущее»', access='domestic', format='online',
                team=[1,2], prize=(1000000,'RUB'), dirs=['Данные','Разработка'], reference='2027-02-28',
                restriction='Школа, СПО или финалисты НТО', eligibility='Открытый трек для школьников и студентов СПО до 18 лет включительно. Отдельный трек для финалистов профиля ИИ НТО 2026/27.',
                desc='Разработать ИИ-агента для поиска событий по публикациям в соцсетях.',
                note='Сезон с декабря по февраль. Проверьте доступность анкеты на сайте.')

def mega(page, url):
    s = txt(page)
    check(s, 'Мегаконкурс Университета ИТМО', 'Онлайн-конкурс для студентов', 'февраля 2027')
    m = END.search(s)
    if not m or not ru(m[1]):
        raise ValueError('Нет срока регистрации')
    yield event(url, 'Мегаконкурс ИТМО', 'Университет ИТМО', 'Соревнование', student=True, access='domestic',
                deadline=ru(m[1]), format='online', eligibility='Студенты бакалавриата и магистратуры, выпускники.',
                desc='Онлайн-конкурс для поступления в магистратуру. Отборочный интенсив и индивидуальное испытание.',
                note='Финал 1–5 февраля с прокторингом.')

HSE = r'/(?:[\w-]+/)*announcements/\d+\.html'
LISTS = {
    'МИСИС': ('https://misis.ru/events/', listing('НИТУ МИСИС', r'/events/\d+/')),
    'Академия ИИ': ('https://ai-academy.ru/events/', listing('Академия ИИ', r'/events/[\w-]+/')),
    'ВШЭ · все мероприятия': ('https://www.hse.ru/announcements/', listing('НИУ ВШЭ', HSE, 'hse.ru')),
    'ВШЭ · инноватика': ('https://inno.hse.ru/announcements/', listing('НИУ ВШЭ', HSE)),
    'МИФИ': ('https://mephi.ru/press/announcements', listing('НИЯУ МИФИ', r'/press/announcements/\d+')),
    'РУДН': ('https://www.rudn.ru/media/events', listing('РУДН', r'/media/events/[a-f0-9-]+')),
    'Сколково': ('https://www.skolkovo.ru/events/', listing('Школа управления Сколково', r'/events/[\w-]+/')),
    'РАНХиГС · Алтай': ('https://www.alt.ranepa.ru/pressroom/anonses/', listing('Алтайский филиал РАНХиГС', r'/pressroom/anonses/\d+\.html')),
    'Яндекс': ('https://yandex.ru/company/news/', listing('Яндекс', r'/company/news/[\w-]+/?')),
    'VK': ('https://vk.company/ru/press/releases/', listing('VK', r'/(?:ru/)?press/releases/\d+/?')),
    'Сбер · фонд «Вклад в будущее»': ('https://vbudushee.ru/about/news/', listing('Фонд «Вклад в будущее»', r'/about/news/[\w-]+/')),
}
SEASONS = {
    'ВШЭ · Inno Case Hack': ('https://inno.hse.ru/innocasehack/', inno),
    'РУДН · F5': ('https://www.rudn.ru/media/events/a3790cd5-1a46-4400-9c32-8349972adf08', rudn),
    'ТИУ · Газовый бизнес': ('https://www.tyuiu.ru/obrazovanie/instituty/vyssaia-inzenernaia-skola-eg/keis-cempionat-gazovyi-biznes', gas),
    'РАНХиГС · Лига решений': ('https://www.alt.ranepa.ru/pressroom/news/ctudencheskiy_keys_chempionat_liga_resheniy_ranhigs_12536.html', league),
    'Академия ИИ · В ленте событий': ('https://ai-academy.ru/events/timeline/', timeline),
    'ИТМО · Мегаконкурс': ('https://mega.itmo.ru/', mega),
}
