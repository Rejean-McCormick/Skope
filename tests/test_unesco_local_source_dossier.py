import importlib.util,pathlib,tempfile,json,hashlib,unittest
p=pathlib.Path(__file__).resolve().parents[1]/'tools/unesco_local_source_dossier.py'
s=importlib.util.spec_from_file_location('dossier',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class TestDossier(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
  root=pathlib.Path(self.t.name)
  self.raw=b'Test wikitext';(root/'page-42.wikitext.txt').write_bytes(self.raw)
  self.root=root
  self.inv={'profile':'encyklopedia.unesco-local-wikipedia-handoff/1.0','branch':'unesco-mt1-10','not_publication':True,'not_canonical':True,'approval_status':'BLOCKED','records':[{'unesco_id':f'concept{i+1}','wikidata':{'qid':'Q123','canonical_exact_match':False},'wikipedia_en_inventory':([{'page_id':42,'title':'Test','latest_revision_id':17}] if i==0 else [])}for i in range(41)]}
  self.sha='a'*64
  self.ex={'profile':'encyklopedia.unesco-enwiki-text-evidence/1.0','private':True,'public_upload_authorized':False,'source_inventory_sha256':self.sha,'pages':[{'page_id':42,'title':'Test','revision_id':'17','relative_path':'page-42.wikitext.txt','sha256':hashlib.sha256(self.raw).hexdigest(),'inventory_title_agrees':True,'inventory_revision_agrees':True}]}
 def test_source_text_verified_without_canonical_upgrade(self):
  d=m.dossier(self.inv,self.ex,inventory_sha=self.sha,xml_root=self.root)
  self.assertEqual(len(d['entries']),41)
  self.assertIn('Test',d['entries'][0]['wikipedia_en'][0]['local_text']['context_excerpt_unverified'])
  self.assertIsNone(d['entries'][0]['canonical_KQ']);self.assertFalse(d['public_upload_authorized'])
 def test_revision_mismatch_retained_but_ineligible(self):
  self.ex['pages'][0]['inventory_revision_agrees']=False
  d=m.dossier(self.inv,self.ex,inventory_sha=self.sha,xml_root=self.root)
  t=d['entries'][0]['wikipedia_en'][0]['local_text']
  self.assertFalse(t['ai_context_eligible'])
  self.assertEqual(t['source_integrity_status'],'INVENTORY_MISMATCH_UNUSABLE')
  self.assertEqual(t['revision_id'],'17')
  self.assertNotIn('context_excerpt_unverified',t)
  self.assertNotIn('local_private_path',t)
 def test_bad_concept_revision_blocked_even_if_manifest_flag_true(self):
  self.inv['records'][0]['wikipedia_en_inventory'][0]['latest_revision_id']=18
  d=m.dossier(self.inv,self.ex,inventory_sha=self.sha,xml_root=self.root)
  self.assertFalse(d['entries'][0]['wikipedia_en'][0]['local_text']['ai_context_eligible'])
 def test_title_mismatch_retained_but_ineligible(self):
  self.ex['pages'][0]['inventory_title_agrees']=False
  d=m.dossier(self.inv,self.ex,inventory_sha=self.sha,xml_root=self.root)
  t=d['entries'][0]['wikipedia_en'][0]['local_text']
  self.assertFalse(t['ai_context_eligible'])
  self.assertIn('text_sha256',t)
 def test_rejects_digest_tamper(self):
  self.ex['pages'][0]['sha256']='0'*64
  with self.assertRaises(m.DossierError):m.dossier(self.inv,self.ex,inventory_sha=self.sha,xml_root=self.root)
 def test_rejects_mismatched_inventory(self):
  with self.assertRaises(m.DossierError):m.dossier(self.inv,self.ex,inventory_sha='other',xml_root=self.root)
if __name__=='__main__':unittest.main()
