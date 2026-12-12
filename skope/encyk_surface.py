"""Explicit Skope provider for EncyK's bounded, private read-only surface.
Not a Skope native V11 extractor, not a KQP implementation. The source backend
remains the existing EncyK/I26 reader. No canonical or index writes.
"""
from __future__ import annotations
import hashlib, json, re, subprocess, sys, zipfile
from pathlib import Path

FORMAT='encyk.experimental-oriented-surface/1'
FLAGS={'publication_authorized':False,'canonical_admission':False,'independent_qualification':'NOT_ESTABLISHED'}
GROUPS=('documentary','human','thematic')
V2_SHA='1c6b9f869b2cf49688cef0a41db8696c9b1975052b231429d2dab961ec62c124'

def need(ok,msg):
    if not ok: raise ValueError(msg)

def sha(b): return hashlib.sha256(b).hexdigest()
def encoded(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'Duplicate JSON key: '+k);d[k]=v
    return d

def decode(b): return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
def private(x): need(all(x.get(k)==v for k,v in FLAGS.items()) and x.get('publication_authorized') is False and x.get('canonical_admission') is False,'Private authority flags required')
def hex64(x): return isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) is not None

def group(a):
    if a['kind']=='DOCUMENTARY_OCCURRENCE': return 'documentary'
    need(a['kind']=='NATIVE_ASSERTION_OCCURRENCE','Unsupported atom kind')
    return 'human' if 'human_role' in a['origin'] else 'thematic'

def identity(a):
    x=a['identity']
    if group(a)=='documentary':
        need(set(x)=={'mission_id','occurrence_sha256'} and re.fullmatch(r'ENR-[0-9a-f]{32}',x['mission_id']) and hex64(x['occurrence_sha256']),'Invalid documentary identity')
        need(a['original']['source_id'] and a['original']['quote'] and type(a['original']['start_offset']) is int and a['original']['start_offset']>=0 and hex64(a['document_sha256']) and a['source']['sha256']==a['document_sha256'],'Invalid documentary locator')
        return ['documentary',x['mission_id'],x['occurrence_sha256']]
    need(set(x)=={'namespace_id','semantic_id'} and isinstance(x['namespace_id'],str) and x['namespace_id'] and re.fullmatch(r'KA[0-9]+',x['semantic_id']),'Invalid native identity')
    assertion=a['assertion'];p=a['proof'];need(assertion['id']==x['semantic_id']==p['KA'] and p['KS'] in assertion['sources'],'Native proof mismatch')
    ids={v['id'] for v in a['identities']};required={assertion['id'],assertion['subject'],assertion['predicate'],*assertion['sources']}
    for q in [assertion]+assertion.get('qualifiers',[]):
        required.add(q['predicate']);o=q['object']
        if o['kind']=='entity':required.add(o['id'])
    need(required<=ids and set(assertion['sources'])<={v['id'] for v in a['source_records']},'Native closure incomplete')
    need(all(v['local_ref']['namespace_id']==x['namespace_id'] for v in a['crosswalk_candidates']),'Crosswalk namespace mismatch')
    return ['native',x['namespace_id'],x['semantic_id']]

def read_surface(path:Path,pin:str):
    """Read exactly one pinned, bounded provider response; never extract archive paths."""
    path=path.resolve(strict=True);need(hex64(pin),'Explicit archive SHA256 required')
    need(path.stat().st_size<=4_000_000,'Archive exceeds limit');archive=path.read_bytes();need(sha(archive)==pin,'Surface archive SHA256 mismatch')
    import io
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        need(sorted(z.namelist())==['rapport.json','surface.json'],'Unexpected archive entries')
        need(z.getinfo('surface.json').file_size<=2_000_000 and z.getinfo('rapport.json').file_size<=100_000,'Surface uncompressed size exceeds bound')
        payload=z.read('surface.json');r=decode(z.read('rapport.json'));s=decode(payload)
    private(r);private(s)
    need(r['state']=='PASS_READ_ONLY_SURFACE' and s['format']==FORMAT and s['status']=='partial','Not a qualified private surface response')
    need(r['payload_sha256']==sha(payload) and r['payload_bytes']==len(payload) and r['selection']==s['selection'],'Surface receipt mismatch')
    need(r['concept']==s['concept']['dossier_id'],'Concept mismatch')
    need(all(hex64(v) for v in s['source_state_fingerprints'].values()),'Invalid snapshot fingerprints')
    sel=s['selection'];need(1<=sel['max_items']<=200 and 8192<=sel['max_bytes']<=2_000_000 and len(payload)<=sel['max_bytes'] and len(s['atoms'])<=sel['max_items'],'Invalid source budget')
    groups={k:[] for k in GROUPS};seen=set()
    for a in s['atoms']:
        k=group(a);key=encoded(identity(a));need(key not in seen,'Duplicate scoped occurrence');seen.add(key);groups[k].append(a)
    for k,rows in groups.items():
        total=sel['available_in_tested_scope'][k];n=sel['returned'][k];omit=sel['omitted_by_payload_budget'][k]
        need(all(type(v) is int and v>=0 for v in (total,n,omit)) and n==len(rows) and total==n+omit,'Source counts mismatch')
    return {k:v for k,v in s.items() if k!='atoms'},groups,r

def extract_live(args,destination:Path):
    """Skope provider delegates to pinned existing EncyK backend.
    The selection ceiling is a transport ceiling, not the final AI budget.
    """
    provider=args.provider.resolve(strict=True);need(sha(provider.read_bytes())==V2_SHA,'Surface V2 backend differs from reviewed file')
    cmd=[sys.executable,'-B','-X','utf8',str(provider)]
    for k in ('repo','collection','config','db','profile','inventory','concept','intent','min_free_gib'):
        value=getattr(args,k);need(value is not None,'Live provider requires --'+k.replace('_','-'));cmd.extend(['--'+k.replace('_','-'),str(value)])
    cmd.extend(['--policy','balanced','--max-items','200','--max-bytes','2000000','--output',str(destination)])
    # The provider performs the source guards and emits a newly created ZIP.
    subprocess.run(cmd,check=True,timeout=600)
    return sha(destination.read_bytes())


def cli(argv):
    """Explicit local operator command; never runs during discovery or imports."""
    import argparse
    p = argparse.ArgumentParser(prog="skope encyk-surface", description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    check = sub.add_parser("verify")
    check.add_argument("--surface", type=Path, required=True)
    check.add_argument("--pin", required=True)
    run = sub.add_parser("extract")
    for key in ("provider", "repo", "collection", "config", "db", "profile", "inventory", "output"):
        run.add_argument("--" + key, type=Path, required=True)
    run.add_argument("--concept", required=True)
    run.add_argument("--intent", required=True)
    run.add_argument("--min-free-gib", type=int, default=100)
    args = p.parse_args(argv)
    if args.action == "verify":
        _, groups, receipt = read_surface(args.surface, args.pin)
        print(json.dumps({"state": "PASS_PRIVATE_SURFACE", "counts": {k: len(v) for k, v in groups.items()}, "source_sha256": receipt["payload_sha256"]}))
    else:
        need(args.min_free_gib > 0, "Positive disk guard required")
        destination = args.output.resolve()
        need(destination.parent.is_dir() and not destination.exists(), "New external output required")
        need(not destination.is_relative_to(args.collection.resolve()), "Output outside collection required")
        # Atomic publication of the verified private transport, not of knowledge.
        import tempfile
        with tempfile.TemporaryDirectory(prefix=".skope-surface-", dir=destination.parent) as td:
            temp = Path(td) / "source.zip"
            pin = extract_live(args, temp)
            _, groups, _ = read_surface(temp, pin)
            need(not destination.exists(), "Output appeared")
            # Exclusive creation avoids overwriting even if another process races.
            with destination.open("xb") as f:
                f.write(temp.read_bytes())
        print(json.dumps({"state": "PASS_PRIVATE_SURFACE", "archive_sha256": pin, "counts": {k: len(v) for k, v in groups.items()}}))
