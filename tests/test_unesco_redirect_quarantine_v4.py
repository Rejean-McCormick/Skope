import importlib.util,pathlib,tempfile,hashlib,unittest
p=pathlib.Path(__file__).resolve().parents[1]/'tools/unesco_local_source_dossier.py'
s=importlib.util.spec_from_file_location('dossier_rfix',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class TestRedirectQuarantine(unittest.TestCase):
 def test_redirect_is_not_ai_context(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);b=b'#REDIRECT [[Literacy]]\n';(root/'page-42.wikitext.txt').write_bytes(b)
   inventory={'profile':'encyklopedia.unesco-local-wikipedia-handoff/1.0','branch':'unesco-mt1-10',
      'not_publication':True,'not_canonical':True,'approval_status':'BLOCKED',
      'records':[{'unesco_id':f'concept{i+1}','wikidata':{'qid':None},
                  'wikipedia_en_inventory':[{'page_id':42,'title':'Illiteracy','latest_revision_id':17}] if i==0 else []} for i in range(41)]}
   manifest={'profile':'encyklopedia.unesco-enwiki-text-evidence/1.0','private':True,
      'public_upload_authorized':False,'source_inventory_sha256':'a'*64,
      'pages':[{'page_id':42,'title':'Illiteracy','revision_id':'17','relative_path':'page-42.wikitext.txt',
      'sha256':hashlib.sha256(b).hexdigest(),'inventory_title_agrees':True,'inventory_revision_agrees':True}]}
   dossier=m.dossier(inventory,manifest,inventory_sha='a'*64,xml_root=root)
   p=dossier['entries'][0]['wikipedia_en'][0]['local_text']
   self.assertTrue(p['mediawiki_redirect'])
   self.assertFalse(p['ai_context_eligible'])
   self.assertEqual(p['source_integrity_status'],'REDIRECT_CONTEXT_ONLY')
   self.assertNotIn('local_private_path',p)
   self.assertNotIn('context_excerpt_unverified',p)
if __name__=='__main__':unittest.main()
