"""Read-only local documentary and Wikidata acquisition for source-first producers.
Uses existing Skope fastio and compact DB; never builds indexes or scans a dump.
Wikipedia offset reader is adapted from EncyK V9 References.read.
"""
from __future__ import annotations
import hashlib, json, re, sqlite3, xml.etree.ElementTree as ET
from pathlib import Path
from contextlib import ExitStack, closing
from . import db, fastio, scope_common
QID=re.compile(r'Q[1-9][0-9]*\Z')

def stamp(p):
    p=Path(p).resolve(strict=True);s=p.stat();return {'path':str(p),'size':s.st_size,'mtime_ns':s.st_mtime_ns}

def ro(p):
    c=sqlite3.connect(Path(p).resolve(strict=True).as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c

class WikidataGraph:
    def __init__(self,path):self.path=path
    def __enter__(self):self.conn=db.connect(self.path);return self
    def __exit__(self,*a):self.conn.close()
    def page(self,anchor,pid,direction,cursor=0,limit=1000):
        if not QID.fullmatch(anchor) or not re.fullmatch(r'P[1-9][0-9]*',pid) or direction not in ('in','out') or not 1<=limit<=1000:raise ValueError('Invalid discovery route')
        key,neighbor=('target_id','subject_id') if direction=='in' else ('subject_id','target_id')
        sql=f'SELECT {neighbor} AS neighbor,statement_count,best_rank FROM entity_edge WHERE {key}=? AND property_id=? AND {neighbor}>? AND best_rank>0 ORDER BY {neighbor} LIMIT ?'
        args=(int(anchor[1:]),int(pid[1:]),int(cursor),int(limit))
        plan=[str(r[3]) for r in self.conn.execute('EXPLAIN QUERY PLAN '+sql,args)]
        if not any('SEARCH entity_edge' in x and key+'=' in x for x in plan):raise ValueError('Indexed discovery route required')
        return [dict(r) for r in self.conn.execute(sql,args)]

class WikidataReader:
    def __init__(self):self.provenance={'mode':'skope-native-source-access','source_modified':False,'scan_entire_dump':False}
    def determine_source(self,source,index):
        p=Path(source).resolve(strict=True)
        if not p.is_file() or not p.name.lower().endswith(('.json.bz2','.json.gz','.json','.jsonl')):raise ValueError('Explicit supported source file required')
        return p
    def iter_entities(self,source,index,wanted,cancel):
        source=Path(source);wanted=set(wanted)
        if not wanted or not all(QID.fullmatch(q) for q in wanted):raise ValueError('Invalid QID inventory')
        if source.suffix=='.jsonl':
            # Explicit bounded cache, not a compressed dump or an implicit scan.
            self.provenance['mode']='explicit-jsonl-cache';seen=set()
            with source.open('rb') as f:
                for line in f:
                    if cancel():raise InterruptedError()
                    r=json.loads(line);q=r.get('id')
                    if q in wanted:
                        if q in seen:raise ValueError('Duplicate cached QID '+q)
                        seen.add(q);yield r
            return
        idx=Path(index).resolve(strict=True);working=next((p for p in idx.parents if p.name=='30_working'),None)
        if working is None or not source.resolve().is_relative_to(working.parent/'10_sources'):raise ValueError('Dump/index not within configured source volume')
        root=working.parent;ok,info=scope_common.fast_access_status(root,source)
        if not ok or not info['random_access_ready']:raise ValueError('Skope random access unavailable; no full scan')
        loc=Path(info['locator_path']);comp=Path(info['compression_index_path']);paths=[source,idx,loc]+([comp] if source.suffix in ('.bz2','.gz') else [])
        before=[stamp(p) for p in paths];self.provenance.update({'inputs':before,'backend':info['runtime_backend']})
        with closing(db.connect(idx)) as c:
            md=db.meta(c);desc=scope_common.dump_descriptor(root,source)
            if md.get('dump_sha1') and md['dump_sha1']!=desc.get('sha1'):raise ValueError('Compact index/dump generation mismatch')
        rows=[]
        with fastio.DenseQidLocatorReader(loc) as reader:
            for q in wanted:
                r=reader.get(int(q[1:]))
                if r:rows.append((r[0],r[1],q))
        with fastio.DumpStream(source,index_path=comp,root=root,threads=4) as stream:
            if not stream.random_access or (source.suffix in ('.bz2','.gz') and not stream._index_loaded):raise ValueError('Compression index not loaded; no sequential fallback')
            for i,(offset,length,q) in enumerate(sorted(rows),1):
                if cancel():raise InterruptedError()
                if not 0<length<=25_000_000:raise ValueError('Invalid locator length '+q)
                stream.seek(offset);raw=fastio.normalize_dump_line(stream.read(length));r=json.loads(raw)
                if r.get('id')!=q:raise ValueError('Locator/QID mismatch '+q)
                yield r
                if i%200==0:print(f'Skope: {i}/{len(wanted)} full entities',flush=True)
        if before!=[stamp(p) for p in paths]:raise ValueError('Source/index changed during extraction')
        self.provenance['unlocated_qids']=sorted(wanted-{q for _,_,q in rows})

class WikipediaReader:
    """Exact local page revision, no network, no inferred claim."""
    def __init__(self,wiki,direct,xml):self.paths=[Path(p) for p in (wiki,direct,xml)]
    def __enter__(self):
        self.before=[stamp(p) for p in self.paths];self.stack=ExitStack()
        try:
            self.wiki=self.stack.enter_context(closing(ro(self.paths[0])));self.direct=self.stack.enter_context(closing(ro(self.paths[1])));self.xml=self.stack.enter_context(self.paths[2].open('rb'))
            self.wiki.execute('SELECT qid,page_id FROM wiki_qid LIMIT 0');self.wiki.execute('SELECT page_id,title,latest_revision,ns,redirect FROM wiki_pages LIMIT 0');self.direct.execute('SELECT page_id,byte_offset,byte_length,namespace,title,revision_id,is_redirect FROM pages LIMIT 0')
            return self
        except BaseException:self.stack.close();raise
    def __exit__(self,*a):
        self.stack.close()
        if a[0] is None and self.before!=[stamp(p) for p in self.paths]:raise ValueError('Wikipedia source/index changed during acquisition')
    def routes(self,qid):
        if not QID.fullmatch(qid):raise ValueError('Invalid QID')
        return [dict(r) for r in self.wiki.execute('SELECT p.page_id,p.title,p.latest_revision FROM wiki_qid q JOIN wiki_pages p ON p.page_id=q.page_id WHERE q.qid=? AND p.ns=0 AND p.redirect=0 ORDER BY p.page_id LIMIT 25',(qid,))]
    def read(self,route):
        pid=int(route['page_id']);revision=str(route['latest_revision']);r=self.direct.execute('SELECT * FROM pages WHERE page_id=?',(pid,)).fetchone()
        if not r or int(r['namespace'])!=0 or int(r['is_redirect']) or str(r['revision_id'])!=revision:raise ValueError('Exact XML revision unavailable')
        n=int(r['byte_length']);off=int(r['byte_offset'])
        if not 0<n<=64*1024*1024 or off<0:raise ValueError('Invalid XML locator')
        self.xml.seek(off);raw=self.xml.read(n)
        if len(raw)!=n or not raw.startswith(b'<page>') or not raw.endswith(b'</page>'):raise ValueError('Index/XML mismatch')
        root=ET.fromstring(raw);title=root.findtext('title');body=root.findtext('revision/text')
        if root.findtext('id')!=str(pid) or root.findtext('ns')!='0' or root.findtext('revision/id')!=revision or title!=r['title'] or title.replace(' ','_')!=route['title'].replace(' ','_') or root.find('redirect') is not None or not body or not body.strip():raise ValueError('Page/XML mismatch')
        return {'page_id':pid,'revision_id':revision,'title':title,'language':'en','body':body,'body_sha256':hashlib.sha256(body.encode()).hexdigest(),'raw_xml_sha256':hashlib.sha256(raw).hexdigest(),'byte_offset':off,'byte_length':n,'url':f'https://en.wikipedia.org/w/index.php?oldid={revision}','status':'DOCUMENTARY_SOURCE_NOT_CLAIM'}
