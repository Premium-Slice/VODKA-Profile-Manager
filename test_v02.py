import json, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import test_core
from core import STORY, slots
from discovery import installations, data_candidates
import sixm

class TestV02(unittest.TestCase):
    setUp=test_core.TestStore.setUp
    tearDown=test_core.TestStore.tearDown
    def test_assignment_preserves_live_and_unassigned(self):
        p2=self.slot.parent.parent/'SARC0002~abcd'/'v1';p2.mkdir(parents=True);(p2/'manifest').write_text('fixture');(p2/'0').write_text('second')
        entries=self.s.scan_live(); keys={p.name:k for k,p,t in entries};self.s.setup_assign({keys['SARC0001~abcd']:STORY,keys['SARC0002~abcd']:None})
        self.assertEqual((p2/'0').read_text(),'second'); self.assertEqual(len(self.s.entries(STORY)),1);self.assertEqual(self.s.entries(STORY)[0]['name'],'Unnamed Save (1)');self.assertTrue(Path(self.s.cfg['setup_backup']).is_dir()); self.s.restore_hidden(STORY);self.assertEqual(len(self.s.entries(STORY)),2)
    def test_import_folder_numbering_archive(self):
        a=self.s.import_save('Sandbox',self.title);b=self.s.import_save('Sandbox',self.title)
        es=self.s.entries('Sandbox');self.assertEqual({e['name'] for e in es},{'Unnamed Save (1)','Unnamed Save (2)'})
        e=next(e for e in es if e['snapshot']==a); dest=self.s.delete_save('Sandbox',e);self.assertTrue(dest.is_dir());self.assertEqual(len(self.s.entries('Sandbox')),1)
    def test_native_hide_does_not_remove(self):
        self.s.activate(STORY); e=self.s.entries(STORY)[0];self.s.delete_save(STORY,e);self.assertFalse(self.s.entries(STORY));self.assertTrue((self.slot/'0').exists());self.s.restore_hidden(STORY);self.assertEqual(len(self.s.entries(STORY)),1)
    def test_discover_portable(self):
        self.assertIn(self.runtime.resolve(),installations([self.runtime],max_dirs=200))
        with patch.dict('os.environ',{'LARP_DATA_DIR':str(self.title.parent)}):self.assertIn(self.title.resolve(),data_candidates())
    def test_write_noop(self):
        before=self.s.file.stat().st_mtime_ns; self.s.discover(); self.assertEqual(self.s.file.stat().st_mtime_ns,before)

class TestSixM(unittest.TestCase):
    def payload(self):return {'tag_name':'v0.8.1','assets':[{'name':'SixM-Setup.exe','browser_download_url':sixm.ASSET,'size':123,'digest':'sha256:'+sixm.PINNED_DIGEST}]}
    def test_asset_metadata(self):self.assertEqual(sixm.asset_info(self.payload())[2],sixm.PINNED_DIGEST)
    def test_missing_digest(self):
        p=self.payload();p['assets'][0]['digest']=None
        with self.assertRaises(ValueError):sixm.asset_info(p)
    def test_url_guard(self):
        for url in ['http://github.com/test','https://github.com.evil.net/test','https://user@github.com/test']:
            with self.assertRaises(ValueError):sixm.check_url(url)
    def test_wrong_asset(self):
        p=self.payload();p['assets'][0]['browser_download_url']='https://github.com/random/setup.exe'
        with self.assertRaises(ValueError):sixm.asset_info(p)
if __name__=='__main__':unittest.main()
