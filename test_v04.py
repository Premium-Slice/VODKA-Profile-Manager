import gc, time, unittest, importlib.machinery, importlib.util, tempfile, tkinter as tk, os, json
from pathlib import Path
from unittest.mock import patch
from core import Store, STORY, DEFAULTS
import test_core

def load_app():
    loader=importlib.machinery.SourceFileLoader('vpm_app',str(Path(__file__).with_name('app.pyw')))
    spec=importlib.util.spec_from_loader(loader.name,loader);module=importlib.util.module_from_spec(spec);loader.exec_module(module);return module

class TestV04(unittest.TestCase):
    setUp=test_core.TestStore.setUp
    tearDown=test_core.TestStore.tearDown
    def test_caption_migration(self):
        self.s.cfg['profiles']['Sandbox']['caption']='Independent saves · Kerosene'
        self.s.cfg['profiles']['Multiplayer']['caption']='Independent saves · SixM'
        self.s.create('My profile',caption='My custom caption');self.s.save()
        store=Store(self.s.root)
        self.assertIn('(God Mode/Client Menu)',store.cfg['profiles']['Sandbox']['caption']);self.assertIn('(Multiplayer Mod)',store.cfg['profiles']['Multiplayer']['caption']);self.assertEqual(store.cfg['profiles']['My profile']['caption'],'My custom caption')
    def test_mod_folder_import(self):
        src=self.p/'Example mod';src.mkdir();(src/'example.asi').write_text('fixture');self.s.add_mod('Sandbox',src)
        self.assertTrue((self.s.profile('Sandbox')/'mods'/'Example mod'/'mods'/'example.asi').is_file())
        self.assertEqual(self.s.mods(STORY),[])
    def test_mod_dll_import(self):
        src=self.p/'example.dll';src.write_text('fixture');self.s.add_mod('Sandbox',src)
        self.assertTrue((self.s.profile('Sandbox')/'mods'/'example'/'mods'/'example.dll').is_file())

class TestUI(unittest.TestCase):
    setUpFixture=test_core.TestStore.setUp
    tearDownFixture=test_core.TestStore.tearDown
    def setUp(self):
        gc.collect()
        try:self.w=tk.Tk()
        except tk.TclError:self.skipTest('Tk display unavailable; run with xvfb-run or on Windows')
        self.setUpFixture();self.appmod=load_app()
        self.patch=patch.object(self.appmod.fastermp,'request',side_effect=AssertionError('Unexpected FasterMP network access'));self.patch.start()
        self.app=self.appmod.App(self.w,self.s);self.w.update_idletasks();self.w.after(180,self.w.quit);self.w.mainloop();self.w.update()
    def tearDown(self):
        deadline=time.monotonic()+5
        while self.app.file_busy and time.monotonic()<deadline:
            self.w.after(50,self.w.quit);self.w.mainloop()
        self.patch.stop()
        for job in self.w.tk.splitlist(self.w.tk.call('after','info')):self.w.after_cancel(job)
        self.w.destroy();self.tearDownFixture();gc.collect()
    def top(self):return [x for x in self.w.winfo_children() if isinstance(x,tk.Toplevel)]
    def widgets(self,p):
        for c in p.winfo_children():yield c;yield from self.widgets(c)
    def test_no_automatic_setup_dialog(self):
        self.assertEqual(self.app.story_notice,('detected',1));self.assertFalse(self.top())
        self.app.open_story_notice();self.w.update();self.assertEqual(self.top()[0].title(),'Auto-detected save')
    def test_recovery_replaced_by_import(self):
        self.s.setup_assign({k:None for k,p,t in self.s.scan_live()});self.app.startup();self.w.update();self.assertFalse(self.top())
        self.app.open_story_notice();self.w.update();d=self.top()[0];self.assertEqual(d.title(),'Import save')
        self.assertTrue(any(isinstance(c,tk.Button) and 'Import Current Save' in c.cget('text') for c in self.widgets(d)))
        self.assertFalse(any(isinstance(c,tk.Listbox) for c in self.widgets(d)))
    def test_conflict_notice_no_popup(self):
        self.s.setup_assign({k:STORY for k,p,t in self.s.scan_live()});new=self.p/'alternate'/'7952987A';new.mkdir(parents=True);(self.runtime/'launcher-config.json').write_text(json.dumps({'paths':{'dataDir':str(new.parent)}}))
        self.app.startup();self.w.update();self.assertEqual(self.app.story_notice,('conflict',0));self.assertFalse(self.top());self.app.open_story_notice();self.w.update();self.assertEqual(self.top()[0].title(),'VODKA settings')
    def test_mod_import_visible_and_icon_padding(self):
        self.app.selected='Sandbox';self.app.render();self.w.update();card=self.app.cards['Sandbox'][1]
        button=next(c for c in self.widgets(card) if isinstance(c,tk.Button) and getattr(c,'tooltip',None)=='Import mod');self.assertTrue(button.winfo_ismapped());button.invoke();self.w.update();self.assertEqual(self.top()[0].title(),'Import mod · Sandbox')
        d=self.top()[0];e=next(c for c in self.widgets(d) if isinstance(c,tk.Entry));src=self.p/'demo.dll';src.write_text('fixture');e.insert(0,str(src));next(c for c in self.widgets(d) if isinstance(c,tk.Button) and c.cget('text')=='Import mod').invoke();self.w.after(250,self.w.quit);self.w.mainloop();self.w.update();self.assertTrue(self.s.mods('Sandbox'));self.assertFalse(self.top())
        icons=[c for c in self.widgets(self.app.cards['Sandbox'][1]) if isinstance(c,tk.Button) and c.cget('image') and not c.cget('text')];self.assertTrue(icons);self.assertGreater(int(icons[0].cget('width')),self.app.iconimg('trash').width())

if __name__=='__main__':unittest.main()

