import unittest,tempfile,zipfile
from pathlib import Path
from core import Store,STORY,slots,unpack,writejson

class TestStore(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name);self.s=Store(self.p/'manager'); self.title=self.p/'live'/'7952987A'; self.title.mkdir(parents=True);self.runtime=self.p/'runtime';self.runtime.mkdir();
  for n in ['vodka.exe','vodka-launcher.exe']:(self.runtime/n).touch()
  self.s.cfg['paths']={'title':str(self.title),'runtime':str(self.runtime/'vodka.exe'),'launcher':str(self.runtime/'vodka-launcher.exe')};self.s.save()
  self.slot=self.title/'saves'/'0009000000000001'/'00000000-0000-0000-0000-00007952987a'/'SARC0001~abcd'/'v1';self.slot.mkdir(parents=True);(self.slot/'manifest').write_text('fixture');(self.slot/'0').write_text('story');(self.title/'storage').mkdir();(self.title/'storage'/'data').write_text('settings')
 def tearDown(self):self.tmp.cleanup()
 def test_profiles_switch_and_restore(self):
  (self.runtime/'mods').mkdir();(self.runtime/'mods'/'foo.dll').write_text('mod');(self.runtime/'xinput1_4.dll').write_text('loader')
  self.s.activate(STORY); self.assertFalse((self.runtime/'xinput1_4.dll').exists());self.assertTrue((self.s.profiles/'Existing Mods').exists());self.assertEqual((self.slot/'0').read_text(),'story')
  e=self.s.entries(STORY)[0];self.s.clone(STORY,e,'Sandbox'); se=self.s.entries('Sandbox')[0]
  self.s.activate('Sandbox',se);(self.slot/'0').write_text('chaos');self.s.activate(STORY);self.assertEqual((self.slot/'0').read_text(),'story');self.s.activate('Sandbox',se);self.assertEqual((self.slot/'0').read_text(),'chaos')
 def test_import_export(self):
  self.s.activate(STORY);e=self.s.entries(STORY)[0];self.s.rename_save(STORY,e,'Named');e=self.s.entries(STORY)[0];z=self.p/'save.zip';self.s.export(STORY,e,z);sn=self.s.import_save('Sandbox',z);entry=self.s.entries('Sandbox')[0];self.assertEqual(entry['name'],'Named');self.assertEqual(entry['snapshot'],sn);self.assertEqual(len(slots(self.s.data('Sandbox',sn))),1)
 def test_mod_package(self):
  z=self.p/'Kerosene.zip';
  with zipfile.ZipFile(z,'w') as f:f.writestr('mods/Kerosene.asi','fixture');f.writestr('bin/xinput1_4.dll','loader')
  self.s.add_mod('Sandbox',z);self.s.activate('Sandbox');self.assertTrue((self.runtime/'mods'/'Kerosene.asi').exists());self.assertTrue((self.runtime/'xinput1_4.dll').exists());self.s.activate(STORY);self.assertFalse((self.runtime/'xinput1_4.dll').exists());self.assertFalse((self.runtime/'mods'/'Kerosene.asi').exists())
 def test_story_protected(self):
  with self.assertRaises(ValueError):self.s.remove(STORY)
  with self.assertRaises(ValueError):self.s.add_mod(STORY,self.p/'fake.dll')
 def test_manual_profiles(self):
  (self.s.profiles/'Test').mkdir();self.s.discover();self.assertIn('Test',self.s.cfg['layout']);self.s.remove('Test');self.assertNotIn('Test',self.s.cfg['layout'])
 def test_zip_traversal(self):
  z=self.p/'bad.zip';
  with zipfile.ZipFile(z,'w') as f:f.writestr('../bad','bad')
  with self.assertRaises(ValueError):unpack(z,self.p/'out')
 def test_recovery(self):
  self.s.activate(STORY); old=self.title/'old';live=self.title/'saves';new=self.title/'new';live.rename(old);live.mkdir();(live/'test').touch();writejson(self.s.root/'transaction.json',{'moves':[{'live':str(live),'old':str(old),'new':str(new),'had':True,'hasnew':True}],'committed':False,'previous':self.s.cfg['active'],'next':None});self.s.recover();self.assertTrue((self.slot/'0').exists());self.assertFalse((live/'test').exists())
if __name__=='__main__': unittest.main()
