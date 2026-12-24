"""Public student channels and cross-post handling."""
import json
import re
from pathlib import Path
from partners import channel

REGISTRY = json.loads(Path(__file__).with_name('community.json').read_text())
COMMUNITY = {'ТГ · '+name: channel(name,handle) for handle,(name,*_) in REGISTRY.items()}
GROUPS = {'ТГ · '+name: group for name,group,*_ in REGISTRY.values()}

def normalized(title):
    title = re.sub(r'хакатон|hackathon|кейс[\s‑–—-]*чемпионат','',title.casefold())
    return re.sub(r'[^а-яa-z0-9]','',title.replace('ё','е'))

def merge_posts(items):
    """Retain hidden IDs for favorites and prefer a direct source over a repost."""
    active = {}
    for item in sorted(items,key=lambda e:(e['owner'] in COMMUNITY,e['added'],e['id'])):
        if not item['listed']:
            continue
        name = normalized(item['title'])
        key = (item['type'],item['deadline'] or item.get('submit'))
        group = active.setdefault(key,[])
        if item['owner'] in COMMUNITY and key[1] and any(
                min(len(other),len(name))>=10 and (other in name or name in other)
                for other in group):
            item['listed'] = False
        else:
            group.append(name)
