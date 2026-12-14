import time
import unittest, tkinter as tk, zipfile, threading
from types import SimpleNamespace
from unittest.mock import patch
from core import STORY, slots, save_fingerprint
import test_core, test_v04, mod_updates, sixm, kerosene

class SaveTests(unittest.TestCase):
    setUp=test_core.TestStore.setUp;tearDown=test_core.TestStore.tearDown
    def test_import_current_and_duplicate(self):
        fp=save_fingerprint(self.title)
        self.assertEqual(self.s.current_save_matches(),())
        self.s.import_current('Sandbox')
        self.assertEqual(self.s.current_save_matches(),('Sandbox',))
        self.assertEqual(save_fingerprint(self.title),fp)
        (self.slot/'0').write_text('new data')
        self.assertEqual(self.s.current_save_matches(),())
        self.s.import_current(STORY)
        self.assertEqual(self.s.current_save_matches(),(STORY,))
    def test_fresh_save_roundtrip(self):
        self.s.setup_assign({k:STORY for k,p,t in self.s.scan_live()})
        sn=self.s.new_save(STORY);entry=next(e for e in self.s.entries(STORY) if e['snapshot']==sn)
        self.assertEqual(entry['folder'],'Not yet created in game')
        self.assertEqual(entry['slot'],'')
        self.assertTrue((self.slot/'0').is_file())
        self.s.activate(STORY,entry);self.assertEqual(slots(self.title),[])
        self.slot.mkdir(parents=True);(self.slot/'manifest').write_text('fixture');(self.slot/'0').write_text('new campaign')
        entry=next(e for e in self.s.entries(STORY) if e['snapshot']==sn)
        self.assertEqual(entry['folder'],'SARC0001~abcd')
        self.s.activate(STORY,None);self.assertEqual((self.slot/'0').read_text(),'story')
        self.s.activate(STORY,entry);self.assertEqual((self.slot/'0').read_text(),'new campaign')
    def test_fresh_export_fails_clearly(self):
        sn=self.s.new_save(STORY);entry=self.s.entries(STORY)[0]
        with self.assertRaisesRegex(ValueError,'Play and save'):self.s.export(STORY,entry,self.p/'blank.zip')
    def test_version_fallback(self):
        dll=self.p/'Kerosene.asi';dll.write_bytes(b'MZ\0example\x000.11.1-alpha\x00')
        self.assertEqual(mod_updates.kerosene_version(dll),'0.11.1-alpha')
        dll.write_bytes(b'MZ\x000.10.1-alpha\x00other\x000.11.1-alpha\x00')
        self.assertIsNone(mod_updates.kerosene_version(dll))
        z=self.p/'Kerosene-0.11.1-alpha-larp.zip'
        with zipfile.ZipFile(z,'w') as f:f.write(dll,'mods/Kerosene.asi')
        self.assertEqual(mod_updates.kerosene_version(dll,self.p),'0.11.1-alpha')
        dll.write_bytes(b'other');self.assertIsNone(mod_updates.kerosene_version(dll,self.p))

class UI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def wait(self,ms=400):
        self.w.after(ms,self.w.quit);self.w.mainloop();self.w.update()
        deadline=time.monotonic()+5
        while self.app.file_busy and time.monotonic()<deadline:self.w.after(50,self.w.quit);self.w.mainloop();self.w.update()
    def button(self,d,text):return next(c for c in self.widgets(d) if isinstance(c,tk.Button) and text in c.cget('text'))
    def test_other_warning_only_recovery_and_duplicate_confirmation(self):
        self.s.setup_assign({k:'Sandbox' for k,p,t in self.s.scan_live()});self.app.scan_story_notice();self.app.selected=STORY;self.app.render();self.w.update()
        card=self.app.cards[STORY][1];self.assertFalse(any(isinstance(c,tk.Label) and 'Saves belong to another profile' in c.cget('text') for c in self.widgets(card)))
        self.app.import_save(STORY);b=self.button(self.top()[0],'Import Current Save')
        with patch.object(self.appmod.messagebox,'askyesno',return_value=False) as confirm:b.invoke();self.wait();self.assertIn('Sandbox',confirm.call_args.args[1]);self.assertFalse(self.s.entries(STORY))
        self.app.import_save(STORY);b=self.button(self.top()[0],'Import Current Save')
        with patch.object(self.appmod.messagebox,'askyesno',return_value=True):b.invoke();self.wait()
        self.assertEqual(len(self.s.entries(STORY)),1)
        self.assertEqual(self.app.saveid,self.s.entries(STORY)[0]['id'])
    def test_new_save_button(self):
        self.app.selected=STORY;self.app.render();self.w.update();self.button(self.app.cards[STORY][1],'New Save').invoke();self.assertEqual(self.s.entries(STORY)[0]['folder'],'Not yet created in game')
    def test_kerosene_disabled_and_closes_on_success(self):
        z=self.p/'Kerosene-0.11.1-alpha-larp.zip'
        with zipfile.ZipFile(z,'w') as f:
            for n in ('mods/Kerosene.asi','mods/ViceHook.dll','bin/xinput1_4.dll'):f.writestr(n,'fixture')
        self.app.install_kerosene();d=self.top()[0];b=self.button(d,'Download & install Kerosene')
        with patch.object(kerosene,'download',return_value=(z,'fixture-digest')) as dl,patch.object(self.appmod.messagebox,'askyesno',return_value=True):
            b.invoke();self.assertEqual(b.cget('state'),'disabled');self.assertEqual(b.cget('bg'),self.appmod.EDGE);b.invoke();self.wait();self.assertEqual(dl.call_count,1)
        self.assertFalse(self.top());self.assertFalse(self.app.six_busy);self.assertEqual(self.s.cfg['mod_versions']['Sandbox']['version'],'0.11.1-alpha')
    def test_sixm_disabled_and_closes_on_success(self):
        launcher=self.p/'VIMP.exe';launcher.touch();installer=self.p/'VIMP-Setup.exe';installer.touch()
        self.app.install_sixm();d=self.top()[0];b=self.button(d,'Download & install VIMP')
        with patch.object(self.appmod,'os',SimpleNamespace(name='nt')),patch.object(self.appmod,'assert_closed'),patch.object(self.appmod.messagebox,'askyesno',return_value=True) as confirm,patch.object(sixm,'download',return_value=(installer,'fixture-digest')) as dl,patch.object(sixm,'locate',return_value=[launcher]),patch.object(self.appmod.subprocess,'Popen',return_value=SimpleNamespace(wait=lambda:0)) as proc:
            b.invoke();self.assertEqual(b.cget('state'),'disabled');self.assertEqual(b.cget('bg'),self.appmod.EDGE);b.invoke();self.wait(850);self.assertEqual(dl.call_count,1);self.assertEqual(proc.call_count,1);self.assertEqual(confirm.call_count,2)
        self.assertFalse(self.top());self.assertFalse(self.app.six_busy);self.assertEqual(self.s.cfg['sixm'],str(launcher))
    def test_cancel_installer_prompt_reenables(self):
        installer=self.p/'VIMP-Setup.exe';installer.touch();self.app.install_sixm();d=self.top()[0];b=self.button(d,'Download & install VIMP')
        with patch.object(self.appmod,'os',SimpleNamespace(name='nt')),patch.object(self.appmod,'assert_closed'),patch.object(self.appmod.messagebox,'askyesno',side_effect=[True,False]),patch.object(sixm,'download',return_value=(installer,'fixture-digest')),patch.object(self.appmod.subprocess,'Popen') as proc:
            b.invoke();self.wait();proc.assert_not_called()
        self.assertEqual(b.cget('state'),'normal');self.assertFalse(self.app.six_busy);self.assertTrue(d.winfo_exists())
