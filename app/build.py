"""Generate the website from public feed data only."""
import json
import sys
import tempfile
from pathlib import Path
import store
import os
import qwen
from expected import upcoming
from copy import deepcopy

ROOT = store.BASE
CACHE = ROOT / 'catalog.json'

def update(previous):
    key=os.environ.pop("QWEN_API_KEY","")
    qwen.PENDING.clear()
    with tempfile.TemporaryDirectory() as tmp:
        store.DB = Path(tmp) / 'feeds.sqlite'
        store.init()
        with store.connect() as db:
            for raw in previous['events']:
                e = raw.copy()
                owner, added, checked = (e.pop(k) for k in ('owner', 'added', 'checked'))
                listed = e.pop('listed')
                e.pop('stale')
                if owner in store.FEEDS:
                    db.execute('insert into feed_cache values(?,?,?,?,?,?)',
                               (e['id'],owner,json.dumps(e),added,checked,listed))
            for src in previous['sources']:
                db.executemany('insert into feed_review values(?,?,?)',
                               [(src['name'],r['url'],r['title']) for r in src['review']])
        store.refresh()
        result = store.catalog()
        for source in result['sources']:
            if source['error']:
                source['error'] = 'Источник временно недоступен'
        if not any(e['listed'] for e in result['events']):
            raise RuntimeError('Empty catalog, keeping previous deployment')
        if key:
            try:
                enhanced=deepcopy(result)
                qwen.enrich(previous,enhanced,key)
                result=enhanced
            except Exception as exc:
                print("Qwen unavailable:",type(exc).__name__)
        if 'qwen' in previous and 'qwen' not in result:
            result['qwen']=previous['qwen']
        return result

if __name__ == '__main__':
    data = json.loads(CACHE.read_text())
    if '--refresh' in sys.argv:
        data = update(data)
        CACHE.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True))
    out = ROOT / 'public'
    out.mkdir(exist_ok=True)
    template = (ROOT / 'app/index.html').read_text()
    payload = dict(events=data['events'],sources=data['sources'],expected=upcoming(data['events']))
    encoded = json.dumps(payload,ensure_ascii=False).replace('<',r'\u003c')
    (out / 'index.html').write_text(template.replace('__DATA__', encoded))
    (out / 'version.json').write_text(json.dumps({'latest':max(s['checked'] for s in data['sources'])}))
