"""Public announcement channels and recurring competitions. No account required."""
import re
from datetime import datetime, timedelta
from feeds import MSK, event, now, ru, txt
from direct import CASE, CASES, HACK, listing

CLOSED = re.compile(r'хакатон заверш|регистраци[яию][^.!?]{0,32}(?:заверш|закры|оконч)|при[её]м заявок (?:заверш|закры)|подвели итоги|определены победители',re.I)
INVITE = re.compile(r'регистри|регистраци|при[её]м заявок|подать заявку|подавай|заявки принимаются|успей|записаться',re.I)
LIMIT = re.compile(r'(?:регистраци[яию]|зарегистрир\w*|при[её]м заявок|подать заявку|заявки принимаются|подача заявок|заявки|записаться|дедлайн)[^.!?;]{0,52}?\b(?:до|по)\s+(\d{1,2} [а-я]+)(?: (20\d\d)\b)?',re.I)

def cutoff(body, published=None):
    for m in LIMIT.finditer(body):
        if not m[2] and not published:
            continue
        try:
            year = int(m[2]) if m[2] else published.year
            day = ru(m[1], year)
            if day and not m[2] and published.month == 12 and day[5:7] in ('01','02'):
                day = ru(m[1], year+1)
            if day:
                return day
        except ValueError:
            continue

def announcement(org, link, title, body, published=None):
    deadline = cutoff(body, published)
    if CLOSED.search(body) or (deadline and deadline < now().date().isoformat()):
        return dict(closed=True, url=link)
    if not deadline or (published and len(LIMIT.findall(body)) > 1):
        return dict(review=True, url=link, title=title[:140])
    kind = CASE if CASES.search(body) else 'Хакатон'
    return event(link, title[:140], org, kind, deadline=deadline, sourceOnly=True,
                 publisherOnly=published is not None, access='domestic',
                 student=bool(re.search('для студент|студенческ',body,re.I)),
                 restriction='Проверьте возраст' if re.search('для школьник',body,re.I) else '',
                 note='Условия участия и время закрытия регистрации уточняйте в анонсе.')

def post_event(org, link, title, body, published):
    structured = '• Описание:' in body
    if structured:
        title = body.split('• Описание:')[0].strip()
    quoted = re.search(r'(?:хакатон|кейс[\s‑–—-]*чемпионат)\s+«([^»]{5,100})»',body,re.I)
    if quoted:
        title = quoted[1]
    result = announcement(org,link,title,body,published)
    if 'id' not in result:
        return result
    if re.search(r'\bdevpost\b|\bdevfolio\b|global hackathon|international hackathon|международный онлайн',body,re.I):
        result.update(country='world',access='check')
    if structured:
        if 'Локация: Онлайн' in body:
            result['format']='online'
        prize = re.search(r'Призы: \$([\d ]+)',body)
        if prize:
            result['prize']=(int(prize[1].replace(' ','')),'USD')
        if re.search(r'(сабмит\w*|сдача (проектов|решений)) до ',body,re.I):
            result.update(submit=result['deadline'],reference=result['deadline'],deadline=None,
                          note='Указана дата сдачи проекта. Срок регистрации и допуск проверьте у организатора.')
    return result

def channel(org, handle):
    def parse(page, url):
        posts = page.select('.tgme_widget_message[data-post]')
        seen = set()
        for post in posts:
            key = post['data-post']
            stamp = post.select_one('time[datetime]')
            if not stamp or not re.fullmatch(re.escape(handle)+r'/\d+',key,re.I) or key in seen:
                continue
            seen.add(key)
            published = datetime.fromisoformat(stamp['datetime'].replace('Z','+00:00')).astimezone(MSK)
            if now()-published > timedelta(days=35):
                continue
            message = post.select_one('.tgme_widget_message_text')
            body = txt(message)
            body = re.sub(r'кейс\s*[‑–—-]\s*чемп','кейс-чемп',body,flags=re.I)
            if not CLOSED.search(body) and (not INVITE.search(body) or not cutoff(body,published) or len(LIMIT.findall(body))!=1):
                from qwen import consider
                consider('https://t.me/'+key,org,body,published)
            if not (CASES.search(body) or HACK.search(body)) or not INVITE.search(body):
                continue
            if re.search(r'защита проектов|итоги хакатона|приз[её]ры|прош[её]л хакатон',body,re.I):
                continue
            title = next((s for s in message.stripped_strings if CASES.search(s) or HACK.search(s)),body)
            if len(title)<14 or len(title)>140:
                title = body
            result = post_event(org, 'https://t.me/'+key, title, body, published)
            if result.get('review') and (now()-published>timedelta(days=7) or not re.search(r'заявк|регистрируй|регистрация открыта|дедлайн',body,re.I)):
                continue
            yield result
        if not seen:
            raise ValueError('Не найдены датированные сообщения канала')
    return 'https://t.me/s/'+handle, parse

def season(url, org, title, marker):
    def parse(page, address):
        body = txt(page)
        if marker.casefold() not in body.casefold():
            raise ValueError('Не распознана страница соревнования')
        if not CLOSED.search(body) and INVITE.search(body):
            yield announcement(org,address,title,body)
    return url, parse

CHANNELS = {
    'Т-Банк · Т-Образование': channel('Т-Банк','tbank_education'),
    'Альфа-Банк · Альфа-Будущее': channel('Альфа-Банк','alfafuture'),
    'Авито · AvitoTech': channel('Авито','avitotech'),
    'Ozon Tech': channel('Ozon','ozon_tech'),
    'МТС · True Tech': channel('МТС','truetechcommunity'),
    'МТС · True Tech Старт': channel('МТС','truetechstudents'),
    'Иннополис · анонсы': channel('Университет Иннополис','universityinnopolis'),
    'СПбПУ · анонсы ИММиТ': channel('СПбПУ','immitspbstu'),
}
WATCH = {
    'МТС · True Tech Hack': season('https://truetechhack.ru/','МТС','True Tech Hack','True Tech Hack'),
    'Авито · Лаборатория кода': season('https://avito-start.action.group/','Авито','Лаборатория кода','Лаборатория кода'),
    'Ozon · Робозон': season('https://ozon-robozon.ru/','Ozon','Робозон','Робозон'),
    'Иннополис · Инноглобалхак': season('https://globalhack.innopolis.university/','Университет Иннополис','Инноглобалхак','ИННОГЛОБАЛХАК'),
    'Иннополис · AI Energy': season('https://aistudy.innopolis.university/aienergy','Университет Иннополис','AI Energy','AI Energy'),
    'НГУ · DeepCode Challenge': season('https://events.nsu.ru/hackathon/','НГУ','DeepCode Challenge','DeepCode Challenge'),
    'Сколтех × Сбер': season('https://events.skoltech.ru/ai-ml-modeli-sber','Сколтех и Сбер','AI-хакатон по переносимости ML-моделей','переносимости'),
}
EVENTS = r'/events/[\w-]+/?'
CAMPUS = {
    'МГТУ им. Баумана': ('https://bmstu.ru/events',listing('МГТУ им. Баумана',EVENTS)),
    'МГТУ · Калуга': ('https://kf.bmstu.ru/events',listing('МГТУ им. Баумана · Калуга',EVENTS)),
    'РЭУ им. Плеханова': ('https://www.rea.ru/events',listing('РЭУ им. Плеханова',EVENTS)),
    'Центральный университет': ('https://cu.ru/events',listing('Центральный университет',EVENTS)),
    'Университет Иннополис': ('https://innopolis.university/news/',listing('Университет Иннополис',r'/news/[\w-]+/?')),
    'СПбГУ': ('https://events.spbu.ru/',listing('СПбГУ',r'/[\w-]+/?')),
    'СПбПУ · ИММиТ': ('https://immit.spbstu.ru/events/',listing('СПбПУ',EVENTS)),
}
