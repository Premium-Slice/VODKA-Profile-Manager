import unittest, zipfile
from unittest.mock import patch
from pathlib import Path
from core import STORY,slots
import test_core,kerosene,sixm
class TestV03(unittest.TestCase):
    setUp=test_core.TestStore.setUp
    tearDown=test_core.TestStore.tearDown
    def test_direct_manifest(self):
        self.slot.rename(self.slot.with_name('version-data')); p=self.slot.parent; self.assertEqual(len(slots(self.title)),1); self.assertEqual(slots(self.title)[0][1],p)
    def test_opaque_save_tree(self):
        import shutil
        shutil.rmtree(self.slot.parent);(self.title/'saves'/'other-format').write_text('save'); self.assertEqual(slots(self.title)[0][0],'saves'); self.s.setup_assign({'saves':STORY});self.assertEqual(self.s.entries(STORY)[0]['slot'],'saves')
    def test_story_recovery_keeps_live(self):
        self.s.setup_assign({k:None for k,p,t in self.s.scan_live()}); self.assertFalse(self.s.entries(STORY));sn=self.s.recover_story(self.title); self.assertEqual(self.s.entries(STORY)[0]['snapshot'],sn);self.assertEqual((self.slot/'0').read_text(),'story')
    def test_kerosene_detection_and_adoption(self):
        self.assertIsNone(self.s.required_mod('Sandbox'));m=self.runtime/'mods';m.mkdir();(m/'Kerosene.asi').write_text('fixture');(m/'ViceHook.dll').touch();(self.runtime/'xinput1_4.dll').touch(); self.s.adopt_kerosene(self.runtime);self.assertIsNotNone(self.s.required_mod('Sandbox'));self.s.cfg['profiles']['Sandbox']['disabled']=['Kerosene'];self.assertIsNone(self.s.required_mod('Sandbox'))
    def test_kerosene_zip_validation(self):
        z=self.p/'Kerosene.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('mods/Kerosene.asi','fixture')
        with self.assertRaises(ValueError):self.s.add_kerosene(z)
        with zipfile.ZipFile(z,'a') as f:f.writestr('mods/ViceHook.dll','fixture');f.writestr('bin/xinput1_4.dll','fixture')
        self.s.add_kerosene(z); self.assertTrue(self.s.required_mod('Sandbox'))
    def test_launcher_custom_path(self):
        from discovery import configured_data, data_candidates, guess
        import json
        (self.runtime/'launcher-config.json').write_text(json.dumps({'paths':{'dataDir':str(self.title.parent)}}))
        self.assertEqual(configured_data(self.runtime)[0],[self.title.resolve()]);self.assertIn(self.title.resolve(),data_candidates(self.runtime));self.assertEqual(guess(self.runtime)['title'],str(self.title.resolve()))
    def test_rebind_keeps_both_locations(self):
        import shutil
        self.s.setup_assign({k:STORY for k,p,t in self.s.scan_live()});new=self.p/'custom'/'7952987A';shutil.copytree(self.title,new);slot=new/self.slot.relative_to(self.title);(slot/'0').write_text('other')
        sn=self.s.rebind_story(new);self.assertEqual(self.s.cfg['paths']['title'],str(new.resolve()));self.assertIsNone(self.s.cfg['active']);self.assertEqual((self.slot/'0').read_text(),'story');self.assertEqual((slot/'0').read_text(),'other');self.assertTrue(any(e['snapshot']==sn for e in self.s.entries(STORY)))
    def test_kerosene_metadata(self):
        a={'name':'Kerosene-0.11.1-alpha-larp.zip','browser_download_url':'https://github.com/ACDevkit/Kerosene/releases/download/v0.11.1-alpha/Kerosene-0.11.1-alpha-larp.zip','size':12,'digest':'sha256:'+'a'*64};p=[{'tag_name':'v0.11.1-alpha','assets':[a]}];self.assertEqual(kerosene.asset_info(p)[2],'a'*64);a['digest']=''
        with self.assertRaises(ValueError):kerosene.asset_info(p)
if __name__=='__main__':unittest.main()
