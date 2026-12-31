import unittest, tkinter as tk, shutil
from pathlib import Path
from unittest.mock import patch
from core import STORY,MULTI,Store,slots,writejson
import starter,reliability,test_core,test_v04,test_rc8

class ReleaseStore(unittest.TestCase):
    setUp=test_core.TestStore.setUp;tearDown=test_core.TestStore.tearDown
    def test_pinned_migration_preserves_legacy(self):
        old=self.s.profile(MULTI)/'mods'/'legacy.dll';old.write_bytes(b'old')
        self.s.cfg['layout']=[{'title':'old group','children':[MULTI,'Sandbox']},STORY];self.s.save()
        s=Store(self.s.root);self.assertTrue(old.exists());self.assertEqual(s.cfg['layout'][0]['children'],['Sandbox'])
        for fn,args in [(s.remove,(MULTI,)),(s.new_save,(MULTI,)),(s.import_save,(MULTI,self.title)),(s.add_mod,(MULTI,old))]:
            with self.assertRaises(ValueError):fn(*args)
        self.assertEqual(s.entries(MULTI),[]);self.assertEqual(s.mods(MULTI),[])
    def test_multiplayer_isolation(self):
        self.s.activate(STORY);p=self.s.data(STORY)/self.slot.relative_to(self.title)/'0'
        test_rc8.install_fixture(self.s,self.p);self.s.activate(MULTI);self.assertFalse(slots(self.title));self.assertEqual(p.read_text(),'story')
        self.slot.mkdir(parents=True);(self.slot/'0').write_text('multiplayer local');(self.slot/'manifest').write_text('fixture')
        self.assertEqual(self.s.sync(),(False,0,0));self.s.activate(STORY);self.assertEqual((self.slot/'0').read_text(),'story')
        self.assertTrue(any(r['owner']==MULTI for r in reliability.catalog(self.s)))
    def test_starter_original_and_optional(self):
        if not starter.ARCHIVE.is_file():self.skipTest('Private starter archive intentionally not bundled')
        self.assertFalse(self.s.entries('Sandbox'));sn=starter.import_free_roam(self.s,'Sandbox');self.assertEqual(len(slots(self.s.data('Sandbox',sn))),3)
        self.assertEqual(self.s.entries('Sandbox')[0]['name'],'Free Roam');self.assertEqual((self.slot/'0').read_text(),'story')
        sn2=starter.import_free_roam(self.s,'Sandbox');self.assertNotEqual(sn,sn2)
    def test_permanent_deletion_only_selected_archive(self):
        self.s.activate(STORY);sn=self.s.import_current('Sandbox');e=self.s.entries('Sandbox')[0];self.s.delete_save('Sandbox',e)
        row=next(r for r in reliability.catalog(self.s) if r['kind']=='save');reliability.delete_recovery(self.s,row);self.assertFalse(row['path'].exists());self.assertEqual((self.slot/'0').read_text(),'story')
        initial=next(r for r in reliability.catalog(self.s) if str(r['path'])==self.s.cfg['setup_backup'])
        with self.assertRaises(ValueError):reliability.delete_recovery(self.s,initial)
        with self.assertRaises(ValueError):reliability.delete_recovery(self.s,{'path':self.s.profile(STORY),'kind':'save'})
        b=self.s.capture();r=next(r for r in reliability.catalog(self.s) if r['path']==b);writejson(self.s.root/'transaction.json',{'test':True})
        with self.assertRaises(ValueError):reliability.delete_recovery(self.s,r)

class ReleaseUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def wait(self,ms=500):self.w.after(ms,self.w.quit);self.w.mainloop();self.w.update()
    def test_pinned_ui_and_multiplayer_launcher(self):
        launcher=self.runtime/'vodka-launcher.exe';test_rc8.install_fixture(self.s,self.p);self.s.cfg['fastermp_isolation_ack']=True;self.s.activate(STORY);self.app.selected=MULTI;self.app.render();self.w.update()
        self.assertEqual(self.app.story.pack_slaves(),[self.app.cards[n][0] for n in (STORY,MULTI)])
        self.assertEqual(self.app.start.cget('text'),'Start Multiplayer');self.assertFalse(hasattr(self.app.cards[MULTI][2],'_remove'))
        self.assertFalse(any(isinstance(c,tk.Label) and c.cget('text') in ('SAVE GAMES','MODS') for c in self.widgets(self.app.cards[MULTI][1])))
        with patch.object(self.appmod.subprocess,'Popen') as popen:
            self.app.launch();self.wait();self.assertEqual(popen.call_args.args[0],[str(launcher)]);self.assertEqual(popen.call_args.kwargs['env']['FASTERMP_NO_ANALYTICS'],'1')
    def test_deploy_no_launch(self):
        self.s.activate(STORY);(self.s.profile('Sandbox')/'mods'/'Kerosene.asi').write_text('fixture');self.app.selected='Sandbox';self.app.render();self.assertTrue(self.app.deploy_button.winfo_manager())
        with patch.object(self.appmod.subprocess,'Popen') as popen:
            self.app.deploy();self.wait();popen.assert_not_called()
        self.assertEqual(self.s.cfg['active']['profile'],'Sandbox');self.assertFalse(self.app.deploy_button.winfo_manager())
    def test_unified_import(self):
        self.app.selected=STORY;self.app.render();card=self.app.cards[STORY][1]
        self.assertFalse(any(isinstance(c,tk.Button) and 'Import Current Save' in c.cget('text') for c in self.widgets(card)))
        self.app.import_save(STORY);d=self.top()[0];buttons=[c.cget('text') for c in self.widgets(d) if isinstance(c,tk.Button)]
        self.assertTrue(any('Import Current Save' in b for b in buttons));self.assertTrue(any('Starter Save' in b for b in buttons));self.assertTrue(any('Browse' in b and '▾' not in b for b in buttons))

