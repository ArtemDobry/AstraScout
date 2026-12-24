from feeds import *
from direct import LISTS, SEASONS
from partners import CHANNELS, WATCH, CAMPUS
from community import COMMUNITY, GROUPS, merge_posts
LISTS = {**LISTS, **CHANNELS, **CAMPUS, **COMMUNITY}
FEEDS = {**FEEDS, **LISTS, **SEASONS, **WATCH}
import sqlite3,json,threading,concurrent.futures as cf
from pathlib import Path
from contextlib import closing
BASE=Path(__file__).resolve().parents[1]
DB=BASE/'data/catalog.sqlite3'
lock=threading.Lock()
def connect():
    db=sqlite3.connect(DB,timeout=12)
    db.execute('pragma foreign_keys=on')
    return db
def init():
    with closing(connect()) as db:
        if not db.execute('pragma user_version').fetchone()[0]:db.executescript((BASE/'database/schema.sql').read_text())
        db.executescript('''CREATE TABLE IF NOT EXISTS feed_review(owner text, url text, title text, primary key(owner,url));
        CREATE TABLE IF NOT EXISTS feed_cache(key text primary key, owner text, facts text, added text, checked text, listed int);
        CREATE TABLE IF NOT EXISTS feed_log(name text primary key,url text,checked text,found int,error text);''')
def valid(e):
    return (e['deadline'] or e.get('reference',''))>=now().date().isoformat()
def refresh_one(name):
    url,parser=FEEDS[name]
    stamp=now().isoformat(timespec='seconds')
    error=''
    try:
        rows=list(parser(fetch(url),url))
        review=[(name,e['url'],e['title']) for e in rows if e.get('review')]
        batch={e['id']:e for e in rows if 'id' in e and valid(e)}
        if not rows and name not in LISTS and name not in WATCH and parser is not changellenge:raise ValueError('Нет актуальных записей')
    except Exception as exc:
        error=str(exc)[:160];batch={}
    with closing(connect()) as db,db:
        if not error:
            db.execute('delete from feed_review where owner=?',(name,))
            db.executemany('insert or replace into feed_review values(?,?,?)', review)
            # Новости уходят с первой страницы до окончания регистрации.
            if name not in LISTS:
                db.execute('update feed_cache set listed=0 where owner=?',(name,))
            else:
                for link in [r['url'] for r in rows]:
                    db.execute("update feed_cache set listed=0 where owner=? and key=?",(name,'e'+event_key(link)))
            for key,e in batch.items():
                db.execute('''insert into feed_cache values(?,?,?,?,?,1)
                on conflict(key) do update set facts=excluded.facts,checked=excluded.checked,listed=1,owner=excluded.owner''',(key,name,json.dumps(e,ensure_ascii=False),stamp,stamp))
        db.execute('insert or replace into feed_log values(?,?,?,?,?)',(name,url,stamp,len(batch),error))
    return name,len(batch),error
def refresh():
    if not lock.acquire(False):return False
    try:
        with cf.ThreadPoolExecutor(4) as pool:
            for status in pool.map(refresh_one,FEEDS):print(status,flush=True)
        return True
    finally:lock.release()
def catalog():
    with closing(connect()) as db:
        sources=[dict(name=n,url=u,checked=t,count=c,error=err) for n,u,t,c,err in db.execute('select * from feed_log order by name')]
        for src in sources:
            src['mode']=GROUPS[src['name']] if src['name'] in GROUPS else 'Telegram' if src['name'] in CHANNELS else 'Мониторинг сезона' if src['name'] in WATCH else 'Лента' if src['name'] in LISTS else 'Страница сезона' if src['name'] in SEASONS else ''
            src['review']=[dict(url=u,title=t) for u,t in db.execute('select url,title from feed_review where owner=?',(src['name'],))]
        failed={s['name'] for s in sources if s['error']}
        items=[]
        for name,facts,added,checked,listed in db.execute('select owner,facts,added,checked,listed from feed_cache order by key'):
            e=json.loads(facts)
            items.append(dict(e,owner=name,added=added,checked=checked,listed=bool(listed and valid(e)),stale=name in failed))
        merge_posts(items)
        return dict(events=items,sources=sources)
if __name__=='__main__':
    init();refresh()
    for e in catalog()['events']:print(e['title'],e['deadline'],e['prize'])
