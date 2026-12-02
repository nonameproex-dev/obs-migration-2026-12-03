"""Evidence-preserving local memory; no inferred claims are saved as facts."""
import sqlite3,json,time,math,re,threading,hashlib
from collections import deque
from pathlib import Path

def tokens(text):
    words=re.findall(r'[가-힣A-Za-z0-9]+',text.lower())
    return set(words)|{w[i:i+2] for w in words for i in range(len(w)-1)}

class MemoryEngine:
    def __init__(self,path,clock=time.time):
        self.clock=clock;self.lock=threading.RLock();self.immediate={}
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(str(path),check_same_thread=False);self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY,speaker TEXT,kind TEXT,text TEXT,source TEXT,event_id TEXT,importance REAL,affect REAL,created REAL,last_access REAL,count INTEGER DEFAULT 1,active INTEGER DEFAULT 1,fact_key TEXT DEFAULT '',UNIQUE(speaker,kind,text));
        CREATE INDEX IF NOT EXISTS memory_speaker ON memories(speaker,active,created);
        CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY,speaker TEXT,role TEXT,text TEXT,source TEXT,event_id TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS relations(speaker TEXT PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS states(key TEXT PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS metrics(id INTEGER PRIMARY KEY,kind TEXT,data TEXT,created REAL);
        ''');self.db.commit()
    def state(self,key,default=None):
        with self.lock:
            r=self.db.execute('SELECT data FROM states WHERE key=?',(key,)).fetchone()
            return json.loads(r[0]) if r else default
    def save_state(self,key,data):
        with self.lock:self.db.execute('INSERT OR REPLACE INTO states VALUES(?,?)',(key,json.dumps(data,ensure_ascii=False)));self.db.commit()
    def add(self,speaker,kind,text,source,event_id,importance=.4,affect=.2,fact_key=''):
        if not text.strip() or len(text)>1000:return
        now=self.clock()
        with self.lock:
            if fact_key:
                self.db.execute('UPDATE memories SET active=0 WHERE speaker=? AND kind=? AND fact_key=? AND text<>?',(speaker,kind,fact_key,text))
            self.db.execute('''INSERT INTO memories(speaker,kind,text,source,event_id,importance,affect,created,last_access,fact_key) VALUES(?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(speaker,kind,text) DO UPDATE SET count=count+1,last_access=excluded.last_access,active=1,importance=max(importance,excluded.importance)''',
            (speaker,kind,text,source,event_id,importance,affect,now,now,fact_key))
            self.db.commit()
    def observe(self,event,affect=.2):
        with self.lock:self.immediate[event.speaker]={'text':event.text,'source':event.source,'event_id':event.id}
        if not event.text:return
        self.turn(event.speaker,'user',event.text,event.source,event.id)
        # Raw input is evidence that this was said, never evidence a game event was seen.
        important=.85 if re.search('기억해|중요|처음|이겼|졌어|죽었|승리|패배',event.text) else .35
        self.add(event.speaker,'episodic',event.text,event.source,event.id,important,affect)
        for pattern,key in [(r'(?:나는|난|저는|내)\s*(.{1,25}?)(?:을|를|이|가)?\s*(?:좋아해|좋아한다|좋아함|싫어해|싫어한다)',None),
                            (r'(?:내|제)\s*(?:이름|닉네임)은?\s*([^.!?]{1,24})','name')]:
            match=re.search(pattern,event.text)
            if match:
                fact=match.group(0);factkey=key or 'preference:'+re.sub(r'(을|를|이|가)$','',match.group(1).strip())
                self.add(event.speaker,'semantic',fact,event.source,event.id,.8,affect,factkey)
        if '기억해' in event.text:self.add(event.speaker,'long_term',event.text,event.source,event.id,.95,affect)
        with self.lock:
            repeated=self.db.execute("SELECT * FROM memories WHERE speaker=? AND kind='episodic' AND count>=3 AND active=1",(event.speaker,)).fetchall()
        for r in repeated:self.add(event.speaker,'long_term',r['text'],r['source'],r['event_id'],.85,r['affect'])
    def turn(self,speaker,role,text,source,event_id):
        with self.lock:
            self.db.execute('INSERT INTO turns(speaker,role,text,source,event_id,created) VALUES(?,?,?,?,?,?)',(speaker,role,text[:1000],source,event_id,self.clock()))
            self.db.execute('DELETE FROM turns WHERE id IN (SELECT id FROM turns WHERE speaker=? ORDER BY id DESC LIMIT -1 OFFSET 80)',(speaker,));self.db.commit()
    def working(self,speaker,limit=6):
        with self.lock:rows=self.db.execute('SELECT role,text FROM turns WHERE speaker=? ORDER BY id DESC LIMIT ?',(speaker,limit)).fetchall()
        return [{'role':r['role'],'content':r['text']} for r in reversed(rows)]
    def retrieve(self,speaker,query,limit=5):
        with self.lock:rows=self.db.execute('SELECT * FROM memories WHERE speaker=? AND active=1 ORDER BY importance DESC,created DESC LIMIT 800',(speaker,)).fetchall()
        q=tokens(query);now=self.clock();rank=[]
        for row in rows:
            r=dict(row);t=tokens(r['text']);rel=len(q&t)/max(1,len(q|t));recent=math.exp(-max(0,now-r['created'])/(86400*7))
            score=.52*rel+.18*recent+.2*r['importance']+.1*r['affect']
            r['score']=round(score,4);r['relevance']=rel;rank.append(r)
        selected=sorted(rank,key=lambda r:r['score'],reverse=True);unique=[];seen=set()
        for r in selected:
            if r['text'] in seen:continue
            seen.add(r['text']);unique.append(r)
            if len(unique)>=limit:break
        return unique
    def evidence_context(self,speaker,query,budget=1400):
        rows=self.retrieve(speaker,query);output=[];used=0
        for r in rows:
            line=f"[{r['kind']}|{r['source']}|{time.strftime('%m-%d',time.localtime(r['created']))}] {r['text']}"
            if used+len(line)>budget:break
            output.append(line);used+=len(line)
        return output
    def relation(self,speaker):
        with self.lock:r=self.db.execute('SELECT data FROM relations WHERE speaker=?',(speaker,)).fetchone()
        return json.loads(r[0]) if r else None
    def save_relation(self,speaker,data):
        with self.lock:self.db.execute('INSERT OR REPLACE INTO relations VALUES(?,?)',(speaker,json.dumps(data)));self.db.commit()
    def metric(self,kind,data):
        with self.lock:
            self.db.execute('INSERT INTO metrics(kind,data,created) VALUES(?,?,?)',(kind,json.dumps(data,ensure_ascii=False),self.clock()))
            self.db.execute('DELETE FROM metrics WHERE id IN (SELECT id FROM metrics ORDER BY id DESC LIMIT -1 OFFSET 2000)');self.db.commit()
    def stats(self):
        with self.lock:
            return {'memories':dict(self.db.execute('SELECT kind,count(*) FROM memories WHERE active=1 GROUP BY kind').fetchall()),'people':self.db.execute('SELECT count(*) FROM relations').fetchone()[0],'turns':self.db.execute('SELECT count(*) FROM turns').fetchone()[0]}
    def reset_working(self):
        with self.lock:self.immediate.clear();self.db.execute('DELETE FROM turns');self.db.commit()
    def forget(self,speaker):
        with self.lock:
            for table in ('memories','turns','relations'):self.db.execute(f'DELETE FROM {table} WHERE speaker=?',(speaker,))
            self.db.commit();self.immediate.pop(speaker,None)
