"""Only manually vetted recurring series enter the forecast."""
from pathlib import Path
import json
import re
from feeds import now

SERIES = json.loads(Path(__file__).with_name('expected.json').read_text())

def matches(series,event):
    end = event.get('deadline') or ''
    if not end.startswith(str(series['year'])+'-') or end > series['until']:
        return False
    if event.get('type') != ('Хакатон' if series['kind']=='hack' else 'Кейс-чемпионат'):
        return False
    name = re.sub(r'[^а-яa-z0-9]+',' ',event['title'].casefold().replace('ё','е')).strip()
    if series.get('exclude') and re.search(series['exclude'],name):
        return False
    return bool(re.search(series['match'],name))

def upcoming(events, today=None):
    today = today or now().date().isoformat()
    result = []
    for series in SERIES:
        if series['until']<today:
            continue
        editions=[e for e in events if matches(series,e)]
        active=next((e for e in editions if e['listed'] and e['deadline']>=today),None)
        if not active and any(e['deadline']<today for e in editions):
            continue
        public={k:v for k,v in series.items() if k not in ('match','exclude')}
        result.append(dict(public,active=active['id'] if active else None))
    return result
