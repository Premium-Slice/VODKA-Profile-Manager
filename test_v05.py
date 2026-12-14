import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from core import STORY
import test_core
import test_v04
import sixm

class RecoveryTests(unittest.TestCase):
    setUp=test_core.TestStore.setUp
    tearDown=test_core.TestStore.tearDown
    def test_matching_profile_and_backup_origin(self):
        self.s.setup_assign({k:'Sandbox' for k,p,t in self.s.scan_live()})
        self.assertEqual(self.s.recovery_origin(self.title)[0],('Sandbox',))
        self.s.activate('Sandbox');b=self.s.capture()
        self.assertEqual(self.s.recovery_origin(b/'data'),(('Sandbox',),'Recorded backup origin'))
    def test_same_slot_id_not_same_save(self):
        self.s.setup_assign({k:'Sandbox' for k,p,t in self.s.scan_live()})
        f=next(self.title.rglob('manifest'));f.write_text('different campaign bytes')
        self.assertEqual(self.s.recovery_origin(self.title)[0],())
    def test_legacy_and_current_asset(self):
        for repo in (sixm.REPOSITORY,sixm.LEGACY_REPOSITORY):
            url=f'https://github.com/{repo}/releases/download/v0.8.1/SixM-Setup.exe'
            a={'name':'SixM-Setup.exe','browser_download_url':url,'size':123,'digest':'sha256:'+sixm.PINNED_DIGEST}
            self.assertEqual(sixm.asset_info({'tag_name':'v0.8.1','assets':[a]})[0],url)
            a['browser_download_url']=url.replace(repo,'untrusted/other')
            with self.assertRaises(ValueError):sixm.asset_info({'tag_name':'v0.8.1','assets':[a]})

class UIChanges(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def test_scroll_only_when_overflow(self):
        self.w.geometry('900x1000');self.w.update()
        self.assertFalse(self.app.canvas._overflow);self.assertFalse(self.app.scroll.winfo_manager())
        c=self.app.canvas;self.app.wheel(SimpleNamespace(x_root=c.winfo_rootx()+2,y_root=c.winfo_rooty()+2,delta=-120,num=0));self.assertEqual(c.yview(),(0.,1.))
        for i in range(12):self.s.create('Extra '+str(i))
        self.app.render();self.w.update();self.assertTrue(c._overflow);self.assertTrue(self.app.scroll.winfo_manager())
        for i in range(12):self.s.remove('Extra '+str(i))
        self.app.render();self.w.update();self.assertFalse(c._overflow);self.assertEqual(c.yview(),(0.,1.))
    def test_other_profile_warning_and_no_autoselection(self):
        self.s.setup_assign({k:'Sandbox' for k,p,t in self.s.scan_live()});self.app.scan_story_notice();self.app.render();self.w.update()
        self.assertEqual(self.app.story_notice,('other',1));self.app.open_story_notice();self.w.update();d=self.top()[0]
        self.assertEqual(d.title(),'Import save');self.assertFalse(any(isinstance(c,tk.Listbox) for c in self.widgets(d)))
    def test_import_buttons_are_icon_only_and_in_section_headers(self):
        self.app.selected='Sandbox';self.app.render();self.w.update();card=self.app.cards['Sandbox'][1]
        for label,folder in [('Import save','Open selected save folder'),('Import mod','Open mod folder')]:
            b=next(c for c in self.widgets(card) if getattr(c,'tooltip',None)==label);f=next(c for c in self.widgets(card) if getattr(c,'tooltip',None)==folder)
            self.assertEqual(b.cget('text'),'');self.assertIs(b.master,f.master);self.assertTrue(b.winfo_ismapped())
