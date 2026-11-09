"""Private UNESCO mt1.10 evidence dossier from local EncyK + extracted Wikimedia.

No network, semantic approval, Wikidata exactMatch, or public redistribution.
A page text excerpt is context for research only, never a verified citation.
"""
from __future__ import annotations
import argparse,hashlib,json,re,sys
from pathlib import Path
PROFILE='skope.unesco-mt1-10-local-source-dossier/1.0'
class DossierError(ValueError):pass

def digest(b):return hashlib.sha256(b).hexdigest()


def is_mediawiki_redirect(text:str)->bool:
    """A MediaWiki redirect is a pointer, not a standalone article source."""
    return bool(re.match(r'^\ufeff?\s*#\s*redirect\b\s*:?\s*\[\[',text,re.I))

def read(path,max_bytes=8_000_000):
    if not path.is_file() or path.stat().st_size>max_bytes:raise DossierError('Missing/oversized input')
    b=path.read_bytes();return json.loads(b),digest(b)

def dossier(inv:dict,extracted:dict|None=None,*,inventory_sha=None,xml_manifest_sha=None,xml_root:Path|None=None):
    if inv.get('profile')!='encyklopedia.unesco-local-wikipedia-handoff/1.0' or inv.get('branch')!='unesco-mt1-10':
        raise DossierError('Wrong UNESCO research inventory')
    if inv.get('not_publication') is not True or inv.get('not_canonical') is not True or inv.get('approval_status')!='BLOCKED':
        raise DossierError('Research authority boundary violated')
    records=inv.get('records')
    if not isinstance(records,list) or len(records)!=41:raise DossierError('Expected 41 source concepts')
    wikis={}
    if extracted is not None:
        if (extracted.get('profile')!='encyklopedia.unesco-enwiki-text-evidence/1.0' or
            extracted.get('private') is not True or extracted.get('public_upload_authorized') is not False or
            extracted.get('source_inventory_sha256')!=inventory_sha):
            raise DossierError('Local text manifest mismatches this exact inventory')
        if xml_root is None:raise DossierError('Root of local extracted files required')
        for p in extracted.get('pages',[]):
            pid=p.get('page_id');f=p.get('relative_path')
            if type(pid) is not int or pid in wikis:raise DossierError('Repeated page identifier')
            if f is not None:
                if not re.fullmatch(r'page-[1-9][0-9]*\.wikitext\.txt',str(f)) or f!=f'page-{pid}.wikitext.txt':
                    raise DossierError('Unsafe text filename')
                file=xml_root/f
                if file.is_symlink() or not file.is_file() or file.stat().st_size>16_000_000:
                    raise DossierError('Local text file not available')
                data=file.read_bytes()
                if digest(data)!=p.get('sha256'):raise DossierError('Text digest mismatch')
                # The digest verifies local bytes, NOT the relationship to the
                # requested page/revision in a different SQL dump snapshot.
                # Keep mismatching observations for research, but do not offer
                # their text or paths as eligible context to the AI intake.
                title_ok=p.get('inventory_title_agrees') is True
                revision_ok=p.get('inventory_revision_agrees') is True
                is_redirect=is_mediawiki_redirect(data[:4096].decode('utf8','replace'))
                eligible=title_ok and revision_ok and not is_redirect
                wikis[pid]={'page_id':pid,'title':p.get('title'),'revision_id':p.get('revision_id'),
                            'text_sha256':p['sha256'],
                            'title_agrees':title_ok,'revision_agrees':revision_ok,
                            'ai_context_eligible':eligible,'mediawiki_redirect':is_redirect,
                            'source_integrity_status':('REDIRECT_CONTEXT_ONLY' if is_redirect else
                                ('CANDIDATE_MATCHED' if eligible else 'INVENTORY_MISMATCH_UNUSABLE'))}
                if eligible:
                    wikis[pid]['local_private_path']=str(file.resolve())
                    wikis[pid]['context_excerpt_unverified']=data.decode('utf8','replace')[:950]
    out=[]
    names=set()
    for r in records:
        cid=r.get('unesco_id')
        if not isinstance(cid,str) or cid in names:raise DossierError('Invalid/duplicate concept')
        names.add(cid)
        refs=[]
        for page in r.get('wikipedia_en_inventory',[]):
            pid=page.get('page_id')
            if type(pid) is not int:raise DossierError('Invalid page_id')
            candidate=wikis.get(pid)
            if candidate is not None and candidate.get('ai_context_eligible') is True:
                exp_title=page.get('title')
                exp_revision=page.get('latest_revision_id')
                if (not isinstance(exp_title,str) or not isinstance(candidate.get('title'),str) or
                    exp_title.replace('_',' ')!=candidate['title'].replace('_',' ') or
                    exp_revision is None or str(exp_revision)!=str(candidate.get('revision_id'))):
                    candidate=dict(candidate)
                    candidate['ai_context_eligible']=False
                    candidate['source_integrity_status']='INVENTORY_MISMATCH_UNUSABLE'
                    candidate.pop('context_excerpt_unverified',None)
                    candidate.pop('local_private_path',None)
            refs.append({'page_id':pid,'wikidata_qid_candidate':r.get('wikidata',{}).get('qid'),
                         'wikipedia_page_metadata':page,'local_text':candidate})
        out.append({'unesco_id':cid,'unesco_source_uri':r.get('unesco_uri'),
                    'unesco_preferred_labels':r.get('unesco_preferred_labels'),
                    'wikidata':r.get('wikidata'),'wikipedia_en':refs,
                    'canonical_KQ':None,'canonical_KA':[],'canonical_KS':[],
                    'factual_verification':'PENDING','source_rights_review':'PENDING',
                    'ai_proposal_status':'NOT_REQUESTED'})
    return {'profile':PROFILE,'branch':'unesco-mt1-10','one_branch_kristal':True,
            'inventory_sha256':inventory_sha,'xml_manifest_sha256':xml_manifest_sha,
            'entries':out,'concept_count':41,'private':True,'not_canonical':True,
            'automatic_kq_minting':False,'public_upload_authorized':False,
            'source_excerpt_status':'UNVERIFIED_RESEARCH_CONTEXT'}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inventory',type=Path,required=True)
    p.add_argument('--xml-manifest',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(argv)
    try:
        inv,sha=read(a.inventory)
        xm,xsha=read(a.xml_manifest,max_bytes=15_000_000) if a.xml_manifest else (None,None)
        v=dossier(inv,xm,inventory_sha=sha,xml_manifest_sha=xsha,
                  xml_root=a.xml_manifest.parent if a.xml_manifest else None)
        if a.out.exists() or any((p/'.git').exists() for p in a.out.resolve().parents):
            raise DossierError('Output must be new and outside a Git checkout')
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with a.out.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n')
        print(json.dumps({'status':'PRIVATE_UNVERIFIED_DOSSIER','concepts':41,'out':str(a.out)}));return 0
    except (DossierError,ValueError,TypeError,KeyError,OSError) as e:
        print(json.dumps({'status':'BLOCKED','error':str(e)}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
