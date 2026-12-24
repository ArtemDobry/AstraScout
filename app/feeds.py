"""Public pages only. Keep source facts separate from presentation."""
from bs4 import BeautifulSoup
import re, subprocess, hashlib
from urllib.parse import urlsplit,urljoin
from datetime import datetime,date,timedelta,timezone
MSK=timezone(timedelta(hours=3))
def now():return datetime.now(MSK)
def txt(node):return ' '.join(node.get_text(' ',strip=True).split()) if node else ''
def fetch(url):
    request=['curl','-fsSL','--proto','=https','--max-time','18','--max-filesize','6000000','--compressed',url]
    try:
        data=subprocess.run(request,capture_output=True,check=True,timeout=22).stdout
    except subprocess.CalledProcessError as error:
        if error.returncode not in (7,28,52,56,92):
            raise
        # A second attempt over HTTP/1.1 also covers intermittent HTTP/2 errors.
        retry=['curl','-fsSL','--http1.1','--proto','=https','--max-time','32','--max-filesize','6000000','--compressed',url]
        try:
            data=subprocess.run(retry,capture_output=True,check=True,timeout=36).stdout
        except subprocess.CalledProcessError as failed:
            raise RuntimeError(f'curl {failed.returncode} on {urlsplit(url).hostname}') from failed
    return BeautifulSoup(data.decode('utf8'),'html.parser')
def num(s):return int(re.sub(r'\D','',s))
def ru(s,year=None):
    match=re.search(r'(\d{1,2}) (января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)(?: (20\d\d))?',s.lower())
    if not match or not (match[3] or year):return None
    return date(int(match[3] or year),'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split().index(match[2])+1,int(match[1])).isoformat()
def rub(s):
    m=re.search(r'(?<![\d.,])(\d[\d ]*)\s*(?:₽|руб)',s)
    return (num(m[1]),'RUB') if m else None
def event_key(url):
    return hashlib.sha256(url.split('?')[0].rstrip('/').encode()).hexdigest()[:16]
def event(url,title,org,kind='Хакатон',**kw):
    assert url.startswith('https://') and title and urlsplit(url).hostname
    data=dict(url=url,title=title,org=org,type=kind,format='unknown',city='',student=False,final='',access='check',team=[0,0],prize=None,dirs=[],desc='',eligibility='',deadline=None,submit=None,time=None,note='',sourceOnly=False)
    data.update(kw)
    if not data['dirs']:
        s=(title+' '+data['desc']).lower()
        data['dirs']=[v for k,v in [('финанс|банк|финтех','Финтех'),('продукт|дизайн|product','Продукт'),('данн|нейросет|\\bai\\b|ии-|ml-мод','Данные'),('код|разработ|программ','Разработка'),('маркетинг','Маркетинг')] if re.search(k,s)] or ['Другое']
    data['id']='e'+event_key(url)
    return data

def hacklist(b,url):
    if not b.select_one('a[href^="/itevents/"]'):raise ValueError('catalog')
    seen=set()
    for el in b.select('h2,h3'):
        if 'Прошедшие' in txt(el):break
        a=el.select_one('a[href]') or el.find_parent('a')
        if not a or not re.fullmatch('/itevents/[a-zA-Z0-9_-]+/',a.get('href','')) or a['href'] in seen:continue
        seen.add(a['href'])
        link=urljoin(url,a['href']);page=fetch(link);s=txt(page)
        meta={txt(x):txt(x.find_next_sibling('dd')) for x in page.select('dt')}
        title=txt(page.h1); fmt=meta.get('Формат','');who=meta.get('Для кого','')
        if not title or not meta or re.search('митап|вебинар|конференция',title,re.I):continue
        city=re.search(r'\(([^)]+)\)',fmt)
        mode='hybrid' if 'Онлайн' in fmt and 'Офлайн' in fmt else 'online' if 'Онлайн' in fmt else 'offline' if 'Офлайн' in fmt else 'unknown'
        kind='Кейс-чемпионат' if 'кейс' in title.lower() else 'Олимпиада' if 'олимпиад' in title.lower() else 'Хакатон'
        yield event(link,title,meta.get('Организатор','HackList'),kind,format=mode,city=city[1] if city else '',student='студент' in who.lower(),eligibility=who,deadline=ru(meta.get('Регистрация','')),prize=rub(s),access='domestic' if 'Екатеринбург' in fmt else 'check',desc=meta.get('Когда','')+' · '+fmt,sourceOnly=True)

def codenrock(b,url):
    cards=b.select('a[href^="/contests/"]')
    if not cards:raise ValueError('catalog')
    for a in cards:
        title=txt(a.h3);desc=txt(a.p);deadline=ru(txt(a.select_one('[data-testid$="registration-dates"]')))
        if not deadline or not re.search('хакатон|hackathon|олимпиад|кейс-чемпионат|Гик-батл',title,re.I):continue
        by=re.search(r'(?:соревнование|хакатон|чемпионат|олимпиада) от ([^.,:]{2,75}?)(?= по | для |[.,:]|$)',desc,re.I)
        org='Сбер и Phystech.Genesis' if 'Снежный Гик' in title else by[1] if by else 'Codenrock'
        kind='Олимпиада' if 'олимпиад' in title.lower() else 'Соревнование' if 'Гик-батл' in title else 'Кейс-чемпионат' if 'кейс-чемпионат' in title.lower() else 'Хакатон'
        yield event(urljoin(url,a['href']),title,org,kind,deadline=deadline,desc=desc,student='для студент' in desc.lower(),prize=rub(txt(a)),sourceOnly=True,access='domestic' if org.startswith('Сбер') else 'check')

def zero(b,url):
    if not b.select('article.event'):raise ValueError('catalog')
    for a in b.select('article.event[data-games="0"][data-format="online"]'):
        if a.get('data-russia') not in ('not_excluded','unclear'):continue
        link=a.h2.a['href'];title=txt(a.h2).replace('↗','').strip()
        if re.search('включает резидентов России в исключения|резиденты РФ исключены',txt(a.details),re.I) or 'genesis.smartsng.dev' in link or 'winter of code' in title.lower():continue
        t=a.select('.timings strong')
        if len(t)<3:continue
        appl=txt(t[1]);submission=txt(t[2]); terms=txt(a.details).split('Что требуется.')[-1][:400]
        team=re.search(r'(\d+)–(\d+) (?:человек|участник)',terms)
        prize=txt(a.select_one('.prize'));m=re.match(r'\$([\d ]+)|([\d ]+) USDC',prize)
        money=(num(m[1] or m[2]),'USD' if m[1] else 'USDC') if m else None
        deadline=ru(appl) if re.match(r'^\d+ ',appl) else None
        if not deadline and a['data-sort']<now().date().isoformat():continue
        yield event(link,title,urlsplit(link).hostname,format='online',student='студент' in terms.lower(),deadline=deadline,
          team=list(map(int,team.groups())) if team else [0,0],prize=money,prizeNote=prize,eligibility=terms,desc=txt(a.select_one('.task')),
          note='Заявка: '+appl+'. Сдача / финал: '+submission,reference=a['data-sort'],sourceOnly=False)
def genesis(b,url):
    s=txt(b);end=re.search(r'по (\d+ января 2027) \(до (\d+:\d+) UTC\+3',s)
    assert end and 'Любая страна' in s and '$4 000' in s and '1–5' in s
    yield event(url,'SmartSNG Genesis Winter 2027','SmartSNG',deadline=ru(end[1]),time=end[2],format='online',team=[1,5],prize=(4000,'USD'),access='ok',dirs=['Продукт','Разработка','Данные','Бизнес'],desc='Выберите трек и решите задачу партнёра с 3 по 7 января. В продуктовом треке нужен кликабельный прототип.',eligibility='Любая страна. Нужен опыт в одном из направлений.',submit='2027-01-07',note='Сдача 7 января до 18:00. Онлайн-подведение итогов 12 января.')
def hse(b,url):
    s=txt(b);end=re.search(r'открыта до (\d+:\d+) мск (\d+ января)',s,re.I)
    assert end and 'января 2027' in s
    yield event(url,'Высшая лига 2026/27','НИУ ВШЭ','Олимпиада',student=True,deadline=ru(end[2],2027),time=end[1],access='domestic',dirs=['Экономика','Данные','Бизнес'],desc='Олимпиада студентов и выпускников. Онлайн-отбор в конце января — начале февраля. Заключительный этап в марте.',note='Расписание зависит от направления.')
def finfor(b,url):
    s=txt(b);assert '26-27' in s and 'Суперфинал' in s
    yield event(url,'FinFor 2026/27','FinFor','Кейс-чемпионат',student=True,access='domestic',final='Москва' if 'приглашаются в Москву' in s else '',dirs=['Бизнес','Финтех'],desc='Оценить инвестиционный потенциал проекта и предложить решение для привлечения капитала.',note='Сроки и состав команды уточняйте в региональном регламенте.',reference='2027-06-30')
def msu(b,url):
    s=txt(b);m=re.search(r'Регистрация до (\d+ апреля) (\d+:\d+)',s)
    assert m and 'Апр 2027' in s
    yield event(url,'Ломоносов · Финансовая аналитика','МГУ','Олимпиада',student=True,access='domestic',city='Москва',deadline=ru(m[1],2027),note='На портале указано '+m[2]+'. Проверьте сроки отдельных туров и часовой пояс.',dirs=['Финтех','Экономика'],desc='Универсиада экономического факультета для студентов и выпускников бакалавриата и специалитета. Период мероприятия с 28 декабря.')
FEEDS={
 'HackList':('https://hacklist.ru/',hacklist),
 'Codenrock':('https://codenrock.com/',codenrock),
 'ZeroHub':('https://web.zerohub.ru/hackathons/',zero),
 'SmartSNG':('https://genesis.smartsng.dev/',genesis),
 'ВШЭ':('https://olymp.hse.ru/ma/',hse),
 'FinFor':('https://finfor.ru/',finfor),
 'МГУ':('https://universiade.msu.ru/rus/event/10884/',msu)}

def changellenge(b,url):
    """Scan both public listing formats. A card date alone is not a registration deadline."""
    events=fetch(urljoin(url,'/event/'))
    if not events.select_one('.events-grid') or not (b.select_one('.champ-card') or 'Кейс-чемпионаты и хакатоны' in txt(b)):
        raise ValueError('Не найдена структура каталога Changellenge')
    seen=set()
    for c in b.select('.champ-card')+events.select('.event-card'):
        title=txt(c.select_one('h3'))
        label=txt(c.select_one('.event-card__subtitle'))
        if not title or re.search('учебник|вебинар|тренаж[её]р|подкаст|демо[- ]|мастер-класс',title,re.I):continue
        if re.search('заверш[её]н|регистрация закрыта|уже ид[её]т',txt(c),re.I):continue
        if re.search('хакатон|hackathon|hack&change',title+' '+label,re.I):kind='Хакатон'
        elif re.search(r'кейс[- –—]?(?:чемпионат|турнир)|case (?:cup|championship|competition)|\bcup\b|\bчемпионат\b',title+' '+label,re.I):kind='Кейс-чемпионат'
        else:continue
        a=c.select_one('.event-card__link[href],.champ-card__title a[href]')
        if not a:continue
        link=urljoin(url,a['href']).split('?')[0]
        if not re.fullmatch(r'https://changellenge.com/(?:event|championships)/[a-zA-Z0-9_-]+/?',link):continue
        key=re.sub(r'\W','',title.casefold())
        if key in seen:continue
        seen.add(key)
        org=label.split('•')[0].strip() if '•' in label else 'Changellenge'
        desc=txt(c.select_one('p'))
        m=re.search(r'(?:регистрац\w*|регистрируйтесь|заявки) до (\d{1,2} [а-я]+ 20\d\d)',txt(c),re.I)
        yield event(link,title,org,kind,deadline=ru(m[1]) if m else None,
                    reference=(now().date()+timedelta(days=2)).isoformat(),desc=desc,
                    note='Проверьте сроки и условия на странице Changellenge.',sourceOnly=True,
                    student=bool(re.search('для студент|студенческ',title+' '+desc,re.I)),prize=rub(txt(c)))
FEEDS['Changellenge']=('https://changellenge.com/championships/',changellenge)
