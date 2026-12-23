-- AstraScout v1. SQLite >= 3.38. Enable foreign_keys on every connection.
PRAGMA foreign_keys=ON;
BEGIN;
CREATE TABLE series(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, organizer TEXT,
 watching INTEGER NOT NULL DEFAULT 0 CHECK(watching IN (0,1))
);
CREATE TABLE events(
 id INTEGER PRIMARY KEY, series_id INTEGER NOT NULL REFERENCES series,
 edition TEXT NOT NULL CHECK(length(trim(edition))>0),
 title TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('hackathon','case','product','game','olympiad')),
 state TEXT NOT NULL DEFAULT 'unknown' CHECK(state IN ('unknown','announced','open','closed','running','finished','cancelled')),
 official_url TEXT, registration_url TEXT, rules_url TEXT,
 format TEXT CHECK(format IN ('online','offline','hybrid')), city TEXT, country TEXT,
 eligibility TEXT NOT NULL DEFAULT 'unknown' CHECK(eligibility IN ('unknown','allowed','restricted')),
 team_min INTEGER CHECK(team_min>=1), team_max INTEGER CHECK(team_max>=1),
 prize_minor INTEGER CHECK(prize_minor>=0), currency TEXT,
 details TEXT NOT NULL DEFAULT '{}' CHECK(json_type(details)='object'),
 CHECK(team_min<=team_max), CHECK(prize_minor IS NULL OR prize_minor=0 OR length(coalesce(currency,''))=3),
 UNIQUE(series_id,edition)
);
CREATE TABLE sources(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL UNIQUE,
 method TEXT NOT NULL CHECK(method IN ('html','xml','json','manual')),
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1))
);
CREATE TABLE runs(
 id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources,
 started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, ended_at TEXT,
 status TEXT NOT NULL CHECK(status IN ('running','ok','empty','error')),
 found INTEGER CHECK(found>=0), error TEXT
);
CREATE INDEX runs_by_source ON runs(source_id,started_at);
-- An unresolved candidate has no event_id until reviewed.
CREATE TABLE listings(
 id INTEGER PRIMARY KEY,source_id INTEGER NOT NULL REFERENCES sources,
 external_key TEXT NOT NULL, edition_key TEXT NOT NULL,
 url TEXT NOT NULL, event_id INTEGER REFERENCES events,
 seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 facts TEXT NOT NULL DEFAULT '{}' CHECK(json_type(facts)='object'),
 UNIQUE(source_id,external_key,edition_key)
);
CREATE INDEX listings_by_event ON listings(event_id);
CREATE TABLE milestones(
 id INTEGER PRIMARY KEY,event_id INTEGER NOT NULL REFERENCES events,
 code TEXT NOT NULL, label TEXT NOT NULL, local_date TEXT NOT NULL,
 local_time TEXT, zone TEXT,
 CHECK(date(local_date,'+0 days') IS local_date),
 CHECK(local_time IS NULL OR (length(local_time)=5 AND strftime('%H:%M',local_time) IS local_time AND local_time<'24:00')),
 UNIQUE(event_id,code)
);
CREATE INDEX calendar_days ON milestones(local_date);
CREATE TABLE changes(
 id INTEGER PRIMARY KEY,event_id INTEGER NOT NULL REFERENCES events,
 field TEXT NOT NULL, previous TEXT, replacement TEXT,
 origin TEXT NOT NULL CHECK(origin IN ('manual','source')),
 evidence_url TEXT, changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CHECK(previous IS NOT replacement), CHECK(origin='manual' OR evidence_url IS NOT NULL)
);
CREATE INDEX history ON changes(event_id,id);
CREATE TABLE personal(
 event_id INTEGER PRIMARY KEY REFERENCES events, favorite INTEGER NOT NULL DEFAULT 0 CHECK(favorite IN (0,1)),
 stage TEXT NOT NULL DEFAULT 'none' CHECK(stage IN ('none','discussing','registered','waiting','participating','finalist','won','eliminated','withdrawn')),
 participated INTEGER NOT NULL DEFAULT 0 CHECK(participated IN (0,1)),
 finalist INTEGER NOT NULL DEFAULT 0 CHECK(finalist IN (0,1)),
 won INTEGER NOT NULL DEFAULT 0 CHECK(won IN (0,1)),
 archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),
 notes TEXT NOT NULL DEFAULT '', team TEXT, links TEXT NOT NULL DEFAULT '[]' CHECK(json_type(links)='array'),
 locked_fields TEXT NOT NULL DEFAULT '[]' CHECK(json_type(locked_fields)='array'),
 CHECK(finalist<=participated AND won<=participated),
 CHECK(stage NOT IN ('participating','finalist','won') OR participated=1),
 CHECK(stage!='finalist' OR finalist=1),CHECK(stage!='won' OR won=1)
);
CREATE VIEW stats AS SELECT coalesce(sum(participated),0) participations,
 coalesce(sum(finalist),0) finals,coalesce(sum(won),0) wins FROM personal;
CREATE TABLE topics(name TEXT PRIMARY KEY NOT NULL, priority INTEGER NOT NULL DEFAULT 0);
CREATE TABLE event_topics(event_id INTEGER NOT NULL REFERENCES events, topic TEXT NOT NULL REFERENCES topics(name),PRIMARY KEY(event_id,topic));
CREATE TABLE preferences(key TEXT PRIMARY KEY NOT NULL,value TEXT NOT NULL CHECK(json_valid(value)));
CREATE TABLE notifications(
 id INTEGER PRIMARY KEY, event_id INTEGER REFERENCES events,
 dedup_key TEXT NOT NULL UNIQUE, due_utc TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','sent','cancelled','failed')),
 payload TEXT NOT NULL CHECK(json_type(payload)='object')
);
CREATE INDEX pending ON notifications(status,due_utc);
PRAGMA user_version=1;
COMMIT;
