import tkinter as tk, unittest
from pathlib import Path
from unittest.mock import patch
from core import STORY,Store,readjson,writejson
import reliability,starter,test_core,test_v04

class RollingHistory(unittest.TestCase):
    setUp=test_core.TestStore.setUp;tearDown=test_core.TestStore.tearDown
    def test_repeated_deployment_reuses_exact_backup(self):
        self.s.activate(STORY)
        # First deployment normalizes the absent mods directory into an empty one.
        self.s.activate(STORY)
        first=next(p for p in (self.s.root/'backups').iterdir() if readjson(p/'origin.json',{}).get('automatic_kind')=='deployment')
        for _ in range(5):self.s.activate(STORY)
        self.assertEqual(reliability._automatic_groups(self.s)[('deployment',STORY)],[first])
        self.assertTrue(Path(self.s.cfg['setup_backup']).exists())
        self.assertEqual((self.slot/'0').read_text(),'story')
    def test_rolling_sync_and_switch_keep_latest(self):
        self.s.activate(STORY)
        for i in range(5):
            (self.slot/'0').write_text(str(i));self.s.sync();self.s.activate(STORY)
        groups=reliability._automatic_groups(self.s)
        self.assertEqual(len(groups[('deployment',STORY)]),1)
        self.assertEqual(len(groups[('sync',STORY,None)]),1)
        slot=self.slot.relative_to(self.title)/'0'
        self.assertEqual((groups[('sync',STORY,None)][0]/'data'/slot).read_text(),'3')
        self.assertEqual((self.s.data(STORY)/slot).read_text(),'4')
        self.assertTrue(Path(self.s.cfg['setup_backup']).exists())
    def test_legacy_and_manual_archives_not_expired(self):
        self.s.activate(STORY);manual=self.s.capture(record_active=False,reason='Installation verification');legacy=self.s.capture()
        self.s.import_save('Sandbox',self.title);deleted=self.s.delete_save('Sandbox',self.s.entries('Sandbox')[0])
        for i in range(3):
            (self.slot/'0').write_text(str(i));self.s.sync();self.s.activate(STORY)
        self.assertTrue(all(p.exists() for p in (manual,legacy,deleted)))
        candidates={r['path'] for r in reliability.review_automatic_cleanup(self.s,1)}
        self.assertIn(legacy,candidates);self.assertNotIn(manual,candidates);self.assertNotIn(deleted,candidates)
        self.assertNotIn(Path(self.s.cfg['setup_backup']),candidates)
    def test_config_history_rolls_over(self):
        pkg=self.p/'config';pkg.mkdir();(pkg/'foo.ini').write_text('initial');self.s.add_mod('Sandbox',pkg);self.s.activate('Sandbox')
        for i in range(4):
            (self.runtime/'mods'/'foo.ini').write_text(str(i));self.s.sync()
        paths=[p for key,ps in reliability._automatic_groups(self.s).items() if key[0]=='config' for p in ps]
        self.assertEqual(len(paths),1);self.assertEqual((paths[0]/'foo.ini').read_text(),'2')
    def test_pruning_disabled_during_transaction(self):
        self.s.activate(STORY);self.s.cfg['routine_backup_keep']=2
        (self.slot/'0').write_text('new');self.s.activate(STORY);self.s.cfg['routine_backup_keep']=1
        writejson(self.s.root/'transaction.json',{'fixture':True});reliability.prune_automatic(self.s)
        self.assertEqual(len(reliability._automatic_groups(self.s)[('deployment',STORY)]),2)
    def test_starter_seed_once_and_no_resurrection(self):
        if not starter.ARCHIVE.is_file():self.skipTest('Private starter omitted')
        sn=starter.seed_sandbox(self.s);self.assertTrue(sn);self.assertEqual(self.s.entries('Sandbox')[0]['name'],'Free Roam');self.assertIsNone(starter.seed_sandbox(self.s))
        self.s.delete_save('Sandbox',self.s.entries('Sandbox')[0]);self.assertIsNone(starter.seed_sandbox(Store(self.s.root)));self.assertFalse(self.s.entries('Sandbox'))
        self.assertEqual((self.slot/'0').read_text(),'story')
    def test_existing_sandbox_not_changed(self):
        if not starter.ARCHIVE.is_file():self.skipTest('Private starter omitted')
        self.s.new_save('Sandbox');before=self.s.entries('Sandbox');self.assertIsNone(starter.seed_sandbox(self.s));self.assertEqual(self.s.entries('Sandbox'),before)

class PolishUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def test_dark_settings_style_and_tab_content(self):
        self.app.settings_home();self.w.update();d=self.top()[0]
        self.assertFalse(any(isinstance(w,tk.ttk.Notebook) for w in self.widgets(d)))
        for name,button in d.settings_tabs.items():
            button.invoke();self.w.update();self.assertEqual(d.settings_selected,name)
            self.assertEqual(button.cget('fg'),self.appmod.ACC)
            self.assertTrue(d.settings_pages[name].winfo_ismapped())
            self.assertFalse(any(p.winfo_ismapped() for n,p in d.settings_pages.items() if n!=name))
        d.settings_tabs['General'].invoke();self.w.update()
        self.assertFalse(d.settings_canvases['General']._overflow)
    def test_settings_default_scale_and_resize(self):
        self.assertEqual(self.s.cfg['ui_scale'],125)
        self.app.settings_home();self.w.update();d=self.top()[0]
        self.assertGreater(d.winfo_width(),d.winfo_height())
        self.assertGreaterEqual(d.winfo_width(),min(800,d.winfo_screenwidth()-80))
        scale=next(w for w in self.widgets(d) if isinstance(w,tk.ttk.Combobox))
        self.assertEqual(scale.get(),'125%');scale.set('150%');scale.event_generate('<<ComboboxSelected>>');self.w.update()
        self.assertEqual(Store(self.s.root).cfg['ui_scale'],150)
        d.geometry(f'{d.minsize()[0]}x{d.minsize()[1]}');self.w.update()
        self.assertTrue(d.settings_canvases['General']._overflow)
        close=next(w for w in self.widgets(d) if isinstance(w,tk.Button) and w.cget('text')=='Close')
        self.assertTrue(close.winfo_ismapped());self.assertLessEqual(close.winfo_rooty()+close.winfo_height(),d.winfo_rooty()+d.winfo_height())
    def test_guide_only_in_installed_dialog(self):
        (self.s.profile('Sandbox')/'mods'/'Kerosene.asi').touch();self.app.selected='Sandbox';self.app.modopen=True;self.app.render()
        self.assertFalse(any(isinstance(w,tk.Button) and 'installation guide' in w.cget('text') for w in self.widgets(self.app.cards['Sandbox'][1])))
        with patch.object(self.appmod.mod_updates,'latest_kerosene',return_value=('v1.0','https://kerosene.gg/docs/')):
            self.app.check_mod_updates('Sandbox');self.w.update();d=self.top()[0];self.assertTrue(any(isinstance(w,tk.Button) and 'installation guide' in w.cget('text') for w in self.widgets(d)))
            self.w.after(180,self.w.quit);self.w.mainloop()
